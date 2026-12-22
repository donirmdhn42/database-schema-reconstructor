# Contributing

Thanks for your interest in database-schema-reconstructor. This document
covers how to set up a development environment, what kinds of changes are in
scope, and what a good pull request looks like.

## Development setup

Requires Python >= 3.10.

```bash
git clone https://github.com/donirmdhn42/database-schema-reconstructor
cd database-schema-reconstructor
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

The only runtime dependency is SQLGlot (MIT). Please do not add new runtime
dependencies without discussing it in an issue first; keeping the install
small and auditable is a design goal (see
[docs/design-decisions.md](docs/design-decisions.md)).

## Scope

In scope for contributions:

- Parser coverage for MySQL/MariaDB, PostgreSQL, and SQLite DDL constructs.
- Relationship analysis (explicit and inferred) and quality rules, with
  evidence-based, conservative behavior.
- Output generators (Mermaid, DBML, JSON, dictionary, reports, diff).
- CLI usability, diagnostics, and documentation.
- The Agent Skill under `skills/database-schema-reconstructor/`.

Out of scope unless discussed first (see
[docs/limitations.md](docs/limitations.md)): live database introspection,
ORM adapters, migration SQL generation, and anything that executes input
SQL. The tool is a static, offline analyzer; that boundary is deliberate.

## Reporting bugs

Use the bug report template. The most useful report contains:

- The exact command you ran and its output (including `--verbose`
  diagnostics if relevant).
- A minimal SQL reproduction: the smallest DDL snippet that shows the
  problem. **Remove real data, credentials, and secrets** — never attach a
  production dump.
- The dialect, Python version, and tool version
  (`schema-reconstructor --version`).

## Pull requests

- Keep changes focused: one fix or feature per pull request.
- Add or update tests for behavior changes. Parser changes should include a
  fixture under `tests/fixtures/` where practical.
- Run `pytest` and `ruff check .` before submitting.
- If you change CLI options, output formats, quality rule IDs, or supported
  constructs, update the matching documentation in the same pull request
  (`README.md`, `docs/`, and the skill references if agent-facing behavior
  changes).
- Quality rule IDs (`Q001`, `Q101`, ...) are stable identifiers. Do not
  renumber existing rules; add new IDs for new rules.
- Inferred relationships must stay clearly separated from explicit facts in
  every output. Do not add code that converts an inference into a declared
  constraint.
- Write commit messages that explain why, not only what.

## Agent Skill changes

The skill in `skills/database-schema-reconstructor/` must stay valid against
the Agent Skills specification: `name` matches the directory, is at most 64
characters, lowercase letters/numbers/hyphens only; `description` is at most
1024 characters; references are one level deep with relative paths. Validate
with:

```bash
python skills/database-schema-reconstructor/scripts/validate_skill.py
```

## License

By contributing, you agree that your contributions are licensed under the
MIT License (see [LICENSE](LICENSE)).
