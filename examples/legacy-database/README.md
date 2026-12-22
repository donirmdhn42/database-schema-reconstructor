# Legacy Database Example — Intentional Defects

This fixture is intentionally imperfect. It exists to exercise inference,
linting, and reconstruction logic in `database-schema-reconstructor`.
All data and names are fictional. Do not use it as a schema template.

## Tables (11)

`tbl_users`, `Customers`, `tbl_products`, `Categories`, `tbl_orders`,
`order_details`, `tbl_payments`, `reviews_tbl`, `tbl_suppliers`,
`audit_log`, `settings`

## Intentional defects

### Missing primary keys
- `tbl_users` — no PK; `user_id` is nullable.
- `tbl_products` — no PK; `product_id` is nullable.
- `tbl_orders` — no PK; `order_id` is nullable.
- `order_details` — no PK; `id` is nullable and not unique.
- `reviews_tbl` — no PK; `review_id` is nullable.
- `audit_log` — no PK; `log_id` is nullable.
- `settings` — no PK; `setting_key` is nullable and not unique.

Tables that do have a PK for contrast: `Customers.cust_id`,
`Categories.cat_id`, `tbl_payments.payment_id`, `tbl_suppliers.supplier_id`.

### Missing foreign keys (inferable relationships)
No `FOREIGN KEY` is declared anywhere in this file. The following columns
have types compatible with their likely targets, so inference should be
able to propose them:

- `tbl_orders.customer_id` (INT) → likely `Customers.cust_id` (INT), despite the name mismatch.
- `tbl_orders.cust_id` (INT) → `Customers.cust_id` (INT). Note `tbl_orders` carries both `customer_id` and `cust_id`, so which one is authoritative is ambiguous.
- `tbl_orders.user_id` (INT) → `tbl_users.user_id` (INT).
- `order_details.order_id` (INT) → `tbl_orders.order_id` (INT).
- `order_details.product_id` (INT) → `tbl_products.product_id` (INT).
- `tbl_products.category_id` (INT) → `Categories.cat_id` (INT), name mismatch.
- `tbl_products.supplier_id` (INT) → `tbl_suppliers.supplier_id` (INT).
- `Categories.parent_cat` (INT) → self-reference to `Categories.cat_id` (INT), name mismatch.
- `tbl_payments.order_id` (INT) → `tbl_orders.order_id` (INT).
- `tbl_payments.customer_id` (INT) → likely `Customers.cust_id` (INT).
- `reviews_tbl.product_id` (INT) → `tbl_products.product_id` (INT).
- `reviews_tbl.customer_id` (INT) → likely `Customers.cust_id` (INT).
- `audit_log.user_id` / `cust_id` / `customer_id` / `product_id` / `order_id` (all INT) → corresponding `*_id` columns above.

### Inconsistent naming
- `tbl_` prefix on some tables only: `tbl_users`, `tbl_products`,
  `tbl_orders`, `tbl_payments`, `tbl_suppliers`; suffix in `reviews_tbl`;
  no prefix in `Customers`, `Categories`, `order_details`, `audit_log`,
  `settings`.
- Mixed case table names: `Customers`, `Categories` vs lowercase elsewhere.
- Same concept, different column names: `cust_id` vs `customer_id`,
  `cat_id` vs `category_id`, `parent_cat` vs a conventional `parent_id`,
  `prod_name` vs `product_id`, `pass` for password hash, `created` vs
  `created_at`, `qty` vs a conventional `quantity`.

### Inconsistent types for the same concept
- `user_id` is `INT` in `tbl_users`, `tbl_orders`, and `audit_log`, but
  `VARCHAR(50)` in `Customers`, `VARCHAR(100)` in `reviews_tbl`, and
  `VARCHAR(36)` in `settings`. Inference must not blindly link the VARCHAR
  variants to the INT target without a type-mismatch warning.
- `owner_id` is `INT` in `tbl_products`, `tbl_orders`, `order_details`,
  `reviews_tbl`, `tbl_suppliers`, and `audit_log`, but `VARCHAR(36)` in
  `settings`.
- Money as text: `tbl_orders.total VARCHAR(20)` and
  `order_details.price VARCHAR(20)` vs `tbl_products.price DECIMAL(10,2)`
  and `tbl_payments.amount DECIMAL(10,2)`.
- Dates as text: `tbl_users.created VARCHAR(30)`,
  `tbl_orders.order_date VARCHAR(50)`, `audit_log.created_at VARCHAR(50)`
  vs `tbl_payments.paid_at DATETIME`.

### Redundant / duplicate indexes
- `tbl_users`: `idx_user_id` and `idx_user_id_2` on the same column;
  `idx_email` and `idx_email_dup` on the same column.
- `Customers`: `idx_cust_name` and `idx_cust_name2` on the same column.
- `tbl_orders`: `idx_customer_id` and `idx_customer_id_2` on the same column.
- `tbl_payments`: `idx_order_id` and `idx_order_id_dup` on the same column.
- `audit_log`: `idx_owner_id` and `idx_owner_id_2` on the same column.

### Ambiguous relationship columns
- `owner_id` appears in `tbl_products`, `tbl_orders`, `order_details`,
  `reviews_tbl`, `tbl_suppliers`, `audit_log` (INT) and `settings`
  (VARCHAR(36)). There is no `owners` table, so it could plausibly refer
  to `tbl_users.user_id`, `Customers.cust_id`, or `tbl_suppliers.supplier_id`.
  Inference should report ambiguity rather than pick one silently.

### Nullable key columns
- Every would-be key listed under "Missing primary keys" is nullable.
- Relationship columns such as `tbl_orders.customer_id`,
  `order_details.order_id`, and `reviews_tbl.product_id` are all nullable
  with no `NOT NULL` constraint.

### Other defects
- No column or table comments anywhere.
- No unique constraints (e.g. `tbl_users.email`, `Customers.customer_email`,
  `settings.setting_key` are not unique).
- No check constraints (e.g. `reviews_tbl.rating`, stock/quantity columns).
- Mixed engines and charsets: MyISAM/latin1, InnoDB/utf8, and bare InnoDB.
- No defaults except implicit NULL; no AUTO_INCREMENT anywhere.
