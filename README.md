# Student Placement Management System

A responsive college placement-cell web application built with Python, Flask, SQLite, HTML, CSS and JavaScript.

## Features
- First-run administrator setup and secure password hashing.
- Dashboard with student, company, open-drive and selection counts.
- Student directory with enrollment uniqueness and department/CGPA/skills.
- Company directory and recruiter information.
- Placement drives with package, eligibility and deadline.
- Application tracking with duplicate prevention and status pipeline.
- Interview scheduling by date, round and mode.
- Department summary and downloadable CSV placement report.
- Responsive layout for desktop and mobile.

## Run on Windows
1. Extract this ZIP and open this folder in VS Code (the folder containing `app.py`).
2. Open Terminal → New Terminal and run:

```bash
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```

3. Visit `http://127.0.0.1:5000/setup` to create the first administrator.
4. Sign in at `http://127.0.0.1:5000/login`.

You can also run `run_windows.bat` on Windows.

## GitHub upload
Create a public repository named `student-placement-management-system`. In the VS Code terminal:

```bash
git init
git add .
git status
git commit -m "Initial release: Student Placement Management System"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/student-placement-management-system.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Never upload `.env`, `.venv` or `placement.db`.

## Demo sequence
Create an admin → add students → add companies → publish a drive → record an application → update its status → schedule an interview → export the report.

## Notes
This is an academic/demo application. Use fictional student and recruiter data in demonstrations. It records placement activity; it does not submit applications to external employer websites. Before public deployment, add CSRF protection, stronger production configuration, HTTPS, backups and a production database.
