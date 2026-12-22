-- Migration 003: add order status (MySQL)
ALTER TABLE `orders`
  ADD COLUMN `status` VARCHAR(20) NOT NULL DEFAULT 'pending' AFTER `total_cents`;

CREATE INDEX `idx_orders_status_placed_at` ON `orders` (`status`, `placed_at`);
