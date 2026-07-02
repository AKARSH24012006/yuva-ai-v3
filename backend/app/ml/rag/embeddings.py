"""
Pluggable embedding provider. Mirrors app/services/llm_client.py's pattern
deliberately: production uses Sentence Transformers (downloaded from
HuggingFace) or OpenAI's embeddings API, but the whole RAG pipeline must
still be buildable, testable, and demoable without network access to either.

The fallback is a deterministic hashing embedding — NOT semantically
meaningful (it won't cluster "doctor" near "physician"), but it is stable,
fast, and dependency-free, which is exactly what's needed to prove the
ingestion -> storage -> retrieval -> citation pipeline is wired correctly
end to end. Swapping in real embeddings later (set EMBEDDING_PROVIDER=
sentence_transformers or openai) changes zero calling code.
"""
import hashlib
import json

import numpy as np

from app.core.config import settings

EMBEDDING_DIM = 384  # matches all-MiniLM-L6-v2, the intended sentence_transformers model


class EmbeddingProvider:
    def __init__(self) -> None:
        self.provider = settings.EMBEDDING_PROVIDER
        self._model = None
        self._openai_client = None

    def _load_sentence_transformer(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer("all-MiniLM-L6-v2")
        return self._model

    def _load_openai_client(self):
        if self._openai_client is None:
            from openai import OpenAI

            self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return self._openai_client

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Cache-aware: checks Redis for each text's embedding before calling
        the (potentially expensive/rate-limited) underlying provider, and
        writes results back. Cache misses for ALL texts still produce
        correct results — Redis being unreachable degrades to "always
        recompute," never to an error."""
        cached, missing_idx, missing_texts = self._check_cache(texts)
        if not missing_texts:
            return cached

        computed = self._embed_uncached(missing_texts)
        self._write_cache(missing_texts, computed)

        for idx, vec in zip(missing_idx, computed):
            cached[idx] = vec
        return cached

    def _embed_uncached(self, texts: list[str]) -> list[list[float]]:
        if self.provider == "sentence_transformers":
            model = self._load_sentence_transformer()
            return model.encode(texts, normalize_embeddings=True).tolist()

        if self.provider == "openai":
            client = self._load_openai_client()
            response = client.embeddings.create(model="text-embedding-3-small", input=texts)
            return [item.embedding for item in response.data]

        return [self._hash_embedding(t) for t in texts]

    def _cache_key(self, text: str) -> str:
        digest = hashlib.sha256(text.encode()).hexdigest()
        return f"embedding:{self.provider}:{digest}"

    def _check_cache(self, texts: list[str]) -> tuple[list[list[float] | None], list[int], list[str]]:
        results: list[list[float] | None] = [None] * len(texts)
        missing_idx: list[int] = []
        missing_texts: list[str] = []
        try:
            from app.services.cache import redis_client

            keys = [self._cache_key(t) for t in texts]
            raw_values = redis_client.mget(keys)
        except Exception:
            # Redis unreachable/misconfigured — treat everything as a miss
            # rather than failing the request. Caching is an optimization,
            # not a dependency.
            raw_values = [None] * len(texts)

        for i, raw in enumerate(raw_values):
            if raw is not None:
                results[i] = json.loads(raw)
            else:
                missing_idx.append(i)
                missing_texts.append(texts[i])
        return results, missing_idx, missing_texts

    def _write_cache(self, texts: list[str], vectors: list[list[float]]) -> None:
        try:
            from app.services.cache import redis_client

            pipe = redis_client.pipeline()
            for text, vec in zip(texts, vectors):
                # 7-day TTL — embeddings for unchanged content stay valid
                # indefinitely in principle, but a TTL bounds cache growth
                # and naturally self-heals if the embedding model changes
                # without a corresponding cache-key version bump.
                pipe.set(self._cache_key(text), json.dumps(vec), ex=60 * 60 * 24 * 7)
            pipe.execute()
        except Exception:
            pass  # caching is best-effort

    @staticmethod
    def _hash_embedding(text: str) -> list[float]:
        """Deterministic, dependency-free pseudo-embedding for dev/test/CI.
        Hashes overlapping word shingles into a fixed-size vector and
        normalizes it — gives consistent, non-trivial similarity behavior
        (repeated/shared words pull vectors together) without any model."""
        vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        words = text.lower().split()
        for word in words:
            digest = hashlib.sha256(word.encode()).digest()
            idx = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


embedding_provider = EmbeddingProvider()
