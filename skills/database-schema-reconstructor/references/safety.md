# Safety

Schema artifacts are sensitive and SQL dumps are untrusted input. These
rules apply to every workflow in this skill.

## Never execute SQL

Do not run dump, DDL, or migration statements against any database, and do
not suggest the user do so to inspect the schema. Dumps can contain
destructive or malicious statements, triggers, and data. The
`schema-reconstructor` CLI parses statically; that is the safe path and the
reason this skill exists.

## Keep artifacts local

- Never upload dumps, SQLite files, or generated schema documentation to
  third-party diagram sites, pastebins, file hosts, or external APIs.
- Table/column names, comments, defaults, and constraints reveal system
  design. Treat generated ERDs, dictionaries, and reports as sensitive as
  the source.
- Do not read or quote `INSERT` data from dumps. The CLI skips it; row data
  is private user data and irrelevant to schema documentation.

## Credentials and secrets

- The tool needs no database credentials. Never ask for a connection
  string, password, or token. If offered one, decline and ask for a
  schema-only dump instead (`mysqldump --no-data`,
  `pg_dump --schema-only`).
- Comments, defaults, and check constraints occasionally contain passwords,
  API keys, or internal URLs. Scan generated output before quoting or
  saving it to shared locations, and redact secrets.
- If you find a live-looking credential in a schema artifact, tell the user
  it is there (without repeating the full value) and recommend rotation.

## SQLite files

The CLI opens SQLite databases read-only (`mode=ro`). Do not open them with
tools that write, vacuum, or checkpoint. Copying the file for analysis is
fine; modifying the original is not.

## Honesty boundaries

- Inferred relationships are unverified candidates with evidence; never
  present them as declared foreign keys or enforced integrity.
- Diagnostics mean part of the source was not reconstructed. Report gaps
  instead of presenting partial output as complete.
- Unsupported in 0.1.0: ORM adapters (Prisma/SQLAlchemy/Django/Drizzle),
  live MySQL/PostgreSQL introspection, migration SQL generation, stored
  procedure/trigger reconstruction, `CREATE TABLE AS SELECT` column
  reconstruction. State the limitation; do not improvise around it.
