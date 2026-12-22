# Architecture

database-schema-reconstructor is a deterministic pipeline: static artifacts
in, one canonical schema model in the middle, every output rendered from
that model. There is no database connection and no LLM in the extraction
path; the Agent Skill orchestrates the CLI and explains its output, but the
engine decides every schema fact.

```
SQL file ────────┐
SQLite file ─────┼─> loaders/parsers ─> canonical schema model ─> analyzers ─> generators ─> outputs
Migration dir ───┘        │                    │                      │              │
                     diagnostics          provenance           relationships    Mermaid / DBML
                     (unsupported,        (source of each      quality rules    JSON / dictionary
                      incomplete           object)             diff             analysis / diff
                      history)                                                     reports
```

## Package layout

```
src/schema_reconstructor/
  cli.py               command-line interface (inspect/analyze/erd/dictionary/diff/migrations)
  models.py            canonical schema model (tables, columns, keys, indexes, views, findings)
  validators.py        model validation helpers
  parsers/
    loader.py          source detection and loading (SQL file, SQLite file, directory)
    splitter.py        streaming statement splitting for large dumps
    sql_parser.py      DDL parsing on top of SQLGlot, per-dialect handling
    sqlite_file.py     read-only SQLite introspection (mode=ro)
    migrations.py      ordered migration directory replay
  analyzers/
    relationships.py   explicit relationships + conservative inference
    quality.py         structural quality findings (Q001, Q101, ...)
    diff.py            schema comparison and change classification
  generators/
    outputs.py         Mermaid ER, DBML, JSON schema/graph, data dictionary
    report.py          analysis and diff reports (Markdown/JSON)
```

## Pipeline stages

### 1. Loading and statement splitting

The loader detects the source kind: a `.sql` file, a SQLite database file,
or a directory of migration files. SQL text is split into statements in a
streaming fashion so that large dumps do not need to be held as one parsed
tree, and data statements such as `INSERT` are skipped rather than parsed
for structure. SQL is treated as text throughout; nothing is executed.

Migration directories are processed in deterministic sorted filename order.
Each file's DDL is applied to the model in sequence, unsupported operations
produce diagnostics instead of failing the run, and a history that does not
look self-contained (for example, altering tables that were never created)
produces an incomplete-history warning.

SQLite files are opened read-only with `mode=ro` and read through SQLite's
own catalog pragmas; the file is never written to.

### 2. Parsing into the canonical model

DDL parsing uses SQLGlot as the dialect-aware SQL parser. On top of its AST,
the parser assembles `CREATE TABLE`, `ALTER TABLE`, and `CREATE INDEX`
statements into the canonical model: tables, columns (type, nullability,
default, comment), primary keys including composite keys, unique and check
constraints, indexes, foreign keys, and views. Quoted identifiers and
schema-qualified names are preserved. Constructs the model cannot represent
(stored procedures, triggers, `CREATE TABLE AS SELECT` column derivation)
become diagnostics, not silent guesses — SQLGlot is a forgiving parser, so
the reconstructor surfaces uncertainty instead of trusting every AST.

### 3. Analysis

Analyzers read the model and produce derived results, kept distinct from
declared facts:

- **Relationships.** Explicit foreign keys become relationships with
  cardinality from uniqueness and nullability (unique FK = one-to-one,
  junction table = many-to-many, self-reference and composite keys handled
  directly). Separately, conservative inference proposes candidate
  relationships for columns without a declared FK, using naming, type
  compatibility, and primary/unique-key targets. Every candidate carries an
  evidence list and a qualitative confidence; weak or contradictory evidence
  yields an `uncertain` classification. Inferred relationships are never
  merged into the declared schema.
- **Quality.** Structural checks emit findings with stable IDs (`Q001`,
  `Q101`, ...), severity, category, evidence, suggested action, and a
  human-review flag. Findings are observations, not verdicts: a table
  without a primary key may be intentional.
- **Diff.** Two models are compared object by object; each change is
  classified additive, potentially breaking, destructive, or unknown.

### 4. Generation

Generators render the model (plus analysis results where requested) into
Mermaid ER, DBML, JSON schema, JSON graph, data dictionary
(Markdown/CSV/JSON), analysis reports, and diff reports. Because all outputs
come from the same model with stable ordering, the same input produces the
same output byte for byte, which keeps generated documentation diffable in
version control.

## Diagnostics and exit codes

Parsing and analysis produce diagnostics for unsupported constructs,
incomplete migration history, and similar uncertainty. `--verbose` prints
them to stderr; `--strict` turns warning/error diagnostics into exit code 3
(for `diff`, destructive changes), which is the CI gating mechanism. Other
exit codes: 0 success, 1 runtime/IO error, 2 usage error.

## The Agent Skill

`skills/database-schema-reconstructor/` contains a `SKILL.md` that teaches
an agent the workflow — inspect the files, detect source and dialect, run
the CLI, read diagnostics, validate outputs, explain findings, and separate
facts from inference — plus focused references. The skill contains no schema
logic of its own; determinism comes from the engine, and the agent's job is
orchestration and explanation. See
[design-decisions.md](design-decisions.md) for the reasoning.
