# Schema analysis

- Dialect: postgres
- Tables: 9
- Views: 1
- Columns: 63
- Explicit relationships: 11
- Inferred relationships (unverified): 0
- Uncertain relationship candidates: 0

## Tables

| Table | Columns | Primary key | Foreign keys |
| --- | ---: | --- | ---: |
| public.academic_programs | 7 | id | 1 |
| public.classrooms | 5 | id | 0 |
| public.courses | 6 | department_id, code | 1 |
| public.departments | 5 | id | 0 |
| public.enrollments | 8 | student_id, department_id, course_code, semester_id | 3 |
| public.lecturers | 7 | id | 1 |
| public.schedules | 10 | id | 4 |
| public.semesters | 6 | id | 0 |
| public.students | 9 | id | 1 |

## Explicit relationships

- `public.academic_programs(department_id)` -> `public.departments(id)` (one-to-many)
- `public.courses(department_id)` -> `public.departments(id)` (one-to-many)
- `public.enrollments(department_id, course_code)` -> `public.courses(department_id, code)` (one-to-many)
- `public.enrollments(semester_id)` -> `public.semesters(id)` (one-to-many)
- `public.enrollments(student_id)` -> `public.students(id)` (one-to-many)
- `public.lecturers(department_id)` -> `public.departments(id)` (one-to-many)
- `public.schedules(classroom_id)` -> `public.classrooms(id)` (one-to-many)
- `public.schedules(department_id, course_code)` -> `public.courses(department_id, code)` (one-to-many)
- `public.schedules(lecturer_id)` -> `public.lecturers(id)` (one-to-many)
- `public.schedules(semester_id)` -> `public.semesters(id)` (one-to-many)
- `public.students(program_id)` -> `public.academic_programs(id)` (one-to-many)

## Quality findings

### Q202 [low] public.academic_programs

- Category: indexes
- Evidence: foreign key column department_id is not the leading column of any index
- Explanation: Joins and cascading deletes on this foreign key may scan the table. Some engines (InnoDB) create such an index automatically.
- Suggested action: Consider an index starting with department_id if the engine does not create one.
- Confidence: medium; human review: yes

### Q202 [low] public.schedules

- Category: indexes
- Evidence: foreign key column classroom_id is not the leading column of any index
- Explanation: Joins and cascading deletes on this foreign key may scan the table. Some engines (InnoDB) create such an index automatically.
- Suggested action: Consider an index starting with classroom_id if the engine does not create one.
- Confidence: medium; human review: yes

Inferred relationships and quality findings are analysis results with stated evidence, not schema facts. Explicit structure above comes directly from the source.
