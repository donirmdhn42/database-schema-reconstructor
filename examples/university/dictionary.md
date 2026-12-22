# Data dictionary

## public.academic_programs

Degree programs offered by a department

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | NO |  | PK | _(missing)_ |
| department_id | INT | NO |  | FK | _(missing)_ |
| code | VARCHAR(30) | NO |  |  | _(missing)_ |
| name | VARCHAR(200) | NO |  |  | _(missing)_ |
| degree_level | VARCHAR(30) | NO | 'bachelor' |  | diploma | bachelor | master | doctorate |
| total_credits_required | INT | NO | 144 |  | _(missing)_ |
| is_active | BOOLEAN | NO | TRUE |  | _(missing)_ |

## public.classrooms

Physical classrooms

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | NO |  | PK | _(missing)_ |
| building | VARCHAR(100) | NO |  |  | _(missing)_ |
| room_number | VARCHAR(30) | NO |  |  | _(missing)_ |
| capacity | INT | NO | 40 |  | _(missing)_ |
| has_projector | BOOLEAN | NO | TRUE |  | _(missing)_ |

## public.courses

Courses identified compositely by department and course code

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| department_id | INT | NO |  | PK, FK | _(missing)_ |
| code | VARCHAR(20) | NO |  | PK | Course code within department, e.g. CS101 |
| title | VARCHAR(255) | NO |  |  | _(missing)_ |
| credits | INT | NO | 3 |  | Credit hours; must be > 0 |
| description | TEXT | YES |  |  | _(missing)_ |
| is_elective | BOOLEAN | NO | FALSE |  | _(missing)_ |

## public.departments

Academic departments / study units

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | NO |  | PK | _(missing)_ |
| code | VARCHAR(20) | NO |  | UK | Short department code, e.g. CS, MATH |
| name | VARCHAR(150) | NO |  |  | _(missing)_ |
| faculty | VARCHAR(150) | YES | CAST('General' AS VARCHAR) |  | _(missing)_ |
| created_at | TIMESTAMPTZ | NO | CURRENT_TIMESTAMP |  | _(missing)_ |

## public.enrollments

Student course enrollments per semester; composite PK

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| student_id | BIGINT | NO |  | PK, FK | _(missing)_ |
| department_id | INT | NO |  | PK, FK | _(missing)_ |
| course_code | VARCHAR(20) | NO |  | PK, FK | _(missing)_ |
| semester_id | INT | NO |  | PK, FK | _(missing)_ |
| enrolled_at | TIMESTAMPTZ | NO | CURRENT_TIMESTAMP |  | _(missing)_ |
| grade | VARCHAR(5) | YES |  |  | Letter grade, e.g. A, B+, NULL until graded |
| grade_points | DECIMAL(3, 2) | YES |  |  | _(missing)_ |
| status | VARCHAR(30) | NO | 'enrolled' |  | _(missing)_ |

## public.lecturers

Teaching staff belonging to a department

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | NO |  | PK | _(missing)_ |
| department_id | INT | NO |  | FK | _(missing)_ |
| lecturer_number | VARCHAR(30) | NO |  | UK | _(missing)_ |
| full_name | VARCHAR(200) | NO |  |  | _(missing)_ |
| email | VARCHAR(255) | NO |  | UK | _(missing)_ |
| academic_title | VARCHAR(50) | YES | CAST('M.Sc.' AS VARCHAR) |  | _(missing)_ |
| is_active | BOOLEAN | NO | TRUE |  | _(missing)_ |

## public.schedules

Weekly class schedules; composite FK to courses

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT | NO |  | PK | _(missing)_ |
| department_id | INT | NO |  | FK | _(missing)_ |
| course_code | VARCHAR(20) | NO |  | FK | Part of composite FK to courses.code |
| semester_id | INT | NO |  | FK | _(missing)_ |
| lecturer_id | INT | YES |  | FK | _(missing)_ |
| classroom_id | INT | YES |  | FK | _(missing)_ |
| day_of_week | SMALLINT | NO |  |  | _(missing)_ |
| starts_at | TIME | NO |  |  | _(missing)_ |
| ends_at | TIME | NO |  |  | _(missing)_ |
| group | VARCHAR(20) | NO | 'A' |  | Reserved word used as quoted identifier |

## public.semesters

Academic semesters / terms

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | INT | NO |  | PK | _(missing)_ |
| academic_year | VARCHAR(9) | NO |  |  | _(missing)_ |
| term | VARCHAR(20) | NO |  |  | _(missing)_ |
| starts_on | DATE | NO |  |  | _(missing)_ |
| ends_on | DATE | NO |  |  | _(missing)_ |
| is_current | BOOLEAN | NO | FALSE |  | _(missing)_ |

## public.students

Enrolled students (fictional data only)

| Column | Type | Nullable | Default | Key | Description |
| --- | --- | --- | --- | --- | --- |
| id | BIGINT | NO |  | PK | _(missing)_ |
| student_number | VARCHAR(30) | NO |  | UK | _(missing)_ |
| fullName | VARCHAR(200) | NO |  |  | Quoted camelCase identifier to test identifier handling |
| email | VARCHAR(255) | NO |  | UK | _(missing)_ |
| program_id | INT | YES |  | FK | _(missing)_ |
| enrollment_year | INT | NO |  |  | _(missing)_ |
| status | VARCHAR(30) | NO | 'active' |  | _(missing)_ |
| date_of_birth | DATE | YES |  |  | _(missing)_ |
| created_at | TIMESTAMPTZ | NO | CURRENT_TIMESTAMP |  | _(missing)_ |

## Columns without descriptions

- `public.academic_programs.id`
- `public.academic_programs.department_id`
- `public.academic_programs.code`
- `public.academic_programs.name`
- `public.academic_programs.total_credits_required`
- `public.academic_programs.is_active`
- `public.classrooms.id`
- `public.classrooms.building`
- `public.classrooms.room_number`
- `public.classrooms.capacity`
- `public.classrooms.has_projector`
- `public.courses.department_id`
- `public.courses.title`
- `public.courses.description`
- `public.courses.is_elective`
- `public.departments.id`
- `public.departments.name`
- `public.departments.faculty`
- `public.departments.created_at`
- `public.enrollments.student_id`
- `public.enrollments.department_id`
- `public.enrollments.course_code`
- `public.enrollments.semester_id`
- `public.enrollments.enrolled_at`
- `public.enrollments.grade_points`
- `public.enrollments.status`
- `public.lecturers.id`
- `public.lecturers.department_id`
- `public.lecturers.lecturer_number`
- `public.lecturers.full_name`
- `public.lecturers.email`
- `public.lecturers.academic_title`
- `public.lecturers.is_active`
- `public.schedules.id`
- `public.schedules.department_id`
- `public.schedules.semester_id`
- `public.schedules.lecturer_id`
- `public.schedules.classroom_id`
- `public.schedules.day_of_week`
- `public.schedules.starts_at`
- `public.schedules.ends_at`
- `public.semesters.id`
- `public.semesters.academic_year`
- `public.semesters.term`
- `public.semesters.starts_on`
- `public.semesters.ends_on`
- `public.semesters.is_current`
- `public.students.id`
- `public.students.student_number`
- `public.students.email`
- `public.students.program_id`
- `public.students.enrollment_year`
- `public.students.status`
- `public.students.date_of_birth`
- `public.students.created_at`

Descriptions marked _(missing)_ have no database comment. This tool does not invent business descriptions; add comments in the schema or document them separately.
