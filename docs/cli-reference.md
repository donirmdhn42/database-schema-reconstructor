# CLI reference

```
schema-reconstructor [--version] <command> [options] <input>
```

Static analysis only: SQL is never executed. Inputs are a SQL file, a SQLite
database file, or a migration directory, depending on the command.

## Commands

### `inspect`

Print a concise schema summary: dialect, table/view/column counts,
explicit and inferred relationship counts, and one line per table.

```bash
schema-reconstructor inspect schema.sql --dialect mysql
schema-reconstructor inspect app.db
schema-reconstructor inspect schema.sql --format json
```

Formats: `text` (default), `json`.

### `analyze`

Full analysis report: tables, explicit relationships, inferred
relationships (with `--include-inferred`), and quality findings with stable
IDs, severity, category, evidence, suggested action, and human-review flag.

```bash
schema-reconstructor analyze schema.sql --dialect postgres
schema-reconstructor analyze legacy.sql --dialect mysql --include-inferred
schema-reconstructor analyze schema.sql --format json --output analysis.json
```

Formats: `markdown` (default), `json`.

### `erd`

Generate an entity-relationship diagram or schema export.

```bash
schema-reconstructor erd schema.sql --dialect mysql --output erd.mmd
schema-reconstructor erd schema.sql --format dbml --output schema.dbml
schema-reconstructor erd schema.sql --format json --output schema.json
schema-reconstructor erd legacy.sql --include-inferred --output erd.mmd
```

Formats: `mermaid` (default), `dbml`, `json` (JSON schema/graph export).

### `dictionary`

Generate a data dictionary: per table, each column's type, nullability,
default, key role, and description from comments.

```bash
schema-reconstructor dictionary schema.sql --output dictionary.md
schema-reconstructor dictionary schema.sql --format csv --output dictionary.csv
schema-reconstructor dictionary schema.sql --format json --output dictionary.json
```

Formats: `markdown` (default), `csv`, `json`.

### `diff`

Compare two schema sources (`old` and `new`; each a SQL file, SQLite file,
or migration directory). Changes are classified additive, potentially
breaking, destructive, or unknown.

```bash
schema-reconstructor diff before.sql after.sql --dialect mysql
schema-reconstructor diff before.sql after.sql --format json --output diff.json
schema-reconstructor diff before.sql after.sql --strict
```

Formats: `markdown` (default), `json`. With `--strict`, exit code 3 when
destructive changes are found.

### `migrations`

Analyze a directory of `.sql` migration files, applied in deterministic
sorted order. Unsupported operations produce diagnostics; an incomplete
history produces a warning.

```bash
schema-reconstructor migrations ./migrations --dialect postgres
schema-reconstructor migrations ./migrations --format markdown --output schema.md
schema-reconstructor migrations ./migrations --format json --output schema.json
```

Formats: `text` (default), `markdown`, `json`.

## Common options

| Option | Applies to | Meaning |
| --- | --- | --- |
| `--dialect {mysql,mariadb,postgres,postgresql,sqlite}` | all | SQL dialect. Default: auto-detect. Pass explicitly when known. |
| `--format FORMAT` | all | Output format; allowed values depend on the command (see above). |
| `--output FILE`, `-o FILE` | all | Write output to this file instead of stdout. |
| `--tables TABLES` | `inspect`, `analyze`, `erd`, `dictionary` | Comma-separated table names to include. |
| `--schema SCHEMA` | `inspect`, `analyze`, `erd`, `dictionary` | Only include tables from this schema. |
| `--include-inferred` | `inspect`, `analyze`, `erd`, `dictionary`, `migrations` | Include inferred/uncertain relationships. They remain labelled unverified. |
| `--strict` | all | Exit 3 when warning/error diagnostics are present (`diff`: when destructive changes are found). |
| `--verbose` | all | Print diagnostics to stderr. |
| `--quiet` | all | Suppress informational stderr output. |
| `--version` | top level | Print the version and exit. |
| `-h`, `--help` | all | Show help and exit. |

## Exit codes

| Code | Meaning |
| ---: | --- |
| 0 | Success |
| 1 | Runtime or IO error (for example, input not found or unreadable) |
| 2 | Usage error (unknown command/option, invalid argument) |
| 3 | Strict mode: warning/error diagnostics present, or destructive changes in `diff` |

## Notes

- Output ordering is deterministic: the same input produces the same output,
  so generated files can be committed and diffed.
- Inferred relationships are never presented as declared foreign keys, in
  any format. Without `--include-inferred` they are excluded from diagrams
  and dictionaries.
- Diagnostics describe constructs the tool could not reconstruct (for
  example stored procedures or triggers). Run with `--verbose` to see them;
  a clean exit code does not mean every construct was understood — check
  diagnostics when completeness matters, or use `--strict` in CI.
