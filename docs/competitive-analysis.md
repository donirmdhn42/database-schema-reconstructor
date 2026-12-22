# Competitive Analysis — database-schema-reconstructor

> Research date: 2026-12-23. Scope: deterministic DB schema reverse-engineering toolkit + Agent Skill + CLI (Python, MIT).
> Method: public web search and vendor/project pages only. No code or branding copied from any project below.
> Claims about competitors are summaries of their public positioning; re-verify versions/pricing before citing externally.

## Existing alternatives

| Tool | Category | Primary input | Live DB required? | Implicit / inferred relationships | Large dump handling | Migration history | License | Main limitation for our use case |
|---|---|---|---|---|---|---|---|---|
| SchemaSpy | Schema documentation / ER diagrams | Live DB via JDBC | Yes (JDBC + driver; Java runtime; Graphviz `dot` for diagrams) | Yes — implied relationships (name/type match to a PK), Rails naming conventions, orphan/anomaly pages | Not a dump parser; reads catalog metadata from a running DB (can use an empty replica) | No — documents current state only | LGPL-3.0 | Needs a reachable database + JDBC driver + Java; static HTML report, no public API / diffable canonical model |
| tbls | CI-friendly schema documentation | Live DB via connection URL (many engines) | Yes, primarily (also diffs against generated docs / another DB) | No headline inference feature found; documents declared FKs, lints conventions/coverage | Not a dump parser; connects and reads metadata | No — current state + doc diff/lint/coverage in CI | MIT | Live-DB-first; Go binary; output is docs (Markdown/DOT/PlantUML/Mermaid/JSON/YAML/Excel), not a provenance-tracked reconstruction from static artifacts |
| SQLGlot | SQL parser / transpiler / optimizer (library) | Static SQL text (30+ dialects) | No | No relationship inference; schema-aware column qualification / type inference / lineage if a schema is supplied | Parses SQL strings/ASTs; no dump-specific streaming, DML-skipping, or schema-assembly workflow | No — parses statements, does not replay/assemble migration history into a final schema | MIT | A building block, not a product: no canonical schema model, ER/docs output, quality analysis, or agent workflow out of the box; forgiving parser, explicitly not a validator |
| Atlas (Ariga) | Schema-as-code management & migrations | Desired state in HCL / SQL / ORM + target DB; `schema inspect` from DB URL | Usually yes for inspect/apply; dev-database used to normalize desired state; diff can compare file/migration-dir states | No — works from declared schema; no inferred-FK discovery positioning | Not aimed at huge static dumps; aimed at managed schemas + migration planning | Yes — core strength: declarative + versioned migration workflows, linting, drift detection | Open core: Community Edition Apache-2.0; standard binary under Atlas MSA, Pro features paid | Migration-management product, not offline reconstruction; several drivers/features (linting, views/triggers/functions, extra engines) gated outside Community Edition |
| DBML / dbdocs / dbdiagram.io | Schema-as-text design + docs/diagrams | DBML text; SQL import via CLI (`sql2dbml`); live DB via `db2dbml` | No for DBML/SQL-file path; optional for `db2dbml` | No — relationships are authored/imported `Ref:` lines, not inferred with evidence | SQL-file import exists, but positioned for design-size schemas, not multi-GB dump triage | No — design/documentation, explicitly not a migration tool; diagram drifts unless regenerated | DBML language/parser/CLI Apache-2.0; dbdiagram.io/dbdocs.io hosted SaaS (free + paid tiers) | Design-first: covers tables/columns/refs/indexes/enums; docs do not cover views/triggers/functions as a full schema copy; no provenance, inference, quality analysis, or diff of reconstructed states |
| Mermaid ER diagrams | Diagram-as-code rendering | Hand-authored `erDiagram` text in Markdown | No | No — relationship lines and `PK`/`FK`/`UK` markers are authored; Mermaid does not validate FK markers against relationship lines | No ingestion at all; large schemas render unreadably (guidance: split into 5–15 entity diagrams) | No | MIT (core library; hosted Mermaid Chart is commercial) | Output format only: no NOT NULL/defaults/indexes/cascade rules, no layout control, nothing connects the block to source artifacts — it drifts by hand |
| Existing database/SQL Agent Skills (e.g. `database-schema-designer`, `database-schema-design`, `sql-schema-designer`, `database-documentation`, `database-assistant`) | Prompt/instruction skills (SKILL.md) | Requirements text, or (for `database-documentation`) a live DB as ground truth cross-checked vs ORM/migrations/queries | Varies: design skills no; documentation skill yes (live DB is ground truth) | No deterministic inference engine; any inference is LLM judgement in-context | No — context-window bound; no streaming dump parser | Design skills generate migration scripts; none found that deterministically replay an existing migration history into a canonical model | Varies per skill (Apache-2.0 / MIT examples found) | Mostly schema *design from requirements* or live-DB documentation; instructions without a deterministic engine — results vary by model/run, no provenance/evidence model, no reproducible CLI |

### Notes per alternative

**SchemaSpy.** Mature Java tool: connects via JDBC (12+ database types out of the box, pluggable drivers), generates a browsable static HTML report with ER diagrams, table/column/constraint detail, statistics, and anomaly detection. Its implied-relationship detection (column name/type matching a primary key, plus Rails conventions) and orphan-table reporting are genuinely useful on legacy schemas — the closest existing analogue to our inferred-relationship feature. Costs: Java 17+ (current releases), a JDBC driver per engine, Graphviz for diagrams, and a live (or replica) database. Output is a report for humans, not a canonical machine-readable model with per-object provenance; no schema diff workflow.

**tbls.** Go CLI, MIT, CI-oriented: `tbls doc <db-url>` writes GitHub-flavored Markdown docs and can emit DOT, PlantUML, Mermaid, SVG/PNG/JPG, JSON, YAML, Excel. It can diff a database against generated docs or another database, lint configurable rules (e.g. required comments, column-count limits), and measure documentation coverage — strong CI story (Docker image, GitHub Action). Still live-DB-first: the input is a connection, not a pile of static artifacts (dump + migrations + partial DDL). No inferred-relationship or evidence/provenance model found in its public positioning.

**SQLGlot.** Pure-Python, no-dependency, MIT SQL parser/transpiler/optimizer across 30+ dialects, with AST traversal, schema-aware qualification/type inference, and lineage. This is the obvious *component* choice for a Python toolkit rather than a competitor product: it gives dialect parsing, but assembling DDL + ALTERs + migration sequences into one canonical schema, separating explicit vs inferred relationships, tracking provenance, scoring quality, diffing states, and emitting docs/diagrams/agent output is all work on top. Note its stated non-goal: it is a forgiving parser, not a SQL validator — a reconstructor must surface parse uncertainty instead of silently trusting the AST.

**Atlas (Ariga).** The strongest schema-management product in the set: declarative (Terraform-like) and versioned workflows, `schema inspect` (DB URL → HCL/JSON/SQL/ERD), `schema diff` between DB/HCL/SQL/ORM/migration-dir states, migration planning/linting/apply, 16 ORM loaders across 6 languages (incl. Prisma, Drizzle, Django, SQLAlchemy). Two gaps for our niche: (1) it manages a schema you control toward a desired state, typically with a target/dev database — not offline reconstruction from whatever static artifacts survive; (2) open-core licensing — Community Edition is Apache-2.0 but narrower (drivers and features such as linting/views/triggers/functions gated in the standard binary under the Atlas MSA / Pro). Also no inferred-relationship discovery: undeclared FKs stay invisible.

**DBML / dbdocs / dbdiagram.io.** DBML is a small, readable, Apache-2.0 schema-as-text language; the CLI converts DBML↔SQL (PostgreSQL/MySQL/SQL Server/Oracle out; plus Snowflake in) and can generate DBML from a live DB (`db2dbml`). dbdiagram.io renders/shares diagrams; dbdocs.io publishes documentation from the same DBML. Excellent design-and-share UX, and DBML is a credible *output* format for us. As reconstruction it stops at import: no multi-source merging, no inference with evidence, no provenance, no quality analysis, and coverage is tables/columns/refs/indexes/enums rather than a full schema (views/triggers/functions not covered in DBML docs).

**Mermaid ER diagrams.** Ubiquitous diagram-as-code: `erDiagram` blocks render natively on GitHub/GitLab and in most doc generators; crow's-foot cardinality, identifying vs non-identifying lines, `PK`/`FK`/`UK` attribute markers, free-text types. Pure presentation layer: no ingestion, no validation that FK markers match relationship lines, no place for nullability/defaults/indexes/cascade rules, automatic layout only, and unreadable beyond roughly a dozen-plus entities per diagram. For us it is an output target (with per-domain splitting for large schemas), not a competitor engine.

**Existing database/SQL Agent Skills.** The skills found cluster into (a) schema *design* from requirements — normalization, indexing, RLS, migration script generation (`database-schema-designer` Apache-2.0; `database-schema-design`, `sql-schema-designer`, `database-assistant` MIT examples) — and (b) live-DB-grounded documentation (`database-documentation`: introspects the live DB as ground truth, cross-validates ORM/migrations/types/seeds/queries, emits Mermaid ERDs, data dictionaries, `schema.json`). None found pairs a skill with a deterministic reconstruction engine over static artifacts: no streaming dump handling, no explicit-vs-inferred relationship separation with evidence, no source provenance, no reproducible diff. That absence — not a better prompt — is the opening. (Atlas also ships agent skills for its own CLI, reinforcing that agent-controlled schema workflows are a real direction; those skills drive Atlas's live/managed workflow, not offline reconstruction.)

## Strengths (of the existing landscape)

- **Live introspection is solved.** SchemaSpy, tbls, Atlas, and `db2dbml` all read a running database accurately across many engines; nobody needs another JDBC/metadata reader.
- **Migration management is solved.** Atlas's declarative + versioned workflows, linting, and drift detection set a high bar for teams that control their schema.
- **SQL parsing is solved as a library.** SQLGlot covers 30+ dialects in dependency-free Python with AST, optimizer, and lineage.
- **Schema-as-text and diagram-as-code are solved as formats.** DBML (design/docs) and Mermaid ERD (rendering everywhere) are credible, widely understood output targets.
- **CI documentation exists.** tbls diff/lint/coverage and Atlas CI checks show teams will gate on schema artifacts.
- **Agent skills for databases exist** — but as design guidance or live-DB documentation prompts, validating demand for agent-driven schema work.

## Gaps

1. **No live database, no product.** The common real-world case — "all we have is a dump / a migrations folder / partial DDL from a dead system, no credentials, no running DB" — is served only partially (DBML SQL import, SQLGlot parsing) and never end-to-end.
2. **Multi-source reality is unhandled.** Schemas in the wild are scattered across a base dump, ordered migration files, seed/DDL fragments, and docs. Existing tools take one authoritative input; none normalize and merge several static sources with conflict reporting.
3. **Inferred relationships lack an evidence model.** SchemaSpy detects implied relationships, but as report pages. Elsewhere undeclared FKs are simply absent, or an LLM guesses them. Nobody separates *explicit* (declared constraint) from *inferred* (naming/type/index evidence) with per-relationship evidence and confidence that downstream tools/agents can filter on.
4. **No source provenance.** Outputs don't answer "which file/statement/line did this table/column/constraint come from?" — essential when reconstructing from untrusted or partial artifacts and when an agent must justify a claim.
5. **Large dumps are an afterthought.** Multi-GB dumps are mostly `INSERT`/`COPY` data with DDL interleaved; tools positioned for design-size SQL or live metadata don't advertise streaming, data-skipping, bounded-memory ingestion.
6. **Migration history as input, not output.** Atlas/ORM tools *produce* migrations; replaying an existing, possibly messy migration sequence (CREATE + ALTER + DROP over time) into the final canonical state — and reporting what each step changed — is not a headline feature anywhere.
7. **Quality analysis is shallow or gated.** Anomaly pages (SchemaSpy), doc lint/coverage (tbls), and migration lint (Atlas, partly Pro) each cover a slice; none combine missing PKs/FKs/indexes, orphan tables, naming/type inconsistencies, and inference candidates into one deterministic report over a reconstructed model.
8. **Agent workflow without determinism.** Existing skills rely on in-context LLM reasoning: non-reproducible, context-bound, unauditable. There is no skill whose job is to *drive a deterministic engine* and present its evidence.

## Our differentiation

`database-schema-reconstructor` is a deterministic, offline-first reconstruction toolkit (Python, MIT) plus an Agent Skill that drives it:

- **Static reconstruction without a live DB.** Inputs are files: SQL dumps, DDL scripts, migration directories. No connection string, no credentials, no Java/JDBC, no dev database. Works on artifacts from systems that no longer run.
- **Multi-source normalization.** Multiple static sources are parsed (dialect-aware, e.g. via a SQL parser component) and merged into one canonical schema model, with conflicts and overrides reported rather than silently resolved.
- **Explicit vs inferred relationship separation with evidence.** Declared FK constraints and inferred candidate relationships are distinct classes in the model. Every inferred relationship carries its evidence (naming pattern, type match, index presence, etc.) and confidence, so humans and agents can accept, filter, or reject them — never presented as fact.
- **Source provenance.** Every table, column, constraint, index, and relationship traces back to its source file and statement, making the reconstruction auditable and every agent claim checkable.
- **Multiple output formats from one model.** Canonical JSON (machine-readable source of truth), Markdown data dictionary, Mermaid ER diagrams (split by domain for large schemas), DBML, and SQL DDL — generated, never hand-maintained, so they cannot drift from each other.
- **Quality analysis.** Deterministic checks over the reconstructed model: missing primary keys, unindexed FK/inferred-FK columns, orphan tables, naming and type inconsistencies, and inference candidates — reported with provenance, not prose.
- **Schema diff.** Diff two reconstructed states (e.g. before/after a migration range, or dump vs migrations) as a structured, deterministic change set.
- **Agent-controlled workflow.** The Agent Skill teaches an agent to run the CLI, read its structured output, and present evidence-backed findings — the agent orchestrates and explains; the engine decides. This keeps results reproducible regardless of model.
- **Deterministic results.** Same inputs → byte-identical canonical output (stable ordering, no LLM in the extraction path), suitable for CI gating, golden-file tests, and diffing reconstructions over time.
- **Large-dump handling by design.** Streaming ingestion that skips data statements (`INSERT`/`COPY`/etc.) and bounds memory, so dump size is not a context-window or RAM problem.

Positioning in one line: *SchemaSpy/tbls need the database; Atlas needs control of it; DBML/Mermaid need you to author the schema; design skills need requirements — we reconstruct the schema from the static artifacts you actually have, with evidence.*

## Features deliberately excluded from v0.1

- **ORM adapters (Prisma, SQLAlchemy, Django, Drizzle, etc.).** Atlas already covers ORM-as-desired-state well; ORM model parsing is a large, framework-specific surface. v0.1 input is SQL artifacts only. (Revisit once the canonical model and SQL pipeline are proven.)
- **Live DB introspection.** Deliberately out: it is the crowded, solved space (SchemaSpy/tbls/Atlas/`db2dbml`), it brings credentials/drivers/network surface, and it would blur the offline/static differentiation. Users with a live DB can dump DDL and feed us the file.
- Also out of v0.1 by the same logic (noted for clarity): applying migrations to a database, generating migration plans toward a desired state, hosted diagram editing/sharing, and LLM-based extraction of schema facts. The skill may use an LLM to *explain* engine output, never to *be* the extractor.

## Agent Skills spec summary

Source: https://agentskills.io/specification (fetched 2026-12-23; page updated 2026-08-04). A skill is a directory containing at minimum a `SKILL.md` file: YAML frontmatter followed by Markdown instructions (no format restrictions on the body; recommended: step-by-step instructions, input/output examples, edge cases). Optional directories: `scripts/` (executable code; self-contained or documented dependencies, helpful errors, graceful edge cases; Python/Bash/JS common), `references/` (on-demand documentation; keep files focused/small), `assets/` (templates, images, data files). Progressive disclosure: metadata (`name`+`description`, ~100 tokens) loaded at startup → full `SKILL.md` body on activation (<5000 tokens recommended; keep under 500 lines) → `scripts/`/`references/`/`assets/` only as needed. File references use relative paths from the skill root, one level deep from `SKILL.md`; avoid deeply nested reference chains. Validation via the `skills-ref` reference library.

Exact frontmatter constraints:

| Field | Required | Constraints |
|---|---|---|
| `name` | Yes | Max 64 characters. Lowercase letters, numbers, and hyphens only. Must not start or end with a hyphen. |
| `description` | Yes | Max 1024 characters. Non-empty. Describes what the skill does and when to use it. |
| `license` | No | License name or reference to a bundled license file. |
| `compatibility` | No | Max 500 characters. Indicates environment requirements (intended product, system packages, network access, etc.). |
| `metadata` | No | Arbitrary key-value mapping for additional metadata (a map from string keys to string values). |
| `allowed-tools` | No | Space-separated string of pre-approved tools the skill may use. (Experimental) |

Additional exact rules: `name` must be 1-64 characters, may only contain unicode lowercase alphanumeric characters (`a-z`, `0-9`) and hyphens (`-`), must not start or end with a hyphen, must not contain consecutive hyphens (`--`), and **must match the parent directory name** — so this skill lives in `database-schema-reconstructor/` with `name: database-schema-reconstructor` (29 chars, valid). `description` must be 1-1024 characters, describe both what the skill does and when to use it, and include specific keywords for task matching. `compatibility`, if provided, must be 1-500 characters and should only be included for specific environment requirements (most skills don't need it). `license` should be kept short (license name or bundled file name) — `license: MIT`. `metadata` is a string→string map; use reasonably unique keys. `allowed-tools` is a space-separated string and experimental (support varies) — do not depend on it.

## Sources

- Agent Skills specification: https://agentskills.io/specification
- SchemaSpy: https://schemaspy.readthedocs.io/en/v6.2.0/features.html · https://dev.co/databases/open-source/schemaspy
- tbls: https://github.com/k1LoW/tbls
- SQLGlot: https://dev.co/databases/open-source/sqlglot · https://stackscape.org/en/p/sqlglot/
- Atlas: https://github.com/ariga/atlas · https://cloudparts.dev/technologies/atlas/
- DBML/dbdiagram/dbdocs: https://codewithsql.com/sql-tools/dbdiagram-io · https://cloudparts.dev/technologies/dbdiagram/
- Mermaid ER diagrams: https://mermaid.js.org/syntax/entityRelationshipDiagram.html
- Existing skills: https://github.com/TerminalSkills/skills/blob/main/skills/database-schema-designer/SKILL.md · https://www.agskills.dev/a-tokyo/agent-skills/database-documentation · https://marketplace.agentscli.com/items/jayrha-agentskills-sql-schema-designer
