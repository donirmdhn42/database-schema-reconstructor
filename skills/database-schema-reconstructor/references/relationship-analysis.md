# Relationship analysis

Two classes of relationships exist in every output. Keeping them separate
is the most important reporting rule in this skill.

## Explicit relationships (facts)

Derived from declared foreign key constraints. Cardinality comes from
uniqueness and nullability:

- Foreign key columns covered by a unique constraint: **one-to-one**.
- Otherwise: **one-to-many** (many side may be optional when the FK is
  nullable, shown as `||--o{` in Mermaid).
- A junction table whose primary key is two foreign keys: a **many-to-many**
  link between the referenced tables.
- **Self-references** (for example `categories.parent_id -> categories.id`)
  and **composite** foreign keys are handled directly.

Explicit relationships may be stated as facts about the source schema.

## Inferred relationships (unverified candidates)

For columns with no declared foreign key, the analyzer looks for converging
evidence:

- **Naming:** the column name follows a referencing convention (for example
  `customer_id` pointing at a customers/customers-like table key).
- **Type compatibility:** the column type family is compatible with the
  target key type.
- **Key target:** the target column is a primary key or unique key.
- **Absence of a declaration:** no foreign key already covers the column.

Each candidate carries its evidence list and a qualitative confidence
(for example `high`). When evidence is weak or contradictory — ambiguous
target, type mismatch, competing candidates — the candidate is classified
**uncertain** instead of inferred.

Rules when reporting:

- Always label inferred/uncertain relationships as unverified and show the
  evidence. Never call them foreign keys; nothing enforces them.
- They appear in diagrams/dictionaries only with `--include-inferred`, and
  stay labelled there too.
- They are never converted into foreign key constraints by the tool, and
  you must not generate `ALTER TABLE ... ADD FOREIGN KEY` statements from
  them without explicit user instruction and verification. Migration SQL
  generation is out of scope for 0.1.0.
- Expect misses (unusual naming) and false candidates (external references
  that look like keys). Say so when presenting results, especially for
  legacy schemas with zero declared FKs.

## Example shape

From a legacy MySQL schema with 11 tables and 0 explicit foreign keys, the
analyzer reports 5 inferred relationships, each like:

```text
- `tbl_orders(customer_id)` -> `Customers(cust_id)` (one-to-many, confidence: high)
  - evidence: naming convention: customer_id matches customer_id
  - evidence: target Customers.cust_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column
```

Present it exactly that way: candidate, evidence, confidence, and a clear
"verify before relying on this" note.
