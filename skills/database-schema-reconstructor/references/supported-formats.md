# Supported formats

Version 0.1.0. Inputs are static artifacts; SQL is parsed, never executed,
and there is no live MySQL/PostgreSQL introspection.

## Inputs

| Input | How it is handled |
| --- | --- |
| SQL file (`.sql`) | DDL scripts and dumps. Streaming statement splitting; `INSERT` and other data statements are skipped. |
| SQLite database file (`.db`, `.sqlite`, ...) | Opened read-only (`mode=ro`); catalog read via pragmas. Never modified. |
| Migration directory | `.sql` files applied in deterministic sorted order; unsupported operations produce diagnostics; incomplete history produces a warning. |

## Dialects

`--dialect` accepts `mysql`, `mariadb`, `postgres`, `postgresql`, `sqlite`.
Omit it to auto-detect; pass it explicitly when known, especially for small
files. Detection hints: backticks/`ENGINE=InnoDB`/phpMyAdmin or mysqldump
headers suggest MySQL/MariaDB; double-quoted identifiers and schema
qualification such as `public.` suggest PostgreSQL.

## Reconstructed constructs

- `CREATE TABLE` with column types, nullability, defaults, and comments
- Primary keys, including composite; unique and check constraints
- Foreign keys, including composite, self-referencing, and nullable
- `CREATE INDEX`, including multi-column and unique indexes
- `ALTER TABLE` changes as supported by the parser (applied in order, which
  is what makes migration replay work)
- Quoted identifiers and schema-qualified names (SQLite: `main`/`temp` only)
- Views (catalogued in the model and counts; query bodies are not analyzed)

Engine-specific types are preserved as written (for example MySQL
`BIGINT UNSIGNED`, `ENUM(...)`, `TINYINT(1)`).

## Not reconstructed (diagnostics instead)

- Stored procedures and functions
- Triggers
- `CREATE TABLE AS SELECT` column derivation (table recognized, columns not
  derived; quality finding `Q002` flags column-less tables)

## Not supported at all in 0.1.0

- ORM model files: Prisma, SQLAlchemy, Django, Drizzle. Ask for generated
  DDL or a schema-only dump instead.
- Live database connections. Ask for `mysqldump --no-data` or
  `pg_dump --schema-only` output.
- Migration SQL generation. `diff` reports and classifies changes only.
- Data profiling. Row data is skipped by design.

When a request hits an unsupported case, say so plainly, produce what is
supported, and name the gap. Never improvise the missing reconstruction.
