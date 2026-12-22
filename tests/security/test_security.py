"""Security: static analysis only — hostile SQL is data, never executed;
credentials are redacted; oversized/binary inputs fail safely."""

from __future__ import annotations

import pytest

from schema_reconstructor.cli import main
from schema_reconstructor.generators.outputs import to_json
from schema_reconstructor.parsers import load_source, parse_sql_text, redact

# -- malicious SQL is never executed and does not alter the model -------------

def test_drop_table_inside_insert_string():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY, bio TEXT);"
        "INSERT INTO users VALUES (1, 'x');"
        "INSERT INTO users VALUES (2, '; DROP TABLE users; --');",
        dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]


def test_drop_table_inside_comment():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "-- ; DROP TABLE users; --\n"
        "/* ; DROP TABLE users; -- */\n"
        "CREATE TABLE orders (id INT PRIMARY KEY);",
        dialect="mysql")
    assert {t.name for t in schema.tables} == {"users", "orders"}


def test_drop_table_inside_column_comment():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY "
        "COMMENT '; DROP TABLE users; --');",
        dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]
    assert schema.table("users").column("id").comment == \
        "; DROP TABLE users; --"


def test_fake_create_table_inside_string_not_in_model():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY, bio TEXT "
        "DEFAULT 'CREATE TABLE fake (id INT); DROP TABLE users;');"
        "INSERT INTO users (bio) VALUES "
        "('CREATE TABLE evil (id INT); GRANT ALL ON *.* TO x;');",
        dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]
    assert schema.table("fake") is None
    assert schema.table("evil") is None


def test_data_statements_are_skipped_not_executed():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(9));"
        "UPDATE users SET name = 'pwned';"
        "DELETE FROM users WHERE id = 1;"
        "INSERT INTO users VALUES (1, 'x');",
        dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]
    skipped = " ".join(d.message for d in schema.diagnostics
                       if d.code == "skipped-statement")
    assert "UPDATE" in skipped and "DELETE" in skipped
    assert "INSERT" in skipped


# -- credential redaction ---------------------------------------------------------

@pytest.mark.parametrize("text,secret", [
    ("password=hunter2secret", "hunter2secret"),
    ("passwd: hunter2secret", "hunter2secret"),
    ("pwd=hunter2secret", "hunter2secret"),
    ("secret = hunter2secret", "hunter2secret"),
    ("token=hunter2secret", "hunter2secret"),
    ("api_key=hunter2secret", "hunter2secret"),
    ("api-key: hunter2secret", "hunter2secret"),
    ("mysql://root:hunter2secret@localhost:3306/app", "hunter2secret"),
    ("postgres://app:hunter2secret@db.internal/app", "hunter2secret"),
    ("CREATE USER 'app'@'%' IDENTIFIED BY 'hunter2secret';",
     "hunter2secret"),
])
def test_redact_removes_credentials(text, secret):
    redacted = redact(text)
    assert secret not in redacted
    assert "[redacted]" in redacted


def test_redact_leaves_ordinary_text_alone():
    text = "CREATE TABLE users (id INT PRIMARY KEY); -- no secrets here"
    assert redact(text) == text


def test_credential_not_leaked_via_diagnostic_excerpt():
    schema = parse_sql_text(
        "CREATE USER 'app'@'%' IDENTIFIED BY 'hunter2secret';"
        "CREATE TABLE t (id INT);",
        dialect="mysql")
    assert "hunter2secret" not in to_json(schema, [])


# -- oversized and binary inputs ----------------------------------------------------

def test_oversized_input_rejected(examples_dir):
    path = str(examples_dir / "ecommerce" / "schema.sql")
    with pytest.raises(ValueError, match="safety limit"):
        load_source(path, max_bytes=10)
    # A generous limit loads the same file fine.
    assert len(load_source(path, max_bytes=10_000_000).tables) == 9


def test_binary_file_does_not_crash_cli(tmp_path, capsys):
    binary = tmp_path / "dump.sql"
    binary.write_bytes(bytes(range(256)) * 40)
    exit_code = main(["inspect", str(binary)])
    captured = capsys.readouterr()
    assert exit_code in (0, 1)
    assert "Traceback" not in captured.err
    # The garbage surfaces as a diagnostic, not a silent empty success.
    schema = load_source(str(binary))
    assert schema.tables == []
    assert any(d.severity in ("warning", "error")
               for d in schema.diagnostics)


def test_empty_file_is_empty_schema_not_crash(tmp_path, capsys):
    empty = tmp_path / "empty.sql"
    empty.write_text("", encoding="utf-8")
    assert main(["inspect", str(empty)]) == 0
    assert "tables: 0" in capsys.readouterr().out


# -- path handling ---------------------------------------------------------------------

def test_output_to_nested_directory(tmp_path, examples_dir, capsys):
    target = tmp_path / "deep" / "nested" / "dir" / "erd.mmd"
    source = str(examples_dir / "ecommerce" / "schema.sql")
    assert main(["erd", source, "--output", str(target)]) == 0
    assert target.read_text(encoding="utf-8").startswith("erDiagram")
    assert capsys.readouterr().out == ""


def test_input_path_with_dotdot_resolves(tmp_path, capsys):
    nested = tmp_path / "sub"
    nested.mkdir()
    (tmp_path / "schema.sql").write_text(
        "CREATE TABLE users (id INT PRIMARY KEY);", encoding="utf-8")
    weird_path = str(nested / ".." / "schema.sql")
    assert main(["inspect", weird_path]) == 0
    assert "tables: 1" in capsys.readouterr().out
    schema = load_source(weird_path)
    assert [t.name for t in schema.tables] == ["users"]
