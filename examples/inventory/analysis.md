# Schema analysis

- Dialect: sqlite
- Tables: 7
- Views: 1
- Columns: 53
- Explicit relationships: 8
- Inferred relationships (unverified): 0
- Uncertain relationship candidates: 0

## Tables

| Table | Columns | Primary key | Foreign keys |
| --- | ---: | --- | ---: |
| inventory_balances | 5 | warehouse_id, product_id | 2 |
| products | 10 | id | 0 |
| purchase_order_items | 5 | purchase_order_id, product_id | 2 |
| purchase_orders | 9 | id | 2 |
| stock_movements | 9 | id | 2 |
| suppliers | 8 | id | 0 |
| warehouses | 7 | id | 0 |

## Explicit relationships

- `inventory_balances(product_id)` -> `products(id)` (one-to-many)
- `inventory_balances(warehouse_id)` -> `warehouses(id)` (one-to-many)
- `purchase_order_items(product_id)` -> `products(id)` (one-to-many)
- `purchase_order_items(purchase_order_id)` -> `purchase_orders(id)` (one-to-many)
- `purchase_orders(supplier_id)` -> `suppliers(id)` (one-to-many)
- `purchase_orders(warehouse_id)` -> `warehouses(id)` (one-to-many)
- `stock_movements(product_id)` -> `products(id)` (one-to-many)
- `stock_movements(warehouse_id)` -> `warehouses(id)` (one-to-many)

## Quality findings

### Q202 [low] stock_movements

- Category: indexes
- Evidence: foreign key column warehouse_id is not the leading column of any index
- Explanation: Joins and cascading deletes on this foreign key may scan the table. Some engines (InnoDB) create such an index automatically.
- Suggested action: Consider an index starting with warehouse_id if the engine does not create one.
- Confidence: medium; human review: yes

Inferred relationships and quality findings are analysis results with stated evidence, not schema facts. Explicit structure above comes directly from the source.
