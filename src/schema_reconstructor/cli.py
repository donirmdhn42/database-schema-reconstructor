"""Command-line interface: schema-reconstructor.

Commands: inspect, analyze, erd, dictionary, diff, migrations.
Exit codes: 0 success, 1 runtime error, 2 usage error (argparse),
3 strict-mode diagnostics present.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .analyzers.diff import diff_schemas
from .analyzers.quality import analyze_quality
from .analyzers.relationships import all_relationships
from .generators import outputs
from .generators.report import analysis_markdown, inspect_summary
from .models import DatabaseSchema
from .parsers.loader import load_source, redact
from .parsers.migrations import parse_migration_directory
from .validators import validate_csv, validate_dbml, validate_json, validate_mermaid


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "input", help="SQL file, SQLite database file, or migration directory"
    )
    parser.add_argument(
        "--dialect",
        choices=["mysql", "mariadb", "postgres", "postgresql", "sqlite"],
        help="SQL dialect (default: auto-detect)",
    )
    parser.add_argument(
        "--output", "-o", help="write output to this file instead of stdout"
    )
    parser.add_argument("--tables", help="comma-separated table names to include")
    parser.add_argument("--schema", help="only include tables from this schema")
    parser.add_argument(
        "--include-inferred",
        action="store_true",
        help="include inferred/uncertain relationships",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 3 when warning/error diagnostics are present",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="print diagnostics to stderr"
    )
    parser.add_argument(
        "--quiet", action="store_true", help="suppress informational stderr output"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="schema-reconstructor",
        description="Reconstruct, document and validate database schemas "
        "from SQL dumps, migrations and SQLite files. Static "
        "analysis only: SQL is never executed.",
    )
    parser.add_argument(
        "--version", action="version", version=f"schema-reconstructor {__version__}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inspect", help="print a concise schema summary")
    _add_common(p)
    p.add_argument("--format", choices=["text", "json"], default="text")

    p = sub.add_parser("analyze", help="full analysis report (Markdown or JSON)")
    _add_common(p)
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")

    p = sub.add_parser("erd", help="generate an entity-relationship diagram")
    _add_common(p)
    p.add_argument("--format", choices=["mermaid", "dbml", "json"], default="mermaid")

    p = sub.add_parser("dictionary", help="generate a data dictionary")
    _add_common(p)
    p.add_argument("--format", choices=["markdown", "csv", "json"], default="markdown")

    p = sub.add_parser("diff", help="compare two schema sources")
    p.add_argument("old", help="old SQL/SQLite/migration source")
    p.add_argument("new", help="new SQL/SQLite/migration source")
    p.add_argument(
        "--dialect", choices=["mysql", "mariadb", "postgres", "postgresql", "sqlite"]
    )
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--output", "-o")
    p.add_argument(
        "--strict",
        action="store_true",
        help="exit 3 when destructive changes are found",
    )
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--quiet", action="store_true")

    p = sub.add_parser("migrations", help="analyze a SQL migration directory")
    p.add_argument("input", help="directory containing .sql migration files")
    p.add_argument(
        "--dialect", choices=["mysql", "mariadb", "postgres", "postgresql", "sqlite"]
    )
    p.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    p.add_argument("--output", "-o")
    p.add_argument("--include-inferred", action="store_true")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--quiet", action="store_true")
    return parser


def _load(args) -> DatabaseSchema:
    schema = load_source(args.input, dialect=getattr(args, "dialect", None))
    tables = None
    if getattr(args, "tables", None):
        tables = [t.strip() for t in args.tables.split(",") if t.strip()]
    return outputs.filter_tables(
        schema, tables=tables, schema_name=getattr(args, "schema", None)
    )


def _emit(text: str, output: str | None) -> None:
    if output:
        directory = os.path.dirname(os.path.abspath(output))
        os.makedirs(directory, exist_ok=True)
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        sys.stdout.write(text)


def _report_diagnostics(schema: DatabaseSchema, args) -> int:
    warnings = [d for d in schema.diagnostics if d.severity != "info"]
    if getattr(args, "verbose", False) and not getattr(args, "quiet", False):
        for diag in schema.diagnostics:
            location = ""
            if diag.source and diag.source.file:
                location = f" ({diag.source.file}:{diag.source.line})"
            print(
                f"[{diag.severity}] {diag.code}: {redact(diag.message)}{location}",
                file=sys.stderr,
            )
    if getattr(args, "strict", False) and warnings:
        return 3
    return 0


def _validate(text: str, fmt: str) -> list[str]:
    if fmt == "mermaid":
        return validate_mermaid(text)
    if fmt == "dbml":
        return validate_dbml(text)
    if fmt == "json":
        return validate_json(text)
    if fmt == "csv":
        return validate_csv(text)
    return []


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "diff":
            return _cmd_diff(args)
        if args.command == "migrations":
            schema = parse_migration_directory(args.input, dialect=args.dialect)
        else:
            schema = _load(args)
        relationships = all_relationships(
            schema,
            include_inferred=getattr(args, "include_inferred", False)
            or args.command in ("analyze", "inspect", "migrations"),
        )
        if args.command == "inspect":
            text = (
                outputs.to_json(schema, relationships)
                if args.format == "json"
                else inspect_summary(schema, relationships)
            )
        elif args.command == "analyze":
            findings = analyze_quality(schema)
            if args.format == "json":
                payload = schema.to_dict(relationships)
                payload["findings"] = [f.to_dict() for f in findings]
                text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
            else:
                text = analysis_markdown(schema, relationships, findings)
        elif args.command == "erd":
            if args.format == "mermaid":
                text = outputs.to_mermaid(schema, relationships)
            elif args.format == "dbml":
                text = outputs.to_dbml(schema, relationships)
            else:
                text = outputs.to_graph_json(schema, relationships)
        elif args.command == "dictionary":
            if args.format == "markdown":
                text = outputs.dictionary_markdown(schema)
            elif args.format == "csv":
                text = outputs.dictionary_csv(schema)
            else:
                text = outputs.dictionary_json(schema)
        elif args.command == "migrations":
            if args.format == "json":
                text = outputs.to_json(schema, relationships)
            elif args.format == "markdown":
                text = analysis_markdown(schema, relationships, analyze_quality(schema))
            else:
                text = inspect_summary(schema, relationships)
        else:  # pragma: no cover - argparse restricts commands
            return 2
        problems = _validate(text, getattr(args, "format", ""))
        if problems:
            for problem in problems:
                print(f"output validation failed: {problem}", file=sys.stderr)
            return 1
        _emit(text, getattr(args, "output", None))
        return _report_diagnostics(schema, args)
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"error: {redact(str(exc))}", file=sys.stderr)
        return 1


def _cmd_diff(args) -> int:
    old = load_source(args.old, dialect=args.dialect)
    new = load_source(args.new, dialect=args.dialect)
    diff = diff_schemas(old, new)
    if args.format == "json":
        text = json.dumps(diff.to_dict(), indent=2, ensure_ascii=False) + "\n"
    else:
        text = diff.to_markdown()
    _emit(text, args.output)
    if args.strict and any(c.classification == "destructive" for c in diff.changes):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
