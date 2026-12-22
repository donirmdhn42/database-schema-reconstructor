"""Sequential SQL migration directory analysis.

Files are sorted deterministically (numeric prefix first, then name) and
applied in order to one model. Operations the parser cannot understand
surface as diagnostics; the result is never presented as a complete final
schema when such diagnostics exist.
"""

from __future__ import annotations

import os
import re

from ..models import DatabaseSchema, Diagnostic
from .sql_parser import SqlSchemaParser, detect_dialect, normalize_dialect

_NUMERIC_PREFIX = re.compile(r"^(\d+)")


def discover_migrations(directory: str) -> list[str]:
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"not a directory: {directory}")
    names = [
        n
        for n in os.listdir(directory)
        if n.lower().endswith(".sql") and os.path.isfile(os.path.join(directory, n))
    ]
    return sorted(names, key=_sort_key)


def _sort_key(name: str):
    match = _NUMERIC_PREFIX.match(name)
    if match:
        return (0, int(match.group(1)), name.lower())
    return (1, 0, name.lower())


def parse_migration_directory(
    directory: str, dialect: str | None = None
) -> DatabaseSchema:
    files = discover_migrations(directory)
    if not files:
        raise ValueError(f"no .sql migration files found in {directory}")
    resolved = normalize_dialect(dialect)
    if resolved is None:
        with open(
            os.path.join(directory, files[0]), encoding="utf-8", errors="replace"
        ) as handle:
            resolved = detect_dialect(handle.read(200_000))
    parser = SqlSchemaParser(resolved, source_type="migration")
    schema = parser.schema
    for name in files:
        path = os.path.join(directory, name)
        if path not in schema.source_files:
            schema.source_files.append(path)
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        from .splitter import split_statements

        for statement, line in split_statements(text):
            parser._handle(statement, line, path)
    schema = parser._finish()
    unsupported = [
        d
        for d in schema.diagnostics
        if d.code
        in (
            "unsupported-statement",
            "unsupported-alter-action",
            "parse-error",
            "alter-unknown-table",
        )
    ]
    if unsupported:
        schema.diagnostics.append(
            Diagnostic(
                severity="warning",
                code="incomplete-migration-history",
                message=f"{len(unsupported)} migration operation(s) could not be "
                "understood; the reconstructed schema may be incomplete",
            )
        )
    return schema
