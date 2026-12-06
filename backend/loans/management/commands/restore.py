"""Restore data from a JSON backup made by the backup command."""
import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction

TABLES = [
    "audit_log", "unmatched_payments", "loan_changes", "payments", "installments",
    "loan_decisions", "loans", "loan_products", "clients", "employees",
]


class Command(BaseCommand):
    help = "Wipes the loans tables and loads a JSON backup. Asks for --yes."

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--yes", action="store_true", help="Do not ask for confirmation.")

    def handle(self, *args, **opts):
        path = Path(opts["file"])
        if not path.is_file():
            raise CommandError(f"File not found: {path}")
        self.check_backup(path)  # before the wipe: an empty or foreign file must not erase the data
        if not opts["yes"]:
            answer = input("This replaces the current loans data. Type YES to continue: ")
            if answer.strip() != "YES":
                raise CommandError("Cancelled.")
        with transaction.atomic(), connection.cursor() as cur:
            cur.execute("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY CASCADE")
            self.free_usernames(path)
            cur.execute("SET LOCAL mf.restore = 'on'")  # old rows come in any order: the insert rules of the database wait
            try:
                call_command("loaddata", str(path), verbosity=0)
            except Exception as exc:  # the transaction is undone: the old data stays
                raise CommandError(f"The backup could not be loaded, nothing was changed: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Restored from {path}"))

    def check_backup(self, path):
        """A real backup has at least one employee and one loan product (an admin must be able to log in)."""
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"The file is not a readable backup: {exc}")
        models = {i.get("model") for i in items if isinstance(i, dict)} if isinstance(items, list) else set()
        missing = {"auth.user", "loans.employee", "loans.loanproduct"} - models
        if missing:
            raise CommandError(f"This is not a backup of this system (missing: {', '.join(sorted(missing))}). Nothing was changed.")

    def free_usernames(self, path):
        """The file holds the users with their ids. A user with the same name but ANOTHER id (for example after seed_demo --reset)
        would stop the load with a duplicate-name error, so that user is removed first. The employee and client rows were wiped above."""
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"The file is not a readable backup: {exc}")
        users = [i for i in items if isinstance(i, dict) and i.get("model") == "auth.user"]
        for item in users:
            name = (item.get("fields") or {}).get("username")
            if name:
                get_user_model().objects.filter(username=name).exclude(pk=item.get("pk")).delete()
