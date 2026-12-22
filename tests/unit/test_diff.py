"""Schema diff: classifications on the paired fixture and edge cases."""

from __future__ import annotations

from schema_reconstructor.analyzers import diff_schemas
from schema_reconstructor.parsers import load_source, parse_sql_text


def load_diff_fixture(fixtures_dir):
    old = load_source(str(fixtures_dir / "diff" / "old.sql"))
    new = load_source(str(fixtures_dir / "diff" / "new.sql"))
    return diff_schemas(old, new)


def test_diff_fixture_changes_and_classifications(fixtures_dir):
    diff = load_diff_fixture(fixtures_dir)
    changes = {(c.kind, c.object, c.classification) for c in diff.changes}
    assert changes == {
        ("table-added", "shipments", "additive"),
        ("table-removed", "legacy_notes", "destructive"),
        ("column-added", "users.phone", "additive"),
        ("column-removed", "users.legacy_flag", "destructive"),
        ("column-type-changed", "users.name", "additive"),
        ("column-type-changed", "products.stock_quantity", "additive"),
        ("column-nullability-changed", "users.age",
         "potentially-breaking"),
        ("column-default-changed", "users.status", "unknown"),
        ("index-added", "users", "additive"),
        ("foreign-key-added", "orders", "potentially-breaking"),
    }
    assert not diff.is_empty


def test_diff_fixture_details(fixtures_dir):
    diff = load_diff_fixture(fixtures_dir)
    by_object = {(c.kind, c.object): c.detail for c in diff.changes}
    assert by_object[("column-type-changed", "users.name")] == \
        "VARCHAR(50) -> VARCHAR(100)"
    assert by_object[("column-type-changed",
                      "products.stock_quantity")] == "INT -> BIGINT"
    assert by_object[("column-nullability-changed", "users.age")] == \
        "NULL -> NOT NULL"
    assert by_object[("foreign-key-added", "orders")] == \
        "(user_id) -> users(id)"


def test_diff_to_dict_summary(fixtures_dir):
    payload = load_diff_fixture(fixtures_dir).to_dict()
    assert payload["summary"] == {
        "destructive": 2,
        "potentially-breaking": 2,
        "additive": 5,
        "unknown": 1,
    }
    assert len(payload["changes"]) == 10
    for change in payload["changes"]:
        assert set(change) == {"kind", "object", "detail", "classification"}


def test_diff_to_markdown(fixtures_dir):
    markdown = load_diff_fixture(fixtures_dir).to_markdown()
    assert markdown.startswith("# Schema diff")
    assert "## destructive (2)" in markdown
    assert "## potentially-breaking (2)" in markdown
    assert "## additive (5)" in markdown
    assert "**table-removed** `legacy_notes`" in markdown
    assert "**column-removed** `users.legacy_flag`" in markdown


def test_identical_schemas_empty_diff(fixtures_dir):
    old = load_source(str(fixtures_dir / "diff" / "old.sql"))
    same = load_source(str(fixtures_dir / "diff" / "old.sql"))
    diff = diff_schemas(old, same)
    assert diff.is_empty
    assert diff.changes == []
    assert diff.to_dict() == {"summary": {}, "changes": []}
    assert "No structural differences" in diff.to_markdown()


def diff_sql(old_sql: str, new_sql: str):
    return diff_schemas(parse_sql_text(old_sql, dialect="mysql"),
                        parse_sql_text(new_sql, dialect="mysql"))


def test_type_narrowing_is_potentially_breaking():
    diff = diff_sql("CREATE TABLE t (id INT PRIMARY KEY, a VARCHAR(100));",
                    "CREATE TABLE t (id INT PRIMARY KEY, a VARCHAR(50));")
    assert [(c.kind, c.classification) for c in diff.changes] == [
        ("column-type-changed", "potentially-breaking")]


def test_not_null_column_without_default_is_potentially_breaking():
    diff = diff_sql("CREATE TABLE t (id INT PRIMARY KEY);",
                    "CREATE TABLE t (id INT PRIMARY KEY, a INT NOT NULL);")
    assert [(c.kind, c.classification) for c in diff.changes] == [
        ("column-added", "potentially-breaking")]


def test_relaxing_nullability_is_additive():
    diff = diff_sql("CREATE TABLE t (id INT PRIMARY KEY, a INT NOT NULL);",
                    "CREATE TABLE t (id INT PRIMARY KEY, a INT);")
    assert [(c.kind, c.detail, c.classification) for c in diff.changes] == [
        ("column-nullability-changed", "NOT NULL -> NULL", "additive")]


def test_view_added_and_removed():
    added = diff_sql(
        "CREATE TABLE t (id INT PRIMARY KEY);",
        "CREATE TABLE t (id INT PRIMARY KEY);"
        "CREATE VIEW v AS SELECT id FROM t;")
    assert [(c.kind, c.classification) for c in added.changes] == [
        ("view-added", "additive")]

    removed = diff_sql(
        "CREATE TABLE t (id INT PRIMARY KEY);"
        "CREATE VIEW v AS SELECT id FROM t;",
        "CREATE TABLE t (id INT PRIMARY KEY);")
    assert [(c.kind, c.classification) for c in removed.changes] == [
        ("view-removed", "potentially-breaking")]


def test_primary_key_change_is_potentially_breaking():
    diff = diff_sql(
        "CREATE TABLE t (id INT PRIMARY KEY, a INT NOT NULL);",
        "CREATE TABLE t (id INT NOT NULL, a INT NOT NULL, "
        "PRIMARY KEY (id, a));")
    pk_changes = [c for c in diff.changes
                  if c.kind == "primary-key-changed"]
    assert len(pk_changes) == 1
    assert pk_changes[0].detail == "(id) -> (id, a)"
    assert pk_changes[0].classification == "potentially-breaking"
