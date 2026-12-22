# Limitations

What version 0.1.0 deliberately does not do, and where its results need
human judgement. These are stated plainly so nobody builds a workflow on a
capability that is not there.

## Not implemented in 0.1.0

- **ORM adapters.** Prisma, SQLAlchemy, Django, and Drizzle model files are
  not parsed. Input is SQL artifacts and SQLite files only. If your schema
  lives in an ORM, generate DDL from it (or dump the database schema) and
  feed that file to the tool.
- **Live database introspection.** There is no MySQL or PostgreSQL
  connection support, by design: the tool works offline on static artifacts
  and never needs credentials. Export schema-only DDL and analyze the file.
  SQLite files are the exception and are opened read-only.
- **Migration SQL generation.** The `diff` command reports and classifies
  changes; it does not produce `ALTER TABLE` scripts to apply them, and the
  `migrations` command replays existing migrations rather than writing new
  ones.
- **Stored procedures, functions, and triggers.** These are not
  reconstructed into the model. They produce diagnostics so you know they
  were present and skipped.
- **`CREATE TABLE AS SELECT` column reconstruction.** The resulting table is
  recognized, but its columns are not derived from the query. Quality
  finding `Q002` flags tables with no reconstructed columns.
- **PyPI publication.** Install from a clone with `pip install .`.

## Interpretation limits

- **Inference is heuristic.** Inferred relationships are based on naming,
  type compatibility, and key targets. The analyzer is conservative and
  labels weak or contradictory candidates `uncertain`, but it can still miss
  real relationships (unusual naming) and propose candidates that are wrong
  (a `customer_id` that is an external reference, not a foreign key). Always
  read the evidence list and verify before acting on an inference.
- **Quality findings are observations, not verdicts.** A missing primary
  key, an unindexed foreign key, or a foreign key cycle can be intentional.
  Findings carry severity, evidence, and a human-review flag for this
  reason.
- **Partial sources give partial schemas.** If a dump or migration directory
  is incomplete, the reconstruction is incomplete in the same way. A foreign
  key to a table outside the analyzed sources is reported (`Q101`), and an
  incomplete migration history produces a warning, but the tool cannot
  invent the missing objects.
- **Dialect auto-detection can be wrong** on small or ambiguous files. Pass
  `--dialect` explicitly when you know the engine.
- **Parser forgiveness.** SQLGlot is a forgiving parser, not a validator.
  Syntactically invalid or exotic DDL may parse into an approximate model;
  diagnostics surface known uncertainty, and `--strict` lets CI fail on it,
  but a clean run is not proof the input was valid SQL for the target
  engine.
- **Views are catalogued, not analyzed.** Views appear in the model and
  counts; their query bodies are not turned into lineage or column-level
  documentation in 0.1.0.
- **No data profiling.** Row data is skipped by design. The tool cannot tell
  you whether an inferred relationship actually holds in the data, whether a
  column contains nulls in practice, or what values an unconstrained status
  column takes.
- **Large diagrams get unreadable.** Mermaid ER output for very large
  schemas is complete but hard to read; use `--tables` or `--schema` to
  render one domain at a time.

## When another tool fits better

- You have a live database and want browsable HTML documentation:
  SchemaSpy or tbls.
- You control the schema and want migration planning/apply with drift
  detection: Atlas or your ORM's migration tooling.
- You are designing a new schema from requirements rather than
  reconstructing an existing one: a schema design tool or DBML editor.

See [competitive-analysis.md](competitive-analysis.md) for the detailed
comparison.
