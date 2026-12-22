"""Regression: example fixtures keep their known shape and generated files
stay byte-identical to fresh generation."""

from __future__ import annotations

import pytest

from schema_reconstructor.analyzers import (
    all_relationships,
    explicit_relationships,
    inferred_relationships,
)
from schema_reconstructor.generators.outputs import (
    dictionary_markdown,
    to_json,
    to_mermaid,
)
from schema_reconstructor.parsers import load_source

# name -> (dialect, tables, views, columns, tables_with_pk, explicit_fks,
#          inferred)
EXPECTED = {
    "ecommerce": ("mysql", 9, 1, 73, 9, 12, 0),
    "university": ("postgres", 9, 1, 63, 9, 11, 0),
    "inventory": ("sqlite", 7, 1, 53, 7, 8, 0),
    "legacy-database": ("mysql", 11, 0, 65, 4, 0, 5),
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_example_fixture_shape(examples_dir, name):
    dialect, tables, views, columns, with_pk, fks, inferred = EXPECTED[name]
    schema = load_source(str(examples_dir / name / "schema.sql"))
    assert schema.dialect == dialect
    assert len(schema.tables) == tables
    assert len(schema.views) == views
    assert sum(len(t.columns) for t in schema.tables) == columns
    assert sum(1 for t in schema.tables if t.primary_key) == with_pk
    assert sum(len(t.foreign_keys) for t in schema.tables) == fks
    assert len(explicit_relationships(schema)) == fks
    assert len([r for r in inferred_relationships(schema)
                if r.classification == "inferred"]) == inferred


def test_university_tables_are_public_qualified(load_example):
    schema = load_example("university")
    assert all(t.qualified_name.startswith("public.")
               for t in schema.tables)
    assert schema.table("students", "public") is not None


def test_legacy_tables_have_no_declared_fks(load_example):
    schema = load_example("legacy-database")
    assert all(t.foreign_keys == [] for t in schema.tables)
    # Inference must not write constraints back into the model.
    all_relationships(schema, include_inferred=True)
    assert all(t.foreign_keys == [] for t in schema.tables)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_generated_erd_matches_fresh_generation(examples_dir, name):
    schema = load_source(str(examples_dir / name / "schema.sql"))
    fresh = to_mermaid(schema, all_relationships(schema,
                                                 include_inferred=True))
    on_disk = (examples_dir / name / "erd.mmd").read_text(encoding="utf-8")
    assert fresh == on_disk


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_generated_dictionary_matches_fresh_generation(examples_dir, name):
    schema = load_source(str(examples_dir / name / "schema.sql"))
    fresh = dictionary_markdown(schema)
    on_disk = (examples_dir / name / "dictionary.md").read_text(
        encoding="utf-8")
    assert fresh == on_disk


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_generated_schema_json_matches_fresh_generation(examples_dir, name):
    path = examples_dir / name / "schema.sql"
    schema = load_source(str(path))
    fresh = to_json(schema, all_relationships(schema,
                                              include_inferred=True))
    on_disk = (examples_dir / name / "schema.json").read_text(
        encoding="utf-8")
    # schema.json embeds the source path as it was passed at generation
    # time; compare modulo that one field.
    import json
    fresh_payload = json.loads(fresh)
    disk_payload = json.loads(on_disk)
    fresh_payload.pop("source_files", None)
    disk_payload.pop("source_files", None)
    assert fresh_payload == disk_payload
