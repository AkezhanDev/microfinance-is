"""Create the database roles (sql/db_roles.sql) and show what each role can do.

    python manage.py db_roles            # create / refresh the roles
    python manage.py db_roles --check    # demo for the defense: allowed and denied reads

Needs a database user that may create roles (in Docker this is already true).
"""
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, CommandError
from django.db import DatabaseError, ProgrammingError, connection, transaction

CHECKS = [
    # (role, sql, should work?)
    ("mf_collector", "SELECT loan_id, full_name, phone, overdue_amount, days_past_due FROM collector_late_list LIMIT 3", True),
    ("mf_collector", "SELECT * FROM clients LIMIT 1", False),
    ("mf_readonly", "SELECT loan_id, status, amount_kzt FROM loans LIMIT 3", True),
    ("mf_readonly", "SELECT * FROM auth_user LIMIT 1", False),
    ("mf_readonly", "UPDATE loans SET amount_kzt = 1", False),
    ("mf_readonly", "SELECT * FROM payment_intents LIMIT 1", False),
    ("mf_collector", "SELECT * FROM payment_intents LIMIT 1", False),
    ("mf_readonly", "SELECT * FROM ai_reconcile_runs LIMIT 1", False),
    ("mf_collector", "SELECT * FROM ai_reconcile_runs LIMIT 1", False),
]


class Command(BaseCommand):
    help = "Creates the database roles mf_collector and mf_readonly. Use --check to test them."

    def add_arguments(self, parser):
        parser.add_argument("--check", action="store_true", help="Only show what each role can do.")

    def handle(self, *args, **opts):
        if not opts["check"]:
            script = (Path(settings.BASE_DIR) / "sql" / "db_roles.sql").read_text(encoding="utf-8")
            try:
                with connection.cursor() as cur:
                    cur.execute(script)
            except DatabaseError as exc:
                raise CommandError(
                    "The database user cannot create roles. Run the script as a superuser:\n"
                    "  psql -U postgres -d microfinance -f sql/db_roles.sql\n"
                    f"({exc})"
                )
            self.stdout.write(self.style.SUCCESS("Roles mf_collector and mf_readonly are ready."))
        self.run_checks()

    # Not named "check": Django's BaseCommand already has check() and runs it before handle().
    def run_checks(self):
        ok = True
        for role, sql, should_work in CHECKS:
            try:
                with transaction.atomic():  # a failed command must not break the next one
                    with connection.cursor() as cur:
                        try:
                            cur.execute(f"SET LOCAL ROLE {role}")
                        except ProgrammingError as exc:
                            raise CommandError(
                                f"The database user cannot act as {role}. Use a superuser "
                                f"(in Docker this is already true).\n({exc})"
                            )
                        try:
                            cur.execute(sql)
                            rows = cur.fetchall() if cur.description else []
                            worked = True
                        except ProgrammingError as exc:  # "permission denied" arrives as this error
                            worked, rows = False, [str(exc).splitlines()[0]]
                    transaction.set_rollback(True)  # never keep changes from a check
            except DatabaseError as exc:
                raise CommandError(f"Database error: {exc}")
            good = worked == should_work
            ok = ok and good
            mark = self.style.SUCCESS("OK  ") if good else self.style.ERROR("FAIL")
            wanted = "allowed" if should_work else "must be denied"
            self.stdout.write(f"{mark} {role:12} {wanted:15} {sql[:70]}")
            if worked and should_work:
                for row in rows:
                    self.stdout.write(f"       {row}")
            elif not worked:
                self.stdout.write(f"       -> {rows[0]}")
        if not ok:
            raise CommandError("A role check failed.")
