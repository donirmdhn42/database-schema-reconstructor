"""Quality findings: structure, indexes, FK problems, type inconsistency."""

from __future__ import annotations

from collections import Counter

from schema_reconstructor.analyzers import analyze_quality
from schema_reconstructor.parsers import parse_sql_text


def findings(sql: str):
    return analyze_quality(parse_sql_text(sql, dialect="mysql"))


def by_id(sql: str, finding_id: str):
    return [f for f in findings(sql) if f.id == finding_id]


def test_missing_primary_key_finding():
    result = by_id("CREATE TABLE t (id INT, name VARCHAR(9));", "Q001")
    assert len(result) == 1
    finding = result[0]
    assert finding.severity == "medium"
    assert finding.category == "structure"
    assert finding.object == "t"
    assert "no primary key" in finding.evidence
    assert finding.human_review is True


def test_table_with_pk_has_no_missing_pk_finding():
    assert by_id("CREATE TABLE t (id INT PRIMARY KEY);", "Q001") == []


def test_duplicate_index_finding():
    result = by_id(
        "CREATE TABLE t (id INT PRIMARY KEY, email VARCHAR(9), "
        "KEY i1 (email), KEY i2 (email));", "Q201")
    assert len(result) == 1
    assert result[0].severity == "low"
    assert result[0].category == "indexes"
    assert result[0].object == "t"
    assert "i1" in result[0].evidence and "i2" in result[0].evidence


def test_distinct_indexes_no_duplicate_finding():
    assert by_id(
        "CREATE TABLE t (id INT PRIMARY KEY, email VARCHAR(9), "
        "name VARCHAR(9), KEY i1 (email), KEY i2 (name));", "Q201") == []


def test_fk_to_missing_table_finding():
    result = by_id(
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES ghost (id));", "Q101")
    assert len(result) == 1
    assert result[0].severity == "high"
    assert result[0].category == "relationships"
    assert "ghost" in result[0].evidence


def test_fk_to_missing_column_finding():
    result = by_id(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES users (nope));", "Q102")
    assert len(result) == 1
    assert result[0].severity == "high"
    assert "nope" in result[0].evidence


def test_fk_type_family_mismatch_finding():
    result = by_id(
        "CREATE TABLE users (id VARCHAR(50) PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES users (id));", "Q103")
    assert len(result) == 1
    assert result[0].severity == "medium"
    assert "INT" in result[0].evidence
    assert "VARCHAR(50)" in result[0].evidence


def test_missing_fk_candidate_finding():
    result = by_id(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT);", "Q104")
    assert len(result) == 1
    finding = result[0]
    assert finding.severity == "low"
    assert finding.category == "relationships"
    assert finding.object == "orders.user_id"
    assert "naming convention" in finding.evidence
    assert finding.confidence == "medium"
    assert finding.human_review is True


def test_declared_fk_has_no_missing_fk_candidate():
    assert by_id(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES users (id));", "Q104") == []


def test_type_inconsistency_finding():
    result = by_id(
        "CREATE TABLE a (user_id INT);"
        "CREATE TABLE b (user_id VARCHAR(50));", "Q301")
    assert len(result) == 1
    finding = result[0]
    assert finding.severity == "medium"
    assert finding.category == "columns"
    assert finding.object == "user_id"
    assert "a.user_id (INT)" in finding.evidence
    assert "b.user_id (VARCHAR(50))" in finding.evidence


def test_consistent_key_types_no_finding():
    assert by_id(
        "CREATE TABLE a (user_id INT); CREATE TABLE b (user_id BIGINT);",
        "Q301") == []


def test_unindexed_fk_column_finding():
    result = by_id(
        "CREATE TABLE users (id INT PRIMARY KEY);"
        "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, "
        "FOREIGN KEY (user_id) REFERENCES users (id));", "Q202")
    assert len(result) == 1
    assert "user_id" in result[0].evidence


def test_clean_schema_has_no_findings(load_example):
    assert analyze_quality(load_example("ecommerce")) == []


def test_legacy_fixture_findings(load_example):
    result = analyze_quality(load_example("legacy-database"))
    counts = Counter(f.id for f in result)
    assert counts == {"Q001": 7, "Q104": 5, "Q201": 6, "Q301": 2}
    # Every finding is fully populated for reporting.
    for finding in result:
        assert finding.severity in {"info", "low", "medium", "high"}
        assert finding.category
        assert finding.object
        assert finding.evidence
        assert finding.explanation
        assert finding.suggested_action
    # Deterministic ordering: by finding id, then object (case-insensitive).
    assert [(f.id, f.object) for f in result] == sorted(
        ((f.id, f.object) for f in result),
        key=lambda pair: (pair[0], pair[1].lower()))
