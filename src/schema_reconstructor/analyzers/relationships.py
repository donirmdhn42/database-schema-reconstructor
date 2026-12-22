"""Relationship reconstruction: explicit foreign keys first, then
conservative inference for undeclared relationships.

Inference requires multiple independent signals (naming convention, type
compatibility, and a primary-key/unique target). A matching name alone is
never sufficient, and inferred relationships are never written back as
foreign key constraints.
"""

from __future__ import annotations

import re

from ..models import DatabaseSchema, Relationship, Table

_INT_TYPES = {
    "TINYINT",
    "SMALLINT",
    "MEDIUMINT",
    "INT",
    "INTEGER",
    "BIGINT",
    "SERIAL",
    "BIGSERIAL",
    "SMALLSERIAL",
}
_STRING_TYPES = {"CHAR", "VARCHAR", "TEXT", "UUID", "NCHAR", "NVARCHAR"}


def explicit_relationships(schema: DatabaseSchema) -> list[Relationship]:
    relationships: list[Relationship] = []
    for table in schema.tables:
        for fk in table.foreign_keys:
            target = schema.table(fk.ref_table, fk.ref_schema)
            ref_columns = fk.ref_columns
            if not ref_columns and target is not None:
                ref_columns = list(target.primary_key)
            nullable = any(
                (table.column(c).nullable if table.column(c) else True)
                for c in fk.columns
            )
            relationships.append(
                Relationship(
                    source_table=table.qualified_name,
                    source_columns=list(fk.columns),
                    target_table=(
                        f"{fk.ref_schema}.{fk.ref_table}"
                        if fk.ref_schema
                        else fk.ref_table
                    ),
                    target_columns=ref_columns,
                    classification="explicit",
                    cardinality=_cardinality(table, fk.columns),
                    constraint_name=fk.name,
                    nullable=nullable,
                    self_referencing=(
                        fk.ref_table.lower() == table.name.lower()
                        and (fk.ref_schema or table.schema or "").lower()
                        == (table.schema or "").lower()
                    ),
                    evidence=[
                        "declared foreign key" + (f" {fk.name}" if fk.name else "")
                    ],
                )
            )
    return _sort(relationships)


def _cardinality(table: Table, columns: list[str]) -> str:
    """one-to-one only when the FK columns are themselves unique."""
    if table.is_unique(columns):
        return "one-to-one"
    return "one-to-many"


def junction_tables(schema: DatabaseSchema) -> dict[str, list[Relationship]]:
    """Detect many-to-many junction tables from explicit FK structure.

    A junction table's primary key consists of exactly two foreign keys to
    two different tables.
    """
    result: dict[str, list[Relationship]] = {}
    for table in schema.tables:
        if len(table.foreign_keys) != 2 or not table.primary_key:
            continue
        fk_columns = [c for fk in table.foreign_keys for c in fk.columns]
        if {c.lower() for c in fk_columns} != {c.lower() for c in table.primary_key}:
            continue
        targets = {fk.ref_table.lower() for fk in table.foreign_keys}
        if len(targets) != 2:
            continue
        rels = []
        for fk in table.foreign_keys:
            rels.append(
                Relationship(
                    source_table=table.qualified_name,
                    source_columns=list(fk.columns),
                    target_table=fk.ref_table,
                    target_columns=list(fk.ref_columns),
                    classification="explicit",
                    cardinality="many-to-many",
                    constraint_name=fk.name,
                    evidence=[
                        f"junction table {table.qualified_name}: primary key "
                        "is composed of two foreign keys"
                    ],
                )
            )
        result[table.qualified_name] = rels
    return result


def _singular(name: str) -> str:
    lowered = name.lower()
    if lowered.endswith("ies") and len(lowered) > 3:
        return lowered[:-3] + "y"
    if lowered.endswith("ses"):
        return lowered[:-2]
    if lowered.endswith("s") and not lowered.endswith("ss"):
        return lowered[:-1]
    return lowered


def _type_family(base_type: str) -> str:
    base = base_type.upper()
    if base in _INT_TYPES:
        return "integer"
    if base in _STRING_TYPES:
        return "string"
    return base.lower()


def _types_compatible(source_base: str, target_base: str) -> bool:
    return _type_family(source_base) == _type_family(target_base)


def inferred_relationships(schema: DatabaseSchema) -> list[Relationship]:
    """Conservative inference for columns that look like undeclared FKs.

    A column becomes an *inferred* relationship only when all of these hold:
    the column name follows ``<table>_id`` / ``<singular>_id`` (or matches a
    referenced key name exactly), exactly one candidate target table exists,
    the target column is a primary key or unique, and the types are
    compatible. Anything weaker is reported as *uncertain* with the reason.
    """
    explicit_columns = {
        (t.qualified_name.lower(), c.lower())
        for t in schema.tables
        for fk in t.foreign_keys
        for c in fk.columns
    }
    by_singular: dict[str, list[Table]] = {}
    for table in schema.tables:
        by_singular.setdefault(_singular(table.name), []).append(table)
        by_singular.setdefault(table.name.lower(), []).append(table)

    results: list[Relationship] = []
    for table in schema.tables:
        for column in table.columns:
            if (table.qualified_name.lower(), column.name.lower()) in explicit_columns:
                continue
            match = re.match(r"^(.+)_id$", column.name.lower())
            if not match:
                continue
            stem = match.group(1)
            candidates = []
            seen: set[str] = set()
            for key in (stem, _singular(stem)):
                for candidate in by_singular.get(key, []):
                    if candidate.qualified_name.lower() in seen:
                        continue
                    seen.add(candidate.qualified_name.lower())
                    if candidate.qualified_name.lower() == table.qualified_name.lower():
                        continue
                    candidates.append(candidate)
            if not candidates:
                continue
            viable = []
            rejected = []
            for candidate in candidates:
                target_column = _target_key_column(candidate)
                if target_column is None:
                    rejected.append(
                        f"{candidate.qualified_name} has no single-column "
                        "primary key or unique key to reference"
                    )
                    continue
                if not _types_compatible(column.base_type, target_column.base_type):
                    rejected.append(
                        f"type mismatch: {table.qualified_name}.{column.name} is "
                        f"{column.data_type} but {candidate.qualified_name}."
                        f"{target_column.name} is {target_column.data_type}"
                    )
                    continue
                viable.append((candidate, target_column))
            if len(viable) == 1 and not rejected:
                candidate, target_column = viable[0]
                results.append(
                    Relationship(
                        source_table=table.qualified_name,
                        source_columns=[column.name],
                        target_table=candidate.qualified_name,
                        target_columns=[target_column.name],
                        classification="inferred",
                        cardinality=_cardinality(table, [column.name]),
                        nullable=column.nullable,
                        evidence=[
                            f"naming convention: {column.name} matches "
                            f"{_singular(candidate.name)}_id",
                            f"target {candidate.qualified_name}.{target_column.name} "
                            "is a primary key or unique key",
                            f"compatible types: {column.data_type} / "
                            f"{target_column.data_type}",
                            "no foreign key is declared for this column",
                        ],
                        confidence="high",
                        explanation="Multiple structural signals agree, but no "
                        "constraint declares this relationship; verify "
                        "before relying on it.",
                    )
                )
            elif viable or rejected:
                reasons = rejected[:]
                if len(viable) > 1:
                    reasons.append(
                        "multiple candidate target tables: "
                        + ", ".join(c.qualified_name for c, _ in viable)
                    )
                target = viable[0][0] if viable else candidates[0]
                target_column = _target_key_column(target)
                results.append(
                    Relationship(
                        source_table=table.qualified_name,
                        source_columns=[column.name],
                        target_table=target.qualified_name,
                        target_columns=[target_column.name] if target_column else [],
                        classification="uncertain",
                        cardinality="unknown",
                        nullable=column.nullable,
                        evidence=[
                            f"naming convention: {column.name} resembles a foreign key"
                        ]
                        + reasons,
                        confidence="low",
                        explanation="Evidence is insufficient or contradictory; "
                        "human verification required.",
                    )
                )
    return _sort(results)


def _target_key_column(table: Table):
    if len(table.primary_key) == 1:
        return table.column(table.primary_key[0])
    for uc in table.unique_constraints:
        if len(uc.columns) == 1:
            return table.column(uc.columns[0])
    for idx in table.indexes:
        if idx.unique and len(idx.columns) == 1:
            return table.column(idx.columns[0])
    return None


def all_relationships(
    schema: DatabaseSchema, include_inferred: bool = True
) -> list[Relationship]:
    relationships = explicit_relationships(schema)
    if include_inferred:
        relationships += inferred_relationships(schema)
    return _sort(relationships)


def _sort(relationships: list[Relationship]) -> list[Relationship]:
    order = {"explicit": 0, "inferred": 1, "uncertain": 2}
    return sorted(
        relationships,
        key=lambda r: (
            order.get(r.classification, 3),
            r.source_table.lower(),
            r.source_columns,
            r.target_table.lower(),
        ),
    )
