"""Restore data from a JSON backup made by the backup command."""
from pathlib import Path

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
        if not opts["yes"]:
            answer = input("This replaces the current loans data. Type YES to continue: ")
            if answer.strip() != "YES":
                raise CommandError("Cancelled.")
        with transaction.atomic(), connection.cursor() as cur:
            cur.execute("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY CASCADE")
            cur.execute("SET LOCAL mf.restore = 'on'")  # old rows come in any order: the insert rules of the database wait
            call_command("loaddata", str(path), verbosity=0)
        self.stdout.write(self.style.SUCCESS(f"Restored from {path}"))
