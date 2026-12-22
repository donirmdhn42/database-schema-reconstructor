# Example agent workflows

End-to-end workflows an agent can follow with this skill. Each assumes the
CLI is installed (`pip install .` from a clone; verify with
`schema-reconstructor --version`). Replace paths and dialects with the
user's actual files. Always run `inspect` first, read diagnostics with
`--verbose` when completeness matters, and report exact output paths.

## 1. "Create an ERD from this SQL file"

User provides `dump.sql` with a phpMyAdmin header (MySQL).

```bash
schema-reconstructor inspect dump.sql --dialect mysql
schema-reconstructor erd dump.sql --dialect mysql --output erd.mmd
```

Report: dialect used and why, table/view counts from `inspect`, path of
`erd.mmd`, any diagnostics. If the schema is large, also offer per-domain
diagrams with `--tables`.

## 2. "Reconstruct and document this database schema"

User provides a PostgreSQL schema-only dump and wants documentation.

```bash
schema-reconstructor inspect schema.sql --dialect postgres
schema-reconstructor erd schema.sql --dialect postgres --output erd.mmd
schema-reconstructor dictionary schema.sql --dialect postgres --output dictionary.md
schema-reconstructor analyze schema.sql --dialect postgres --output analysis.md
schema-reconstructor erd schema.sql --dialect postgres --format json --output schema.json
```

Report: all four paths, headline counts, quality findings grouped by
severity, missing descriptions noted as missing (do not invent them).

## 3. "Inspect this SQLite database"

User provides `app.db`.

```bash
schema-reconstructor inspect app.db
schema-reconstructor dictionary app.db --output dictionary.md
schema-reconstructor erd app.db --output erd.mmd
```

The file is opened read-only (`mode=ro`). Report counts and paths; do not
open the database with any read-write tool.

## 4. "Find missing foreign keys" (legacy schema)

User provides a legacy MySQL dump with no declared foreign keys.

```bash
schema-reconstructor inspect legacy.sql --dialect mysql
schema-reconstructor analyze legacy.sql --dialect mysql --include-inferred --output analysis.md
schema-reconstructor erd legacy.sql --dialect mysql --include-inferred --output erd.mmd
```

Report: explicit relationship count (possibly 0), each inferred candidate
with its evidence and confidence, `uncertain` candidates labelled as such,
and related findings (`Q104` missing-FK candidates, `Q001` missing primary
keys). State clearly that inferred relationships are unverified and not
enforced. Do not generate `ADD FOREIGN KEY` SQL unless the user explicitly
asks after verification.

## 5. "Compare two SQL dumps"

User provides `before.sql` and `after.sql`.

```bash
schema-reconstructor diff before.sql after.sql --dialect mysql --output diff.md
schema-reconstructor diff before.sql after.sql --dialect mysql --format json --output diff.json
```

Report: changes grouped by classification, destructive and potentially
breaking first. Mention that `--strict` exits 3 on destructive changes if
they want a CI gate. The tool reports the diff; it does not generate
migration SQL.

## 6. "What does this migration folder produce?"

User provides `./migrations` with ordered `.sql` files.

```bash
schema-reconstructor migrations ./migrations --dialect postgres --verbose
schema-reconstructor migrations ./migrations --dialect postgres --format markdown --output schema.md
```

Report: resulting table/relationship counts, diagnostics for unsupported
operations, and any incomplete-history warning (files altering objects they
never create). If history is incomplete, ask whether a base dump or earlier
migrations exist instead of presenting the result as the full schema.

## 7. Unsupported request handling

User asks to document a Prisma schema, connect to a live PostgreSQL server,
or generate migration SQL from a diff. These are not supported in 0.1.0.
Say so plainly, then offer the supported path: generated DDL or a
schema-only dump (`pg_dump --schema-only`, `mysqldump --no-data`) analyzed
offline, and a classified diff report instead of migration scripts. Never
ask for database credentials and never execute the user's SQL.
