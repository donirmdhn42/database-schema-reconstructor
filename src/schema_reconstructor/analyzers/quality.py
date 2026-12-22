"""Structural quality analysis.

Findings are observations with evidence, not verdicts: a table without a
primary key or a nullable foreign key can be intentional. Every finding
states its uncertainty and whether a human should review it.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ..models import DatabaseSchema, Finding
from .relationships import _type_family, inferred_relationships


def analyze_quality(schema: DatabaseSchema) -> list[Finding]:
    findings: list[Finding] = []
    findings += _missing_primary_keys(schema)
    findings += _empty_tables(schema)
    findings += _duplicate_names(schema)
    findings += _fk_problems(schema)
    findings += _index_problems(schema)
    findings += _naming_and_types(schema)
    findings += _missing_fk_candidates(schema)
    findings += _circular_dependencies(schema)
    findings.sort(key=lambda f: (f.id, f.object.lower()))
    return findings


def _missing_primary_keys(schema: DatabaseSchema) -> list[Finding]:
    return [
        Finding(
            id="Q001",
            severity="medium",
            category="structure",
            object=t.qualified_name,
            evidence="no primary key declared",
            explanation="Rows cannot be identified uniquely; updates and "
            "replication become harder. Staging/analytics tables "
            "sometimes omit a primary key intentionally.",
            suggested_action="Add a primary key, or document why the table "
            "intentionally has none.",
            confidence="high",
            human_review=True,
        )
        for t in schema.tables
        if not t.primary_key
    ]


def _empty_tables(schema: DatabaseSchema) -> list[Finding]:
    return [
        Finding(
            id="Q002",
            severity="low",
            category="structure",
            object=t.qualified_name,
            evidence="table has no columns in the reconstructed model",
            explanation="The definition may be incomplete (e.g. CREATE TABLE AS "
            "SELECT) or the table is a placeholder.",
            suggested_action="Check the source definition.",
            confidence="medium",
            human_review=True,
        )
        for t in schema.tables
        if not t.columns
    ]


def _duplicate_names(schema: DatabaseSchema) -> list[Finding]:
    counts = Counter(t.name.lower() for t in schema.tables)
    return [
        Finding(
            id="Q003",
            severity="medium",
            category="structure",
            object=name,
            evidence=f"table name appears {count} times (across schemas)",
            explanation="Same-named tables in different schemas are legal but "
            "easy to confuse in queries and documentation.",
            suggested_action="Qualify references with the schema name.",
            confidence="high",
            human_review=True,
        )
        for name, count in sorted(counts.items())
        if count > 1
    ]


def _fk_problems(schema: DatabaseSchema) -> list[Finding]:
    findings = []
    for table in schema.tables:
        for fk in table.foreign_keys:
            target = schema.table(fk.ref_table, fk.ref_schema)
            label = fk.name or f"{table.qualified_name}({', '.join(fk.columns)})"
            if target is None:
                findings.append(
                    Finding(
                        id="Q101",
                        severity="high",
                        category="relationships",
                        object=label,
                        evidence=f"references {fk.ref_table}, which is not in the "
                        "reconstructed schema",
                        explanation="The referenced table may live outside the "
                        "analyzed sources, or the constraint is broken.",
                        suggested_action="Confirm the referenced table exists in "
                        "the full schema.",
                        confidence="medium",
                        human_review=True,
                    )
                )
                continue
            ref_columns = fk.ref_columns or list(target.primary_key)
            for source_col, ref_col in zip(fk.columns, ref_columns, strict=False):
                source = table.column(source_col)
                ref = target.column(ref_col)
                if source is None or ref is None:
                    findings.append(
                        Finding(
                            id="Q102",
                            severity="high",
                            category="relationships",
                            object=label,
                            evidence=f"column {source_col} -> {ref_col} does not "
                            "exist on one side",
                            explanation="The constraint references a missing column.",
                            suggested_action="Fix the constraint or the column name.",
                            confidence="high",
                            human_review=True,
                        )
                    )
                elif _type_family(source.base_type) != _type_family(ref.base_type):
                    findings.append(
                        Finding(
                            id="Q103",
                            severity="medium",
                            category="relationships",
                            object=label,
                            evidence=f"{table.qualified_name}.{source_col} is "
                            f"{source.data_type} but "
                            f"{target.qualified_name}.{ref_col} is "
                            f"{ref.data_type}",
                            explanation="Type-family mismatch between foreign key "
                            "and referenced key can prevent index use "
                            "and cause implicit conversions.",
                            suggested_action="Align the column types.",
                            confidence="high",
                            human_review=True,
                        )
                    )
    return findings


def _index_problems(schema: DatabaseSchema) -> list[Finding]:
    findings = []
    for table in schema.tables:
        seen: dict[tuple, str] = {}
        for index in table.indexes:
            key = (tuple(c.lower() for c in index.columns), index.unique)
            if key in seen:
                findings.append(
                    Finding(
                        id="Q201",
                        severity="low",
                        category="indexes",
                        object=table.qualified_name,
                        evidence=f"indexes {seen[key]} and {index.name} cover the "
                        f"same columns ({', '.join(index.columns)})",
                        explanation="Duplicate indexes cost write time and storage "
                        "without helping reads.",
                        suggested_action="Drop one of the duplicate indexes after "
                        "checking query plans.",
                        confidence="high",
                        human_review=True,
                    )
                )
            else:
                seen[key] = index.name or "(unnamed)"
        indexed_first = {idx.columns[0].lower() for idx in table.indexes if idx.columns}
        pk_first = table.primary_key[0].lower() if table.primary_key else None
        for fk in table.foreign_keys:
            if not fk.columns:
                continue
            first = fk.columns[0].lower()
            if first not in indexed_first and first != pk_first:
                findings.append(
                    Finding(
                        id="Q202",
                        severity="low",
                        category="indexes",
                        object=table.qualified_name,
                        evidence=f"foreign key column {fk.columns[0]} is not the "
                        "leading column of any index",
                        explanation="Joins and cascading deletes on this foreign "
                        "key may scan the table. Some engines "
                        "(InnoDB) create such an index automatically.",
                        suggested_action="Consider an index starting with "
                        f"{fk.columns[0]} if the engine does not "
                        "create one.",
                        confidence="medium",
                        human_review=True,
                    )
                )
    return findings


def _naming_and_types(schema: DatabaseSchema) -> list[Finding]:
    findings = []
    # Same column name, different type families across tables.
    by_name: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for table in schema.tables:
        for column in table.columns:
            by_name[column.name.lower()][_type_family(column.base_type)].append(
                f"{table.qualified_name}.{column.name} ({column.data_type})"
            )
    for name, families in sorted(by_name.items()):
        if len(families) > 1 and name.endswith("_id"):
            evidence = "; ".join(item for items in families.values() for item in items)
            findings.append(
                Finding(
                    id="Q301",
                    severity="medium",
                    category="columns",
                    object=name,
                    evidence=(
                        f"same key column name with incompatible types: {evidence}"
                    ),
                    explanation="Inconsistent key types usually mean one of the "
                    "columns cannot actually reference the same entity.",
                    suggested_action="Align the types or rename the column that "
                    "means something else.",
                    confidence="high",
                    human_review=True,
                )
            )
    # Nullable primary-key columns (should not happen; parser normalizes).
    for table in schema.tables:
        for col_name in table.primary_key:
            column = table.column(col_name)
            if column is not None and column.nullable:
                findings.append(
                    Finding(
                        id="Q302",
                        severity="medium",
                        category="columns",
                        object=f"{table.qualified_name}.{col_name}",
                        evidence="primary key column is nullable",
                        explanation="Primary key columns must be NOT NULL.",
                        suggested_action="Add NOT NULL.",
                        confidence="high",
                        human_review=False,
                    )
                )
    return findings


def _missing_fk_candidates(schema: DatabaseSchema) -> list[Finding]:
    findings = []
    for rel in inferred_relationships(schema):
        if rel.classification != "inferred":
            continue
        findings.append(
            Finding(
                id="Q104",
                severity="low",
                category="relationships",
                object=f"{rel.source_table}.{rel.source_columns[0]}",
                evidence="; ".join(rel.evidence),
                explanation="The column looks like a foreign key to "
                f"{rel.target_table}.{rel.target_columns[0]} but no "
                "constraint declares it, so referential integrity is "
                "not enforced. This is an inference, not a fact.",
                suggested_action="Verify the relationship, then consider adding "
                "a foreign key constraint.",
                confidence="medium",
                human_review=True,
            )
        )
    return findings


def _circular_dependencies(schema: DatabaseSchema) -> list[Finding]:
    graph: dict[str, set[str]] = defaultdict(set)
    for table in schema.tables:
        for fk in table.foreign_keys:
            target = schema.table(fk.ref_table, fk.ref_schema)
            if target is not None and target.qualified_name != table.qualified_name:
                graph[table.qualified_name].add(target.qualified_name)
    findings = []
    reported: set[frozenset] = set()
    for start in sorted(graph):
        stack = [(start, [start])]
        while stack:
            node, path = stack.pop()
            for nxt in sorted(graph.get(node, ())):
                if nxt == start and len(path) > 1:
                    cycle = frozenset(path)
                    if cycle not in reported:
                        reported.add(cycle)
                        findings.append(
                            Finding(
                                id="Q105",
                                severity="low",
                                category="relationships",
                                object=" -> ".join(path + [start]),
                                evidence="foreign keys form a cycle",
                                explanation="Cycles complicate inserts and deletes; "
                                "they are sometimes intentional.",
                                suggested_action="Confirm the cycle is intended and "
                                "document the insert order.",
                                confidence="high",
                                human_review=True,
                            )
                        )
                elif nxt not in path and len(path) < 6:
                    stack.append((nxt, path + [nxt]))
    return findings
