-- PostgreSQL basic fixture
-- This comment contains SQL keywords: CREATE TABLE DROP TABLE SELECT INSERT; do not parse it
/* Block comment with keywords: ALTER TABLE "fake" ADD COLUMN x integer; CREATE INDEX idx_fake ON fake (x); */
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;

CREATE TABLE public."users" (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email character varying(255) NOT NULL,
    "displayName" character varying(100) NOT NULL DEFAULT 'Anonymous; guest'::character varying,
    bio text DEFAULT 'CREATE TABLE fake (id int); is only a default string'::text,
    status character varying(20) NOT NULL DEFAULT 'it''s active; really'::character varying,
    score integer NOT NULL DEFAULT 0,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_score_non_negative CHECK (score >= 0)
);

COMMENT ON TABLE public."users" IS 'Users table; DROP TABLE users; is only a comment';
COMMENT ON COLUMN public."users".email IS 'Unique email; SELECT keyword in comment';

CREATE TABLE public.orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL,
    "order-number" character varying(40) NOT NULL,
    total_cents bigint NOT NULL DEFAULT 0,
    note character varying(255) NOT NULL DEFAULT 'semi;colon and ''escaped quote'''::character varying,
    CONSTRAINT uq_orders_order_number UNIQUE ("order-number"),
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES public."users" (id) ON DELETE CASCADE,
    CONSTRAINT chk_orders_total_non_negative CHECK (total_cents >= 0)
);

-- Composite PK and composite FK target
CREATE TABLE public.course_offerings (
    department_id integer NOT NULL,
    course_code character varying(20) NOT NULL,
    title character varying(200) NOT NULL DEFAULT 'Untitled; draft'::character varying,
    CONSTRAINT pk_course_offerings PRIMARY KEY (department_id, course_code)
);

CREATE TABLE public.enrollments (
    student_id bigint NOT NULL,
    department_id integer NOT NULL,
    course_code character varying(20) NOT NULL,
    semester_id integer NOT NULL,
    grade character varying(5),
    CONSTRAINT pk_enrollments PRIMARY KEY (student_id, department_id, course_code, semester_id),
    CONSTRAINT fk_enrollments_offering
        FOREIGN KEY (department_id, course_code)
        REFERENCES public.course_offerings (department_id, course_code)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- INSERTs with tricky strings a parser must skip, not mistake for DDL
INSERT INTO public."users" (email, "displayName", bio, status) VALUES
('tricky@example.com', 'Tricky; User', 'CREATE TABLE fake (id INT); DROP TABLE users;', 'it''s fine; ok'),
('semi@example.com', 'Semi;Colon', 'INSERT INTO orders VALUES (1); -- not real', 'active');

INSERT INTO public.orders (user_id, "order-number", note) VALUES
(1, 'ORD-001', 'note with CREATE TABLE text; and ''quotes''');

-- ALTER TABLE variants
ALTER TABLE public."users" ADD COLUMN last_login_at timestamp with time zone;
ALTER TABLE public.orders ADD CONSTRAINT chk_orders_note_not_empty CHECK (length(note) > 0);
-- PostgreSQL has no ALTER TABLE ... ADD INDEX; CREATE INDEX is the equivalent.
-- (Kept as a comment so parsers do not treat it as a statement:)
-- ALTER TABLE public.orders ADD INDEX idx_orders_total_cents (total_cents);

CREATE INDEX idx_orders_user_id ON public.orders USING btree (user_id);
CREATE INDEX idx_orders_total_cents ON public.orders USING btree (total_cents);
CREATE INDEX idx_enrollments_semester ON public.enrollments USING btree (semester_id, student_id);
CREATE UNIQUE INDEX idx_course_offerings_title ON public.course_offerings USING btree (title);

CREATE OR REPLACE VIEW public.user_order_totals AS
SELECT
    u.id AS user_id,
    u.email,
    count(o.id) AS order_count,
    COALESCE(sum(o.total_cents), 0) AS total_cents
FROM public."users" u
LEFT JOIN public.orders o ON o.user_id = u.id
GROUP BY u.id, u.email;

COMMENT ON VIEW public.user_order_totals IS 'Order totals per user; CREATE TABLE in comment only';
