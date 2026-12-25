# Online MCQ Examination System

Web application for scheduled MCQ examinations. Students, faculty, and the administrator use separate dashboards.

## Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: Django, Django REST Framework
- Database: SQLite

## First-time setup

```powershell
cd D:\projects\sk-std-quiz\backend
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo
.\.venv\Scripts\python manage.py runserver
```

In a second terminal:

```powershell
cd D:\projects\sk-std-quiz\frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173

Django’s built-in admin is at http://127.0.0.1:8000/django-admin/ after `skumar` has set a password.

## Login

1. New students and faculty can open **Register** and create an account.
2. Enter roll number, employee ID, or `skumar`.
3. An account created by the administrator, on first visit, enters date of birth as `DD-MM-YYYY` when one is on file, then sets a new password.
4. Later visits: enter ID and password.
5. If a password is forgotten, use **Forgot password?** and confirm the date of birth again.

Demo accounts created by `seed_demo`:

| Role | ID | Date of birth |
| --- | --- | --- |
| Administrator | `skumar` | `01-01-1990` |
| Faculty | `EMP001` | `15-05-1985` |
| Student | `21CS001` | `12-08-2004` |
| Student | `21CS002` | `03-11-2004` |

The administrator date of birth above is only for local demo data. Change it before real use.

Students and faculty can register themselves from the login page. The administrator can also register them in Administration.

## Current milestone

The academic structure is School → Department → Program → Semester. Adding a program does not create semesters; the administrator adds each semester on the Semesters tab. Most programs have 8 semesters. MTech, MSc, and MCA have 4. Demo data includes School of Engineering, Computer Science and Engineering, and Information Technology. The administrator maintains schools, departments, programs, semesters, subjects, students, faculty, and user accounts in the Administration module, with one tab for each category. Questions is a separate menu, like Administration. Each list has Edit and Delete actions. A record that is still used by other records cannot be deleted until those links are removed.

Faculty can add and edit questions, and upload questions from the CSV template. Only the administrator can delete questions. The administrator can also add, edit, upload, and delete questions from the Questions menu.

Quiz scheduling, the examination screen, and results come in later milestones.

## Deploying on Railway

The `Dockerfile` builds the React app and serves it from Django as one website.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django secret key (required) |
| `SQLITE_PATH` | Database file on a volume, for example `/data/db.sqlite3` |
| `ADMIN_PASSWORD` | Creates the first administrator, `admin`, when none exists |

Do not run `seed_demo` on a public site: its accounts can be claimed with the dates of birth listed above.
