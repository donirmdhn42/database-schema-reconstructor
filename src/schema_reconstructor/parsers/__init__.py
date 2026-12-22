"""Input parsers: SQL text/files, SQLite files, migration directories."""

from .loader import load_source, redact
from .migrations import discover_migrations, parse_migration_directory
from .sql_parser import detect_dialect, parse_sql_file, parse_sql_text
from .sqlite_file import is_sqlite_file, parse_sqlite_file

__all__ = [
    "detect_dialect",
    "discover_migrations",
    "is_sqlite_file",
    "load_source",
    "parse_migration_directory",
    "parse_sql_file",
    "parse_sql_text",
    "parse_sqlite_file",
    "redact",
]
