"""Analyzers: relationships, quality findings, schema diff."""

from .diff import SchemaDiff, diff_schemas
from .quality import analyze_quality
from .relationships import (
    all_relationships,
    explicit_relationships,
    inferred_relationships,
    junction_tables,
)

__all__ = [
    "SchemaDiff",
    "all_relationships",
    "analyze_quality",
    "diff_schemas",
    "explicit_relationships",
    "inferred_relationships",
    "junction_tables",
]
