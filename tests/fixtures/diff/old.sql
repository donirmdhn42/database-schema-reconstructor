-- Diff fixture: old schema (MySQL)
-- Paired with new.sql; see README expectations in test code.
-- Differences in new.sql: +shipments table, -legacy_notes table,
-- +users.phone, -users.legacy_flag, users.name VARCHAR(50)->VARCHAR(100),
-- products.stock_quantity INT->BIGINT, users.age NULL->NOT NULL,
-- users.status default 'active'->'pending', +index idx_users_status,
-- +FK fk_orders_user.

CREATE TABLE `users` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `email` VARCHAR(255) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `age` INT DEFAULT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'active',
  `legacy_flag` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `products` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `sku` VARCHAR(64) NOT NULL,
  `name` VARCHAR(255) NOT NULL,
  `stock_quantity` INT NOT NULL DEFAULT 0,
  `price_cents` BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_products_sku` (`sku`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `orders` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `total_cents` BIGINT NOT NULL DEFAULT 0,
  `placed_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_orders_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `legacy_notes` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `note` TEXT DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
