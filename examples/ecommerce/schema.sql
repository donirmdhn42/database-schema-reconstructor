-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: localhost:3306
-- Generation Time: Dec 23, 2026 at 05:25 AM
-- Server version: 8.0.36
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `ecommerce_demo`
--

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Surrogate primary key',
  `email` VARCHAR(255) NOT NULL COMMENT 'Unique login email address',
  `password_hash` VARCHAR(255) NOT NULL COMMENT 'Argon2id password hash',
  `first_name` VARCHAR(100) NOT NULL,
  `last_name` VARCHAR(100) NOT NULL,
  `phone` VARCHAR(32) DEFAULT NULL COMMENT 'E.164 phone number, optional',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1 = active, 0 = deactivated',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`),
  KEY `idx_users_last_name` (`last_name`),
  KEY `idx_users_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Registered customers and staff accounts';

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `email`, `password_hash`, `first_name`, `last_name`, `phone`, `is_active`) VALUES
(1, 'alice.example@example.com', '$argon2id$v=19$m=65536,t=3,p=4$examplehashalice', 'Alice', 'Example', '+6281200000001', 1),
(2, 'bob.example@example.com', '$argon2id$v=19$m=65536,t=3,p=4$examplehashbob', 'Bob', 'Sample', NULL, 1);

-- --------------------------------------------------------

--
-- Table structure for table `addresses`
--

CREATE TABLE `addresses` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT 'Owner of this address',
  `label` VARCHAR(50) NOT NULL DEFAULT 'home' COMMENT 'home, office, or other label',
  `street` VARCHAR(255) NOT NULL,
  `city` VARCHAR(100) NOT NULL,
  `province` VARCHAR(100) DEFAULT NULL,
  `postal_code` VARCHAR(20) NOT NULL,
  `country_code` CHAR(2) NOT NULL DEFAULT 'ID' COMMENT 'ISO 3166-1 alpha-2',
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_addresses_user_id` (`user_id`),
  KEY `idx_addresses_city` (`city`),
  CONSTRAINT `fk_addresses_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Postal addresses belonging to users';

-- --------------------------------------------------------

--
-- Table structure for table `categories`
--

CREATE TABLE `categories` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `parent_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Parent category; NULL for top-level',
  `name` VARCHAR(100) NOT NULL,
  `slug` VARCHAR(120) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `sort_order` INT NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_categories_slug` (`slug`),
  KEY `idx_categories_parent_id` (`parent_id`),
  CONSTRAINT `fk_categories_parent` FOREIGN KEY (`parent_id`) REFERENCES `categories` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Product categories; self-referencing tree';

-- --------------------------------------------------------

--
-- Table structure for table `products`
--

CREATE TABLE `products` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `sku` VARCHAR(64) NOT NULL COMMENT 'Stock keeping unit, unique per product',
  `name` VARCHAR(255) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `price_cents` BIGINT NOT NULL DEFAULT 0 COMMENT 'Unit price in minor currency units',
  `currency` CHAR(3) NOT NULL DEFAULT 'IDR' COMMENT 'ISO 4217 currency code',
  `stock_quantity` INT NOT NULL DEFAULT 0,
  `is_published` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_products_sku` (`sku`),
  KEY `idx_products_name` (`name`),
  KEY `idx_products_is_published_price` (`is_published`, `price_cents`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Sellable products';

--
-- Dumping data for table `products`
--

INSERT INTO `products` (`id`, `sku`, `name`, `description`, `price_cents`, `stock_quantity`, `is_published`) VALUES
(1, 'SKU-DEMO-001', 'Demo Notebook', 'A fictional notebook; semicolon inside string for parser tests', 4900000, 120, 1),
(2, 'SKU-DEMO-002', 'Demo Pen', 'It''s a fictional pen with an escaped quote', 1500000, 500, 1);

-- --------------------------------------------------------

--
-- Table structure for table `product_categories`
--

CREATE TABLE `product_categories` (
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT 'FK to products.id',
  `category_id` BIGINT UNSIGNED NOT NULL COMMENT 'FK to categories.id',
  `assigned_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`product_id`, `category_id`),
  KEY `idx_product_categories_category_id` (`category_id`),
  CONSTRAINT `fk_product_categories_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_product_categories_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Many-to-many junction between products and categories';

-- --------------------------------------------------------

--
-- Table structure for table `orders`
--

CREATE TABLE `orders` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT 'Customer who placed the order',
  `shipping_address_id` BIGINT UNSIGNED DEFAULT NULL,
  `status` ENUM('pending','paid','shipped','delivered','cancelled','refunded') NOT NULL DEFAULT 'pending',
  `subtotal_cents` BIGINT NOT NULL DEFAULT 0,
  `shipping_cents` BIGINT NOT NULL DEFAULT 0,
  `tax_cents` BIGINT NOT NULL DEFAULT 0,
  `total_cents` BIGINT NOT NULL DEFAULT 0 COMMENT 'subtotal + shipping + tax',
  `currency` CHAR(3) NOT NULL DEFAULT 'IDR',
  `placed_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_orders_user_id` (`user_id`),
  KEY `idx_orders_status_placed_at` (`status`, `placed_at`),
  KEY `idx_orders_shipping_address_id` (`shipping_address_id`),
  CONSTRAINT `fk_orders_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_orders_shipping_address` FOREIGN KEY (`shipping_address_id`) REFERENCES `addresses` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Customer orders';

-- --------------------------------------------------------

--
-- Table structure for table `order_items`
--

CREATE TABLE `order_items` (
  `order_id` BIGINT UNSIGNED NOT NULL COMMENT 'FK to orders.id; part of composite PK',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT 'FK to products.id; part of composite PK',
  `quantity` INT NOT NULL DEFAULT 1,
  `unit_price_cents` BIGINT NOT NULL COMMENT 'Price snapshot at purchase time',
  `discount_cents` BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (`order_id`, `product_id`),
  KEY `idx_order_items_product_id` (`product_id`),
  CONSTRAINT `fk_order_items_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_order_items_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `chk_order_items_quantity_positive` CHECK (`quantity` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Line items of an order; composite primary key';

-- --------------------------------------------------------

--
-- Table structure for table `payments`
--

CREATE TABLE `payments` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NOT NULL,
  `provider` VARCHAR(50) NOT NULL DEFAULT 'manual' COMMENT 'e.g. manual, stripe, midtrans (fictional usage)',
  `provider_reference` VARCHAR(128) DEFAULT NULL COMMENT 'External transaction reference',
  `amount_cents` BIGINT NOT NULL,
  `currency` CHAR(3) NOT NULL DEFAULT 'IDR',
  `status` ENUM('initiated','authorized','captured','failed','refunded') NOT NULL DEFAULT 'initiated',
  `paid_at` TIMESTAMP NULL DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_payments_provider_reference` (`provider`, `provider_reference`),
  KEY `idx_payments_order_id` (`order_id`),
  KEY `idx_payments_status` (`status`),
  CONSTRAINT `fk_payments_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Payment attempts for orders';

-- --------------------------------------------------------

--
-- Table structure for table `reviews`
--

CREATE TABLE `reviews` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT UNSIGNED NOT NULL,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `order_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Verified purchase order, if any',
  `rating` TINYINT UNSIGNED NOT NULL COMMENT '1 to 5 stars',
  `title` VARCHAR(150) DEFAULT NULL,
  `body` TEXT DEFAULT NULL,
  `is_approved` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reviews_product_user` (`product_id`, `user_id`),
  KEY `idx_reviews_user_id` (`user_id`),
  KEY `idx_reviews_order_id` (`order_id`),
  KEY `idx_reviews_product_rating` (`product_id`, `rating`),
  CONSTRAINT `fk_reviews_product` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_reviews_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_reviews_order` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `chk_reviews_rating_range` CHECK (`rating` BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Customer product reviews';

-- --------------------------------------------------------

--
-- View structure for view `order_totals`
--

CREATE OR REPLACE VIEW `order_totals` AS
SELECT
  o.`id` AS `order_id`,
  o.`user_id` AS `user_id`,
  o.`status` AS `status`,
  COUNT(oi.`product_id`) AS `item_count`,
  COALESCE(SUM(oi.`quantity` * oi.`unit_price_cents` - oi.`discount_cents`), 0) AS `items_total_cents`,
  o.`total_cents` AS `total_cents`,
  o.`placed_at` AS `placed_at`
FROM `orders` o
LEFT JOIN `order_items` oi ON oi.`order_id` = o.`id`
GROUP BY o.`id`, o.`user_id`, o.`status`, o.`total_cents`, o.`placed_at`;

--
-- Additional sample data (INSERTs a dump parser should skip)
--

INSERT INTO `categories` (`id`, `parent_id`, `name`, `slug`) VALUES
(1, NULL, 'Stationery', 'stationery'),
(2, 1, 'Notebooks', 'notebooks');

INSERT INTO `orders` (`id`, `user_id`, `status`, `subtotal_cents`, `total_cents`) VALUES
(1, 1, 'paid', 4900000, 4900000);

INSERT INTO `order_items` (`order_id`, `product_id`, `quantity`, `unit_price_cents`) VALUES
(1, 1, 1, 4900000);

COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
