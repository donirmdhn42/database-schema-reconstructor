# Data dictionary

## audit_log

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| log_id | INT | YES |  |  | _(missing)_ |
| user_id | INT | YES |  |  | _(missing)_ |
| cust_id | INT | YES |  |  | _(missing)_ |
| customer_id | INT | YES |  |  | _(missing)_ |
| product_id | INT | YES |  |  | _(missing)_ |
| order_id | INT | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |
| action | VARCHAR(100) | YES |  |  | _(missing)_ |
| created_at | VARCHAR(50) | YES |  |  | _(missing)_ |

## Categories

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| cat_id | INT | NO |  | PK | _(missing)_ |
| cat_name | VARCHAR(100) | YES |  |  | _(missing)_ |
| parent_cat | INT | YES |  |  | _(missing)_ |

## Customers

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| cust_id | INT | NO |  | PK | _(missing)_ |
| cust_name | VARCHAR(100) | YES |  |  | _(missing)_ |
| customer_email | VARCHAR(100) | YES |  |  | _(missing)_ |
| phone | VARCHAR(20) | YES |  |  | _(missing)_ |
| address | TEXT | YES |  |  | _(missing)_ |
| user_id | VARCHAR(50) | YES |  |  | _(missing)_ |

## order_details

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | YES |  |  | _(missing)_ |
| order_id | INT | YES |  |  | _(missing)_ |
| product_id | INT | YES |  |  | _(missing)_ |
| qty | INT | YES |  |  | _(missing)_ |
| price | VARCHAR(20) | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |

## reviews_tbl

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| review_id | INT | YES |  |  | _(missing)_ |
| product_id | INT | YES |  |  | _(missing)_ |
| user_id | VARCHAR(100) | YES |  |  | _(missing)_ |
| customer_id | INT | YES |  |  | _(missing)_ |
| rating | INT | YES |  |  | _(missing)_ |
| comment | TEXT | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |

## settings

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| setting_key | VARCHAR(100) | YES |  |  | _(missing)_ |
| setting_value | TEXT | YES |  |  | _(missing)_ |
| user_id | VARCHAR(36) | YES |  |  | _(missing)_ |
| owner_id | VARCHAR(36) | YES |  |  | _(missing)_ |

## tbl_orders

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| order_id | INT | YES |  |  | _(missing)_ |
| customer_id | INT | YES |  |  | _(missing)_ |
| cust_id | INT | YES |  |  | _(missing)_ |
| user_id | INT | YES |  |  | _(missing)_ |
| order_date | VARCHAR(50) | YES |  |  | _(missing)_ |
| total | VARCHAR(20) | YES |  |  | _(missing)_ |
| status | VARCHAR(20) | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |

## tbl_payments

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| payment_id | INT | NO |  | PK | _(missing)_ |
| order_id | INT | YES |  |  | _(missing)_ |
| customer_id | INT | YES |  |  | _(missing)_ |
| amount | DECIMAL(10, 2) | YES |  |  | _(missing)_ |
| method | VARCHAR(30) | YES |  |  | _(missing)_ |
| paid_at | DATETIME | YES |  |  | _(missing)_ |

## tbl_products

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| product_id | INT | YES |  |  | _(missing)_ |
| prod_name | VARCHAR(255) | YES |  |  | _(missing)_ |
| price | DECIMAL(10, 2) | YES |  |  | _(missing)_ |
| stock | INT | YES |  |  | _(missing)_ |
| category_id | INT | YES |  |  | _(missing)_ |
| supplier_id | INT | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |

## tbl_suppliers

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| supplier_id | INT | NO |  | PK | _(missing)_ |
| supplier_name | VARCHAR(150) | YES |  |  | _(missing)_ |
| contact | VARCHAR(100) | YES |  |  | _(missing)_ |
| owner_id | INT | YES |  |  | _(missing)_ |

## tbl_users

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| user_id | INT | YES |  |  | _(missing)_ |
| username | VARCHAR(50) | YES |  |  | _(missing)_ |
| email | VARCHAR(100) | YES |  |  | _(missing)_ |
| pass | VARCHAR(255) | YES |  |  | _(missing)_ |
| created | VARCHAR(30) | YES |  |  | _(missing)_ |

## Columns without descriptions

- `audit_log.log_id`
- `audit_log.user_id`
- `audit_log.cust_id`
- `audit_log.customer_id`
- `audit_log.product_id`
- `audit_log.order_id`
- `audit_log.owner_id`
- `audit_log.action`
- `audit_log.created_at`
- `Categories.cat_id`
- `Categories.cat_name`
- `Categories.parent_cat`
- `Customers.cust_id`
- `Customers.cust_name`
- `Customers.customer_email`
- `Customers.phone`
- `Customers.address`
- `Customers.user_id`
- `order_details.id`
- `order_details.order_id`
- `order_details.product_id`
- `order_details.qty`
- `order_details.price`
- `order_details.owner_id`
- `reviews_tbl.review_id`
- `reviews_tbl.product_id`
- `reviews_tbl.user_id`
- `reviews_tbl.customer_id`
- `reviews_tbl.rating`
- `reviews_tbl.comment`
- `reviews_tbl.owner_id`
- `settings.setting_key`
- `settings.setting_value`
- `settings.user_id`
- `settings.owner_id`
- `tbl_orders.order_id`
- `tbl_orders.customer_id`
- `tbl_orders.cust_id`
- `tbl_orders.user_id`
- `tbl_orders.order_date`
- `tbl_orders.total`
- `tbl_orders.status`
- `tbl_orders.owner_id`
- `tbl_payments.payment_id`
- `tbl_payments.order_id`
- `tbl_payments.customer_id`
- `tbl_payments.amount`
- `tbl_payments.method`
- `tbl_payments.paid_at`
- `tbl_products.product_id`
- `tbl_products.prod_name`
- `tbl_products.price`
- `tbl_products.stock`
- `tbl_products.category_id`
- `tbl_products.supplier_id`
- `tbl_products.owner_id`
- `tbl_suppliers.supplier_id`
- `tbl_suppliers.supplier_name`
- `tbl_suppliers.contact`
- `tbl_suppliers.owner_id`
- `tbl_users.user_id`
- `tbl_users.username`
- `tbl_users.email`
- `tbl_users.pass`
- `tbl_users.created`

Descriptions marked _(missing)_ have no database comment. This tool does not invent business descriptions; add comments in the schema or document them separately.
