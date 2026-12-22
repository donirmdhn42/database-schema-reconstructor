---
name: Feature request
about: Suggest a construct, output, analysis, or workflow improvement
title: "[Feature] "
labels: enhancement
assignees: ""
---

## Problem

What schema artifact or workflow can you not handle today? Include the
engine/dialect and input kind (SQL file, SQLite file, migration directory).

## Proposed behavior

What should the tool produce? Example input SQL and expected output help a
lot (synthetic only — no real data or credentials).

## Alternatives considered

Workarounds you use now, or other tools that cover part of this.

## Scope check

Note: 0.1.0 deliberately excludes ORM adapters, live MySQL/PostgreSQL
introspection, migration SQL generation, and stored procedure/trigger
reconstruction (see `docs/limitations.md`). If your request touches those,
explain the use case so it can be weighed against the offline/static design.
