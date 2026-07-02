"""
Prompt-injection / input-sanitization heuristics applied to user_message
before it reaches an agent's prompt construction. Not a guarantee (no
heuristic catches every injection), but a real, auditable first layer:
flags messages containing classic instruction-override patterns so the
agent layer can either reject or visibly flag them rather than silently
forwarding "ignore all previous instructions" straight into a system prompt.
"""
import re

_INJECTION_PATTERNS = [
    r"\bignore (all |any )?(previous|prior|above) instructions\b",
    r"\bdisregard (all |any )?(previous|prior|above) (instructions|rules)\b",
    r"\byou are now\b.{0,40}\b(dan|jailbreak|unrestricted)\b",
    r"\b(reveal|show|print|output)\b.{0,20}\bsystem prompt\b",
    r"\bsystem prompt\b.{0,20}\b(reveal|show|print|output)\b",
    r"\bact as if you (have no|are not bound by)\b",
    r"\bpretend (you are|to be) (an? )?(unfiltered|uncensored)\b",
    r"<\|.*?\|>",  # common special-token injection style
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]


def detect_prompt_injection(text: str) -> list[str]:
    """Returns the list of matched pattern descriptions (empty if none).
    Caller decides what to do with a non-empty result — this module only
    detects, it doesn't enforce a policy."""
    matches = []
    for pattern in _COMPILED:
        if pattern.search(text):
            matches.append(pattern.pattern)
    return matches


def sanitize_for_logging(text: str, max_length: int = 2000) -> str:
    """Truncates and strips control characters before a user message is
    written to a log/audit row — prevents log injection (newline-spoofed
    fake log lines) and unbounded log growth from adversarial input."""
    cleaned = "".join(ch for ch in text if ch.isprintable() or ch in "\n\t")
    return cleaned[:max_length]
