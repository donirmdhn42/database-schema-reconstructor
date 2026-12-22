-- Migration 004: intentionally unsupported operations (MySQL)
-- A schema reconstructor should report/skip these, not crash or misparse them
-- as table definitions.

-- Data backfill (DML, not DDL)
UPDATE `orders`
SET `status` = 'paid'
WHERE `total_cents` > 0 AND `status` = 'pending';

-- Stored procedure with DELIMITER handling
DELIMITER $$

CREATE PROCEDURE `recalculate_order_totals`(IN p_user_id BIGINT UNSIGNED)
BEGIN
  DECLARE done INT DEFAULT 0;
  DECLARE v_order_id BIGINT UNSIGNED;

  DECLARE cur CURSOR FOR
    SELECT `id` FROM `orders` WHERE `user_id` = p_user_id;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;

  OPEN cur;
  read_loop: LOOP
    FETCH cur INTO v_order_id;
    IF done THEN
      LEAVE read_loop;
    END IF;
    -- Placeholder body; intentionally contains CREATE TABLE text in a string
    SET @msg = 'CREATE TABLE fake (id INT); not real DDL';
  END LOOP;
  CLOSE cur;
END$$

DELIMITER ;

CALL `recalculate_order_totals`(1);
