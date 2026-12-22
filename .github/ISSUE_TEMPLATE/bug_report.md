---
name: Bug report
about: Report incorrect reconstruction, output, or CLI behavior
title: "[Bug] "
labels: bug
assignees: ""
---

## What happened

Describe the incorrect behavior and what you expected instead.

## Reproduction

Exact command you ran:

```bash
schema-reconstructor inspect schema.sql --dialect mysql
```

Minimal SQL that reproduces the problem (synthetic only — remove real data,
credentials, and secrets; never attach a production dump):

```sql
CREATE TABLE example (
  id BIGINT PRIMARY KEY
);
```

## Actual output

Paste the output, including `--verbose` diagnostics if relevant.

## Environment

- Tool version (`schema-reconstructor --version`):
- Python version:
- Operating system:
- Input kind: SQL file / SQLite file / migration directory
- Dialect:
