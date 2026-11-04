"""Offline backup: one JSON file (always) and a pg_dump file (if pg_dump is installed)."""
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, CommandError

from loans import services


class Command(BaseCommand):
    help = "Saves all data to backups/ as JSON (and as SQL if pg_dump exists)."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=str(settings.BACKUP_DIR))

    def handle(self, *args, **opts):
        folder = Path(opts["dir"])
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        json_file = folder / f"microfinance-{stamp}.json"
        json_file.write_text(services.backup_json(), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"JSON backup: {json_file}"))

        if shutil.which("pg_dump"):
            db = settings.DATABASES["default"]
            sql_file = folder / f"microfinance-{stamp}.sql"
            env = {"PGPASSWORD": str(db["PASSWORD"]), "PATH": "/usr/bin:/bin:/usr/local/bin"}
            cmd = [
                "pg_dump", "-h", str(db["HOST"]), "-p", str(db["PORT"]),
                "-U", str(db["USER"]), "-f", str(sql_file), str(db["NAME"]),
            ]
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if result.returncode != 0:
                raise CommandError("pg_dump failed: " + result.stderr.strip())
            self.stdout.write(self.style.SUCCESS(f"SQL backup:  {sql_file}"))
        else:
            self.stdout.write("pg_dump not found: only the JSON backup was made.")
        services.audit(None, "backup.command", detail=json_file.name)
