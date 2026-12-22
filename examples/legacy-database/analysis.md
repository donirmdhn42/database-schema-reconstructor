# Schema analysis

- Dialect: mysql
- Tables: 11
- Views: 0
- Columns: 65
- Explicit relationships: 0
- Inferred relationships (unverified): 5
- Uncertain relationship candidates: 0

## Tables

| Table | Columns | Primary key | Foreign keys |
| --- | ---: | --- | ---: |
| audit_log | 9 | _(none)_ | 0 |
| Categories | 3 | cat_id | 0 |
| Customers | 6 | cust_id | 0 |
| order_details | 6 | _(none)_ | 0 |
| reviews_tbl | 7 | _(none)_ | 0 |
| settings | 4 | _(none)_ | 0 |
| tbl_orders | 8 | _(none)_ | 0 |
| tbl_payments | 6 | payment_id | 0 |
| tbl_products | 7 | _(none)_ | 0 |
| tbl_suppliers | 4 | supplier_id | 0 |
| tbl_users | 5 | _(none)_ | 0 |

## Explicit relationships

None declared.

## Inferred relationships (not declared; verify)

- `audit_log(customer_id)` -> `Customers(cust_id)` (one-to-many, confidence: high)
  - evidence: naming convention: customer_id matches customer_id
  - evidence: target Customers.cust_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column
- `reviews_tbl(customer_id)` -> `Customers(cust_id)` (one-to-many, confidence: high)
  - evidence: naming convention: customer_id matches customer_id
  - evidence: target Customers.cust_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column
- `tbl_orders(customer_id)` -> `Customers(cust_id)` (one-to-many, confidence: high)
  - evidence: naming convention: customer_id matches customer_id
  - evidence: target Customers.cust_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column
- `tbl_payments(customer_id)` -> `Customers(cust_id)` (one-to-many, confidence: high)
  - evidence: naming convention: customer_id matches customer_id
  - evidence: target Customers.cust_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column
- `tbl_products(category_id)` -> `Categories(cat_id)` (one-to-many, confidence: high)
  - evidence: naming convention: category_id matches category_id
  - evidence: target Categories.cat_id is a primary key or unique key
  - evidence: compatible types: INT / INT
  - evidence: no foreign key is declared for this column

## Quality findings

### Q001 [medium] audit_log

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] order_details

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] reviews_tbl

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] settings

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] tbl_orders

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] tbl_products

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q001 [medium] tbl_users

- Category: structure
- Evidence: no primary key declared
- Explanation: Rows cannot be identified uniquely; updates and replication become harder. Staging/analytics tables sometimes omit a primary key intentionally.
- Suggested action: Add a primary key, or document why the table intentionally has none.
- Confidence: high; human review: yes

### Q104 [low] audit_log.customer_id

- Category: relationships
- Evidence: naming convention: customer_id matches customer_id; target Customers.cust_id is a primary key or unique key; compatible types: INT / INT; no foreign key is declared for this column
- Explanation: The column looks like a foreign key to Customers.cust_id but no constraint declares it, so referential integrity is not enforced. This is an inference, not a fact.
- Suggested action: Verify the relationship, then consider adding a foreign key constraint.
- Confidence: medium; human review: yes

### Q104 [low] reviews_tbl.customer_id

- Category: relationships
- Evidence: naming convention: customer_id matches customer_id; target Customers.cust_id is a primary key or unique key; compatible types: INT / INT; no foreign key is declared for this column
- Explanation: The column looks like a foreign key to Customers.cust_id but no constraint declares it, so referential integrity is not enforced. This is an inference, not a fact.
- Suggested action: Verify the relationship, then consider adding a foreign key constraint.
- Confidence: medium; human review: yes

### Q104 [low] tbl_orders.customer_id

- Category: relationships
- Evidence: naming convention: customer_id matches customer_id; target Customers.cust_id is a primary key or unique key; compatible types: INT / INT; no foreign key is declared for this column
- Explanation: The column looks like a foreign key to Customers.cust_id but no constraint declares it, so referential integrity is not enforced. This is an inference, not a fact.
- Suggested action: Verify the relationship, then consider adding a foreign key constraint.
- Confidence: medium; human review: yes

### Q104 [low] tbl_payments.customer_id

- Category: relationships
- Evidence: naming convention: customer_id matches customer_id; target Customers.cust_id is a primary key or unique key; compatible types: INT / INT; no foreign key is declared for this column
- Explanation: The column looks like a foreign key to Customers.cust_id but no constraint declares it, so referential integrity is not enforced. This is an inference, not a fact.
- Suggested action: Verify the relationship, then consider adding a foreign key constraint.
- Confidence: medium; human review: yes

### Q104 [low] tbl_products.category_id

- Category: relationships
- Evidence: naming convention: category_id matches category_id; target Categories.cat_id is a primary key or unique key; compatible types: INT / INT; no foreign key is declared for this column
- Explanation: The column looks like a foreign key to Categories.cat_id but no constraint declares it, so referential integrity is not enforced. This is an inference, not a fact.
- Suggested action: Verify the relationship, then consider adding a foreign key constraint.
- Confidence: medium; human review: yes

### Q201 [low] audit_log

- Category: indexes
- Evidence: indexes idx_owner_id and idx_owner_id_2 cover the same columns (owner_id)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q201 [low] Customers

- Category: indexes
- Evidence: indexes idx_cust_name and idx_cust_name2 cover the same columns (cust_name)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q201 [low] tbl_orders

- Category: indexes
- Evidence: indexes idx_customer_id and idx_customer_id_2 cover the same columns (customer_id)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q201 [low] tbl_payments

- Category: indexes
- Evidence: indexes idx_order_id and idx_order_id_dup cover the same columns (order_id)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q201 [low] tbl_users

- Category: indexes
- Evidence: indexes idx_email and idx_email_dup cover the same columns (email)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q201 [low] tbl_users

- Category: indexes
- Evidence: indexes idx_user_id and idx_user_id_2 cover the same columns (user_id)
- Explanation: Duplicate indexes cost write time and storage without helping reads.
- Suggested action: Drop one of the duplicate indexes after checking query plans.
- Confidence: high; human review: yes

### Q301 [medium] owner_id

- Category: columns
- Evidence: same key column name with incompatible types: audit_log.owner_id (INT); order_details.owner_id (INT); reviews_tbl.owner_id (INT); tbl_orders.owner_id (INT); tbl_products.owner_id (INT); tbl_suppliers.owner_id (INT); settings.owner_id (VARCHAR(36))
- Explanation: Inconsistent key types usually mean one of the columns cannot actually reference the same entity.
- Suggested action: Align the types or rename the column that means something else.
- Confidence: high; human review: yes

### Q301 [medium] user_id

- Category: columns
- Evidence: same key column name with incompatible types: audit_log.user_id (INT); tbl_orders.user_id (INT); tbl_users.user_id (INT); Customers.user_id (VARCHAR(50)); reviews_tbl.user_id (VARCHAR(100)); settings.user_id (VARCHAR(36))
- Explanation: Inconsistent key types usually mean one of the columns cannot actually reference the same entity.
- Suggested action: Align the types or rename the column that means something else.
- Confidence: high; human review: yes

Inferred relationships and quality findings are analysis results with stated evidence, not schema facts. Explicit structure above comes directly from the source.
