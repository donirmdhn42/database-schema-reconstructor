"""CLI integration: commands, formats, exit codes, SQLite files."""

from __future__ import annotations

import hashlib
import json
import sqlite3

import pytest

from schema_reconstructor.cli import main
from schema_reconstructor.parsers import load_source, parse_sqlite_file


@pytest.fixture()
def ecommerce(examples_dir):
    return str(examples_dir / "ecommerce" / "schema.sql")


@pytest.fixture()
def legacy(examples_dir):
    return str(examples_dir / "legacy-database" / "schema.sql")


# -- each command on a fixture ---------------------------------------------------

def test_inspect_text(ecommerce, capsys):
    assert main(["inspect", ecommerce]) == 0
    out = capsys.readouterr().out
    assert "dialect: mysql" in out
    assert "tables: 9" in out
    assert "explicit relationships: 12" in out
    assert "users (9 columns, pk: id, fk: 0)" in out


def test_inspect_json(ecommerce, capsys):
    assert main(["inspect", ecommerce, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["tables"]) == 9
    assert len(payload["relationships"]) == 12


def test_analyze_markdown_and_json(ecommerce, capsys):
    assert main(["analyze", ecommerce]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# Schema analysis")
    assert "## Explicit relationships" in out
    assert "## Quality findings" in out

    assert main(["analyze", ecommerce, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["findings"] == []  # ecommerce is clean


def test_analyze_legacy_reports_inferred_and_findings(legacy, capsys):
    assert main(["analyze", legacy]) == 0
    out = capsys.readouterr().out
    assert "Inferred relationships (unverified): 5" in out
    assert "## Inferred relationships (not declared; verify)" in out
    assert "Q001" in out


@pytest.mark.parametrize("fmt,marker", [
    ("mermaid", "erDiagram"),
    ("dbml", 'Table "users"'),
    ("json", '"nodes"'),
])
def test_erd_formats(ecommerce, capsys, fmt, marker):
    assert main(["erd", ecommerce, "--format", fmt]) == 0
    assert marker in capsys.readouterr().out


@pytest.mark.parametrize("fmt,marker", [
    ("markdown", "# Data dictionary"),
    ("csv", "table,column,data_type"),
    ("json", '"description_source"'),
])
def test_dictionary_formats(ecommerce, capsys, fmt, marker):
    assert main(["dictionary", ecommerce, "--format", fmt]) == 0
    assert marker in capsys.readouterr().out


def test_diff_command(fixtures_dir, capsys):
    old = str(fixtures_dir / "diff" / "old.sql")
    new = str(fixtures_dir / "diff" / "new.sql")
    assert main(["diff", old, new]) == 0
    out = capsys.readouterr().out
    assert "## destructive (2)" in out
    assert "shipments" in out

    assert main(["diff", old, new, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["destructive"] == 2


def test_migrations_command(fixtures_dir, capsys):
    directory = str(fixtures_dir / "migrations")
    assert main(["migrations", directory]) == 0
    out = capsys.readouterr().out
    assert "tables: 2" in out
    assert "orders (5 columns, pk: id, fk: 1)" in out

    assert main(["migrations", directory, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert {t["name"] for t in payload["tables"]} == {"users", "orders"}
    codes = {d["code"] for d in payload["diagnostics"]}
    assert "incomplete-migration-history" in codes

    assert main(["migrations", directory, "--format", "markdown"]) == 0
    assert "# Schema analysis" in capsys.readouterr().out


# -- options -----------------------------------------------------------------------

def test_output_file_writing(ecommerce, tmp_path, capsys):
    target = tmp_path / "erd.mmd"
    assert main(["erd", ecommerce, "--output", str(target)]) == 0
    assert capsys.readouterr().out == ""
    assert target.read_text(encoding="utf-8").startswith("erDiagram")


def test_tables_and_schema_filters(ecommerce, examples_dir, capsys):
    assert main(["inspect", ecommerce, "--tables", "users,orders"]) == 0
    out = capsys.readouterr().out
    assert "tables: 2" in out

    university = str(examples_dir / "university" / "schema.sql")
    assert main(["inspect", university, "--schema", "public"]) == 0
    assert "tables: 9" in capsys.readouterr().out
    assert main(["inspect", university, "--schema", "nope"]) == 0
    assert "tables: 0" in capsys.readouterr().out


def test_dialect_option(fixtures_dir, capsys):
    path = str(fixtures_dir / "postgres" / "basic.sql")
    assert main(["inspect", path, "--dialect", "postgres"]) == 0
    assert "dialect: postgres" in capsys.readouterr().out
    assert main(["inspect", path, "--dialect", "postgresql"]) == 0
    assert "dialect: postgres" in capsys.readouterr().out


def test_verbose_and_quiet(fixtures_dir, capsys):
    directory = str(fixtures_dir / "migrations")
    assert main(["migrations", directory, "--verbose"]) == 0
    err = capsys.readouterr().err
    assert "incomplete-migration-history" in err

    assert main(["migrations", directory, "--verbose", "--quiet"]) == 0
    assert capsys.readouterr().err == ""


def test_erd_include_inferred_on_legacy(legacy, capsys):
    assert main(["erd", legacy]) == 0
    assert "inferred" not in capsys.readouterr().out

    assert main(["erd", legacy, "--include-inferred"]) == 0
    out = capsys.readouterr().out
    assert out.count('"inferred"') == 5
    assert 'Customers ||--o{ tbl_orders : "inferred"' in out


# -- exit codes ----------------------------------------------------------------------

def test_missing_file_exit_1(capsys):
    assert main(["inspect", "/nonexistent/definitely-missing.sql"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error: input not found" in captured.err
    assert "Traceback" not in captured.err


def test_strict_diff_with_destructive_changes_exit_3(fixtures_dir, capsys):
    old = str(fixtures_dir / "diff" / "old.sql")
    new = str(fixtures_dir / "diff" / "new.sql")
    assert main(["diff", old, new, "--strict"]) == 3
    capsys.readouterr()
    # Identical schemas: nothing destructive, strict passes.
    assert main(["diff", old, old, "--strict"]) == 0
    assert "No structural differences" in capsys.readouterr().out


def test_strict_with_warning_diagnostics_exit_3(fixtures_dir, ecommerce,
                                                capsys):
    directory = str(fixtures_dir / "migrations")
    assert main(["migrations", directory, "--strict"]) == 3
    capsys.readouterr()
    assert main(["inspect", ecommerce, "--strict"]) == 0
    capsys.readouterr()


def test_usage_error_exit_2(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["bogus-command"])
    assert excinfo.value.code == 2
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 2


def test_version_exit_0(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "schema-reconstructor" in capsys.readouterr().out


# -- SQLite database files -------------------------------------------------------------

def make_sqlite_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            name TEXT DEFAULT 'a;b'
        );
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users (id)
                ON DELETE CASCADE,
            total INTEGER DEFAULT 0
        );
        CREATE INDEX zzz_orders_user_idx ON orders (user_id);
        CREATE VIEW user_orders AS
            SELECT u.id AS user_id, o.id AS order_id
            FROM users u JOIN orders o ON o.user_id = u.id;
        INSERT INTO users (email) VALUES ('x@example.com');
        """)
    conn.commit()
    conn.close()


def test_sqlite_file_inspection_is_read_only(tmp_path, capsys):
    db_path = tmp_path / "app.db"
    make_sqlite_db(db_path)
    before_bytes = db_path.read_bytes()
    before_hash = hashlib.sha256(before_bytes).hexdigest()
    before_mtime = db_path.stat().st_mtime_ns

    assert main(["inspect", str(db_path)]) == 0
    out = capsys.readouterr().out
    assert "dialect: sqlite" in out
    assert "tables: 2" in out
    assert "explicit relationships: 1" in out

    # Read-only (mode=ro): bytes, mtime and directory contents unchanged —
    # no -wal/-journal side files are created either.
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before_hash
    assert db_path.stat().st_mtime_ns == before_mtime
    assert {p.name for p in tmp_path.iterdir()} == {"app.db"}


def test_sqlite_file_model(tmp_path):
    db_path = tmp_path / "app.db"
    make_sqlite_db(db_path)
    schema = parse_sqlite_file(str(db_path))
    assert schema.dialect == "sqlite"
    users = schema.table("users")
    assert users.primary_key == ["id"]
    assert users.column("id").auto_increment is True
    assert users.column("email").nullable is False
    assert any(u.columns == ["email"] for u in users.unique_constraints)
    orders = schema.table("orders")
    assert len(orders.foreign_keys) == 1
    fk = orders.foreign_keys[0]
    assert fk.columns == ["user_id"]
    assert fk.ref_table == "users"
    assert fk.ref_columns == ["id"]
    assert fk.on_delete == "CASCADE"  # PRAGMA path preserves actions
    assert [v.name for v in schema.views] == ["user_orders"]
    # load_source dispatches on the SQLite magic header, not the extension.
    renamed = tmp_path / "dump.sql"
    renamed.write_bytes(db_path.read_bytes())
    assert load_source(str(renamed)).dialect == "sqlite"


def test_sqlite_index_attached_regardless_of_name_order(tmp_path):
    db_path = tmp_path / "app.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        "CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER);"
        "CREATE INDEX idx_orders_user_id ON orders (user_id);")
    conn.commit()
    conn.close()
    schema = parse_sqlite_file(str(db_path))
    assert [i.name for i in schema.table("orders").indexes] == [
        "idx_orders_user_id"]
