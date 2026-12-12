import re
from dataclasses import dataclass

# Patterns for values that should never reach another agent verbatim, even
# inside an item that is otherwise fine to share. Order matters: more
# specific patterns run first so their matches are not re-labelled.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "PRIVATE_KEY",
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
    ),
    ("JWT", re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}\b")),
    (
        "API_KEY",
        re.compile(
            r"\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}"
            r"|gh[pousr]_[A-Za-z0-9]{30,}"
            r"|github_pat_[A-Za-z0-9_]{40,}"
            r"|AKIA[0-9A-Z]{16}"
            r"|xox[abprs]-[A-Za-z0-9-]{10,}"
            r"|AIza[0-9A-Za-z_-]{35})\b"
        ),
    ),
    (
        "SECRET_ASSIGNMENT",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*['\"]?[^\s'\",;]{6,}"
        ),
    ),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    (
        "PHONE",
        re.compile(
            r"(?<![\w+])(?:\+?\d{1,3}[\s-]?)?(?:1[3-9]\d{9}|\(?\d{3}\)?[\s-]\d{3}[\s-]\d{4})\b"
        ),
    ),
    ("ID_CARD", re.compile(r"\b\d{17}[\dXx]\b")),
    ("CARD_NUMBER", re.compile(r"\b(?:(?:\d{4}[ -]?){3}\d{4}|3[47]\d{2}[ -]?\d{6}[ -]?\d{5})\b")),
]


@dataclass(frozen=True)
class Redaction:
    kind: str
    count: int


def redact(text: str) -> tuple[str, list[Redaction]]:
    """Replace sensitive values with ``[REDACTED:KIND]`` placeholders."""
    found: list[Redaction] = []
    for kind, pattern in _PATTERNS:
        text, n = pattern.subn(f"[REDACTED:{kind}]", text)
        if n:
            found.append(Redaction(kind, n))
    return text, found
