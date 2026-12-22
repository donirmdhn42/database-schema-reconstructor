# database-schema-reconstructor

Reconstruct, document, and validate a database schema from the static
artifacts you actually have — a SQL dump, DDL scripts, a migration directory,
or a SQLite file — without a live database and without executing any SQL.

It is for developers, students, and maintainers who inherit a database they
did not design: the original system may be gone, credentials may not exist,
and all that survives is a dump or a folder of migrations. The tool parses
those files deterministically and produces an entity-relationship diagram, a
data dictionary, a machine-readable schema model, a quality analysis, and
schema diffs. Declared structure is reported as fact; guessed relationships
are reported separately, with their evidence, and are never presented as
declared constraints.

```bash
git clone https://github.com/donirmdhn42/database-schema-reconstructor
cd database-schema-reconstructor
pip install .
schema-reconstructor inspect examples/ecommerce/schema.sql --dialect mysql
schema-reconstructor erd examples/ecommerce/schema.sql --dialect mysql --output erd.mmd
schema-reconstructor dictionary examples/ecommerce/schema.sql --dialect mysql --output dictionary.md
schema-reconstructor analyze examples/legacy-database/schema.sql --dialect mysql
```

Version 0.1.0. Python >= 3.10. The only runtime dependency is
[SQLGlot](https://github.com/tobymao/sqlglot) (MIT). The package is installed
from a clone with `pip install .`; it is not published on PyPI.

## Problem and purpose

Most schema documentation tools need a reachable database: a JDBC driver, a
connection string, credentials, sometimes a dev database to normalize
against. That fails exactly when documentation is most needed — a legacy
dump from a dead system, a handover with only migration files, a SQLite file
attached to a bug report, or a schema you are not allowed to connect to.

This project takes the opposite approach. Inputs are files. A deterministic
parser assembles `CREATE TABLE`, `ALTER TABLE`, and `CREATE INDEX`
statements into one canonical schema model, separates explicit foreign keys
from inferred candidate relationships, checks the result for structural
problems, and renders every output from that single model so the diagram,
dictionary, and JSON cannot drift apart. The same input always produces the
same output, which makes results diffable in version control and usable in
CI. An included [Agent Skill](skills/database-schema-reconstructor/SKILL.md)
teaches an AI agent to drive the CLI and explain its evidence instead of
guessing schema facts from raw SQL in context.

## Features

- **Offline reconstruction.** No database connection, no credentials, no
  network. SQL is parsed, never executed.
- **Dump-friendly parsing.** Statements are split in a streaming fashion and
  data statements (`INSERT` and friends) are skipped, so a dump full of rows
  is read for its DDL only.
- **Canonical schema model.** Tables, columns, types, nullability, defaults,
  comments, primary keys (including composite), unique and check
  constraints, indexes, foreign keys, and views, with schema-qualified and
  quoted identifiers preserved.
- **Explicit relationships.** One-to-one (via a unique foreign key),
  one-to-many, many-to-many junction tables, self-references, composite
  foreign keys, and nullable foreign keys.
- **Conservative inferred relationships.** Columns that look like undeclared
  foreign keys are reported with naming, type-compatibility, and
  target-key evidence, a qualitative confidence level, and an `uncertain`
  classification when evidence is weak or contradictory. Inferred
  relationships are never converted into foreign keys.
- **Quality analysis.** Findings with stable IDs (`Q001` missing primary
  key, `Q101` foreign key to a missing table, `Q103` foreign key type
  mismatch, `Q104` missing-foreign-key candidate, `Q105` foreign key cycle,
  `Q201` duplicate index, `Q202` unindexed foreign key, `Q301`
  inconsistent key types, and more), each with severity, category, evidence,
  suggested action, and a human-review flag.
- **Schema diff.** Compare two sources and classify each change as additive,
  potentially breaking, destructive, or unknown.
- **Migration directories.** Replay an ordered directory of SQL migrations
  into the resulting schema, with diagnostics for unsupported operations and
  a warning when the history looks incomplete.
- **Multiple outputs from one model.** Mermaid ER, DBML, JSON schema, JSON
  graph, data dictionary (Markdown/CSV/JSON), analysis report
  (Markdown/JSON), and diff report (Markdown/JSON).
- **Agent Skill included.** A spec-compliant `SKILL.md` plus references so
  an agent can run the deterministic engine and present evidence-backed
  findings.

## Supported inputs

| Input | Notes |
| --- | --- |
| SQL file (`.sql`) | DDL scripts and dumps. `CREATE`/`ALTER TABLE`, `CREATE INDEX`, composite PK/FK, unique/check constraints, defaults, comments, quoted identifiers, schema-qualified names, views. `INSERT` data in dumps is skipped. |
| SQLite database file | Opened read-only (`mode=ro`); the file is never modified. |
| Migration directory | `.sql` files applied in deterministic sorted order; unsupported operations produce diagnostics, and an incomplete history produces a warning. |

## Supported engines

| Engine | Dialect value | Input form |
| --- | --- | --- |
| MySQL | `mysql` | SQL file / migrations |
| MariaDB | `mariadb` | SQL file / migrations |
| PostgreSQL | `postgres` (alias `postgresql`) | SQL file / migrations |
| SQLite | `sqlite` | SQL file, migrations, or database file |

The dialect is auto-detected when `--dialect` is omitted; pass it explicitly
when you know it. See [docs/supported-databases.md](docs/supported-databases.md)
for the per-dialect construct matrix.

Not supported in 0.1.0: live MySQL/PostgreSQL introspection, ORM adapters
(Prisma, SQLAlchemy, Django, Drizzle), migration SQL generation, stored
procedure/trigger reconstruction (diagnostics only), and column
reconstruction for `CREATE TABLE AS SELECT`. See
[docs/limitations.md](docs/limitations.md).

## Installation

```bash
git clone https://github.com/donirmdhn42/database-schema-reconstructor
cd database-schema-reconstructor
pip install .
schema-reconstructor --version
```

For development, including tests and linting:

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## Quick start

Inspect a schema, generate a diagram and dictionary, analyze quality, and
compare two versions:

```bash
# Concise summary
schema-reconstructor inspect schema.sql --dialect mysql

# Mermaid ER diagram (also: --format dbml | json)
schema-reconstructor erd schema.sql --dialect mysql --output erd.mmd

# Data dictionary (also: --format csv | json)
schema-reconstructor dictionary schema.sql --dialect mysql --output dictionary.md

# Quality analysis, including inferred relationships
schema-reconstructor analyze schema.sql --dialect mysql --include-inferred

# Compare two dumps; exit 3 if destructive changes are found with --strict
schema-reconstructor diff old.sql new.sql --dialect mysql --strict

# Replay a migration directory
schema-reconstructor migrations ./migrations --dialect postgres

# Inspect a SQLite database file (read-only)
schema-reconstructor inspect app.db
```

## CLI usage

```
schema-reconstructor <command> [options] <input>
```

| Command | Purpose | Formats |
| --- | --- | --- |
| `inspect` | Concise schema summary | `text`, `json` |
| `analyze` | Full analysis report with quality findings | `markdown`, `json` |
| `erd` | Entity-relationship diagram / schema export | `mermaid`, `dbml`, `json` |
| `dictionary` | Data dictionary | `markdown`, `csv`, `json` |
| `diff` | Compare two schema sources (`old new`) | `markdown`, `json` |
| `migrations` | Analyze a SQL migration directory | `text`, `markdown`, `json` |

Common options: `--dialect`, `--format`, `--output`/`-o`, `--tables`
(comma-separated subset), `--schema`, `--include-inferred`, `--strict`,
`--verbose`, `--quiet`. Full details are in
[docs/cli-reference.md](docs/cli-reference.md).

Exit codes: `0` success, `1` runtime/IO error, `2` usage error, `3` strict
mode found warning/error diagnostics (for `diff`, destructive changes).

## Agent Skill installation

The repository ships an Agent Skill at
[`skills/database-schema-reconstructor/`](skills/database-schema-reconstructor/SKILL.md).
Copy or symlink that directory into your agent's skills directory, and make
sure the CLI is installed (`pip install .` from a clone) so the agent can run
`schema-reconstructor`. The skill covers the workflow (inspect files, detect
source and dialect, run the CLI, read diagnostics, validate outputs,
separate facts from inference), safety rules, and command examples, with
focused references under
[`skills/database-schema-reconstructor/references/`](skills/database-schema-reconstructor/references/).

## Example

Input: [`examples/ecommerce/schema.sql`](examples/ecommerce/schema.sql), a
MySQL dump (9 tables, 1 view) that includes `INSERT` data, which is skipped.

```sql
CREATE TABLE `users` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Surrogate primary key',
  `email` VARCHAR(255) NOT NULL COMMENT 'Unique login email address',
  `password_hash` VARCHAR(255) NOT NULL COMMENT 'Argon2id password hash',
  `first_name` VARCHAR(100) NOT NULL,
  `last_name` VARCHAR(100) NOT NULL,
  `phone` VARCHAR(32) DEFAULT NULL COMMENT 'E.164 phone number, optional',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1 = active, 0 = deactivated',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`),
  KEY `idx_users_last_name` (`last_name`),
  KEY `idx_users_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Registered customers and staff accounts';
```

Terminal output of `schema-reconstructor inspect examples/ecommerce/schema.sql --dialect mysql`:

```text
dialect: mysql
tables: 9
views: 1
columns: 73
explicit relationships: 12
inferred relationships: 0
  addresses (10 columns, pk: id, fk: 1)
  categories (7 columns, pk: id, fk: 1)
  order_items (5 columns, pk: order_id, product_id, fk: 2)
  orders (11 columns, pk: id, fk: 2)
  payments (9 columns, pk: id, fk: 1)
  product_categories (3 columns, pk: product_id, category_id, fk: 2)
  products (10 columns, pk: id, fk: 0)
  reviews (9 columns, pk: id, fk: 3)
  users (9 columns, pk: id, fk: 0)
```

Generated Mermaid ERD (trimmed from
[`examples/ecommerce/erd.mmd`](examples/ecommerce/erd.mmd)):

```mermaid
erDiagram
    addresses {
        BIGINT_UNSIGNED id PK
        BIGINT_UNSIGNED user_id FK "Owner of this address"
        VARCHAR_50 label "home, office, or other label"
        VARCHAR_255 street
        VARCHAR_100 city
        VARCHAR_100 province
        VARCHAR_20 postal_code
        CHAR_2 country_code "ISO 3166-1 alpha-2"
        TINYINT_1 is_default
        TIMESTAMP created_at
    }
    categories {
        BIGINT_UNSIGNED id PK
        BIGINT_UNSIGNED parent_id FK "Parent category; NULL for top-level"
        VARCHAR_100 name
        VARCHAR_120 slug UK
        TEXT description
        INT sort_order
        TIMESTAMP created_at
    }
    users ||--|{ addresses : "fk_addresses_user"
    categories ||--o{ categories : "fk_categories_parent"
    orders ||--|{ order_items : "fk_order_items_order"
    products ||--|{ order_items : "fk_order_items_product"
    addresses ||--o{ orders : "fk_orders_shipping_address"
    users ||--|{ orders : "fk_orders_user"
    orders ||--|{ payments : "fk_payments_order"
    categories ||--|{ product_categories : "fk_product_categories_category"
    products ||--|{ product_categories : "fk_product_categories_product"
    orders ||--o{ reviews : "fk_reviews_order"
    products ||--|{ reviews : "fk_reviews_product"
    users ||--|{ reviews : "fk_reviews_user"
```

Generated data dictionary (trimmed from
[`examples/ecommerce/dictionary.md`](examples/ecommerce/dictionary.md)):

```markdown
## addresses

Postal addresses belonging to users

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| user_id | BIGINT UNSIGNED | NO |  | FK | Owner of this address |
| label | VARCHAR(50) | NO | 'home' |  | home, office, or other label |
| street | VARCHAR(255) | NO |  |  | _(missing)_ |
| city | VARCHAR(100) | NO |  |  | _(missing)_ |
| province | VARCHAR(100) | YES |  |  | _(missing)_ |
| postal_code | VARCHAR(20) | NO |  |  | _(missing)_ |
| country_code | CHAR(2) | NO | 'ID' |  | ISO 3166-1 alpha-2 |
| is_default | TINYINT(1) | NO | 0 |  | _(missing)_ |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |
```

More examples, each with `schema.sql` plus generated `erd.mmd`,
`dictionary.md`, `analysis.md`, and `schema.json`:

| Example | Engine | Tables | Notes |
| --- | --- | ---: | --- |
| [`examples/ecommerce`](examples/ecommerce/) | MySQL | 9 | Clean schema, 12 explicit relationships |
| [`examples/university`](examples/university/) | PostgreSQL | 9 | PostgreSQL DDL |
| [`examples/inventory`](examples/inventory/) | SQLite | 7 | SQLite DDL |
| [`examples/legacy-database`](examples/legacy-database/) | MySQL | 11 | Imperfect legacy schema: 0 explicit FKs, 5 inferred relationships |

## Relationship inference

Declared foreign keys are facts and are always reported as explicit
relationships, with cardinality derived from uniqueness and nullability:
a unique foreign key is one-to-one, a junction table with two foreign keys
in its primary key is a many-to-many link, and self-references and composite
keys are handled directly.

Many real schemas, especially legacy ones, declare no foreign keys at all.
For those, the analyzer looks for columns that behave like foreign keys: the
name follows a referencing convention (for example `customer_id`), the type
is compatible with the target key, and the target column is a primary key or
unique key. Each candidate carries its evidence list and a qualitative
confidence level. When evidence is weak or contradictory, the candidate is
classified `uncertain` instead of inferred. Inferred relationships are
analysis results to verify, not schema facts: they are excluded unless
requested (`--include-inferred` where applicable), they are labelled
unverified in reports, and they are never rewritten into foreign key
constraints. In the legacy example, all 5 inferred relationships are
reported this way, alongside quality findings such as missing primary keys.

## Schema comparison

```bash
schema-reconstructor diff before.sql after.sql --dialect postgres
schema-reconstructor diff before.sql after.sql --format json --output diff.json
schema-reconstructor diff before.sql after.sql --strict   # exit 3 on destructive changes
```

Each change — added/dropped tables and columns, type and nullability
changes, key and index changes — is classified as **additive**,
**potentially breaking**, **destructive**, or **unknown**, so a reviewer can
see at a glance whether a new dump or migration range is safe to adopt. The
tool reports the diff; it does not generate migration SQL to apply it.

## Security

- SQL input is parsed statically and **never executed**.
- SQLite files are opened read-only (`mode=ro`).
- No network access, no credentials, no telemetry. Dumps stay on your
  machine; do not upload production dumps to third-party services to
  document them.
- Treat generated documentation as sensitive as the schema itself: table and
  column names, comments, and defaults can reveal system design. Redact
  credentials or secrets that appear in comments or defaults before sharing
  output.

See [SECURITY.md](SECURITY.md) for reporting issues.

## Limitations

Version 0.1.0 deliberately does not include: ORM adapters (Prisma,
SQLAlchemy, Django, Drizzle), live MySQL/PostgreSQL introspection, migration
SQL generation, stored procedure/trigger reconstruction (such constructs
produce diagnostics), or `CREATE TABLE AS SELECT` column reconstruction.
Inference is heuristic and conservative by design; it can miss real
relationships and can propose candidates that turn out to be wrong, which is
why every candidate carries evidence. Full list:
[docs/limitations.md](docs/limitations.md).

## Testing

```bash
pip install -e ".[dev]"
pytest
ruff check .
python -m build
```

Tests cover the parsers, relationship analysis, quality rules, diff, and CLI
against fixtures for MySQL, PostgreSQL, SQLite, migrations, and diffs.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports with a minimal SQL
reproduction are especially useful; please remove real data and credentials
from any dump you attach.

## Documentation

- [docs/architecture.md](docs/architecture.md) — how the engine is put together
- [docs/usage.md](docs/usage.md) — task-oriented usage guide
- [docs/cli-reference.md](docs/cli-reference.md) — commands, options, exit codes
- [docs/supported-databases.md](docs/supported-databases.md) — compatibility matrix
- [docs/limitations.md](docs/limitations.md) — what 0.1.0 does not do
- [docs/design-decisions.md](docs/design-decisions.md) — why it is built this way
- [docs/competitive-analysis.md](docs/competitive-analysis.md) — landscape and positioning

## License

MIT. Copyright (c) 2026 Doni Ramadhan. See [LICENSE](LICENSE).
