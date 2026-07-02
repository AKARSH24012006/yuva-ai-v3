"""
Synthetic labeled training data for the Career Affinity Classifier.

This is explicitly synthetic, not scraped/real student records — generating
it programmatically (rather than hand-writing 100+ rows) keeps it
reproducible and auditable: every sample's label is traceable to which
keyword template produced it. Real production training data (anonymized
historical student outcomes) is a data-collection problem, not an
architecture one — swapping this module for a real dataset loader changes
nothing else in train.py/predictor.py, same fallback-provider pattern used
throughout this codebase.
"""
import random

CAREER_LABELS = ["AI/ML Engineer", "Full-Stack Developer", "Data Analyst", "Product Manager"]

_KEYWORD_POOLS = {
    "AI/ML Engineer": [
        "python", "machine learning", "deep learning", "pytorch", "tensorflow",
        "statistics", "data science", "neural networks", "nlp", "computer vision",
        "scikit-learn", "research", "mathematics", "linear algebra", "algorithms",
    ],
    "Full-Stack Developer": [
        "javascript", "react", "node.js", "html", "css", "typescript", "api design",
        "databases", "web development", "git", "docker", "rest apis", "ui design",
        "frontend", "backend",
    ],
    "Data Analyst": [
        "excel", "sql", "data visualization", "tableau", "power bi", "statistics",
        "reporting", "business analysis", "python", "data cleaning", "dashboards",
        "communication", "spreadsheets",
    ],
    "Product Manager": [
        "communication", "leadership", "stakeholder management", "roadmapping",
        "user research", "agile", "business analysis", "presentation", "strategy",
        "prioritization", "market research", "writing",
    ],
}

_NOISE_KEYWORDS = ["reading", "sports", "music", "travel", "photography", "gaming"]


def generate_dataset(samples_per_class: int = 30, seed: int = 42) -> tuple[list[list[str]], list[str]]:
    """Returns (X, y) where X is a list of keyword lists (a synthetic
    student's stated interests/skills) and y is the career label. Each
    sample draws a random subset of its class's keyword pool (so the model
    has to generalize across partial/overlapping keyword sets, not just
    memorize one fixed bag of words per class) plus a small chance of
    unrelated noise keywords, which keeps the task realistically imperfect."""
    rng = random.Random(seed)
    X: list[list[str]] = []
    y: list[str] = []

    for label in CAREER_LABELS:
        pool = _KEYWORD_POOLS[label]
        for _ in range(samples_per_class):
            k = rng.randint(3, 6)
            sample = rng.sample(pool, min(k, len(pool)))
            if rng.random() < 0.3:
                sample.append(rng.choice(_NOISE_KEYWORDS))
            X.append(sample)
            y.append(label)

    # Shuffle in unison so class order isn't trivially positional during CV splits.
    combined = list(zip(X, y))
    rng.shuffle(combined)
    X, y = zip(*combined)
    return list(X), list(y)
