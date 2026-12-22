# Data dictionary

## inventory_balances

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| warehouse_id | INTEGER | NO |  | PK, FK | _(missing)_ |
| product_id | INTEGER | NO |  | PK, FK | _(missing)_ |
| quantity_on_hand | INTEGER | NO | 0 |  | _(missing)_ |
| quantity_reserved | INTEGER | NO | 0 |  | _(missing)_ |
| updated_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |

## products

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | NO |  | PK | _(missing)_ |
| sku | TEXT | NO |  | UK | _(missing)_ |
| name | TEXT | NO |  |  | _(missing)_ |
| description | TEXT | YES |  |  | _(missing)_ |
| unit | TEXT | NO | 'pcs' |  | _(missing)_ |
| reorder_level | INTEGER | NO | 0 |  | _(missing)_ |
| unit_cost_cents | INTEGER | NO | 0 |  | _(missing)_ |
| is_active | INTEGER | NO | 1 |  | _(missing)_ |
| created_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |
| updated_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |

## purchase_order_items

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| purchase_order_id | INTEGER | NO |  | PK, FK | _(missing)_ |
| product_id | INTEGER | NO |  | PK, FK | _(missing)_ |
| quantity_ordered | INTEGER | NO |  |  | _(missing)_ |
| quantity_received | INTEGER | NO | 0 |  | _(missing)_ |
| unit_price_cents | INTEGER | NO |  |  | _(missing)_ |

## purchase_orders

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | NO |  | PK | _(missing)_ |
| po_number | TEXT | NO |  | UK | _(missing)_ |
| supplier_id | INTEGER | NO |  | FK | _(missing)_ |
| warehouse_id | INTEGER | NO |  | FK | _(missing)_ |
| status | TEXT | NO | 'draft' |  | _(missing)_ |
| ordered_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |
| expected_at | TEXT | YES |  |  | _(missing)_ |
| total_cents | INTEGER | NO | 0 |  | _(missing)_ |
| notes | TEXT | YES |  |  | _(missing)_ |

## stock_movements

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | NO |  | PK | _(missing)_ |
| product_id | INTEGER | NO |  | FK | _(missing)_ |
| warehouse_id | INTEGER | NO |  | FK | _(missing)_ |
| movement_type | TEXT | NO |  |  | _(missing)_ |
| quantity_delta | INTEGER | NO |  |  | _(missing)_ |
| reference_type | TEXT | YES |  |  | _(missing)_ |
| reference_id | INTEGER | YES |  |  | _(missing)_ |
| reason | TEXT | YES |  |  | _(missing)_ |
| created_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |

## suppliers

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | NO |  | PK | _(missing)_ |
| code | TEXT | NO |  | UK | _(missing)_ |
| name | TEXT | NO |  |  | _(missing)_ |
| contact_email | TEXT | YES |  | UK | _(missing)_ |
| phone | TEXT | YES |  |  | _(missing)_ |
| address | TEXT | YES |  |  | _(missing)_ |
| is_active | INTEGER | NO | 1 |  | _(missing)_ |
| created_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |

## warehouses

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | NO |  | PK | _(missing)_ |
| code | TEXT | NO |  | UK | _(missing)_ |
| name | TEXT | NO |  |  | _(missing)_ |
| address | TEXT | YES |  |  | _(missing)_ |
| city | TEXT | NO | 'Purwakarta' |  | _(missing)_ |
| is_active | INTEGER | NO | 1 |  | _(missing)_ |
| created_at | TEXT | NO | (DATETIME('now')) |  | _(missing)_ |

## Columns without descriptions

- `inventory_balances.warehouse_id`
- `inventory_balances.product_id`
- `inventory_balances.quantity_on_hand`
- `inventory_balances.quantity_reserved`
- `inventory_balances.updated_at`
- `products.id`
- `products.sku`
- `products.name`
- `products.description`
- `products.unit`
- `products.reorder_level`
- `products.unit_cost_cents`
- `products.is_active`
- `products.created_at`
- `products.updated_at`
- `purchase_order_items.purchase_order_id`
- `purchase_order_items.product_id`
- `purchase_order_items.quantity_ordered`
- `purchase_order_items.quantity_received`
- `purchase_order_items.unit_price_cents`
- `purchase_orders.id`
- `purchase_orders.po_number`
- `purchase_orders.supplier_id`
- `purchase_orders.warehouse_id`
- `purchase_orders.status`
- `purchase_orders.ordered_at`
- `purchase_orders.expected_at`
- `purchase_orders.total_cents`
- `purchase_orders.notes`
- `stock_movements.id`
- `stock_movements.product_id`
- `stock_movements.warehouse_id`
- `stock_movements.movement_type`
- `stock_movements.quantity_delta`
- `stock_movements.reference_type`
- `stock_movements.reference_id`
- `stock_movements.reason`
- `stock_movements.created_at`
- `suppliers.id`
- `suppliers.code`
- `suppliers.name`
- `suppliers.contact_email`
- `suppliers.phone`
- `suppliers.address`
- `suppliers.is_active`
- `suppliers.created_at`
- `warehouses.id`
- `warehouses.code`
- `warehouses.name`
- `warehouses.address`
- `warehouses.city`
- `warehouses.is_active`
- `warehouses.created_at`

Descriptions marked _(missing)_ have no database comment. This tool does not invent business descriptions; add comments in the schema or document them separately.
