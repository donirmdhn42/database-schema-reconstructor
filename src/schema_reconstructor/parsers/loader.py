"""Input loading and safety helpers.

Static analysis is local and offline: inputs are read from disk, SQL is
never executed, and anything that looks like a credential is redacted from
diagnostics and reports.
"""

from __future__ import annotations

import os

from ..models import DatabaseSchema
from .migrations import parse_migration_directory
from .redact import redact
from .sql_parser import parse_sql_file
from .sqlite_file import is_sqlite_file, parse_sqlite_file

__all__ = ["DEFAULT_MAX_BYTES", "load_source", "redact"]

# Refuse absurd inputs rather than exhausting memory. Schema dumps with
# data can be large, so the default is generous; override per call.
DEFAULT_MAX_BYTES = 512 * 1024 * 1024


def load_source(
    path: str, dialect: str | None = None, max_bytes: int = DEFAULT_MAX_BYTES
) -> DatabaseSchema:
    if os.path.isdir(path):
        return parse_migration_directory(path, dialect=dialect)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"input not found: {path}")
    size = os.path.getsize(path)
    if size > max_bytes:
        raise ValueError(
            f"input is {size} bytes, above the {max_bytes}-byte safety limit; "
            "split the dump or raise the limit explicitly"
        )
    if is_sqlite_file(path):
        return parse_sqlite_file(path)
    return parse_sql_file(path, dialect=dialect)
