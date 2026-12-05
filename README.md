# Global Hearts

Django starter project for the Global Hearts dating platform.

## Windows PowerShell setup

```powershell
cd Global-Hearts
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\\venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/

Apps: core, accounts, profiles, messaging, memberships, payments, moderation.
Local development uses SQLite. PostgreSQL can be configured with DATABASE_URL.
