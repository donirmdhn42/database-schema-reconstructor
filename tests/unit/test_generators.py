"""Generators: validation, escaping, determinism, filtering."""

from __future__ import annotations

import csv
import io
import json

import pytest

from schema_reconstructor.analyzers import all_relationships
from schema_reconstructor.generators.outputs import (
    dictionary_csv,
    dictionary_json,
    dictionary_markdown,
    filter_tables,
    to_dbml,
    to_graph_json,
    to_json,
    to_mermaid,
)
from schema_reconstructor.parsers import load_source, parse_sql_text
from schema_reconstructor.validators import (
    validate_csv,
    validate_dbml,
    validate_json,
    validate_mermaid,
)

EXAMPLES = ["ecommerce", "university", "inventory", "legacy-database"]


@pytest.mark.parametrize("name", EXAMPLES)
def test_generated_outputs_validate(load_example, name):
    schema = load_example(name)
    rels = all_relationships(schema, include_inferred=True)
    assert validate_mermaid(to_mermaid(schema, rels)) == []
    assert validate_dbml(to_dbml(schema, rels)) == []
    assert validate_json(to_json(schema, rels)) == []
    assert validate_json(to_graph_json(schema, rels)) == []
    assert validate_json(dictionary_json(schema)) == []
    assert validate_csv(dictionary_csv(schema)) == []


def test_mermaid_structure_and_cardinality(load_example):
    schema = load_example("ecommerce")
    text = to_mermaid(schema, all_relationships(schema))
    assert text.startswith("erDiagram\n")
    assert "    users {" in text
    assert "PK" in text and "FK" in text
    # NOT NULL FK: exactly-one to one-or-many.
    assert 'users ||--|{ orders : "fk_orders_user"' in text
    # Nullable self-reference: zero-or-many on the source side.
    assert 'categories ||--o{ categories : "fk_categories_parent"' in text


def test_mermaid_inferred_relationships_labelled(load_example):
    schema = load_example("legacy-database")
    text = to_mermaid(schema, all_relationships(schema,
                                                include_inferred=True))
    assert 'Customers ||--o{ tbl_orders : "inferred"' in text
    explicit_only = to_mermaid(
        schema, all_relationships(schema, include_inferred=False))
    assert "inferred" not in explicit_only
    assert "--" not in explicit_only  # no relationship lines at all


def test_dbml_refs_and_composite_comment(load_example):
    schema = load_example("university")
    text = to_dbml(schema, all_relationships(schema))
    assert 'Table "public.students" {' in text
    assert 'Ref: "public.students"."program_id" > ' \
           '"public.academic_programs"."id"' in text
    # Composite FKs cannot be a single DBML Ref; they become a comment.
    assert "// composite relationship public.enrollments" in text
    assert validate_dbml(text) == []


def test_json_and_graph_json_content(load_example):
    schema = load_example("ecommerce")
    rels = all_relationships(schema)
    payload = json.loads(to_json(schema, rels))
    assert payload["dialect"] == "mysql"
    assert len(payload["tables"]) == 9
    assert len(payload["relationships"]) == 12
    assert payload["views"][0]["name"] == "order_totals"

    graph = json.loads(to_graph_json(schema, rels))
    node_ids = {n["id"] for n in graph["nodes"]}
    assert "users" in node_ids and "order_totals" in node_ids
    assert len(graph["edges"]) == 12
    assert all(e["classification"] == "explicit" for e in graph["edges"])


def test_dictionary_markdown_missing_descriptions():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY COMMENT 'the id', "
        "note VARCHAR(9));", dialect="mysql")
    text = dictionary_markdown(schema)
    assert "## t" in text
    assert "| id | INT | NO |" in text
    assert "the id" in text
    assert "_(missing)_" in text
    assert "- `t.note`" in text
    assert "does not invent business descriptions" in text


def test_csv_escaping_comma_and_quote_in_comment():
    schema = parse_sql_text(
        "CREATE TABLE t (id INT PRIMARY KEY "
        "COMMENT 'a, b \"quoted\" ; semi', note VARCHAR(9));",
        dialect="mysql")
    text = dictionary_csv(schema)
    assert validate_csv(text) == []
    rows = list(csv.DictReader(io.StringIO(text)))
    assert rows[0]["description"] == 'a, b "quoted" ; semi'
    assert rows[0]["description_source"] == "database comment"
    assert rows[0]["key"] == "PK"
    assert rows[1]["description"] == ""
    assert rows[1]["description_source"] == "missing"


def test_dictionary_json_rows(load_example):
    schema = load_example("inventory")
    rows = json.loads(dictionary_json(schema))
    assert len(rows) == 53  # total columns across the 7 tables
    assert {r["table"] for r in rows} == {
        t.qualified_name for t in schema.tables}


# -- determinism ----------------------------------------------------------------

@pytest.mark.parametrize("name", EXAMPLES)
def test_generation_is_deterministic(load_example, name):
    schema = load_example(name)
    rels = all_relationships(schema, include_inferred=True)
    generators = [
        lambda: to_mermaid(schema, rels),
        lambda: to_dbml(schema, rels),
        lambda: to_json(schema, rels),
        lambda: to_graph_json(schema, rels),
        lambda: dictionary_markdown(schema),
        lambda: dictionary_csv(schema),
        lambda: dictionary_json(schema),
    ]
    for generate in generators:
        assert generate().encode() == generate().encode()


@pytest.mark.parametrize("name", EXAMPLES)
def test_parse_twice_identical_json(examples_dir, name):
    path = str(examples_dir / name / "schema.sql")
    first = load_source(path)
    second = load_source(path)
    assert to_json(first, all_relationships(first)) == \
        to_json(second, all_relationships(second))


# -- filtering --------------------------------------------------------------------

def test_filter_tables_by_name(load_example):
    schema = load_example("university")
    filtered = filter_tables(schema, tables=["students"])
    assert [t.qualified_name for t in filtered.tables] == ["public.students"]
    filtered = filter_tables(
        schema, tables=["public.students", "public.courses"])
    assert [t.qualified_name for t in filtered.tables] == [
        "public.courses", "public.students"]


def test_filter_tables_by_schema(load_example):
    schema = load_example("university")
    assert len(filter_tables(schema, schema_name="public").tables) == 9
    assert len(filter_tables(schema, schema_name="PUBLIC").tables) == 9
    assert filter_tables(schema, schema_name="nope").tables == []
    assert filter_tables(schema, tables=["students"],
                         schema_name="nope").tables == []


def test_filter_tables_noop_returns_same_schema(load_example):
    schema = load_example("ecommerce")
    assert filter_tables(schema) is schema
    filtered = filter_tables(schema, tables=["users", "orders"])
    assert {t.name for t in filtered.tables} == {"users", "orders"}
    # Filtering does not mutate the original schema.
    assert len(schema.tables) == 9


# -- validators reject malformed output -------------------------------------------

def test_validators_reject_malformed():
    assert validate_mermaid("not a diagram")
    assert validate_mermaid("erDiagram\n    users {\n")  # unbalanced
    assert validate_dbml('Table "t" {\n  "id" int\n')  # unbalanced
    assert validate_dbml("Ref: users.id > orders.user_id")  # unquoted
    assert validate_json("{not json")
    assert validate_csv("")
    assert validate_csv("a,b\n1\n")  # ragged row
