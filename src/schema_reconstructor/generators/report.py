"""Human-readable analysis report (Markdown)."""

from __future__ import annotations

from ..models import DatabaseSchema, Finding, Relationship
from ..parsers.loader import redact


def analysis_markdown(
    schema: DatabaseSchema, relationships: list[Relationship], findings: list[Finding]
) -> str:
    explicit = [r for r in relationships if r.classification == "explicit"]
    inferred = [r for r in relationships if r.classification == "inferred"]
    uncertain = [r for r in relationships if r.classification == "uncertain"]
    lines = ["# Schema analysis", ""]
    if schema.name:
        lines.append(f"- Database: `{schema.name}`")
    lines += [
        f"- Dialect: {schema.dialect or 'unknown'}",
        f"- Tables: {len(schema.tables)}",
        f"- Views: {len(schema.views)}",
        f"- Columns: {sum(len(t.columns) for t in schema.tables)}",
        f"- Explicit relationships: {len(explicit)}",
        f"- Inferred relationships (unverified): {len(inferred)}",
        f"- Uncertain relationship candidates: {len(uncertain)}",
        "",
        "## Tables",
        "",
        "| Table | Columns | Primary key | Foreign keys |",
        "| --- | ---: | --- | ---: |",
    ]
    for table in schema.tables:
        pk = ", ".join(table.primary_key) or "_(none)_"
        lines.append(
            f"| {table.qualified_name} | {len(table.columns)} | "
            f"{pk} | {len(table.foreign_keys)} |"
        )
    lines += ["", "## Explicit relationships", ""]
    if explicit:
        for rel in explicit:
            lines.append(
                f"- `{rel.source_table}({', '.join(rel.source_columns)})` -> "
                f"`{rel.target_table}({', '.join(rel.target_columns)})` "
                f"({rel.cardinality})"
            )
    else:
        lines.append("None declared.")
    if inferred:
        lines += ["", "## Inferred relationships (not declared; verify)", ""]
        for rel in inferred:
            lines.append(
                f"- `{rel.source_table}({', '.join(rel.source_columns)})` -> "
                f"`{rel.target_table}({', '.join(rel.target_columns)})` "
                f"({rel.cardinality}, confidence: {rel.confidence})"
            )
            for item in rel.evidence:
                lines.append(f"  - evidence: {item}")
    if uncertain:
        lines += ["", "## Uncertain candidates", ""]
        for rel in uncertain:
            lines.append(
                f"- `{rel.source_table}({', '.join(rel.source_columns)})` "
                f"may reference `{rel.target_table}`"
            )
            for item in rel.evidence:
                lines.append(f"  - {item}")
    lines += ["", "## Quality findings", ""]
    if findings:
        for finding in findings:
            lines.append(f"### {finding.id} [{finding.severity}] {finding.object}")
            lines.append("")
            lines.append(f"- Category: {finding.category}")
            lines.append(f"- Evidence: {finding.evidence}")
            lines.append(f"- Explanation: {finding.explanation}")
            lines.append(f"- Suggested action: {finding.suggested_action}")
            lines.append(
                f"- Confidence: {finding.confidence}; human review: "
                f"{'yes' if finding.human_review else 'no'}"
            )
            lines.append("")
    else:
        lines += ["No structural findings.", ""]
    warnings = [d for d in schema.diagnostics if d.severity != "info"]
    if warnings:
        lines += ["## Diagnostics", ""]
        for diag in warnings:
            location = ""
            if diag.source and diag.source.file:
                location = f" ({diag.source.file}:{diag.source.line})"
            lines.append(
                f"- [{diag.severity}] {diag.code}: {redact(diag.message)}{location}"
            )
        lines.append("")
    lines.append(
        "Inferred relationships and quality findings are analysis "
        "results with stated evidence, not schema facts. Explicit "
        "structure above comes directly from the source."
    )
    lines.append("")
    return "\n".join(lines)


def inspect_summary(schema: DatabaseSchema, relationships: list[Relationship]) -> str:
    explicit = sum(1 for r in relationships if r.classification == "explicit")
    inferred = sum(1 for r in relationships if r.classification == "inferred")
    lines = []
    if schema.name:
        lines.append(f"database: {schema.name}")
    lines += [
        f"dialect: {schema.dialect or 'unknown'}",
        f"tables: {len(schema.tables)}",
        f"views: {len(schema.views)}",
        f"columns: {sum(len(t.columns) for t in schema.tables)}",
        f"explicit relationships: {explicit}",
        f"inferred relationships: {inferred}",
    ]
    for table in schema.tables:
        pk = ", ".join(table.primary_key) or "-"
        lines.append(
            f"  {table.qualified_name} "
            f"({len(table.columns)} columns, pk: {pk}, "
            f"fk: {len(table.foreign_keys)})"
        )
    warnings = [d for d in schema.diagnostics if d.severity != "info"]
    if warnings:
        lines.append(f"diagnostics: {len(warnings)} warning(s)/error(s)")
    return "\n".join(lines) + "\n"
