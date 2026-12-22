-- SQLite basic fixture
-- This comment contains SQL keywords: CREATE TABLE DROP TABLE SELECT INSERT; do not parse it
/* Block comment with keywords: ALTER TABLE "fake" ADD COLUMN x INTEGER; CREATE INDEX idx_fake ON fake (x); */
PRAGMA foreign_keys = ON;

CREATE TABLE main."users" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    "displayName" TEXT NOT NULL DEFAULT 'Anonymous; guest',
    bio TEXT DEFAULT 'CREATE TABLE fake (id INTEGER); is only a default string',
    status TEXT NOT NULL DEFAULT 'it''s active; really',
    score INTEGER NOT NULL DEFAULT 0 CHECK (score >= 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE "orders" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    "order-number" TEXT NOT NULL UNIQUE,
    total_cents INTEGER NOT NULL DEFAULT 0 CHECK (total_cents >= 0),
    note TEXT NOT NULL DEFAULT 'semi;colon and ''escaped quote''',
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES "users" (id) ON DELETE CASCADE
);

-- Composite PK and composite FK target
CREATE TABLE course_offerings (
    department_id INTEGER NOT NULL,
    course_code TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT 'Untitled; draft',
    PRIMARY KEY (department_id, course_code)
) WITHOUT ROWID;

CREATE TABLE enrollments (
    student_id INTEGER NOT NULL,
    department_id INTEGER NOT NULL,
    course_code TEXT NOT NULL,
    semester_id INTEGER NOT NULL,
    grade TEXT,
    PRIMARY KEY (student_id, department_id, course_code, semester_id),
    CONSTRAINT fk_enrollments_offering
        FOREIGN KEY (department_id, course_code)
        REFERENCES course_offerings (department_id, course_code)
        ON DELETE RESTRICT ON UPDATE CASCADE
) WITHOUT ROWID;

-- INSERTs with tricky strings a parser must skip, not mistake for DDL
INSERT INTO "users" (email, "displayName", bio, status) VALUES
('tricky@example.com', 'Tricky; User', 'CREATE TABLE fake (id INT); DROP TABLE users;', 'it''s fine; ok'),
('semi@example.com', 'Semi;Colon', 'INSERT INTO orders VALUES (1); -- not real', 'active');

INSERT INTO "orders" (user_id, "order-number", note) VALUES
(1, 'ORD-001', 'note with CREATE TABLE text; and ''quotes''');

-- ALTER TABLE variants supported by SQLite
ALTER TABLE "users" ADD COLUMN last_login_at TEXT;
-- SQLite does not support ALTER TABLE ... ADD CONSTRAINT or ADD INDEX.
-- Kept as comments so parsers do not treat them as statements:
-- ALTER TABLE "orders" ADD CONSTRAINT chk_orders_note_not_empty CHECK (length(note) > 0);
-- ALTER TABLE "orders" ADD INDEX idx_orders_total_cents (total_cents);

CREATE INDEX idx_orders_user_id ON "orders" (user_id);
CREATE INDEX idx_orders_total_cents ON "orders" (total_cents);
CREATE INDEX idx_enrollments_semester ON enrollments (semester_id, student_id);
CREATE UNIQUE INDEX idx_course_offerings_title ON course_offerings (title);

CREATE VIEW user_order_totals AS
SELECT
    u.id AS user_id,
    u.email AS email,
    COUNT(o.id) AS order_count,
    COALESCE(SUM(o.total_cents), 0) AS total_cents
FROM "users" u
LEFT JOIN "orders" o ON o.user_id = u.id
GROUP BY u.id, u.email;
