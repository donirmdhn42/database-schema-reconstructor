"""Read-only SQLite database file introspection.

The file is opened through a ``mode=ro`` URI so analysis can never modify
the source database. Only schema metadata is read; row data is untouched.
"""

from __future__ import annotations

import os
import sqlite3
import urllib.parse

from ..models import (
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
from .sql_parser import parse_sql_text


def is_sqlite_file(path: str) -> bool:
    try:
        with open(path, "rb") as handle:
            return handle.read(16) == b"SQLite format 3\x00"
    except OSError:
        return False


def parse_sqlite_file(path: str) -> DatabaseSchema:
    uri = "file:" + urllib.parse.quote(os.path.abspath(path)) + "?mode=ro"
    schema = DatabaseSchema(dialect="sqlite", source_files=[path])
    source = SourceRef(
        file=os.path.basename(path), source_type="sqlite-file", dialect="sqlite"
    )
    conn = sqlite3.connect(uri, uri=True)
    try:
        rows = conn.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        # Two passes: an index may sort before its table by name.
        for obj_type, name, _tbl_name, sql in rows:
            if obj_type == "table":
                schema.tables.append(_table(conn, name, sql, source, schema))
            elif obj_type == "view":
                schema.views.append(View(name=name, definition=sql, source=source))
        for obj_type, name, tbl_name, sql in rows:
            if obj_type == "index" and sql:
                _attach_index(conn, schema, name, tbl_name, source)
            elif obj_type == "trigger":
                schema.diagnostics.append(
                    Diagnostic(
                        severity="info",
                        code="unsupported-object",
                        message=f"trigger {name} recorded as diagnostic only",
                        source=source,
                    )
                )
    finally:
        conn.close()
    schema.sort_stable()
    return schema


def _table(
    conn: sqlite3.Connection,
    name: str,
    sql: str | None,
    source: SourceRef,
    schema: DatabaseSchema,
) -> Table:
    table = Table(name=name, source=source)
    pk_columns: list[tuple[int, str]] = []
    for cid, col_name, col_type, notnull, default, pk in conn.execute(
        f'PRAGMA table_info("{name}")'
    ):
        declared = (col_type or "").strip().upper() or "BLOB"
        column = Column(
            name=col_name,
            data_type=declared,
            base_type=declared.split("(")[0],
            nullable=not bool(notnull) and not bool(pk),
            default=str(default) if default is not None else None,
            ordinal=cid,
            source=source,
        )
        table.columns.append(column)
        if pk:
            pk_columns.append((pk, col_name))
    table.primary_key = [name_ for _, name_ in sorted(pk_columns)]
    # Generated columns / auto-increment hints come from the stored DDL.
    if sql:
        _enrich_from_ddl(table, sql)
    # Foreign keys: PRAGMA foreign_key_list groups rows by id.
    fk_groups: dict[int, dict] = {}
    for row in conn.execute(f'PRAGMA foreign_key_list("{name}")'):
        fk_id, seq, ref_table, from_col, to_col, on_update, on_delete = row[:7]
        group = fk_groups.setdefault(
            fk_id,
            {
                "ref_table": ref_table,
                "columns": [],
                "ref_columns": [],
                "on_update": on_update,
                "on_delete": on_delete,
            },
        )
        group["columns"].append((seq, from_col))
        group["ref_columns"].append((seq, to_col))
    for group in fk_groups.values():
        table.foreign_keys.append(
            ForeignKey(
                name=None,
                columns=[c for _, c in sorted(group["columns"])],
                ref_schema=None,
                ref_table=group["ref_table"],
                ref_columns=[c for _, c in sorted(group["ref_columns"]) if c],
                on_delete=group["on_delete"]
                if group["on_delete"] != "NO ACTION"
                else None,
                on_update=group["on_update"]
                if group["on_update"] != "NO ACTION"
                else None,
                source=source,
            )
        )
    # Unique constraints surface as auto-indexes with origin 'u'.
    for row in conn.execute(f'PRAGMA index_list("{name}")'):
        idx_name, _unique, origin = row[1], row[2], row[3]
        if origin == "u":
            columns = [r[2] for r in conn.execute(f'PRAGMA index_info("{idx_name}")')]
            table.unique_constraints.append(
                UniqueConstraint(name=idx_name, columns=columns, source=source)
            )
    return table


def _attach_index(
    conn: sqlite3.Connection,
    schema: DatabaseSchema,
    name: str,
    tbl_name: str,
    source: SourceRef,
) -> None:
    table = schema.table(tbl_name)
    if table is None:
        return
    unique = False
    for row in conn.execute(f'PRAGMA index_list("{tbl_name}")'):
        if row[1] == name:
            unique = bool(row[2])
    columns = [r[2] for r in conn.execute(f'PRAGMA index_info("{name}")') if r[2]]
    table.indexes.append(
        Index(name=name, columns=columns, unique=unique, source=source)
    )


def _enrich_from_ddl(table: Table, sql: str) -> None:
    """Copy generated/auto-increment details from stored DDL when parseable."""
    try:
        parsed = parse_sql_text(sql, dialect="sqlite")
    except Exception:
        return
    ddl_table = parsed.table(table.name)
    if ddl_table is None:
        return
    for column in table.columns:
        match = ddl_table.column(column.name)
        if match is None:
            continue
        column.auto_increment = match.auto_increment
        column.generated = match.generated
        if column.default is None:
            column.default = match.default
