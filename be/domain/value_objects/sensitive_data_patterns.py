"""Built-in Sensitive Data detectors. Stable, well-known regex patterns —
not business/tenant data, so a plain module-level registry is appropriate
(no repository/DB needed, unlike DICTIONARY matches which are tenant-defined
and go through domain/repositories/dictionary_provider.py)."""

import re

SENSITIVE_DATA_PATTERNS: dict[str, re.Pattern[str]] = {
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "CREDIT_CARD": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}\b"),
    "VN_CCCD": re.compile(r"\b\d{12}\b"),
    "PHONE_VN": re.compile(r"\b(?:\+84|0)(?:3|5|7|8|9)\d{8}\b"),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b"),
}


def is_known_pattern(name: str) -> bool:
    return name in SENSITIVE_DATA_PATTERNS


def match_sensitive_data(pattern_name: str, text: str) -> bool:
    pattern = SENSITIVE_DATA_PATTERNS.get(pattern_name)
    if pattern is None:
        return False
    return pattern.search(text) is not None
