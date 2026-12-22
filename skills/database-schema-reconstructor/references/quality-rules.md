# Quality rules

`analyze` emits structural findings with stable IDs. Each finding has a
severity, category, evidence, explanation, suggested action, confidence,
and a human-review flag. Findings are observations, not verdicts: several
patterns are intentional in real schemas. Explain them that way, lead with
high severity, and never auto-fix anything.

| ID | Severity | Category | Meaning |
| --- | --- | --- | --- |
| `Q001` | medium | structure | Table has no primary key. Rows cannot be identified uniquely; staging/analytics tables sometimes omit one intentionally. |
| `Q002` | low | structure | Table has no reconstructed columns. Definition may be incomplete (for example `CREATE TABLE AS SELECT`) or a placeholder. |
| `Q003` | medium | structure | Same table name appears in multiple schemas. Legal, but easy to confuse; qualify references. |
| `Q101` | high | relationships | Foreign key references a table not in the reconstructed schema. It may live outside the analyzed sources, or the constraint is broken. |
| `Q102` | high | relationships | Foreign key references a column that does not exist on one side. |
| `Q103` | medium | relationships | Foreign key column type family differs from the referenced key type; can block index use and cause implicit conversions. |
| `Q104` | low | relationships | Missing-foreign-key candidate: an inferred relationship with no declared constraint, so referential integrity is not enforced. This is an inference, not a fact. |
| `Q105` | low | relationships | Foreign keys form a cycle. Complicates insert/delete order; sometimes intentional. |
| `Q201` | low | indexes | Duplicate indexes cover the same columns. Cost writes/storage without helping reads. |
| `Q202` | low | indexes | Foreign key column is not the leading column of any index. Joins/cascades may scan; some engines (InnoDB) create such an index automatically. |
| `Q301` | medium | columns | Same `*_id` column name with incompatible type families across tables; usually one cannot reference the same entity. |
| `Q302` | medium | columns | Primary key column is nullable. Primary key columns must be `NOT NULL`. |

## How to present findings

1. Group by severity, high first. Quote the evidence; do not paraphrase it
   into a stronger claim.
2. For `Q101`, first consider that the analyzed source may be partial — ask
   whether the referenced table lives in another dump or schema before
   calling the constraint broken.
3. For `Q104`, present the underlying inferred relationship with its
   evidence and confidence (see
   [relationship-analysis.md](relationship-analysis.md)).
4. Note the human-review flag: most findings need a human decision, because
   the pattern may be deliberate.
5. Do not generate fix SQL unless the user explicitly asks; migration SQL
   generation is outside 0.1.0 scope, and suggested actions in findings are
   guidance, not scripts.
