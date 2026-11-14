"""The backup command gives a clear message (no traceback) where the server cannot help it."""
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from loans.models import AuditLog


def run_backup(folder):
    out = StringIO()
    call_command("backup", dir=str(folder), stdout=out)
    return out.getvalue()


class BackupErrorTests(TestCase):
    def test_no_pg_dump_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("shutil.which", return_value=None):
            text = run_backup(folder)
            self.assertEqual(len(list(Path(folder).glob("*.json"))), 1)
        self.assertIn("pg_dump not found", text)

    def test_the_folder_is_created_when_it_is_missing(self):
        with tempfile.TemporaryDirectory() as base, mock.patch("shutil.which", return_value=None):
            run_backup(Path(base) / "a" / "b")
            self.assertEqual(len(list((Path(base) / "a" / "b").glob("*.json"))), 1)

    def test_a_folder_that_cannot_be_written_gives_a_clear_message(self):
        with tempfile.TemporaryDirectory() as base:
            blocker = Path(base) / "file"
            blocker.write_text("x")  # a folder cannot be made inside a file
            with self.assertRaises(CommandError) as ctx:
                run_backup(blocker / "backups")
        self.assertIn("Cannot write the backup", str(ctx.exception))
        self.assertIn("Backup page", str(ctx.exception))

    def test_pg_dump_is_started_by_its_full_path_without_an_empty_port(self):
        db = {"NAME": "neondb", "USER": "u", "PASSWORD": "p", "HOST": "ep-1.neon.tech", "PORT": "",
              "OPTIONS": {"sslmode": "require"}}
        done = mock.Mock(returncode=0, stderr="")
        with tempfile.TemporaryDirectory() as folder, override_settings(DATABASES={"default": db}):
            with mock.patch("shutil.which", return_value="/opt/pg/bin/pg_dump"), \
                    mock.patch("subprocess.run", return_value=done) as run:
                run_backup(folder)
        cmd, env = run.call_args.args[0], run.call_args.kwargs["env"]
        self.assertEqual(cmd[0], "/opt/pg/bin/pg_dump")  # not just "pg_dump"
        self.assertNotIn("-p", cmd)
        self.assertEqual(cmd[-1], "neondb")
        self.assertEqual((env["PGPASSWORD"], env["PGSSLMODE"]), ("p", "require"))

    def test_the_port_is_passed_when_there_is_one(self):
        db = {"NAME": "d", "USER": "u", "PASSWORD": "p", "HOST": "h", "PORT": "5433"}
        with tempfile.TemporaryDirectory() as folder, override_settings(DATABASES={"default": db}):
            with mock.patch("shutil.which", return_value="/x/pg_dump"), \
                    mock.patch("subprocess.run", return_value=mock.Mock(returncode=0, stderr="")) as run:
                run_backup(folder)
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("-p") + 1], "5433")
        self.assertNotIn("PGSSLMODE", run.call_args.kwargs["env"])

    def test_a_pg_dump_that_cannot_start_or_fails_is_a_clear_error_after_the_json_is_saved(self):
        for problem in (OSError("no permission"), mock.Mock(returncode=1, stderr="server version mismatch")):
            kwargs = {"side_effect": problem} if isinstance(problem, OSError) else {"return_value": problem}
            with tempfile.TemporaryDirectory() as folder, mock.patch("shutil.which", return_value="/x/pg_dump"), \
                    mock.patch("subprocess.run", **kwargs):
                with self.assertRaises(CommandError) as ctx:
                    run_backup(folder)
                self.assertIn("JSON backup was made", str(ctx.exception))
                self.assertEqual(len(list(Path(folder).glob("*.json"))), 1)

    def test_the_backup_is_written_to_the_audit_log_even_when_pg_dump_fails(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("shutil.which", return_value="/x/pg_dump"), \
                mock.patch("subprocess.run", return_value=mock.Mock(returncode=1, stderr="boom")):
            with self.assertRaises(CommandError):
                run_backup(folder)
        self.assertTrue(AuditLog.objects.filter(action="backup.command").exists())
