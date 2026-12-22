"""Output generators: Mermaid ER, DBML, JSON graph, data dictionary.

All generators are deterministic: stable ordering, no timestamps, no
random identifiers. Inferred relationships are visually and structurally
separated from explicit ones and are only included on request.
"""

from __future__ import annotations

import csv
import io
import json
import re

from ..models import DatabaseSchema, Relationship, Table


def filter_tables(
    schema: DatabaseSchema,
    tables: list[str] | None = None,
    schema_name: str | None = None,
) -> DatabaseSchema:
    """Return a view of the schema restricted to selected tables/schemas."""
    if not tables and not schema_name:
        return schema
    wanted = {t.lower() for t in tables} if tables else None
    kept = []
    for table in schema.tables:
        if (
            wanted is not None
            and table.name.lower() not in wanted
            and table.qualified_name.lower() not in wanted
        ):
            continue
        if schema_name and (table.schema or "").lower() != schema_name.lower():
            continue
        kept.append(table)
    result = DatabaseSchema(
        name=schema.name,
        dialect=schema.dialect,
        tables=kept,
        views=list(schema.views),
        diagnostics=list(schema.diagnostics),
        source_files=list(schema.source_files),
    )
    return result


def _mermaid_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name)
    return cleaned or "table"


def _mermaid_type(data_type: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", data_type).strip("_") or "unknown"


def to_mermaid(schema: DatabaseSchema, relationships: list[Relationship]) -> str:
    lines = ["erDiagram"]
    names = {t.qualified_name: _mermaid_name(t.qualified_name) for t in schema.tables}
    for table in schema.tables:
        lines.append(f"    {names[table.qualified_name]} {{")
        fk_columns = {c.lower() for fk in table.foreign_keys for c in fk.columns}
        unique_columns = {
            c.lower() for u in table.unique_constraints for c in u.columns
        }
        for column in table.columns:
            markers = []
            if column.name in table.primary_key:
                markers.append("PK")
            if column.name.lower() in fk_columns:
                markers.append("FK")
            if column.name.lower() in unique_columns:
                markers.append("UK")
            marker = f" {','.join(markers)}" if markers else ""
            comment = ""
            if column.comment:
                safe = column.comment.replace('"', "'")[:60]
                comment = f' "{safe}"'
            lines.append(
                f"        {_mermaid_type(column.data_type)} "
                f"{_mermaid_name(column.name)}{marker}{comment}"
            )
        lines.append("    }")
    for rel in relationships:
        source = names.get(rel.source_table)
        target = names.get(rel.target_table)
        if source is None or target is None:
            continue
        left, right = _mermaid_cardinality(rel)
        label = rel.constraint_name or (
            "inferred" if rel.classification != "explicit" else "references"
        )
        label = re.sub(r"[^A-Za-z0-9_ ]", "_", label)
        lines.append(f'    {target} {left}--{right} {source} : "{label}"')
    return "\n".join(lines) + "\n"


def _mermaid_cardinality(rel: Relationship) -> tuple[str, str]:
    # Rendered as: target ||--o{ source (one target, many sources).
    if rel.cardinality == "one-to-one":
        return "||", "||" if not rel.nullable else "o|"
    if rel.cardinality == "many-to-many":
        return "}o", "o{"
    return "||", "o{" if rel.nullable else "|{"


def to_dbml(schema: DatabaseSchema, relationships: list[Relationship]) -> str:
    blocks: list[str] = []
    for table in schema.tables:
        lines = [f'Table "{table.qualified_name}" {{']
        for column in table.columns:
            attrs = []
            if column.name in table.primary_key:
                attrs.append("pk")
            if not column.nullable:
                attrs.append("not null")
            if table.is_unique([column.name]) and column.name not in table.primary_key:
                attrs.append("unique")
            if column.auto_increment:
                attrs.append("increment")
            if column.default is not None:
                attrs.append(f"default: {column.default}")
            if column.comment:
                attrs.append(
                    f"note: '{column.comment.replace(chr(39), chr(92) + chr(39))}'"
                )
            attr_text = f" [{', '.join(attrs)}]" if attrs else ""
            lines.append(f'  "{column.name}" {column.data_type.lower()}{attr_text}')
        if table.indexes:
            lines.append("")
            lines.append("  indexes {")
            for index in table.indexes:
                cols = ", ".join(f'"{c}"' for c in index.columns)
                attrs = []
                if index.unique:
                    attrs.append("unique")
                if index.name:
                    attrs.append(f"name: '{index.name}'")
                attr_text = f" [{', '.join(attrs)}]" if attrs else ""
                lines.append(f"    ({cols}){attr_text}")
            lines.append("  }")
        if table.comment:
            lines.append(
                f"  Note: '{table.comment.replace(chr(39), chr(92) + chr(39))}'"
            )
        lines.append("}")
        blocks.append("\n".join(lines))
    for rel in relationships:
        if len(rel.source_columns) != 1 or len(rel.target_columns) != 1:
            blocks.append(
                f"// composite relationship {rel.source_table}"
                f"({', '.join(rel.source_columns)}) -> {rel.target_table}"
                f"({', '.join(rel.target_columns)}) [{rel.classification}]"
            )
            continue
        symbol = "-" if rel.cardinality == "one-to-one" else ">"
        note = (
            ""
            if rel.classification == "explicit"
            else f" // {rel.classification}: verify before relying on this"
        )
        blocks.append(
            f'Ref: "{rel.source_table}"."{rel.source_columns[0]}" {symbol} '
            f'"{rel.target_table}"."{rel.target_columns[0]}"{note}'
        )
    return "\n\n".join(blocks) + "\n"


def to_json(
    schema: DatabaseSchema, relationships: list[Relationship] | None = None
) -> str:
    return (
        json.dumps(
            schema.to_dict(relationships), indent=2, sort_keys=False, ensure_ascii=False
        )
        + "\n"
    )


def to_graph_json(schema: DatabaseSchema, relationships: list[Relationship]) -> str:
    graph = {
        "nodes": [
            {
                "id": t.qualified_name,
                "kind": "table",
                "columns": [c.name for c in t.columns],
                "primary_key": list(t.primary_key),
            }
            for t in schema.tables
        ]
        + [
            {"id": v.qualified_name, "kind": "view", "columns": list(v.columns)}
            for v in schema.views
        ],
        "edges": [r.to_dict() for r in relationships],
    }
    return json.dumps(graph, indent=2, ensure_ascii=False) + "\n"


def _key_status(table: Table, column_name: str) -> str:
    parts = []
    if column_name in table.primary_key:
        parts.append("PK")
    if any(column_name in fk.columns for fk in table.foreign_keys):
        parts.append("FK")
    if table.is_unique([column_name]) and column_name not in table.primary_key:
        parts.append("UK")
    return ", ".join(parts)


def dictionary_rows(schema: DatabaseSchema) -> list[dict]:
    rows = []
    for table in schema.tables:
        for column in table.columns:
            rows.append(
                {
                    "table": table.qualified_name,
                    "column": column.name,
                    "data_type": column.data_type,
                    "nullable": "YES" if column.nullable else "NO",
                    "default": column.default if column.default is not None else "",
                    "key": _key_status(table, column.name),
                    "description": column.comment or "",
                    "description_source": "database comment"
                    if column.comment
                    else "missing",
                    "source": (
                        f"{column.source.file}:{column.source.line}"
                        if column.source and column.source.file
                        else ""
                    ),
                }
            )
    return rows


def dictionary_markdown(schema: DatabaseSchema) -> str:
    lines = ["# Data dictionary", ""]
    if schema.name:
        lines += [f"Database: `{schema.name}`", ""]
    for table in schema.tables:
        lines.append(f"## {table.qualified_name}")
        lines.append("")
        if table.comment:
            lines += [table.comment, ""]
        lines.append("| Column | Type | Nullable | Default | Key | Description |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for column in table.columns:
            description = column.comment or "_(missing)_"
            lines.append(
                f"| {column.name} | {column.data_type} | "
                f"{'YES' if column.nullable else 'NO'} | "
                f"{column.default if column.default is not None else ''} | "
                f"{_key_status(table, column.name)} | {description} |"
            )
        lines.append("")
    missing = [
        f"{r['table']}.{r['column']}"
        for r in dictionary_rows(schema)
        if r["description_source"] == "missing"
    ]
    lines.append("## Columns without descriptions")
    lines.append("")
    if missing:
        lines += [f"- `{item}`" for item in missing]
    else:
        lines.append("None. Every column has a database comment.")
    lines.append("")
    lines.append(
        "Descriptions marked _(missing)_ have no database comment. "
        "This tool does not invent business descriptions; add "
        "comments in the schema or document them separately."
    )
    lines.append("")
    return "\n".join(lines)


def dictionary_csv(schema: DatabaseSchema) -> str:
    rows = dictionary_rows(schema)
    buffer = io.StringIO()
    fieldnames = [
        "table",
        "column",
        "data_type",
        "nullable",
        "default",
        "key",
        "description",
        "description_source",
        "source",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def dictionary_json(schema: DatabaseSchema) -> str:
    return json.dumps(dictionary_rows(schema), indent=2, ensure_ascii=False) + "\n"
