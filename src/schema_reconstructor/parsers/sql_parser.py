"""Static SQL schema extraction built on SQLGlot's parser.

Statements are parsed, never executed. Data statements (INSERT/UPDATE/...)
are counted and skipped. Unsupported DDL produces diagnostics instead of
being silently dropped.
"""

from __future__ import annotations

import os
import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from ..models import (
    CheckConstraint,
    Column,
    DatabaseSchema,
    Diagnostic,
    ForeignKey,
    Index,
    SourceRef,
    Table,
    UniqueConstraint,
    View,
)
from .redact import redact
from .splitter import iter_file_statements, split_statements

DIALECTS = ("mysql", "postgres", "sqlite")
_DIALECT_ALIASES = {"mariadb": "mysql", "postgresql": "postgres", "pg": "postgres"}

# Statements that carry no schema structure for our purposes.
_SKIP_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "REPLACE",
    "SET",
    "USE",
    "BEGIN",
    "COMMIT",
    "ROLLBACK",
    "START",
    "LOCK",
    "UNLOCK",
    "GRANT",
    "REVOKE",
    "VACUUM",
    "ANALYZE",
    "COPY",
    "PRAGMA",
    "CALL",
    "DO",
    "SELECT",
    "WITH",
    "VALUES",
    "SAVEPOINT",
    "RELEASE",
    "TRUNCATE",
}


def normalize_dialect(dialect: str | None) -> str | None:
    if dialect is None:
        return None
    lowered = dialect.lower()
    lowered = _DIALECT_ALIASES.get(lowered, lowered)
    if lowered not in DIALECTS:
        raise ValueError(
            f"unsupported dialect {dialect!r}; expected one of {', '.join(DIALECTS)} "
            "(mariadb is treated as mysql)"
        )
    return lowered


def detect_dialect(text: str) -> str:
    """Heuristic dialect detection from dump markers. Defaults to mysql."""
    sample = text[:200_000]
    lowered = sample.lower()
    if "sqlite" in lowered or "without rowid" in lowered or "autoincrement" in lowered:
        return "sqlite"
    if (
        "pg_dump" in lowered
        or "serial" in lowered
        or "comment on" in lowered
        or "::" in sample
        or "create extension" in lowered
    ):
        return "postgres"
    if (
        "mysqldump" in lowered
        or "phpmyadmin" in lowered
        or "engine=" in lowered
        or "auto_increment" in lowered
        or "`" in sample
    ):
        return "mysql"
    return "mysql"


class SqlSchemaParser:
    def __init__(self, dialect: str, source_type: str = "sql") -> None:
        self.dialect = dialect
        self.source_type = source_type
        self.schema = DatabaseSchema(dialect=dialect)
        self._skipped: dict[str, int] = {}

    # -- entry points -----------------------------------------------------
    def parse_text(self, text: str, source_file: str | None = None) -> DatabaseSchema:
        if source_file and source_file not in self.schema.source_files:
            self.schema.source_files.append(source_file)
        for statement, line in split_statements(text):
            self._handle(statement, line, source_file)
        return self._finish()

    def parse_file(self, path: str) -> DatabaseSchema:
        if path not in self.schema.source_files:
            self.schema.source_files.append(path)
        # DELIMITER directives need whole-text handling; they are rare and
        # such files are schema scripts, not giant data dumps.
        with open(path, encoding="utf-8", errors="replace") as handle:
            head = handle.read(262144)
        if re.search(r"(?im)^\s*DELIMITER\s+\S+", head):
            with open(path, encoding="utf-8", errors="replace") as handle:
                return self.parse_text(handle.read(), source_file=path)
        for statement, line in iter_file_statements(path):
            self._handle(statement, line, path)
        return self._finish()

    def _finish(self) -> DatabaseSchema:
        for keyword, count in sorted(self._skipped.items()):
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="info",
                    code="skipped-statement",
                    message=f"skipped {count} {keyword} statement(s); data statements "
                    "are never executed during static reconstruction",
                )
            )
        self._skipped = {}
        self.schema.sort_stable()
        return self.schema

    # -- dispatch ---------------------------------------------------------
    def _source(self, line: int, statement: str, source_file: str | None) -> SourceRef:
        excerpt = redact(" ".join(statement.split()))[:160]
        return SourceRef(
            file=os.path.basename(source_file) if source_file else None,
            source_type=self.source_type,
            dialect=self.dialect,
            line=line,
            statement=excerpt,
        )

    def _handle(self, statement: str, line: int, source_file: str | None) -> None:
        stripped = _strip_comments(statement).strip()
        if not stripped:
            return
        keyword = re.match(r"[A-Za-z]+", stripped)
        word = keyword.group(0).upper() if keyword else ""
        if word in _SKIP_KEYWORDS:
            self._skipped[word] = self._skipped.get(word, 0) + 1
            return
        source = self._source(line, stripped, source_file)
        try:
            parsed = sqlglot.parse_one(statement, read=self.dialect)
        except ParseError as exc:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="parse-error",
                    message="could not parse statement: "
                    + (exc.errors[0]["description"] if exc.errors else str(exc)),
                    source=source,
                )
            )
            return
        if parsed is None:
            return
        if isinstance(parsed, exp.Create):
            self._handle_create(parsed, source)
        elif isinstance(parsed, exp.Alter):
            self._handle_alter(parsed, source)
        elif isinstance(parsed, exp.Comment):
            self._handle_comment(parsed, source)
        elif isinstance(parsed, exp.Drop):
            self._handle_drop(parsed, source)
        elif isinstance(parsed, exp.Cache):
            self._unsupported(parsed, source)
        else:
            self._unsupported(parsed, source)

    def _unsupported(self, parsed: exp.Expression, source: SourceRef) -> None:
        kind = type(parsed).__name__
        self.schema.diagnostics.append(
            Diagnostic(
                severity="warning",
                code="unsupported-statement",
                message=f"unsupported {kind} statement was not reconstructed",
                source=source,
            )
        )

    # -- CREATE -----------------------------------------------------------
    def _handle_create(self, node: exp.Create, source: SourceRef) -> None:
        kind = (node.args.get("kind") or "").upper()
        if kind == "TABLE":
            self._create_table(node, source)
        elif kind in ("VIEW", "MATERIALIZED VIEW"):
            self._create_view(node, source)
        elif kind == "INDEX":
            self._create_index(node, source)
        elif kind in ("DATABASE", "SCHEMA"):
            name = node.this.name if node.this else None
            if name and not self.schema.name:
                self.schema.name = name
        elif kind in (
            "TYPE",
            "SEQUENCE",
            "EXTENSION",
            "FUNCTION",
            "PROCEDURE",
            "TRIGGER",
            "DOMAIN",
            "ROLE",
            "USER",
        ):
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="info",
                    code="unsupported-object",
                    message=f"CREATE {kind} is recorded as a diagnostic only; "
                    "it is not part of the reconstructed table model",
                    source=source,
                )
            )
        else:
            self._unsupported(node, source)

    def _create_table(self, node: exp.Create, source: SourceRef) -> None:
        schema_node = node.this
        if isinstance(schema_node, exp.Schema):
            table_node = schema_node.this
            definitions = schema_node.expressions
        elif isinstance(schema_node, exp.Table):
            table_node = schema_node
            definitions = []
            if node.expression is not None:
                self.schema.diagnostics.append(
                    Diagnostic(
                        severity="warning",
                        code="create-table-as-select",
                        message=f"CREATE TABLE {table_node.name} AS SELECT: columns "
                        "cannot be reconstructed statically with certainty",
                        source=source,
                    )
                )
        else:
            self._unsupported(node, source)
            return
        table = Table(
            name=table_node.name,
            schema=table_node.args.get("db").name
            if table_node.args.get("db")
            else None,
            source=source,
        )
        comment = _table_comment(node)
        if comment:
            table.comment = comment
        for definition in definitions:
            self._table_definition(table, definition, source)
        existing = self.schema.table(table.name, table.schema)
        if existing is not None:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="duplicate-table",
                    message=f"table {table.qualified_name} defined more than once; "
                    "keeping the later definition",
                    source=source,
                )
            )
            self.schema.tables.remove(existing)
        self.schema.tables.append(table)

    def _table_definition(
        self, table: Table, node: exp.Expression, source: SourceRef
    ) -> None:
        if isinstance(node, exp.ColumnDef):
            table.columns.append(self._column(node, len(table.columns), source, table))
        elif isinstance(node, exp.PrimaryKey):
            table.primary_key = [c.name for c in node.expressions]
            for col_name in table.primary_key:
                col = table.column(col_name)
                if col is not None:
                    col.nullable = False
        elif isinstance(node, exp.ForeignKey):
            table.foreign_keys.append(self._foreign_key(node, None, source))
        elif isinstance(node, exp.Constraint):
            name = node.this.name if node.this else None
            for inner in node.expressions:
                self._constraint(table, inner, name, source)
        elif isinstance(node, exp.UniqueColumnConstraint):
            table.unique_constraints.append(self._unique(node, None, source))
        elif isinstance(node, exp.IndexColumnConstraint):
            table.indexes.append(self._index_constraint(node, source))
        elif isinstance(node, exp.CheckColumnConstraint):
            table.check_constraints.append(
                CheckConstraint(
                    name=None,
                    expression=node.this.sql(dialect=self.dialect),
                    source=source,
                )
            )
        else:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="unsupported-table-definition",
                    message=f"unsupported {type(node).__name__} in table "
                    f"{table.qualified_name} was not reconstructed",
                    source=source,
                )
            )

    def _constraint(
        self, table: Table, node: exp.Expression, name: str | None, source: SourceRef
    ) -> None:
        if isinstance(node, exp.ForeignKey):
            table.foreign_keys.append(self._foreign_key(node, name, source))
        elif isinstance(node, exp.UniqueColumnConstraint):
            table.unique_constraints.append(self._unique(node, name, source))
        elif isinstance(node, exp.CheckColumnConstraint):
            table.check_constraints.append(
                CheckConstraint(
                    name=name,
                    expression=node.this.sql(dialect=self.dialect),
                    source=source,
                )
            )
        elif isinstance(node, exp.PrimaryKey):
            table.primary_key = [c.name for c in node.expressions]
        elif isinstance(node, exp.IndexColumnConstraint):
            table.indexes.append(self._index_constraint(node, source))
        else:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="unsupported-constraint",
                    message=f"unsupported {type(node).__name__} constraint in table "
                    f"{table.qualified_name}",
                    source=source,
                )
            )

    def _column(
        self,
        node: exp.ColumnDef,
        ordinal: int,
        source: SourceRef,
        table: Table | None = None,
    ) -> Column:
        kind = node.args.get("kind")
        data_type, base, length, precision, scale = _type_info(kind, self.dialect)
        column = Column(
            name=node.this.name,
            data_type=data_type,
            base_type=base,
            length=length,
            precision=precision,
            scale=scale,
            ordinal=ordinal,
            source=source,
        )
        for constraint in node.args.get("constraints") or []:
            inner = (
                (constraint.args.get("kind") or constraint.this)
                if isinstance(constraint, exp.ColumnConstraint)
                else constraint
            )
            self._column_constraint(column, inner, table, source)
        return column

    def _column_constraint(
        self,
        column: Column,
        node: exp.Expression,
        table: Table | None,
        source: SourceRef,
    ) -> None:
        if isinstance(node, exp.NotNullColumnConstraint):
            column.nullable = bool(node.args.get("allow_null"))
        elif isinstance(node, exp.AutoIncrementColumnConstraint):
            column.auto_increment = True
        elif isinstance(node, exp.DefaultColumnConstraint):
            value = node.this.sql(dialect=self.dialect)
            column.default = None if value.upper() == "NULL" else value
        elif isinstance(node, exp.PrimaryKeyColumnConstraint):
            column.nullable = False
            if table is not None and column.name not in table.primary_key:
                table.primary_key.append(column.name)
        elif isinstance(node, exp.UniqueColumnConstraint):
            if table is not None:
                table.unique_constraints.append(
                    UniqueConstraint(name=None, columns=[column.name], source=source)
                )
        elif isinstance(node, exp.Reference):
            if table is not None:
                ref_table, ref_schema, ref_columns = _reference_target(node)
                table.foreign_keys.append(
                    ForeignKey(
                        name=None,
                        columns=[column.name],
                        ref_schema=ref_schema,
                        ref_table=ref_table,
                        ref_columns=ref_columns,
                        on_delete=_ref_action(node, "on_delete"),
                        on_update=_ref_action(node, "on_update"),
                        source=source,
                    )
                )
        elif isinstance(node, exp.CheckColumnConstraint):
            if table is not None:
                table.check_constraints.append(
                    CheckConstraint(
                        name=None,
                        expression=node.this.sql(dialect=self.dialect),
                        source=source,
                    )
                )
        elif isinstance(node, exp.GeneratedAsIdentityColumnConstraint):
            column.auto_increment = True
        elif type(node).__name__ in ("CommentColumnConstraint",):
            column.comment = (
                node.this.name if hasattr(node.this, "name") else str(node.this)
            )
        elif isinstance(node, exp.CollateColumnConstraint):
            pass  # collation does not change structure
        else:
            # Generated columns arrive as VarMap / GeneratedAsIdentity variants
            # depending on dialect; capture expression text when present.
            text = node.sql(dialect=self.dialect)
            if "GENERATED" in text.upper():
                column.generated = text
            else:
                self.schema.diagnostics.append(
                    Diagnostic(
                        severity="info",
                        code="unsupported-column-constraint",
                        message=f"column constraint {type(node).__name__} on "
                        f"{column.name} recorded as diagnostic only",
                        source=source,
                    )
                )

    def _foreign_key(
        self, node: exp.ForeignKey, name: str | None, source: SourceRef
    ) -> ForeignKey:
        columns = [c.name for c in node.expressions]
        reference = node.args.get("reference")
        ref_table, ref_schema, ref_columns = _reference_target(reference)
        return ForeignKey(
            name=name,
            columns=columns,
            ref_schema=ref_schema,
            ref_table=ref_table,
            ref_columns=ref_columns,
            on_delete=_ref_action(reference, "on_delete"),
            on_update=_ref_action(reference, "on_update"),
            source=source,
        )

    def _unique(
        self, node: exp.UniqueColumnConstraint, name: str | None, source: SourceRef
    ) -> UniqueConstraint:
        inner = node.this
        if isinstance(inner, exp.Schema):
            if inner.this is not None and name is None:
                name = inner.this.name
            columns = [c.name for c in inner.expressions]
        elif inner is not None:
            columns = [inner.name]
        else:
            columns = []
        return UniqueConstraint(name=name, columns=columns, source=source)

    def _index_constraint(
        self, node: exp.IndexColumnConstraint, source: SourceRef
    ) -> Index:
        return Index(
            name=node.this.name if node.this else None,
            columns=[_index_column_name(c) for c in node.expressions],
            unique=False,
            source=source,
        )

    def _create_view(self, node: exp.Create, source: SourceRef) -> None:
        table_node = node.this
        if not isinstance(table_node, exp.Table):
            self._unsupported(node, source)
            return
        columns: list[str] = []
        definition = None
        if node.expression is not None:
            definition = node.expression.sql(dialect=self.dialect)
            if isinstance(node.expression, exp.Select):
                for projection in node.expression.expressions:
                    columns.append(projection.alias_or_name)
        view = View(
            name=table_node.name,
            schema=table_node.args.get("db").name
            if table_node.args.get("db")
            else None,
            definition=definition,
            columns=columns,
            source=source,
        )
        existing = [
            v
            for v in self.schema.views
            if v.qualified_name.lower() == view.qualified_name.lower()
        ]
        for old in existing:
            self.schema.views.remove(old)
        self.schema.views.append(view)

    def _create_index(self, node: exp.Create, source: SourceRef) -> None:
        index_node = node.this
        if not isinstance(index_node, exp.Index):
            self._unsupported(node, source)
            return
        table_node = index_node.args.get("table")
        params = index_node.args.get("params")
        columns: list[str] = []
        if params is not None:
            for col in params.args.get("columns") or []:
                columns.append(_index_column_name(col))
        index = Index(
            name=index_node.this.name if index_node.this else None,
            columns=columns,
            unique=bool(node.args.get("unique")),
            source=source,
        )
        if table_node is None:
            self._unsupported(node, source)
            return
        schema_name = (
            table_node.args.get("db").name if table_node.args.get("db") else None
        )
        table = self.schema.table(table_node.name, schema_name)
        if table is None:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="index-on-unknown-table",
                    message=f"index {index.name} targets unknown table "
                    f"{table_node.name}; index not attached",
                    source=source,
                )
            )
            return
        table.indexes.append(index)

    # -- ALTER ------------------------------------------------------------
    def _handle_alter(self, node: exp.Alter, source: SourceRef) -> None:
        table_node = node.this
        if not isinstance(table_node, exp.Table):
            self._unsupported(node, source)
            return
        schema_name = (
            table_node.args.get("db").name if table_node.args.get("db") else None
        )
        table = self.schema.table(table_node.name, schema_name)
        if table is None:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="alter-unknown-table",
                    message=f"ALTER TABLE {table_node.name}: table not defined in "
                    "the analyzed sources; change not applied",
                    source=source,
                )
            )
            return
        for action in node.args.get("actions") or []:
            self._alter_action(table, action, source)

    def _alter_action(
        self, table: Table, action: exp.Expression, source: SourceRef
    ) -> None:
        if isinstance(action, exp.ColumnDef):
            if table.column(action.this.name) is None:
                table.columns.append(
                    self._column(action, len(table.columns), source, table)
                )
        elif isinstance(action, exp.AddConstraint):
            for inner in action.expressions:
                if isinstance(inner, exp.Constraint):
                    name = inner.this.name if inner.this else None
                    for sub in inner.expressions:
                        self._constraint(table, sub, name, source)
                else:
                    self._constraint(table, inner, None, source)
        elif isinstance(action, exp.Drop):
            dropped = False
            for target in action.args.get("tables") or []:
                column = table.column(target.name)
                if column is not None:
                    table.columns.remove(column)
                    dropped = True
            if dropped:
                for i, col in enumerate(table.columns):
                    col.ordinal = i
            else:
                self._unsupported(action, source)
        elif type(action).__name__ == "ModifyColumn":
            definition = action.this
            existing = table.column(definition.this.name)
            if existing is not None:
                replacement = self._column(definition, existing.ordinal, source, table)
                table.columns[table.columns.index(existing)] = replacement
            else:
                self._unsupported(action, source)
        elif isinstance(action, exp.RenameColumn):
            old = action.this.name if action.this else None
            new = action.args.get("to")
            column = table.column(old) if old else None
            if column is not None and new is not None:
                column.name = new.name
            else:
                self._unsupported(action, source)
        else:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="warning",
                    code="unsupported-alter-action",
                    message=f"unsupported ALTER action {type(action).__name__} on "
                    f"{table.qualified_name} was not applied",
                    source=source,
                )
            )

    # -- COMMENT / DROP ---------------------------------------------------
    def _handle_comment(self, node: exp.Comment, source: SourceRef) -> None:
        kind = (node.args.get("kind") or "").upper()
        text = node.expression.name if node.expression else None
        if kind == "TABLE" and isinstance(node.this, exp.Table):
            table = self.schema.table(node.this.name)
            if table is not None:
                table.comment = text
        elif kind == "COLUMN" and isinstance(node.this, exp.Column):
            table_name = node.this.args.get("table")
            table = self.schema.table(table_name.name) if table_name else None
            if table is not None:
                column = table.column(node.this.name)
                if column is not None:
                    column.comment = text
        else:
            self.schema.diagnostics.append(
                Diagnostic(
                    severity="info",
                    code="unsupported-comment",
                    message=f"COMMENT ON {kind or 'object'} recorded as "
                    "diagnostic only",
                    source=source,
                )
            )

    def _handle_drop(self, node: exp.Drop, source: SourceRef) -> None:
        kind = (node.args.get("kind") or "").upper()
        targets = node.args.get("tables") or (
            [node.this] if isinstance(node.this, exp.Table) else []
        )
        if kind == "TABLE" and targets:
            for target in targets:
                table = self.schema.table(target.name)
                if table is not None:
                    self.schema.tables.remove(table)
                self.schema.diagnostics.append(
                    Diagnostic(
                        severity="info",
                        code="drop-table",
                        message=f"DROP TABLE {target.name} applied to the model",
                        source=source,
                    )
                )
        elif kind == "VIEW" and targets:
            names = {t.name.lower() for t in targets}
            self.schema.views = [
                v for v in self.schema.views if v.name.lower() not in names
            ]
        else:
            self._unsupported(node, source)


def _strip_comments(statement: str) -> str:
    text = re.sub(r"/\*.*?\*/", " ", statement, flags=re.S)
    text = re.sub(r"(?m)^\s*--.*$", " ", text)
    text = re.sub(r"(?m)^\s*#.*$", " ", text)
    return text


def _type_info(kind: exp.Expression | None, dialect: str):
    if kind is None:
        return "UNKNOWN", "UNKNOWN", None, None, None
    if isinstance(kind, exp.DataType):
        base = kind.this.name if hasattr(kind.this, "name") else str(kind.this)
        params = []
        for param in kind.expressions or []:
            inner = param.this if isinstance(param, exp.DataTypeParam) else param
            params.append(inner.name if hasattr(inner, "name") else str(inner))
        length = precision = scale = None
        numeric = [int(p) for p in params if str(p).isdigit()]
        if base in ("VARCHAR", "CHAR", "NVARCHAR", "NCHAR", "BINARY", "VARBINARY"):
            length = numeric[0] if numeric else None
        elif base in ("DECIMAL", "NUMERIC"):
            precision = numeric[0] if numeric else None
            scale = numeric[1] if len(numeric) > 1 else None
        elif numeric:
            length = numeric[0]
        rendered = kind.sql(dialect=dialect).upper()
        return rendered, base.upper(), length, precision, scale
    rendered = kind.sql(dialect=dialect).upper()
    return rendered, rendered.split("(")[0], None, None, None


def _reference_target(reference: exp.Expression | None):
    if reference is None:
        return "", None, []
    target = reference.this
    if isinstance(target, exp.Schema):
        table_node = target.this
        columns = [c.name for c in target.expressions]
    else:
        table_node = target
        columns = []
    if isinstance(table_node, exp.Table):
        schema = table_node.args.get("db")
        return table_node.name, (schema.name if schema else None), columns
    return (table_node.name if table_node else ""), None, columns


def _ref_action(reference: exp.Expression | None, key: str) -> str | None:
    if reference is None:
        return None
    value = reference.args.get(key)
    if value is not None:
        if isinstance(value, str):
            return value.upper()
        return value.sql().upper() if hasattr(value, "sql") else str(value).upper()
    # SQLGlot stores referential actions as option strings, e.g.
    # ["ON DELETE CASCADE", "ON UPDATE SET NULL"].
    wanted = "ON DELETE" if key == "on_delete" else "ON UPDATE"
    for option in reference.args.get("options") or []:
        text = option if isinstance(option, str) else option.sql()
        match = re.match(rf"(?i){wanted}\s+(.+)$", text.strip())
        if match:
            return match.group(1).strip().upper()
    return None


def _index_column_name(node: exp.Expression) -> str:
    if isinstance(node, exp.Ordered):
        return _index_column_name(node.this)
    if isinstance(node, exp.ColumnPrefix):
        return node.this.name
    if isinstance(node, exp.Column):
        return node.name
    return node.name if hasattr(node, "name") and node.name else node.sql()


def _table_comment(node: exp.Create) -> str | None:
    props = node.args.get("properties")
    if props is None:
        return None
    for prop in props.expressions or []:
        if isinstance(prop, exp.SchemaCommentProperty):
            return prop.this.name if hasattr(prop.this, "name") else str(prop.this)
        text = prop.sql()
        match = re.match(r"(?i)comment\s*=\s*'(.*)'$", text.strip(), flags=re.S)
        if match:
            return match.group(1).replace("''", "'")
    return None


def parse_sql_text(
    text: str,
    dialect: str | None = None,
    source_file: str | None = None,
    source_type: str = "sql",
) -> DatabaseSchema:
    resolved = normalize_dialect(dialect) or detect_dialect(text)
    parser = SqlSchemaParser(resolved, source_type=source_type)
    return parser.parse_text(text, source_file=source_file)


def parse_sql_file(
    path: str, dialect: str | None = None, source_type: str = "sql"
) -> DatabaseSchema:
    if dialect is None:
        with open(path, encoding="utf-8", errors="replace") as handle:
            head = handle.read(200_000)
        resolved = detect_dialect(head)
    else:
        resolved = normalize_dialect(dialect)
    parser = SqlSchemaParser(resolved, source_type=source_type)
    return parser.parse_file(path)
