-- PostgreSQL database dump (fictional university schema)
-- Dumped from database version 16.2
-- Dumped by pg_dump version 16.2

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

CREATE SCHEMA IF NOT EXISTS public;

-- Departments
CREATE TABLE public.departments (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code character varying(20) NOT NULL,
    name character varying(150) NOT NULL,
    faculty character varying(150) DEFAULT 'General'::character varying,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT uq_departments_code UNIQUE (code),
    CONSTRAINT chk_departments_code_not_empty CHECK (length(btrim(code)) > 0)
);

COMMENT ON TABLE public.departments IS 'Academic departments / study units';
COMMENT ON COLUMN public.departments.code IS 'Short department code, e.g. CS, MATH';

-- Academic programs (degree programs within a department)
CREATE TABLE public.academic_programs (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id integer NOT NULL,
    code character varying(30) NOT NULL,
    name character varying(200) NOT NULL,
    degree_level character varying(30) NOT NULL DEFAULT 'bachelor',
    total_credits_required integer NOT NULL DEFAULT 144,
    is_active boolean NOT NULL DEFAULT true,
    CONSTRAINT fk_academic_programs_department
        FOREIGN KEY (department_id) REFERENCES public.departments (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT uq_academic_programs_department_code UNIQUE (department_id, code),
    CONSTRAINT chk_academic_programs_degree_level
        CHECK (degree_level IN ('diploma', 'bachelor', 'master', 'doctorate')),
    CONSTRAINT chk_academic_programs_credits_positive CHECK (total_credits_required > 0)
);

COMMENT ON TABLE public.academic_programs IS 'Degree programs offered by a department';
COMMENT ON COLUMN public.academic_programs.degree_level IS 'diploma | bachelor | master | doctorate';

-- Students
CREATE TABLE public.students (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_number character varying(30) NOT NULL,
    "fullName" character varying(200) NOT NULL,
    email character varying(255) NOT NULL,
    program_id integer,
    enrollment_year integer NOT NULL,
    status character varying(30) NOT NULL DEFAULT 'active',
    date_of_birth date,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT fk_students_program
        FOREIGN KEY (program_id) REFERENCES public.academic_programs (id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT uq_students_student_number UNIQUE (student_number),
    CONSTRAINT uq_students_email UNIQUE (email),
    CONSTRAINT chk_students_enrollment_year CHECK (enrollment_year BETWEEN 1950 AND 2100),
    CONSTRAINT chk_students_status CHECK (status IN ('active', 'leave', 'graduated', 'dropped'))
);

COMMENT ON TABLE public.students IS 'Enrolled students (fictional data only)';
COMMENT ON COLUMN public.students."fullName" IS 'Quoted camelCase identifier to test identifier handling';

CREATE INDEX idx_students_program_id ON public.students USING btree (program_id);
CREATE INDEX idx_students_enrollment_year ON public.students USING btree (enrollment_year);

-- Lecturers
CREATE TABLE public.lecturers (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id integer NOT NULL,
    lecturer_number character varying(30) NOT NULL,
    full_name character varying(200) NOT NULL,
    email character varying(255) NOT NULL,
    academic_title character varying(50) DEFAULT 'M.Sc.'::character varying,
    is_active boolean NOT NULL DEFAULT true,
    CONSTRAINT fk_lecturers_department
        FOREIGN KEY (department_id) REFERENCES public.departments (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT uq_lecturers_lecturer_number UNIQUE (lecturer_number),
    CONSTRAINT uq_lecturers_email UNIQUE (email)
);

COMMENT ON TABLE public.lecturers IS 'Teaching staff belonging to a department';

CREATE INDEX idx_lecturers_department_id ON public.lecturers USING btree (department_id);

-- Courses: composite primary key (department_id, code).
-- This enables a composite FK from schedules.
CREATE TABLE public.courses (
    department_id integer NOT NULL,
    code character varying(20) NOT NULL,
    title character varying(255) NOT NULL,
    credits integer NOT NULL DEFAULT 3,
    description text,
    is_elective boolean NOT NULL DEFAULT false,
    CONSTRAINT pk_courses PRIMARY KEY (department_id, code),
    CONSTRAINT fk_courses_department
        FOREIGN KEY (department_id) REFERENCES public.departments (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_courses_credits_positive CHECK (credits > 0),
    CONSTRAINT chk_courses_credits_max CHECK (credits <= 12)
);

COMMENT ON TABLE public.courses IS 'Courses identified compositely by department and course code';
COMMENT ON COLUMN public.courses.credits IS 'Credit hours; must be > 0';
COMMENT ON COLUMN public.courses.code IS 'Course code within department, e.g. CS101';

CREATE INDEX idx_courses_title ON public.courses USING btree (title);

-- Semesters
CREATE TABLE public.semesters (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    academic_year character varying(9) NOT NULL,
    term character varying(20) NOT NULL,
    starts_on date NOT NULL,
    ends_on date NOT NULL,
    is_current boolean NOT NULL DEFAULT false,
    CONSTRAINT uq_semesters_year_term UNIQUE (academic_year, term),
    CONSTRAINT chk_semesters_term CHECK (term IN ('odd', 'even', 'short')),
    CONSTRAINT chk_semesters_dates CHECK (ends_on > starts_on)
);

COMMENT ON TABLE public.semesters IS 'Academic semesters / terms';

-- Classrooms
CREATE TABLE public.classrooms (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    building character varying(100) NOT NULL,
    room_number character varying(30) NOT NULL,
    capacity integer NOT NULL DEFAULT 40,
    has_projector boolean NOT NULL DEFAULT true,
    CONSTRAINT uq_classrooms_building_room UNIQUE (building, room_number),
    CONSTRAINT chk_classrooms_capacity_positive CHECK (capacity > 0)
);

COMMENT ON TABLE public.classrooms IS 'Physical classrooms';

-- Schedules: composite FK to courses (department_id, course_code) -> courses (department_id, code)
CREATE TABLE public.schedules (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id integer NOT NULL,
    course_code character varying(20) NOT NULL,
    semester_id integer NOT NULL,
    lecturer_id integer,
    classroom_id integer,
    day_of_week smallint NOT NULL,
    starts_at time without time zone NOT NULL,
    ends_at time without time zone NOT NULL,
    "group" character varying(20) NOT NULL DEFAULT 'A',
    CONSTRAINT fk_schedules_course
        FOREIGN KEY (department_id, course_code)
        REFERENCES public.courses (department_id, code)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_schedules_semester
        FOREIGN KEY (semester_id) REFERENCES public.semesters (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_schedules_lecturer
        FOREIGN KEY (lecturer_id) REFERENCES public.lecturers (id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_schedules_classroom
        FOREIGN KEY (classroom_id) REFERENCES public.classrooms (id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT chk_schedules_day_of_week CHECK (day_of_week BETWEEN 1 AND 7),
    CONSTRAINT chk_schedules_time_range CHECK (ends_at > starts_at),
    CONSTRAINT uq_schedules_room_slot UNIQUE (semester_id, classroom_id, day_of_week, starts_at)
);

COMMENT ON TABLE public.schedules IS 'Weekly class schedules; composite FK to courses';
COMMENT ON COLUMN public.schedules."group" IS 'Reserved word used as quoted identifier';
COMMENT ON COLUMN public.schedules.course_code IS 'Part of composite FK to courses.code';

CREATE INDEX idx_schedules_course ON public.schedules USING btree (department_id, course_code);
CREATE INDEX idx_schedules_semester_id ON public.schedules USING btree (semester_id);
CREATE INDEX idx_schedules_lecturer_id ON public.schedules USING btree (lecturer_id);

-- Enrollments: composite PK (student_id, department_id, course_code, semester_id)
-- Note: task asks student_id+course_id+semester_id; course identity here is
-- composite (department_id, course_code), so the PK carries both course parts.
CREATE TABLE public.enrollments (
    student_id bigint NOT NULL,
    department_id integer NOT NULL,
    course_code character varying(20) NOT NULL,
    semester_id integer NOT NULL,
    enrolled_at timestamp with time zone NOT NULL DEFAULT now(),
    grade character varying(5),
    grade_points numeric(3,2),
    status character varying(30) NOT NULL DEFAULT 'enrolled',
    CONSTRAINT pk_enrollments PRIMARY KEY (student_id, department_id, course_code, semester_id),
    CONSTRAINT fk_enrollments_student
        FOREIGN KEY (student_id) REFERENCES public.students (id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_enrollments_course
        FOREIGN KEY (department_id, course_code)
        REFERENCES public.courses (department_id, code)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_enrollments_semester
        FOREIGN KEY (semester_id) REFERENCES public.semesters (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_enrollments_grade_points CHECK (grade_points IS NULL OR (grade_points >= 0 AND grade_points <= 4.00)),
    CONSTRAINT chk_enrollments_status CHECK (status IN ('enrolled', 'completed', 'withdrawn', 'failed'))
);

COMMENT ON TABLE public.enrollments IS 'Student course enrollments per semester; composite PK';
COMMENT ON COLUMN public.enrollments.grade IS 'Letter grade, e.g. A, B+, NULL until graded';

CREATE INDEX idx_enrollments_course_semester
    ON public.enrollments USING btree (department_id, course_code, semester_id);
CREATE INDEX idx_enrollments_semester_id ON public.enrollments USING btree (semester_id);

-- View: enrollment counts per course per semester
CREATE OR REPLACE VIEW public.course_enrollment_totals AS
SELECT
    c.department_id,
    c.code AS course_code,
    c.title AS course_title,
    c.credits,
    e.semester_id,
    count(e.student_id) AS enrolled_students
FROM public.courses c
LEFT JOIN public.enrollments e
  ON e.department_id = c.department_id
 AND e.course_code = c.code
GROUP BY c.department_id, c.code, c.title, c.credits, e.semester_id;

COMMENT ON VIEW public.course_enrollment_totals IS 'Enrollment totals per course and semester';
