# HR Management System (PY-EN-001)
Django + MySQL: employees, leave, attendance, payroll, reviews, recruitment, employee dashboard, reports.

## Run (Windows)
1. In MySQL Workbench run: CREATE DATABASE hrms CHARACTER SET utf8mb4;
2. Put your MySQL password in config/settings.py (do not upload it to GitHub).
3. py -m venv venv
4. venv\Scripts\python -m pip install -r requirements.txt
5. venv\Scripts\python manage.py makemigrations hr
6. venv\Scripts\python manage.py migrate
7. venv\Scripts\python manage.py createsuperuser
8. venv\Scripts\python manage.py runserver

Open http://127.0.0.1:8000 and log in with the superuser (HR).
Employee logins: create a user at /admin/, then edit the employee and pick that user.
API (HR only): /api/employees/
