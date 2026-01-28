# TimeTune

## Introduction
TimeTune is a time-blocking web app for planning your day, building reusable schedules, and syncing blocks to Google Calendar for reliable reminders.

## Description
This Django-based project helps users create time blocks, organize them by activities and tags, and apply templates to plan faster. It also includes statistics views and optional Google Calendar sync.

Key capabilities:
- Create and edit time blocks with activities, tags, and notes
- Build reusable templates and apply them to your schedule
- View scheduling conflicts and adjust blocks quickly
- Track usage with statistics dashboards
- Sync blocks to Google Calendar (optional)

## Tech Stack
- Python 3.11+
- Django 5.2
- Django Templates + static assets
- PostgreSQL optional (SQLite default)
- Google Calendar API (optional)

## Project Setup

### Prerequisites
- Python 3.11+
- pip
- (Optional) PostgreSQL
- (Optional) Google OAuth credentials for calendar sync

### Installation
1) Create and activate a virtual environment
2) Install dependencies
3) Configure environment variables
4) Run migrations
5) Start the server

Example (PowerShell):
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Environment Variables
Edit `.env` after copying from `.env.example`:
- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (optional)
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` (optional)

### Google Calendar Sync (Optional)
To enable sync, create OAuth credentials in Google Cloud, then set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`.

## Screenshots

![Screenshot 1](screenshots/1.png)
![Screenshot 2](screenshots/2.png)
![Screenshot 3](screenshots/3.png)
![Screenshot 4](screenshots/4.png)
![Screenshot 5](screenshots/5.png)
![Screenshot 6](screenshots/6.png)
![Screenshot 7](screenshots/7.png)
![Screenshot 8](screenshots/8.png)
![Screenshot 9](screenshots/9.png)
![Screenshot 10](screenshots/10.png)
![Screenshot 11](screenshots/11.png)
