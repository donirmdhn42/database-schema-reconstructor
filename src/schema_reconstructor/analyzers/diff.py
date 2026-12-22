"""Schema comparison with change classification.

Changes are classified additive / potentially-breaking / destructive /
unknown. No migration SQL is generated.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from ..models import DatabaseSchema, Table


@dataclass
class Change:
    kind: str
    object: str
    detail: str
    classification: str  # additive | potentially-breaking | destructive | unknown

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SchemaDiff:
    changes: list[Change] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.changes

    def to_dict(self) -> dict:
        summary: dict[str, int] = {}
        for change in self.changes:
            summary[change.classification] = summary.get(change.classification, 0) + 1
        return {"summary": summary, "changes": [c.to_dict() for c in self.changes]}

    def to_markdown(self) -> str:
        if self.is_empty:
            return "# Schema diff\n\nNo structural differences found.\n"
        lines = ["# Schema diff", ""]
        by_class: dict[str, list[Change]] = {}
        for change in self.changes:
            by_class.setdefault(change.classification, []).append(change)
        for classification in (
            "destructive",
            "potentially-breaking",
            "additive",
            "unknown",
        ):
            group = by_class.get(classification)
            if not group:
                continue
            lines.append(f"## {classification} ({len(group)})")
            lines.append("")
            for change in group:
                lines.append(f"- **{change.kind}** `{change.object}` — {change.detail}")
            lines.append("")
        lines.append(
            "Review destructive and potentially-breaking changes "
            "before applying any migration. This report does not "
            "generate migration SQL."
        )
        lines.append("")
        return "\n".join(lines)


def diff_schemas(old: DatabaseSchema, new: DatabaseSchema) -> SchemaDiff:
    changes: list[Change] = []
    old_tables = {t.qualified_name.lower(): t for t in old.tables}
    new_tables = {t.qualified_name.lower(): t for t in new.tables}
    for key in sorted(new_tables.keys() - old_tables.keys()):
        changes.append(
            Change(
                "table-added", new_tables[key].qualified_name, "new table", "additive"
            )
        )
    for key in sorted(old_tables.keys() - new_tables.keys()):
        changes.append(
            Change(
                "table-removed",
                old_tables[key].qualified_name,
                "table dropped; its data is lost",
                "destructive",
            )
        )
    for key in sorted(old_tables.keys() & new_tables.keys()):
        changes += _diff_table(old_tables[key], new_tables[key])
    old_views = {v.qualified_name.lower() for v in old.views}
    new_views = {v.qualified_name.lower() for v in new.views}
    for name in sorted(new_views - old_views):
        changes.append(Change("view-added", name, "new view", "additive"))
    for name in sorted(old_views - new_views):
        changes.append(
            Change("view-removed", name, "view dropped", "potentially-breaking")
        )
    changes.sort(key=lambda c: (c.object.lower(), c.kind, c.detail))
    return SchemaDiff(changes=changes)


def _diff_table(old: Table, new: Table) -> list[Change]:
    changes: list[Change] = []
    name = new.qualified_name
    old_cols = {c.name.lower(): c for c in old.columns}
    new_cols = {c.name.lower(): c for c in new.columns}
    for key in sorted(new_cols.keys() - old_cols.keys()):
        col = new_cols[key]
        classification = (
            "additive" if col.nullable or col.default else "potentially-breaking"
        )
        changes.append(
            Change(
                "column-added",
                f"{name}.{col.name}",
                f"{col.data_type}"
                + ("" if col.nullable else " NOT NULL")
                + (f" DEFAULT {col.default}" if col.default else ""),
                classification,
            )
        )
    for key in sorted(old_cols.keys() - new_cols.keys()):
        changes.append(
            Change(
                "column-removed",
                f"{name}.{old_cols[key].name}",
                "column dropped; its data is lost",
                "destructive",
            )
        )
    for key in sorted(old_cols.keys() & new_cols.keys()):
        before, after = old_cols[key], new_cols[key]
        obj = f"{name}.{after.name}"
        if before.data_type != after.data_type:
            changes.append(
                Change(
                    "column-type-changed",
                    obj,
                    f"{before.data_type} -> {after.data_type}",
                    _type_change_class(before, after),
                )
            )
        if before.nullable != after.nullable:
            changes.append(
                Change(
                    "column-nullability-changed",
                    obj,
                    f"{'NULL' if before.nullable else 'NOT NULL'} -> "
                    f"{'NULL' if after.nullable else 'NOT NULL'}",
                    "additive" if after.nullable else "potentially-breaking",
                )
            )
        if before.default != after.default:
            changes.append(
                Change(
                    "column-default-changed",
                    obj,
                    f"{before.default} -> {after.default}",
                    "unknown",
                )
            )
    if [c.lower() for c in old.primary_key] != [c.lower() for c in new.primary_key]:
        changes.append(
            Change(
                "primary-key-changed",
                name,
                f"({', '.join(old.primary_key)}) -> ({', '.join(new.primary_key)})",
                "potentially-breaking",
            )
        )
    changes += _diff_named(
        name,
        "index",
        {(i.name or ",".join(i.columns)).lower(): i for i in old.indexes},
        {(i.name or ",".join(i.columns)).lower(): i for i in new.indexes},
        lambda i: f"({', '.join(i.columns)})" + (" UNIQUE" if i.unique else ""),
    )
    changes += _diff_named(
        name,
        "unique-constraint",
        {(u.name or ",".join(u.columns)).lower(): u for u in old.unique_constraints},
        {(u.name or ",".join(u.columns)).lower(): u for u in new.unique_constraints},
        lambda u: f"({', '.join(u.columns)})",
    )
    changes += _diff_named(
        name,
        "check-constraint",
        {(c.name or c.expression).lower(): c for c in old.check_constraints},
        {(c.name or c.expression).lower(): c for c in new.check_constraints},
        lambda c: c.expression,
    )
    old_fks = {_fk_key(fk): fk for fk in old.foreign_keys}
    new_fks = {_fk_key(fk): fk for fk in new.foreign_keys}
    for key in sorted(new_fks.keys() - old_fks.keys()):
        fk = new_fks[key]
        changes.append(
            Change(
                "foreign-key-added",
                name,
                f"({', '.join(fk.columns)}) -> {fk.ref_table}"
                f"({', '.join(fk.ref_columns)})",
                "potentially-breaking",
            )
        )
    for key in sorted(old_fks.keys() - new_fks.keys()):
        fk = old_fks[key]
        changes.append(
            Change(
                "foreign-key-removed",
                name,
                f"({', '.join(fk.columns)}) -> {fk.ref_table}"
                f"({', '.join(fk.ref_columns)})",
                "potentially-breaking",
            )
        )
    return changes


def _fk_key(fk) -> str:
    return (
        ",".join(c.lower() for c in fk.columns)
        + "->"
        + fk.ref_table.lower()
        + "("
        + ",".join(c.lower() for c in fk.ref_columns)
        + ")"
    )


def _diff_named(table: str, kind: str, old: dict, new: dict, describe) -> list[Change]:
    changes = []
    for key in sorted(new.keys() - old.keys()):
        changes.append(Change(f"{kind}-added", table, describe(new[key]), "additive"))
    for key in sorted(old.keys() - new.keys()):
        changes.append(
            Change(f"{kind}-removed", table, describe(old[key]), "potentially-breaking")
        )
    return changes


_WIDENING = {
    ("TINYINT", "SMALLINT"),
    ("TINYINT", "INT"),
    ("TINYINT", "BIGINT"),
    ("SMALLINT", "INT"),
    ("SMALLINT", "BIGINT"),
    ("INT", "BIGINT"),
    ("INTEGER", "BIGINT"),
    ("CHAR", "VARCHAR"),
    ("VARCHAR", "TEXT"),
}


def _type_change_class(before, after) -> str:
    if (before.base_type, after.base_type) in _WIDENING:
        return "additive"
    if before.base_type == after.base_type:
        if (before.length or 0) and (after.length or 0):
            return (
                "additive" if after.length >= before.length else "potentially-breaking"
            )
        if (before.precision or 0) and (after.precision or 0):
            return (
                "additive"
                if after.precision >= before.precision
                else "potentially-breaking"
            )
        return "unknown"
    return "potentially-breaking"
