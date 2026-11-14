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
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        json_file = folder / f"microfinance-{stamp}.json"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            json_file.write_text(services.backup_json(), encoding="utf-8")
        except OSError as exc:  # a read-only or missing folder (for example on a hosting service)
            raise CommandError(
                f"Cannot write the backup into {folder} ({exc.strerror or exc}). Use --dir with a folder "
                "you can write to, or download the JSON file on the Backup page."
            )
        self.stdout.write(self.style.SUCCESS(f"JSON backup: {json_file}"))
        services.audit(None, "backup.command", detail=json_file.name)

        pg_dump = shutil.which("pg_dump")
        if pg_dump:
            self.sql_backup(pg_dump, folder / f"microfinance-{stamp}.sql")
        else:
            self.stdout.write("pg_dump not found: only the JSON backup was made.")

    def sql_backup(self, pg_dump, sql_file):
        db = settings.DATABASES["default"]
        env = {"PGPASSWORD": str(db["PASSWORD"]), "PATH": "/usr/bin:/bin:/usr/local/bin"}
        if db.get("OPTIONS", {}).get("sslmode"):
            env["PGSSLMODE"] = db["OPTIONS"]["sslmode"]
        # pg_dump is started by its full path: the short PATH above may not contain it.
        cmd = [pg_dump, "-h", str(db["HOST"]), "-U", str(db["USER"]), "-f", str(sql_file)]
        if db["PORT"]:  # a DATABASE_URL (Neon) has no port: pg_dump then uses its default
            cmd += ["-p", str(db["PORT"])]
        cmd.append(str(db["NAME"]))
        try:
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        except OSError as exc:
            raise CommandError(f"pg_dump could not start ({exc}). The JSON backup was made.")
        if result.returncode != 0:
            raise CommandError("pg_dump failed (the JSON backup was made): " + result.stderr.strip())
        self.stdout.write(self.style.SUCCESS(f"SQL backup:  {sql_file}"))
