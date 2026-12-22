# Output formats

All outputs render from one canonical schema model with stable ordering, so
formats cannot disagree with each other and generated files are safe to
commit and diff.

| Output | Command | Best for |
| --- | --- | --- |
| Summary text/JSON | `inspect [--format json]` | First look; counts; verifying other outputs |
| Mermaid ER (`.mmd`) | `erd` (default) | Diagrams that render in GitHub/GitLab/Markdown docs |
| DBML | `erd --format dbml` | dbdiagram.io / dbdocs.io workflows |
| JSON schema / graph | `erd --format json` | Tooling, agents, further processing; the canonical model |
| Data dictionary Markdown | `dictionary` (default) | Human documentation per table/column |
| Data dictionary CSV | `dictionary --format csv` | Spreadsheets, audits, filling in missing descriptions |
| Data dictionary JSON | `dictionary --format json` | Programmatic consumption |
| Analysis Markdown/JSON | `analyze [--format json]` | Relationships + quality findings for review or CI |
| Diff Markdown/JSON | `diff [--format json]` | Reviewing schema change; CI gating with `--strict` |
| Migrations text/Markdown/JSON | `migrations [--format ...]` | Resulting schema after replaying a migration directory |

## Choosing

- "Create an ERD" → Mermaid unless the user names DBML. For very large
  schemas, offer `--tables`/`--schema` subsets; a complete diagram of 100
  tables is unreadable.
- "Document this schema" → dictionary (Markdown) + ERD + analysis report.
- "What is wrong with this schema / find missing foreign keys" → `analyze
  --include-inferred`; explain findings per
  [quality-rules.md](quality-rules.md).
- "Compare these dumps / what changed" → `diff`; lead with destructive and
  potentially breaking changes. `--strict` exits 3 on destructive changes.
- Machine consumption → JSON variants. Prefer `erd --format json` for the
  full model and `analyze --format json` for findings.

## Conventions to preserve when quoting output

- Inferred relationships stay labelled unverified in every format and appear
  in diagrams/dictionaries only with `--include-inferred`.
- Missing column descriptions show as `_(missing)_` in the Markdown
  dictionary; do not invent descriptions to fill them. You may suggest
  descriptions separately, clearly marked as your suggestions.
- Quote counts from `inspect` rather than recounting objects yourself.
- Always report the exact output paths you wrote.
