---
name: database-schema-reconstructor
description: Reconstruct and document database schemas from SQL dumps, DDL scripts, migration directories, and SQLite files without executing SQL or connecting to a live database. Use when asked to create an ERD from this SQL file, reconstruct this database schema, generate a data dictionary, compare two SQL dumps, inspect this SQLite database, find missing foreign keys, analyze schema quality, or document tables, columns, and relationships. Runs the deterministic schema-reconstructor CLI to produce Mermaid ER, DBML, JSON, data dictionary, analysis, and schema diff outputs, separating declared facts from inferred relationships with evidence.
license: MIT
---

# Database Schema Reconstructor

Reconstruct a database schema from static artifacts — a SQL dump, DDL
scripts, a migration directory, or a SQLite file — using the deterministic
`schema-reconstructor` CLI. Your job is to run the engine and explain its
evidence. Never derive schema facts by reading raw SQL yourself when the
CLI can parse it: engine output is reproducible and separates declared
structure from inference; your reading is neither.

## Prerequisites

- Python >= 3.10 and the CLI installed: from a clone of the project,
  `pip install .`, then verify with `schema-reconstructor --version`.
- If the CLI is not installed and you cannot install it, say so and stop.
  Do not fall back to hand-parsing a dump and presenting the result as
  equivalent.

## Workflow

1. **Inspect the files first.** List what the user actually gave you: file
   names, sizes, extensions. A `.sql` file is a dump/DDL script, a `.db` /
   `.sqlite` file is a SQLite database, a directory of `.sql` files is a
   migration history. Do not open large dumps into context; the CLI streams
   them and skips data statements.
2. **Detect source and dialect.** MySQL/MariaDB dumps usually contain
   backticks, `ENGINE=InnoDB`, or phpMyAdmin/mysqldump headers; PostgreSQL
   uses double-quoted identifiers and `public.` qualification; SQLite DDL is
   plainer. When the dialect is evident, pass `--dialect` explicitly
   (`mysql`, `mariadb`, `postgres`, `sqlite`). Otherwise let the CLI
   auto-detect and state that you did.
3. **Run `inspect` first.** Get table/view/column counts and explicit vs
   inferred relationship counts before generating anything:

   ```bash
   schema-reconstructor inspect schema.sql --dialect mysql
   schema-reconstructor inspect app.db
   ```

4. **Read diagnostics.** Re-run with `--verbose` when counts look wrong or
   completeness matters. Diagnostics name constructs that were not
   reconstructed (stored procedures, triggers, `CREATE TABLE AS SELECT`
   columns) and incomplete migration history. Report them; never present a
   partial reconstruction as complete.
5. **Generate the requested outputs** from the same source so they cannot
   disagree:

   ```bash
   schema-reconstructor erd schema.sql --dialect mysql --output erd.mmd
   schema-reconstructor erd schema.sql --format dbml --output schema.dbml
   schema-reconstructor erd schema.sql --format json --output schema.json
   schema-reconstructor dictionary schema.sql --output dictionary.md
   schema-reconstructor analyze schema.sql --include-inferred --output analysis.md
   schema-reconstructor diff before.sql after.sql --strict
   schema-reconstructor migrations ./migrations --dialect postgres
   ```

6. **Validate before reporting.** Confirm each output file exists, is
   non-empty, and its table/relationship counts match the `inspect` summary.
   If a command exits non-zero, report the exit code and error; exit 3 under
   `--strict` means diagnostics or destructive diff changes were found, not
   that the tool crashed.
7. **Explain findings with facts separated from inference.**
   - Explicit relationships and declared keys are facts from the source.
   - Inferred relationships are unverified candidates. Always present their
     evidence and confidence, keep `uncertain` candidates labelled
     uncertain, and never describe an inferred relationship as a foreign
     key or suggest it is enforced.
   - Quality findings (`Q001`, `Q101`, ...) are observations with severity
     and suggested actions, not verdicts; note that some are intentional
     (for example a staging table without a primary key).
   - Diff changes carry a classification (additive / potentially breaking /
     destructive / unknown); lead with destructive and potentially breaking
     changes.
8. **Communicate unsupported constructs.** If diagnostics mention stored
   procedures, triggers, `CREATE TABLE AS SELECT`, ORM model files, or a
   request needs live MySQL/PostgreSQL introspection or migration SQL
   generation, state plainly that 0.1.0 does not support it and what was
   produced instead. Do not improvise the missing part.
9. **Report output paths.** End with the exact paths written, the source and
   dialect used, headline counts, and any diagnostics or uncertainty the
   user must review.

## Safety rules

- **Never execute SQL** from a dump, migration, or user file, and never
  suggest piping it into a database to "see the schema". Static parsing is
  the whole point.
- **Never upload dumps** or generated schema documentation to third-party
  services (diagram sites, pastebins, external APIs). Schema structure is
  sensitive.
- **SQLite files are read-only.** The CLI opens them with `mode=ro`; do not
  open them with tools that might write, checkpoint, or vacuum.
- **Redact credentials.** Comments, defaults, and check constraints can
  contain passwords, tokens, or internal URLs. Check generated output before
  quoting it, and redact secrets in anything you show or save.
- **Do not ask for database credentials.** The tool needs none. If the user
  offers a connection string, ask for a schema-only dump instead
  (`mysqldump --no-data`, `pg_dump --schema-only`).
- Treat `INSERT` data in dumps as private user data: it is skipped by the
  CLI; do not read or quote it.

## Command reference (summary)

| Command | Use | Formats |
| --- | --- | --- |
| `inspect` | Summary counts and per-table lines | `text`, `json` |
| `analyze` | Relationships + quality findings | `markdown`, `json` |
| `erd` | Diagram / schema export | `mermaid`, `dbml`, `json` |
| `dictionary` | Data dictionary | `markdown`, `csv`, `json` |
| `diff` | Compare two sources | `markdown`, `json` |
| `migrations` | Replay a migration directory | `text`, `markdown`, `json` |

Common options: `--dialect`, `--format`, `--output`/`-o`, `--tables a,b,c`,
`--schema name`, `--include-inferred`, `--strict`, `--verbose`, `--quiet`.
Exit codes: 0 success, 1 runtime/IO error, 2 usage error, 3 strict-mode
diagnostics (or destructive diff changes).

## References

Load only what the task needs:

- [Supported formats](references/supported-formats.md) — inputs, dialects, constructs.
- [Relationship analysis](references/relationship-analysis.md) — explicit vs inferred, evidence, confidence.
- [Quality rules](references/quality-rules.md) — finding IDs and how to explain them.
- [Output formats](references/output-formats.md) — choosing Mermaid/DBML/JSON/dictionary/report.
- [Troubleshooting](references/troubleshooting.md) — wrong dialect, empty output, diagnostics, exit codes.
- [Safety](references/safety.md) — handling dumps, credentials, and sensitive schemas.
- [Example workflows](examples/README.md) — end-to-end agent workflows with commands.
