-- MySQL basic fixture
-- This comment contains SQL keywords: CREATE TABLE DROP TABLE SELECT INSERT; do not parse it
/* Block comment with keywords: ALTER TABLE `fake` ADD COLUMN x INT; CREATE INDEX idx_fake ON fake (x); */
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE `app_db`.`users` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `email` VARCHAR(255) NOT NULL COMMENT 'Unique email; contains SELECT keyword in comment',
  `display name` VARCHAR(100) NOT NULL DEFAULT 'Anonymous; guest',
  `bio` TEXT DEFAULT NULL COMMENT 'Bio with ''quoted'' text and CREATE TABLE words',
  `status` VARCHAR(20) NOT NULL DEFAULT 'it''s active; really',
  `score` INT NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`),
  KEY `idx_users_status` (`status`),
  CONSTRAINT `chk_users_score_non_negative` CHECK (`score` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Users table; DROP TABLE users; is only a comment';

CREATE TABLE `orders` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `order-number` VARCHAR(40) NOT NULL,
  `total_cents` BIGINT NOT NULL DEFAULT 0,
  `note` VARCHAR(255) NOT NULL DEFAULT 'semi;colon and ''escaped quote''',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_orders_order_number` (`order-number`),
  KEY `idx_orders_user_id` (`user_id`),
  CONSTRAINT `fk_orders_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `chk_orders_total_non_negative` CHECK (`total_cents` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Composite PK and composite FK target
CREATE TABLE `course_offerings` (
  `department_id` INT NOT NULL,
  `course_code` VARCHAR(20) NOT NULL,
  `title` VARCHAR(200) NOT NULL DEFAULT 'Untitled; draft',
  PRIMARY KEY (`department_id`, `course_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `enrollments` (
  `student_id` BIGINT NOT NULL,
  `department_id` INT NOT NULL,
  `course_code` VARCHAR(20) NOT NULL,
  `semester_id` INT NOT NULL,
  `grade` VARCHAR(5) DEFAULT NULL,
  PRIMARY KEY (`student_id`, `department_id`, `course_code`, `semester_id`),
  KEY `idx_enrollments_course` (`department_id`, `course_code`),
  CONSTRAINT `fk_enrollments_offering`
    FOREIGN KEY (`department_id`, `course_code`)
    REFERENCES `course_offerings` (`department_id`, `course_code`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- INSERTs with tricky strings a parser must skip, not mistake for DDL
INSERT INTO `users` (`email`, `display name`, `bio`, `status`) VALUES
('tricky@example.com', 'Tricky; User', 'CREATE TABLE fake (id INT); DROP TABLE users;', 'it''s fine; ok'),
('semi@example.com', 'Semi;Colon', 'INSERT INTO orders VALUES (1); -- not real', 'active');

INSERT INTO `orders` (`user_id`, `order-number`, `note`) VALUES
(1, 'ORD-001', 'note with CREATE TABLE text; and ''quotes''');

-- ALTER TABLE variants
ALTER TABLE `users` ADD COLUMN `last_login_at` TIMESTAMP NULL DEFAULT NULL COMMENT 'Last login; nullable';
ALTER TABLE `orders` ADD CONSTRAINT `chk_orders_note_not_empty` CHECK (CHAR_LENGTH(`note`) > 0);
ALTER TABLE `orders` ADD INDEX `idx_orders_total_cents` (`total_cents`);

CREATE INDEX `idx_enrollments_semester` ON `enrollments` (`semester_id`, `student_id`);
CREATE UNIQUE INDEX `idx_course_offerings_title` ON `course_offerings` (`title`);

CREATE OR REPLACE VIEW `user_order_totals` AS
SELECT
  u.`id` AS `user_id`,
  u.`email` AS `email`,
  COUNT(o.`id`) AS `order_count`,
  COALESCE(SUM(o.`total_cents`), 0) AS `total_cents`
FROM `users` u
LEFT JOIN `orders` o ON o.`user_id` = u.`id`
GROUP BY u.`id`, u.`email`;

SET FOREIGN_KEY_CHECKS = 1;
