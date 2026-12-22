"""Credential redaction for diagnostics and reports."""

from __future__ import annotations

import re

_CREDENTIAL_PATTERNS = [
    re.compile(r"(?i)(password|passwd|pwd|secret|token|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)://([^:/@\s]+):([^/@\s]+)@"),
    re.compile(r"(?i)identified\s+by\s+'[^']*'"),
    re.compile(r'(?i)identified\s+by\s+"[^"]*"'),
]


def redact(text: str) -> str:
    """Remove credential-looking values from text destined for reports."""
    redacted = _CREDENTIAL_PATTERNS[0].sub(r"\1=[redacted]", text)
    redacted = _CREDENTIAL_PATTERNS[1].sub(r"://\1:[redacted]@", redacted)
    redacted = _CREDENTIAL_PATTERNS[2].sub("IDENTIFIED BY '[redacted]'", redacted)
    redacted = _CREDENTIAL_PATTERNS[3].sub('IDENTIFIED BY "[redacted]"', redacted)
    return redacted
