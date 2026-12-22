# Supported databases

Version 0.1.0 reconstructs schemas from static artifacts for four engines.
There is no live database introspection for MySQL/PostgreSQL in this
release: export DDL (for example `mysqldump --no-data` or `pg_dump
--schema-only`) and feed the file to the tool. SQLite database files are
read directly, read-only.

| Engine | `--dialect` | SQL file | Migration directory | Database file |
| --- | --- | --- | --- | --- |
| MySQL | `mysql` | Yes | Yes | No |
| MariaDB | `mariadb` | Yes | Yes | No |
| PostgreSQL | `postgres` / `postgresql` | Yes | Yes | No |
| SQLite | `sqlite` | Yes | Yes | Yes (read-only, `mode=ro`) |

The dialect is auto-detected when `--dialect` is omitted. Auto-detection is
a convenience; pass the dialect explicitly when you know it, especially for
small files where detection has little to work with.

## Construct matrix

"Yes" means the construct is reconstructed into the canonical model.
"Diagnostics" means the construct is recognized as unsupported and reported
as a diagnostic (visible with `--verbose`, fatal with `--strict`) instead of
being silently dropped or guessed.

| Construct | MySQL | MariaDB | PostgreSQL | SQLite |
| --- | --- | --- | --- | --- |
| `CREATE TABLE` with column types, nullability, defaults | Yes | Yes | Yes | Yes |
| Table/column comments | Yes | Yes | Yes | Where present in DDL |
| Primary key, including composite | Yes | Yes | Yes | Yes |
| Foreign keys, including composite, self-referencing, nullable | Yes | Yes | Yes | Yes |
| Unique constraints / unique indexes | Yes | Yes | Yes | Yes |
| Check constraints | Yes | Yes | Yes | Yes |
| `CREATE INDEX` (including multi-column) | Yes | Yes | Yes | Yes |
| `ALTER TABLE` (add/drop/alter columns and constraints, as supported by the parser) | Yes | Yes | Yes | Yes |
| Quoted identifiers | Yes (backticks) | Yes (backticks) | Yes (double quotes) | Yes |
| Schema-qualified names | Yes | Yes | Yes | Limited (SQLite has no schemas; `main`/`temp` only) |
| Views | Yes | Yes | Yes | Yes |
| Dump data statements (`INSERT`, etc.) | Skipped | Skipped | Skipped | Skipped |
| Stored procedures / functions | Diagnostics | Diagnostics | Diagnostics | n/a |
| Triggers | Diagnostics | Diagnostics | Diagnostics | Diagnostics |
| `CREATE TABLE AS SELECT` column reconstruction | No (diagnostics) | No (diagnostics) | No (diagnostics) | No (diagnostics) |
| Live server introspection | No | No | No | File only, read-only |

Notes:

- Engine-specific column types are preserved as written (for example
  `BIGINT UNSIGNED`, `ENUM(...)`, `TINYINT(1)` in MySQL) and normalized only
  where outputs require it (for example Mermaid attribute types).
- Relationship inference and quality analysis run on the reconstructed
  model and therefore behave the same across dialects; type-compatibility
  checks use type families rather than exact type strings.
- Very large dumps are handled by streaming statement splitting and skipping
  data statements, so memory use tracks the DDL, not the data volume.
- Constructs not listed here may parse partially. When completeness matters,
  run with `--verbose` and read the diagnostics, or gate on `--strict`.

## Examples by engine

| Example | Engine | Tables |
| --- | --- | ---: |
| `examples/ecommerce` | MySQL | 9 |
| `examples/university` | PostgreSQL | 9 |
| `examples/inventory` | SQLite | 7 |
| `examples/legacy-database` | MySQL (imperfect, no declared FKs) | 11 |
