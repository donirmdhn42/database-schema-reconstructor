# Data dictionary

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

## categories

Product categories; self-referencing tree

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| parent_id | BIGINT UNSIGNED | YES |  | FK | Parent category; NULL for top-level |
| name | VARCHAR(100) | NO |  |  | _(missing)_ |
| slug | VARCHAR(120) | NO |  | UK | _(missing)_ |
| description | TEXT | YES |  |  | _(missing)_ |
| sort_order | INT | NO | 0 |  | _(missing)_ |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## order_items

Line items of an order; composite primary key

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| order_id | BIGINT UNSIGNED | NO |  | PK, FK | FK to orders.id; part of composite PK |
| product_id | BIGINT UNSIGNED | NO |  | PK, FK | FK to products.id; part of composite PK |
| quantity | INT | NO | 1 |  | _(missing)_ |
| unit_price_cents | BIGINT | NO |  |  | Price snapshot at purchase time |
| discount_cents | BIGINT | NO | 0 |  | _(missing)_ |

## orders

Customer orders

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| user_id | BIGINT UNSIGNED | NO |  | FK | Customer who placed the order |
| shipping_address_id | BIGINT UNSIGNED | YES |  | FK | _(missing)_ |
| status | ENUM('PENDING', 'PAID', 'SHIPPED', 'DELIVERED', 'CANCELLED', 'REFUNDED') | NO | 'pending' |  | _(missing)_ |
| subtotal_cents | BIGINT | NO | 0 |  | _(missing)_ |
| shipping_cents | BIGINT | NO | 0 |  | _(missing)_ |
| tax_cents | BIGINT | NO | 0 |  | _(missing)_ |
| total_cents | BIGINT | NO | 0 |  | subtotal + shipping + tax |
| currency | CHAR(3) | NO | 'IDR' |  | _(missing)_ |
| placed_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |
| updated_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## payments

Payment attempts for orders

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| order_id | BIGINT UNSIGNED | NO |  | FK | _(missing)_ |
| provider | VARCHAR(50) | NO | 'manual' |  | e.g. manual, stripe, midtrans (fictional usage) |
| provider_reference | VARCHAR(128) | YES |  |  | External transaction reference |
| amount_cents | BIGINT | NO |  |  | _(missing)_ |
| currency | CHAR(3) | NO | 'IDR' |  | _(missing)_ |
| status | ENUM('INITIATED', 'AUTHORIZED', 'CAPTURED', 'FAILED', 'REFUNDED') | NO | 'initiated' |  | _(missing)_ |
| paid_at | TIMESTAMP | YES |  |  | _(missing)_ |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## product_categories

Many-to-many junction between products and categories

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| product_id | BIGINT UNSIGNED | NO |  | PK, FK | FK to products.id |
| category_id | BIGINT UNSIGNED | NO |  | PK, FK | FK to categories.id |
| assigned_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## products

Sellable products

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| sku | VARCHAR(64) | NO |  | UK | Stock keeping unit, unique per product |
| name | VARCHAR(255) | NO |  |  | _(missing)_ |
| description | TEXT | YES |  |  | _(missing)_ |
| price_cents | BIGINT | NO | 0 |  | Unit price in minor currency units |
| currency | CHAR(3) | NO | 'IDR' |  | ISO 4217 currency code |
| stock_quantity | INT | NO | 0 |  | _(missing)_ |
| is_published | TINYINT(1) | NO | 0 |  | _(missing)_ |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |
| updated_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## reviews

Customer product reviews

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | _(missing)_ |
| product_id | BIGINT UNSIGNED | NO |  | FK | _(missing)_ |
| user_id | BIGINT UNSIGNED | NO |  | FK | _(missing)_ |
| order_id | BIGINT UNSIGNED | YES |  | FK | Verified purchase order, if any |
| rating | TINYINT UNSIGNED | NO |  |  | 1 to 5 stars |
| title | VARCHAR(150) | YES |  |  | _(missing)_ |
| body | TEXT | YES |  |  | _(missing)_ |
| is_approved | TINYINT(1) | NO | 0 |  | _(missing)_ |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## users

Registered customers and staff accounts

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT UNSIGNED | NO |  | PK | Surrogate primary key |
| email | VARCHAR(255) | NO |  | UK | Unique login email address |
| password_hash | VARCHAR(255) | NO |  |  | Argon2id password hash |
| first_name | VARCHAR(100) | NO |  |  | _(missing)_ |
| last_name | VARCHAR(100) | NO |  |  | _(missing)_ |
| phone | VARCHAR(32) | YES |  |  | E.164 phone number, optional |
| is_active | TINYINT(1) | NO | 1 |  | 1 = active, 0 = deactivated |
| created_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |
| updated_at | TIMESTAMP | NO | CURRENT_TIMESTAMP() |  | _(missing)_ |

## Columns without descriptions

- `addresses.id`
- `addresses.street`
- `addresses.city`
- `addresses.province`
- `addresses.postal_code`
- `addresses.is_default`
- `addresses.created_at`
- `categories.id`
- `categories.name`
- `categories.slug`
- `categories.description`
- `categories.sort_order`
- `categories.created_at`
- `order_items.quantity`
- `order_items.discount_cents`
- `orders.id`
- `orders.shipping_address_id`
- `orders.status`
- `orders.subtotal_cents`
- `orders.shipping_cents`
- `orders.tax_cents`
- `orders.currency`
- `orders.placed_at`
- `orders.updated_at`
- `payments.id`
- `payments.order_id`
- `payments.amount_cents`
- `payments.currency`
- `payments.status`
- `payments.paid_at`
- `payments.created_at`
- `product_categories.assigned_at`
- `products.id`
- `products.name`
- `products.description`
- `products.stock_quantity`
- `products.is_published`
- `products.created_at`
- `products.updated_at`
- `reviews.id`
- `reviews.product_id`
- `reviews.user_id`
- `reviews.title`
- `reviews.body`
- `reviews.is_approved`
- `reviews.created_at`
- `users.first_name`
- `users.last_name`
- `users.created_at`
- `users.updated_at`

Descriptions marked _(missing)_ have no database comment. This tool does not invent business descriptions; add comments in the schema or document them separately.
