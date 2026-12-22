# Design decisions

Why the project is built the way it is. Each decision trades something away;
the trade is stated so future changes can revisit it deliberately.

## Deterministic engine, agent as orchestrator

Schema facts come from a deterministic parser and analyzer, never from an
LLM reading raw SQL. An LLM asked to "document this dump" produces output
that varies by model and run, silently drops objects when the dump exceeds
its context, and cannot distinguish a declared constraint from a plausible
guess. The Agent Skill therefore teaches the agent to run the CLI, read its
structured output and diagnostics, and explain the evidence. Same input,
same output — diffable in version control, testable with golden files,
auditable after the fact. The cost is that the engine only understands what
it was programmed to understand; unknown constructs become diagnostics
instead of fluent-sounding guesses. That is the right failure mode for
documentation people will trust.

## SQLGlot as the only runtime dependency

Writing a multi-dialect SQL parser from scratch would consume the project.
SQLGlot is a mature, MIT-licensed, dependency-free Python parser covering
the dialects we need (MySQL, MariaDB, PostgreSQL, SQLite) with a traversable
AST. Using it keeps the install to one auditable dependency and lets the
project's own code focus on schema assembly: merging `CREATE` and `ALTER`
statements, migration replay, relationships, quality, and outputs.

The known cost: SQLGlot is a forgiving parser and explicitly not a
validator. Invalid or exotic DDL may parse approximately. The design
response is diagnostics: constructs the model cannot represent are reported,
`--verbose` shows them, and `--strict` lets CI fail on them, rather than
silently trusting the AST.

## Offline and static only

No live database connections, no credentials, no network. This is the
project's reason to exist — the common hard case is a dump or migration
folder from a system that no longer runs — and it is also a security
property: SQL is never executed, SQLite files are opened read-only
(`mode=ro`), and sensitive dumps never leave the machine. The cost is real:
users with a live database must export DDL first, and the tool cannot
profile actual data. Tools that need the database already exist and do that
job well; see [competitive-analysis.md](competitive-analysis.md).

## Conservative inference, evidence always attached

Undeclared foreign keys are where legacy schemas hide their structure, and
also where a documentation tool can do the most damage by inventing
relationships. Inference therefore requires converging evidence — naming
convention, type compatibility, and a primary/unique-key target — and every
candidate carries its evidence list and a qualitative confidence. Weak or
contradictory evidence is classified `uncertain`, not rounded up to
inferred. Inferred relationships live in a separate class from explicit
ones in every output, are excluded unless requested, are labelled
unverified, and are never rewritten into foreign key constraints. We would
rather miss a real relationship than assert a false one: a missed candidate
costs a human a look at the schema; a false assertion costs trust in every
other line of the documentation.

## Provenance and diagnostics over silent completeness

A reconstruction from partial artifacts must say what it could not do.
Unsupported constructs (stored procedures, triggers, `CREATE TABLE AS
SELECT` columns), foreign keys pointing outside the analyzed sources, and
incomplete migration histories all produce diagnostics or findings instead
of being dropped quietly. Exit code 3 under `--strict` turns that honesty
into a CI gate. The cost is noisier output on messy inputs — which is
accurate, because the inputs are messy.

## One canonical model, many renderers

Mermaid, DBML, JSON, dictionary, analysis, and diff outputs are all rendered
from a single canonical schema model with stable ordering. Hand-maintained
diagrams drift; generated ones cannot drift from each other. Deterministic
ordering also makes generated files safe to commit: a diff in `erd.mmd`
means the schema changed, not that the tool felt different today.

## No migration generation

`diff` classifies changes as additive, potentially breaking, destructive, or
unknown, and stops there. Generating safe migration SQL requires knowing
the target engine's locking behavior, data volumes, and deployment
constraints — information a static artifact does not contain — and a wrong
generated migration is worse than none. Migration planning for schemas you
control is a solved problem elsewhere (Atlas, ORM tooling). This tool
replays migration history as input; it does not author migrations as
output.

## Small, honest scope for 0.1.0

ORM adapters, live introspection, and procedure/trigger reconstruction are
excluded from 0.1.0 and documented as such in
[limitations.md](limitations.md), rather than half-implemented. Each is a
large surface; shipping the SQL-artifact pipeline solidly first keeps the
canonical model honest. The examples include an intentionally imperfect
legacy schema alongside clean ones, because the imperfect case is the one
the tool is for.
