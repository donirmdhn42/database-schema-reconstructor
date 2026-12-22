# Usage guide

Task-oriented examples. For the full option list see
[cli-reference.md](cli-reference.md). All commands assume the package is
installed (`pip install .` from a clone) so `schema-reconstructor` is on
your PATH. SQL input is parsed statically and never executed.

## Document an inherited SQL dump

You have a dump (for example from phpMyAdmin or `mysqldump`) and no running
database. Data rows in the dump are skipped automatically.

```bash
schema-reconstructor inspect dump.sql --dialect mysql
schema-reconstructor erd dump.sql --dialect mysql --output erd.mmd
schema-reconstructor dictionary dump.sql --dialect mysql --output dictionary.md
schema-reconstructor analyze dump.sql --dialect mysql --output analysis.md
```

Commit `erd.mmd`, `dictionary.md`, and `analysis.md` next to the dump, or
regenerate them in CI and fail on unexpected changes. Output ordering is
stable, so diffs reflect real schema changes.

For a PostgreSQL dump use `--dialect postgres`; for SQLite DDL use
`--dialect sqlite`. Omit `--dialect` to auto-detect, but pass it explicitly
when you know it — detection is a convenience, not a guarantee.

## Inspect a SQLite database file

```bash
schema-reconstructor inspect app.db
schema-reconstructor erd app.db --format dbml --output schema.dbml
schema-reconstructor dictionary app.db --format csv --output dictionary.csv
```

The file is opened read-only (`mode=ro`) and is never modified.

## Understand a legacy schema with no foreign keys

When a schema declares few or no foreign keys, ask for inferred
relationships and read the evidence before trusting any of them:

```bash
schema-reconstructor analyze legacy.sql --dialect mysql --include-inferred
schema-reconstructor erd legacy.sql --dialect mysql --include-inferred --output erd.mmd
```

Inferred relationships are labelled unverified, carry an evidence list and a
qualitative confidence, and are classified `uncertain` when evidence is weak
or contradictory. They are candidates for human verification, not declared
constraints. The `examples/legacy-database` example (11 tables, 0 explicit
foreign keys, 5 inferred relationships) shows the expected output shape.

## Check schema quality

```bash
schema-reconstructor analyze schema.sql --dialect postgres
schema-reconstructor analyze schema.sql --dialect postgres --format json --output analysis.json
```

Findings have stable IDs (`Q001` missing primary key, `Q101` foreign key to
missing table, `Q103` foreign key type mismatch, `Q104`
missing-foreign-key candidate, `Q105` foreign key cycle, `Q201` duplicate
index, `Q202` unindexed foreign key, `Q301` inconsistent key types, and
more), each with severity, evidence, suggested action, and a human-review
flag. Findings are observations: a staging table without a primary key may
be intentional.

To gate CI on diagnostics:

```bash
schema-reconstructor analyze schema.sql --dialect postgres --strict
# exit code 3 when warning/error diagnostics are present
```

## Compare two schema versions

```bash
schema-reconstructor diff before.sql after.sql --dialect mysql
schema-reconstructor diff before.sql after.sql --format json --output diff.json
schema-reconstructor diff before.sql after.sql --strict
# exit code 3 when destructive changes are found
```

Changes are classified additive, potentially breaking, destructive, or
unknown. Sources can be SQL files, SQLite files, or migration directories.
The diff is a report only; the tool does not generate migration SQL.

## Replay a migration directory

```bash
schema-reconstructor migrations ./migrations --dialect postgres
schema-reconstructor migrations ./migrations --dialect postgres --format markdown --output schema.md
```

Files are applied in deterministic sorted order. Unsupported operations
produce diagnostics (use `--verbose` to see them), and a history that alters
objects it never created produces an incomplete-history warning — the
reconstructed schema then reflects only the files provided, which may not be
the full database.

## Focus on part of a large schema

```bash
# Only some tables
schema-reconstructor erd dump.sql --dialect mysql --tables users,orders,order_items

# Only one schema in a multi-schema dump
schema-reconstructor dictionary dump.sql --dialect postgres --schema public
```

## Get machine-readable output

```bash
schema-reconstructor inspect schema.sql --format json
schema-reconstructor erd schema.sql --format json --output schema.json
schema-reconstructor dictionary schema.sql --format json --output dictionary.json
schema-reconstructor analyze schema.sql --format json --output analysis.json
```

The JSON schema export is the canonical model; the JSON graph export
(`erd --format json`) is suited to graph tooling and agent consumption.

## Use it through an AI agent

Install the Agent Skill from `skills/database-schema-reconstructor/` into
your agent's skills directory and keep the CLI installed. Then ask in plain
language — "create an ERD from this SQL file", "find missing foreign keys",
"compare these two dumps" — and the agent will run the deterministic CLI,
read its diagnostics, and explain findings with facts separated from
inference. Example workflows are in
`skills/database-schema-reconstructor/examples/README.md`.
