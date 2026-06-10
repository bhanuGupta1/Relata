"""Trust & Safety layer (spec section 7): injection screening + PII redaction.

Prototype implementation is pattern-based; the full build swaps in a
Prompt-Guard-class classifier behind the same two functions.
"""
import re

INJECTION_PATTERNS = [
    r"ignore (all |previous |prior )?(instructions|prompts)",
    r"disregard (the )?(system|above)",
    r"you are now",
    r"reveal (your|the) (system )?prompt",
    r"act as (an?|the) (unrestricted|jailbroken)",
    r"<\s*script",
]

PII_PATTERNS = {
    "email": r"\b[\w.+-]+@[\w-]+\.[\w.]+\b",
    "phone": r"\b(?:\+?\d{1,3}[ -]?)?(?:\(?\d{2,4}\)?[ -]?)?\d{3}[ -]?\d{3,4}\b",
}


def screen_injection(text: str) -> list[str]:
    """Return list of matched attack patterns (empty = clean)."""
    return [p for p in INJECTION_PATTERNS if re.search(p, text, re.I)]


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Redact emails/phones before text is stored or sent to a model."""
    found = []
    for label, pat in PII_PATTERNS.items():
        if re.search(pat, text):
            found.append(label)
            text = re.sub(pat, f"[{label} redacted]", text)
    return text, found
