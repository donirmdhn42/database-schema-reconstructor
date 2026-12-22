"""Normalized schema model.

Every extracted object keeps source provenance so findings and generated
documentation can be traced back to the input. Unknown information is
represented explicitly (``None`` / diagnostics), never invented.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class SourceRef:
    file: str | None = None
    source_type: str = "sql"  # sql | sqlite-file | migration
    dialect: str | None = None
    line: int | None = None
    statement: str | None = None  # short excerpt of the originating statement
    explicit: bool = True  # False for inferred information

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Diagnostic:
    severity: str  # info | warning | error
    code: str
    message: str
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d = {"severity": self.severity, "code": self.code, "message": self.message}
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class Column:
    name: str
    data_type: str  # normalized, e.g. VARCHAR(255), DECIMAL(10,2), BIGINT
    base_type: str = ""  # e.g. VARCHAR, DECIMAL, BIGINT (upper-case family)
    length: int | None = None
    precision: int | None = None
    scale: int | None = None
    nullable: bool = True
    default: str | None = None
    auto_increment: bool = False
    generated: str | None = None  # generation expression, when declared
    comment: str | None = None
    ordinal: int = 0
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d = {
            "name": self.name,
            "data_type": self.data_type,
            "nullable": self.nullable,
            "ordinal": self.ordinal,
        }
        for key in ("length", "precision", "scale", "default", "generated", "comment"):
            value = getattr(self, key)
            if value is not None:
                d[key] = value
        if self.auto_increment:
            d["auto_increment"] = True
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class ForeignKey:
    name: str | None
    columns: list[str]
    ref_schema: str | None
    ref_table: str
    ref_columns: list[str]
    on_delete: str | None = None
    on_update: str | None = None
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d: dict = {
            "name": self.name,
            "columns": list(self.columns),
            "ref_table": self.ref_table,
            "ref_columns": list(self.ref_columns),
        }
        if self.ref_schema:
            d["ref_schema"] = self.ref_schema
        if self.on_delete:
            d["on_delete"] = self.on_delete
        if self.on_update:
            d["on_update"] = self.on_update
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class Index:
    name: str | None
    columns: list[str]
    unique: bool = False
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d: dict = {
            "name": self.name,
            "columns": list(self.columns),
            "unique": self.unique,
        }
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class UniqueConstraint:
    name: str | None
    columns: list[str]
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d: dict = {"name": self.name, "columns": list(self.columns)}
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class CheckConstraint:
    name: str | None
    expression: str
    source: SourceRef | None = None

    def to_dict(self) -> dict:
        d: dict = {"name": self.name, "expression": self.expression}
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class Table:
    name: str
    schema: str | None = None
    columns: list[Column] = field(default_factory=list)
    primary_key: list[str] = field(default_factory=list)
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    indexes: list[Index] = field(default_factory=list)
    unique_constraints: list[UniqueConstraint] = field(default_factory=list)
    check_constraints: list[CheckConstraint] = field(default_factory=list)
    comment: str | None = None
    source: SourceRef | None = None

    @property
    def qualified_name(self) -> str:
        return f"{self.schema}.{self.name}" if self.schema else self.name

    def column(self, name: str) -> Column | None:
        lowered = name.lower()
        for col in self.columns:
            if col.name.lower() == lowered:
                return col
        return None

    def is_unique(self, columns: list[str]) -> bool:
        """True when the column set is covered by PK or a unique constraint/index."""
        wanted = {c.lower() for c in columns}
        if self.primary_key and {c.lower() for c in self.primary_key} == wanted:
            return True
        for uc in self.unique_constraints:
            if {c.lower() for c in uc.columns} == wanted:
                return True
        for idx in self.indexes:
            if idx.unique and {c.lower() for c in idx.columns} == wanted:
                return True
        return False

    def to_dict(self) -> dict:
        d: dict = {
            "name": self.name,
            "qualified_name": self.qualified_name,
            "columns": [c.to_dict() for c in self.columns],
            "primary_key": list(self.primary_key),
            "foreign_keys": [fk.to_dict() for fk in self.foreign_keys],
            "indexes": [i.to_dict() for i in self.indexes],
            "unique_constraints": [u.to_dict() for u in self.unique_constraints],
            "check_constraints": [c.to_dict() for c in self.check_constraints],
        }
        if self.schema:
            d["schema"] = self.schema
        if self.comment:
            d["comment"] = self.comment
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class View:
    name: str
    schema: str | None = None
    definition: str | None = None
    columns: list[str] = field(default_factory=list)
    source: SourceRef | None = None

    @property
    def qualified_name(self) -> str:
        return f"{self.schema}.{self.name}" if self.schema else self.name

    def to_dict(self) -> dict:
        d: dict = {
            "name": self.name,
            "qualified_name": self.qualified_name,
            "columns": list(self.columns),
        }
        if self.schema:
            d["schema"] = self.schema
        if self.definition:
            d["definition"] = self.definition
        if self.source:
            d["source"] = self.source.to_dict()
        return d


@dataclass
class Relationship:
    """A relationship between two tables.

    ``classification`` is one of explicit / inferred / uncertain.
    Inferred and uncertain relationships are analysis results only; they are
    never written back as foreign key constraints.
    """

    source_table: str
    source_columns: list[str]
    target_table: str
    target_columns: list[str]
    classification: str
    cardinality: str = "unknown"  # one-to-one | one-to-many | many-to-many | unknown
    constraint_name: str | None = None
    nullable: bool | None = None
    self_referencing: bool = False
    evidence: list[str] = field(default_factory=list)
    confidence: str | None = None  # high | medium | low (inferred/uncertain only)
    explanation: str | None = None
    verified_by_human: bool = False

    def to_dict(self) -> dict:
        d: dict = {
            "source_table": self.source_table,
            "source_columns": list(self.source_columns),
            "target_table": self.target_table,
            "target_columns": list(self.target_columns),
            "classification": self.classification,
            "cardinality": self.cardinality,
            "self_referencing": self.self_referencing,
            "evidence": list(self.evidence),
            "verified_by_human": self.verified_by_human,
        }
        for key in ("constraint_name", "nullable", "confidence", "explanation"):
            value = getattr(self, key)
            if value is not None:
                d[key] = value
        return d


@dataclass
class Finding:
    id: str
    severity: str  # info | low | medium | high
    category: str
    object: str
    evidence: str
    explanation: str
    suggested_action: str
    confidence: str = "high"  # high | medium | low
    human_review: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DatabaseSchema:
    name: str | None = None
    dialect: str | None = None
    tables: list[Table] = field(default_factory=list)
    views: list[View] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    source_files: list[str] = field(default_factory=list)

    def table(self, name: str, schema: str | None = None) -> Table | None:
        lowered = name.lower()
        for table in self.tables:
            if table.name.lower() == lowered:
                if schema is None or (table.schema or "").lower() == schema.lower():
                    return table
        return None

    def sort_stable(self) -> None:
        self.tables.sort(key=lambda t: t.qualified_name.lower())
        self.views.sort(key=lambda v: v.qualified_name.lower())
        for table in self.tables:
            table.columns.sort(key=lambda c: c.ordinal)
            table.foreign_keys.sort(
                key=lambda fk: (fk.name or "", fk.columns, fk.ref_table)
            )
            table.indexes.sort(key=lambda i: (i.name or "", i.columns))
            table.unique_constraints.sort(key=lambda u: (u.name or "", u.columns))
            table.check_constraints.sort(key=lambda c: (c.name or "", c.expression))

    def to_dict(self, relationships: list[Relationship] | None = None) -> dict:
        d: dict = {
            "name": self.name,
            "dialect": self.dialect,
            "source_files": list(self.source_files),
            "tables": [t.to_dict() for t in self.tables],
            "views": [v.to_dict() for v in self.views],
            "diagnostics": [x.to_dict() for x in self.diagnostics],
        }
        if relationships is not None:
            d["relationships"] = [r.to_dict() for r in relationships]
        return d
