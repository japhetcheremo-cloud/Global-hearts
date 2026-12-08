import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

# Ensure serverless /tmp SQLite is migrated & seeded on cold start if DATABASE_URL is not set
if (os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV")) and not os.environ.get("DATABASE_URL"):
    tmp_db = Path("/tmp/global_hearts.sqlite3")
    if not tmp_db.exists():
        from django.core.management import call_command

        call_command("migrate", interactive=False, verbosity=0)
        call_command("seed_global_hearts", verbosity=0)

from django.core.wsgi import get_wsgi_application

app = get_wsgi_application()
application = app
