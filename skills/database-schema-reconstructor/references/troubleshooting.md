# Troubleshooting

## Exit codes

| Code | Meaning | What to do |
| ---: | --- | --- |
| 0 | Success | Validate outputs against `inspect` counts, then report. |
| 1 | Runtime/IO error | Check the path exists and is readable; report the error verbatim. |
| 2 | Usage error | Fix the command/options; check `schema-reconstructor <command> --help`. |
| 3 | `--strict`: warning/error diagnostics, or destructive diff changes | Not a crash. Read the diagnostics/diff and report what triggered it. |

## Common situations

**Zero tables found.** Likely causes: wrong dialect (pass `--dialect`
explicitly), the file contains only data (`INSERT`) with no DDL, the file
is an ORM model rather than SQL (unsupported in 0.1.0 — ask for generated
DDL), or the path points at the wrong file. Check file size and first lines
(headers such as phpMyAdmin/mysqldump/pg_dump identify the engine) without
loading a large dump into context.

**Counts look too low / objects missing.** Run with `--verbose` and read
diagnostics: stored procedures, triggers, and `CREATE TABLE AS SELECT`
columns are reported, not reconstructed. For migration directories, an
incomplete-history warning means files alter objects they never create —
the reconstruction reflects only the files provided; ask whether earlier
migrations or a base dump exist.

**Foreign key to a missing table (`Q101`).** The referenced table may live
outside the analyzed source (another dump, another schema). Confirm scope
with the user before calling the constraint broken.

**No inferred relationships on a legacy schema.** Inference is conservative:
it needs naming, type compatibility, and a primary/unique-key target.
Unusual naming (for example `cust_ref` with no matching key) yields no
candidate or an `uncertain` one. Report that honestly; do not invent
relationships to fill the gap. Check you passed `--include-inferred` where
the output requires it.

**Diagram unreadable.** The schema is large. Regenerate per domain with
`--tables a,b,c` or per schema with `--schema name`, and say which subset
each file covers.

**Dialect auto-detection seems wrong.** Pass `--dialect` explicitly
(`mysql`, `mariadb`, `postgres`, `sqlite`) and note in your report that you
did. Small files give detection little to work with.

**SQLite file will not open.** Confirm it is really a SQLite database (not
a SQL text file with a `.db` name, or vice versa). The CLI opens database
files read-only (`mode=ro`); if the file is a WAL-mode database, ensure the
`-wal`/`-shm` sidecars are present or checkpointed by the owner — do not
open it read-write yourself to "fix" it.

**CLI not found.** Install from a clone with `pip install .` (Python
>= 3.10) and verify `schema-reconstructor --version`. The package is not on
PyPI in 0.1.0. If you cannot install it, say so instead of hand-parsing.
