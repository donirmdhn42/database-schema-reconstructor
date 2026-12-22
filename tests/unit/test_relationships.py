"""Relationship reconstruction: explicit, junction, inferred, uncertain."""

from __future__ import annotations

from schema_reconstructor.analyzers import (
    all_relationships,
    explicit_relationships,
    inferred_relationships,
    junction_tables,
)
from schema_reconstructor.parsers import parse_sql_text


def parse(sql: str):
    return parse_sql_text(sql, dialect="mysql")


def test_explicit_one_to_many():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT NOT NULL, "
        "CONSTRAINT fk_orders_user FOREIGN KEY (user_id) "
        "REFERENCES users (id));")
    rels = explicit_relationships(schema)
    assert len(rels) == 1
    rel = rels[0]
    assert rel.classification == "explicit"
    assert rel.source_table == "orders"
    assert rel.source_columns == ["user_id"]
    assert rel.target_table == "users"
    assert rel.target_columns == ["id"]
    assert rel.cardinality == "one-to-many"
    assert rel.constraint_name == "fk_orders_user"
    assert rel.nullable is False
    assert rel.self_referencing is False
    assert rel.evidence  # declared-FK evidence is recorded


def test_explicit_one_to_one_when_fk_is_unique():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE profiles (user_id INT PRIMARY KEY, bio TEXT, "
        "FOREIGN KEY (user_id) REFERENCES users (id));")
    rel = explicit_relationships(schema)[0]
    assert rel.cardinality == "one-to-one"


def test_explicit_one_to_one_via_unique_constraint():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE profiles (id INT PRIMARY KEY, user_id INT, "
        "UNIQUE KEY uq_user (user_id), "
        "FOREIGN KEY (user_id) REFERENCES users (id));")
    rel = explicit_relationships(schema)[0]
    assert rel.cardinality == "one-to-one"


def test_self_referencing_relationship():
    schema = parse(
        "CREATE TABLE employees (id INT PRIMARY KEY, manager_id INT, "
        "CONSTRAINT fk_mgr FOREIGN KEY (manager_id) "
        "REFERENCES employees (id));")
    rel = explicit_relationships(schema)[0]
    assert rel.self_referencing is True
    assert rel.source_table == rel.target_table == "employees"
    assert rel.nullable is True


def test_composite_fk_relationship(fixtures_dir):
    from schema_reconstructor.parsers import load_source
    schema = load_source(str(fixtures_dir / "mysql" / "basic.sql"))
    rels = explicit_relationships(schema)
    composite = next(r for r in rels if len(r.source_columns) == 2)
    assert composite.source_table == "enrollments"
    assert composite.source_columns == ["department_id", "course_code"]
    assert composite.target_table == "course_offerings"
    assert composite.target_columns == ["department_id", "course_code"]


def test_junction_table_many_to_many():
    schema = parse(
        "CREATE TABLE students (id INT PRIMARY KEY);"
        "CREATE TABLE courses (id INT PRIMARY KEY);"
        "CREATE TABLE enrollments (student_id INT NOT NULL, "
        "course_id INT NOT NULL, PRIMARY KEY (student_id, course_id), "
        "FOREIGN KEY (student_id) REFERENCES students (id), "
        "FOREIGN KEY (course_id) REFERENCES courses (id));")
    junctions = junction_tables(schema)
    assert set(junctions) == {"enrollments"}
    rels = junctions["enrollments"]
    assert {r.target_table for r in rels} == {"students", "courses"}
    assert all(r.cardinality == "many-to-many" for r in rels)
    assert all("junction" in " ".join(r.evidence) for r in rels)


def test_non_junction_tables_not_detected(load_example):
    # University enrollments has a 4-column PK and 3 FKs: not a junction.
    university = load_example("university")
    assert junction_tables(university) == {}
    # Ecommerce has two pure junctions.
    ecommerce = load_example("ecommerce")
    assert set(junction_tables(ecommerce)) == {
        "order_items", "product_categories"}
    inventory = load_example("inventory")
    assert set(junction_tables(inventory)) == {
        "inventory_balances", "purchase_order_items"}


# -- inference ----------------------------------------------------------------

def test_inferred_relationship_with_evidence():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT);")
    rels = inferred_relationships(schema)
    assert len(rels) == 1
    rel = rels[0]
    assert rel.classification == "inferred"
    assert rel.source_table == "orders"
    assert rel.source_columns == ["user_id"]
    assert rel.target_table == "users"
    assert rel.target_columns == ["id"]
    assert rel.confidence == "high"
    evidence = " ".join(rel.evidence)
    assert "naming convention" in evidence
    assert "primary key" in evidence
    assert "compatible types" in evidence
    assert "no foreign key is declared" in evidence
    # Inference is analysis only: it is never written back as a constraint.
    assert schema.table("orders").foreign_keys == []


def test_inferred_plural_ies_singularization():
    schema = parse(
        "CREATE TABLE categories (id INT PRIMARY KEY);"
        "CREATE TABLE products (id INT PRIMARY KEY, category_id INT);")
    rels = inferred_relationships(schema)
    assert len(rels) == 1
    assert rels[0].classification == "inferred"
    assert rels[0].target_table == "categories"


def test_type_mismatch_candidate_is_uncertain_not_inferred():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id VARCHAR(50));")
    rels = inferred_relationships(schema)
    assert len(rels) == 1
    rel = rels[0]
    assert rel.classification == "uncertain"
    assert rel.confidence == "low"
    assert rel.cardinality == "unknown"
    assert any("type mismatch" in e for e in rel.evidence)


def test_name_only_without_target_table_yields_nothing():
    schema = parse(
        "CREATE TABLE orders (id INT PRIMARY KEY, ghost_id INT, "
        "owner_id INT);")
    assert inferred_relationships(schema) == []


def test_target_without_key_is_uncertain():
    schema = parse(
        "CREATE TABLE users (user_id INT, name VARCHAR(9));"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT);")
    rels = inferred_relationships(schema)
    assert len(rels) == 1
    assert rels[0].classification == "uncertain"
    assert any("no single-column primary key" in e
               for e in rels[0].evidence)


def test_column_already_in_explicit_fk_is_not_inferred():
    schema = parse(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES users (id));")
    assert inferred_relationships(schema) == []
    rels = all_relationships(schema, include_inferred=True)
    assert [r.classification for r in rels] == ["explicit"]


def test_legacy_fixture_inference(load_example):
    schema = load_example("legacy-database")
    assert explicit_relationships(schema) == []
    rels = inferred_relationships(schema)
    inferred = {(r.source_table, tuple(r.source_columns), r.target_table,
                 tuple(r.target_columns))
                for r in rels if r.classification == "inferred"}
    assert inferred == {
        ("audit_log", ("customer_id",), "Customers", ("cust_id",)),
        ("reviews_tbl", ("customer_id",), "Customers", ("cust_id",)),
        ("tbl_orders", ("customer_id",), "Customers", ("cust_id",)),
        ("tbl_payments", ("customer_id",), "Customers", ("cust_id",)),
        ("tbl_products", ("category_id",), "Categories", ("cat_id",)),
    }
    # Nothing weaker sneaks in as inferred, and every inferred rel
    # carries its evidence.
    assert all(r.evidence for r in rels)
    assert all(r.confidence == "high" for r in rels
               if r.classification == "inferred")


def test_all_relationships_include_inferred_flag(load_example):
    legacy = load_example("legacy-database")
    assert all_relationships(legacy, include_inferred=False) == []
    assert len(all_relationships(legacy, include_inferred=True)) == 5

    ecommerce = load_example("ecommerce")
    assert len(all_relationships(ecommerce, include_inferred=False)) == 12
    assert len(all_relationships(ecommerce, include_inferred=True)) == 12
    assert all(r.classification == "explicit"
               for r in all_relationships(ecommerce))

    university = load_example("university")
    assert len(explicit_relationships(university)) == 11
    assert inferred_relationships(university) == []
