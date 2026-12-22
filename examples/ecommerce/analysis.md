# Schema analysis

- Dialect: mysql
- Tables: 9
- Views: 1
- Columns: 73
- Explicit relationships: 12
- Inferred relationships (unverified): 0
- Uncertain relationship candidates: 0

## Tables

| Table | Columns | Primary key | Foreign keys |
| --- | ---: | --- | ---: |
| addresses | 10 | id | 1 |
| categories | 7 | id | 1 |
| order_items | 5 | order_id, product_id | 2 |
| orders | 11 | id | 2 |
| payments | 9 | id | 1 |
| product_categories | 3 | product_id, category_id | 2 |
| products | 10 | id | 0 |
| reviews | 9 | id | 3 |
| users | 9 | id | 0 |

## Explicit relationships

- `addresses(user_id)` -> `users(id)` (one-to-many)
- `categories(parent_id)` -> `categories(id)` (one-to-many)
- `order_items(order_id)` -> `orders(id)` (one-to-many)
- `order_items(product_id)` -> `products(id)` (one-to-many)
- `orders(shipping_address_id)` -> `addresses(id)` (one-to-many)
- `orders(user_id)` -> `users(id)` (one-to-many)
- `payments(order_id)` -> `orders(id)` (one-to-many)
- `product_categories(category_id)` -> `categories(id)` (one-to-many)
- `product_categories(product_id)` -> `products(id)` (one-to-many)
- `reviews(order_id)` -> `orders(id)` (one-to-many)
- `reviews(product_id)` -> `products(id)` (one-to-many)
- `reviews(user_id)` -> `users(id)` (one-to-many)

## Quality findings

No structural findings.

Inferred relationships and quality findings are analysis results with stated evidence, not schema facts. Explicit structure above comes directly from the source.
