"""Parser tests: DDL extraction across dialects and tricky inputs."""

from __future__ import annotations

import pytest

from schema_reconstructor.parsers import (
    detect_dialect,
    discover_migrations,
    load_source,
    parse_migration_directory,
    parse_sql_file,
    parse_sql_text,
)

DIALECT_FIXTURES = ["mysql", "postgres", "sqlite"]


def load_fixture(fixtures_dir, dialect):
    return load_source(str(fixtures_dir / dialect / "basic.sql"))


# -- dialect fixtures shared shape -------------------------------------------

@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_dialect_and_table_set(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    assert schema.dialect == dialect
    assert {t.name for t in schema.tables} == {
        "users", "orders", "course_offerings", "enrollments"}
    # The fake tables inside comments / INSERT strings are never parsed.
    assert schema.table("fake") is None


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_view(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    assert len(schema.views) == 1
    view = schema.views[0]
    assert view.name == "user_order_totals"
    assert view.columns == ["user_id", "email", "order_count", "total_cents"]


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_composite_pk_and_fk(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    offerings = schema.table("course_offerings")
    assert offerings.primary_key == ["department_id", "course_code"]

    enrollments = schema.table("enrollments")
    assert enrollments.primary_key == [
        "student_id", "department_id", "course_code", "semester_id"]
    assert len(enrollments.foreign_keys) == 1
    fk = enrollments.foreign_keys[0]
    assert fk.name == "fk_enrollments_offering"
    assert fk.columns == ["department_id", "course_code"]
    assert fk.ref_table == "course_offerings"
    assert fk.ref_columns == ["department_id", "course_code"]


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_unique_check_and_indexes(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    users = schema.table("users")
    assert any(u.columns == ["email"] for u in users.unique_constraints)
    assert any("score" in c.expression and ">= 0" in c.expression
               for c in users.check_constraints)

    orders = schema.table("orders")
    assert any(u.columns == ["order-number"]
               for u in orders.unique_constraints)
    index_names = {i.name for i in orders.indexes}
    assert {"idx_orders_user_id", "idx_orders_total_cents"} <= index_names

    offerings = schema.table("course_offerings")
    title_index = next(i for i in offerings.indexes
                       if i.name == "idx_course_offerings_title")
    assert title_index.unique is True
    assert title_index.columns == ["title"]


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_defaults_with_semicolons_and_quotes(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    users = schema.table("users")
    display = next(c for c in users.columns
                   if c.name.lower() == "display name"
                   or c.name == "displayName")
    assert "Anonymous; guest" in display.default
    status = users.column("status")
    assert "active; really" in status.default
    assert users.column("score").default == "0"
    orders = schema.table("orders")
    assert "semi;colon" in orders.column("note").default


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_alter_add_column_applied(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    users = schema.table("users")
    assert users.column("last_login_at") is not None
    assert len(users.columns) == 8


@pytest.mark.parametrize("dialect", DIALECT_FIXTURES)
def test_fixture_insert_statements_skipped(fixtures_dir, dialect):
    schema = load_fixture(fixtures_dir, dialect)
    skipped = [d for d in schema.diagnostics if d.code == "skipped-statement"]
    assert any("INSERT" in d.message for d in skipped)
    assert all(d.severity == "info" for d in skipped)


# -- dialect-specific details -------------------------------------------------

def test_mysql_schema_qualified_and_quoted_identifiers(fixtures_dir):
    schema = load_fixture(fixtures_dir, "mysql")
    users = schema.table("users")
    assert users.schema == "app_db"
    assert users.qualified_name == "app_db.users"
    assert users.column("display name") is not None
    orders = schema.table("orders")
    assert orders.column("order-number") is not None


def test_mysql_comments_and_auto_increment(fixtures_dir):
    schema = load_fixture(fixtures_dir, "mysql")
    users = schema.table("users")
    assert users.comment == \
        "Users table; DROP TABLE users; is only a comment"
    assert users.column("email").comment == \
        "Unique email; contains SELECT keyword in comment"
    assert users.column("bio").comment == \
        "Bio with 'quoted' text and CREATE TABLE words"
    assert users.column("id").auto_increment is True
    assert users.column("id").data_type == "BIGINT UNSIGNED"
    assert users.column("email").data_type == "VARCHAR(255)"
    assert users.column("email").base_type == "VARCHAR"
    assert users.column("email").length == 255
    assert users.column("email").nullable is False
    assert users.column("bio").nullable is True


def test_postgres_schema_qualified_and_comments(fixtures_dir):
    schema = load_fixture(fixtures_dir, "postgres")
    assert all(t.schema == "public" for t in schema.tables)
    users = schema.table("users", "public")
    assert users.qualified_name == "public.users"
    assert users.comment == \
        "Users table; DROP TABLE users; is only a comment"
    assert users.column("email").comment == \
        "Unique email; SELECT keyword in comment"
    assert users.column("displayName") is not None
    assert users.column("id").auto_increment is True  # GENERATED AS IDENTITY
    orders = schema.table("orders")
    fk = orders.foreign_keys[0]
    assert fk.ref_schema == "public"
    assert fk.ref_table == "users"


def test_sqlite_inline_constraints(fixtures_dir):
    schema = load_fixture(fixtures_dir, "sqlite")
    users = schema.table("users")
    assert users.schema == "main"
    assert users.primary_key == ["id"]
    assert users.column("id").auto_increment is True
    assert any(u.columns == ["email"] for u in users.unique_constraints)
    assert any(c.expression == "score >= 0"
               for c in users.check_constraints)
    assert users.column("displayName") is not None


# -- CREATE / ALTER behaviour on inline SQL -----------------------------------

def test_create_table_types_defaults_and_nullability():
    schema = parse_sql_text(
        """
        CREATE TABLE t (
          id INT PRIMARY KEY,
          amount DECIMAL(10,2) NOT NULL DEFAULT 1.50,
          label VARCHAR(9) DEFAULT 'x;y',
          flag BOOLEAN DEFAULT TRUE,
          created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          note TEXT
        );
        """, dialect="mysql")
    table = schema.table("t")
    assert table.primary_key == ["id"]
    amount = table.column("amount")
    assert (amount.base_type, amount.precision, amount.scale) == \
        ("DECIMAL", 10, 2)
    assert amount.default == "1.50"
    assert amount.nullable is False
    assert table.column("label").default == "'x;y'"
    assert table.column("label").length == 9
    assert table.column("note").nullable is True
    assert table.column("id").nullable is False  # PK columns are NOT NULL


def test_explicit_null_column_is_nullable():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY, a INT NULL, "
        "b VARCHAR(10) NULL DEFAULT NULL);", dialect="mysql")
    table = schema.table("t")
    assert table.column("a").nullable is True
    assert table.column("b").nullable is True


def test_alter_table_add_column_constraint_and_index():
    schema = parse_sql_text(
        """
        CREATE TABLE users (id BIGINT PRIMARY KEY,
                            email VARCHAR(255) NOT NULL, age INT);
        ALTER TABLE users ADD COLUMN city VARCHAR(50) DEFAULT 'x;y';
        ALTER TABLE users ADD CONSTRAINT uq_email UNIQUE (email);
        ALTER TABLE users ADD CONSTRAINT chk_age CHECK (age >= 0);
        ALTER TABLE users ADD INDEX idx_age (age);
        ALTER TABLE users ADD CONSTRAINT fk_self
          FOREIGN KEY (age) REFERENCES users (id);
        """, dialect="mysql")
    users = schema.table("users")
    assert users.column("city").default == "'x;y'"
    assert [u.name for u in users.unique_constraints] == ["uq_email"]
    assert [c.name for c in users.check_constraints] == ["chk_age"]
    assert [i.name for i in users.indexes] == ["idx_age"]
    assert users.foreign_keys[0].name == "fk_self"
    assert users.foreign_keys[0].ref_table == "users"


def test_alter_drop_column():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY, x INT);"
        "ALTER TABLE t DROP COLUMN x;", dialect="mysql")
    assert [c.name for c in schema.table("t").columns] == ["id"]


def test_alter_unknown_table_diagnostic():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "ALTER TABLE ghost ADD COLUMN x INT;", dialect="mysql")
    assert schema.table("ghost") is None
    warnings = [d for d in schema.diagnostics
                if d.code == "alter-unknown-table"]
    assert len(warnings) == 1
    assert warnings[0].severity == "warning"


def test_create_index_on_unknown_table_diagnostic():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY);"
        "CREATE INDEX idx_ghost ON ghost (id);", dialect="mysql")
    assert any(d.code == "index-on-unknown-table"
               for d in schema.diagnostics)
    assert schema.table("t").indexes == []


def test_inline_references_and_unique_fk():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE profiles (user_id INT PRIMARY KEY "
        "REFERENCES users (id), bio TEXT);", dialect="mysql")
    profiles = schema.table("profiles")
    assert len(profiles.foreign_keys) == 1
    assert profiles.foreign_keys[0].columns == ["user_id"]
    assert profiles.foreign_keys[0].ref_columns == ["id"]


def test_fk_referential_actions_preserved():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "CONSTRAINT fk FOREIGN KEY (user_id) REFERENCES users (id) "
        "ON DELETE CASCADE ON UPDATE SET NULL);", dialect="mysql")
    fk = schema.table("orders").foreign_keys[0]
    assert fk.on_delete == "CASCADE"
    assert fk.on_update == "SET NULL"


def test_drop_table_applied_to_model():
    schema = parse_sql_text(
        "CREATE TABLE users (id INT PRIMARY KEY); DROP TABLE users;",
        dialect="mysql")
    assert schema.table("users") is None


def test_quoted_identifiers_with_spaces_and_keywords():
    schema = parse_sql_text(
        'CREATE TABLE "order details" ("select" INT PRIMARY KEY, '
        '"from" TEXT);', dialect="postgres")
    table = schema.table("order details")
    assert table is not None
    assert [c.name for c in table.columns] == ["select", "from"]
    assert table.primary_key == ["select"]


def test_view_definition_and_columns():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT, name VARCHAR(9));"
        "CREATE OR REPLACE VIEW v AS SELECT id, name AS label FROM t;",
        dialect="mysql")
    view = schema.views[0]
    assert view.name == "v"
    assert view.columns == ["id", "label"]
    assert "SELECT" in view.definition


# -- INSERT / comment safety ---------------------------------------------------

def test_insert_with_fake_create_table_not_parsed():
    schema = parse_sql_text(
        """
        CREATE TABLE users (id INT PRIMARY KEY, bio TEXT);
        INSERT INTO users VALUES (1, 'CREATE TABLE fake (id INT); '
                                     'DROP TABLE users;');
        """, dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]


def test_keywords_in_comments_not_parsed():
    schema = parse_sql_text(
        """
        -- CREATE TABLE fake (id INT); DROP TABLE users;
        /* ALTER TABLE users ADD COLUMN x INT; */
        CREATE TABLE users (id INT PRIMARY KEY);
        """, dialect="mysql")
    assert [t.name for t in schema.tables] == ["users"]
    assert [c.name for c in schema.table("users").columns] == ["id"]


# -- unsupported statements -----------------------------------------------------

def test_unsupported_statement_diagnostic():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY);"
        "CREATE TRIGGER trg BEFORE INSERT ON t FOR EACH ROW SET @x = 1;",
        dialect="mysql")
    assert [t.name for t in schema.tables] == ["t"]
    unsupported = [d for d in schema.diagnostics
                   if d.code == "unsupported-statement"]
    assert unsupported
    assert unsupported[0].severity == "warning"


def test_unparseable_statement_diagnostic_not_crash():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT); FROBNICATE THE WIDGET;", dialect="mysql")
    assert [t.name for t in schema.tables] == ["t"]
    assert any(d.code == "parse-error" for d in schema.diagnostics)


def test_create_table_as_select_diagnostic():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT); CREATE TABLE t2 AS SELECT * FROM t;",
        dialect="mysql")
    assert any(d.code == "create-table-as-select"
               for d in schema.diagnostics)
    assert schema.table("t2").columns == []


def test_duplicate_table_keeps_later_definition():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT);"
        "CREATE TABLE t (id INT, email VARCHAR(9));", dialect="mysql")
    assert len(schema.tables) == 1
    assert [c.name for c in schema.table("t").columns] == ["id", "email"]
    assert any(d.code == "duplicate-table" for d in schema.diagnostics)


# -- dialect detection -----------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("CREATE TABLE `t` (id INT AUTO_INCREMENT) ENGINE=InnoDB;", "mysql"),
    ("-- MySQL dump\nCREATE TABLE t (id INT);", "mysql"),
    ("CREATE TABLE t (id serial PRIMARY KEY);", "postgres"),
    ("COMMENT ON TABLE t IS 'x';", "postgres"),
    ("-- pg_dump\nCREATE TABLE t (id int);", "postgres"),
    ("CREATE TABLE t (id INTEGER PRIMARY KEY AUTOINCREMENT);", "sqlite"),
    ("CREATE TABLE t (id INT) WITHOUT ROWID;", "sqlite"),
    ("CREATE TABLE t (id INT);", "mysql"),  # documented default
])
def test_detect_dialect(text, expected):
    assert detect_dialect(text) == expected


def test_dialect_aliases_and_invalid_dialect():
    assert parse_sql_text("CREATE TABLE t (id INT);",
                          dialect="mariadb").dialect == "mysql"
    assert parse_sql_text("CREATE TABLE t (id INT);",
                          dialect="postgresql").dialect == "postgres"
    with pytest.raises(ValueError, match="unsupported dialect"):
        parse_sql_text("CREATE TABLE t (id INT);", dialect="oracle")


def test_parse_sql_file(fixtures_dir):
    schema = parse_sql_file(str(fixtures_dir / "postgres" / "basic.sql"))
    assert schema.dialect == "postgres"
    assert len(schema.tables) == 4


# -- migrations -------------------------------------------------------------------

def test_discover_migrations_order(fixtures_dir):
    names = discover_migrations(str(fixtures_dir / "migrations"))
    assert names == [
        "001_create_users.sql",
        "002_create_orders.sql",
        "003_add_order_status.sql",
        "004_unsupported.sql",
    ]


def test_parse_migration_directory(fixtures_dir):
    schema = parse_migration_directory(str(fixtures_dir / "migrations"))
    assert schema.dialect == "mysql"
    assert {t.name for t in schema.tables} == {"users", "orders"}
    orders = schema.table("orders")
    # 003 added the status column and its index.
    assert orders.column("status") is not None
    assert orders.column("status").default == "'pending'"
    assert any(i.name == "idx_orders_status_placed_at"
               for i in orders.indexes)
    assert orders.foreign_keys[0].ref_table == "users"
    # 004 (UPDATE + stored procedure) is not silently swallowed.
    codes = {d.code for d in schema.diagnostics}
    assert "incomplete-migration-history" in codes
    incomplete = next(d for d in schema.diagnostics
                      if d.code == "incomplete-migration-history")
    assert incomplete.severity == "warning"
    assert schema.table("fake") is None


def test_load_source_directory_is_migrations(fixtures_dir):
    schema = load_source(str(fixtures_dir / "migrations"))
    assert len(schema.tables) == 2
    assert any(d.code == "incomplete-migration-history"
               for d in schema.diagnostics)


def test_migration_directory_errors(tmp_path):
    with pytest.raises(NotADirectoryError):
        discover_migrations(str(tmp_path / "nope"))
    with pytest.raises(ValueError, match="no .sql migration files"):
        parse_migration_directory(str(tmp_path))
