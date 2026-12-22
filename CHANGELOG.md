# Changelog

All notable changes to this project are documented here. The format is based
on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-23

First release. A deterministic, offline schema reconstruction toolkit plus an
Agent Skill that drives it. Installed from a clone with `pip install .`
(not published on PyPI). Python >= 3.10; the only runtime dependency is
SQLGlot (MIT).

### Added

- SQL file parsing for MySQL, MariaDB, PostgreSQL, and SQLite:
  `CREATE`/`ALTER TABLE`, `CREATE INDEX`, composite primary/foreign keys,
  unique and check constraints, defaults, comments, quoted identifiers,
  schema-qualified names, and views. Dump data statements (`INSERT`) are
  skipped with streaming statement splitting; SQL is never executed.
- SQLite database file inspection, opened read-only (`mode=ro`).
- SQL migration directory analysis with deterministic file ordering,
  diagnostics for unsupported operations, and an incomplete-history warning.
- Explicit relationship extraction: one-to-one via unique foreign keys,
  one-to-many, many-to-many junction detection, self-references, composite
  and nullable foreign keys.
- Conservative inferred relationships based on naming, type compatibility,
  and primary/unique key targets, each with an evidence list, qualitative
  confidence, and an `uncertain` classification when evidence is weak or
  contradictory. Inferred relationships are never converted to foreign keys.
- Quality analysis with stable finding IDs (for example `Q001` missing
  primary key, `Q101` foreign key to missing table, `Q103` foreign key type
  mismatch, `Q104` missing-foreign-key candidate, `Q105` foreign key cycle,
  `Q201` duplicate index, `Q202` unindexed foreign key, `Q301` inconsistent
  key types), including severity, category, evidence, suggested action, and
  human-review flag.
- Outputs: Mermaid ER, DBML, JSON schema, JSON graph, data dictionary
  (Markdown/CSV/JSON), analysis report (Markdown/JSON), and schema diff
  (Markdown/JSON) with additive / potentially breaking / destructive /
  unknown change classification.
- CLI commands `inspect`, `analyze`, `erd`, `dictionary`, `diff`, and
  `migrations`, with `--dialect`, `--format`, `--output`, `--tables`,
  `--schema`, `--include-inferred`, `--strict`, `--verbose`, and `--quiet`
  options and exit codes 0/1/2/3 (3 for strict-mode findings).
- Examples with generated output: `ecommerce` (MySQL, 9 tables),
  `university` (PostgreSQL, 9 tables), `inventory` (SQLite, 7 tables), and
  `legacy-database` (MySQL, 11 tables, 0 explicit foreign keys, 5 inferred
  relationships).
- Agent Skill at `skills/database-schema-reconstructor/` with workflow,
  safety rules, references, and example agent workflows.
- Documentation: architecture, usage, CLI reference, supported databases,
  limitations, design decisions, and competitive analysis.

### Not included in 0.1.0

- ORM adapters (Prisma, SQLAlchemy, Django, Drizzle).
- Live MySQL/PostgreSQL database introspection.
- Migration SQL generation.
- Stored procedure/trigger reconstruction (diagnostics only).
- `CREATE TABLE AS SELECT` column reconstruction.
