"""The command reconcile_eval: stub table, no data left behind, live mode refuses without keys."""
import os
import tempfile
from io import StringIO
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase

from loans.models import AiReconcileRun, Loan, Payment, UnmatchedPayment
from loans.reconcile import golden


class EvalCommandTests(TestCase):
    def run_eval(self, *args):
        out = StringIO()
        with mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""}):
            call_command("reconcile_eval", *args, stdout=out, stderr=StringIO())
        return out.getvalue()

    def test_stub_table_has_a_line_per_case_and_all_pass(self):
        text = self.run_eval()
        self.assertIn("| case | title | expected | got | pass |", text)
        cases = golden.load_cases()
        for case in cases:
            self.assertIn(f"| {case['id']} |", text)
        self.assertIn(f"{len(cases)} of {len(cases)} cases passed (stub).", text)
        self.assertIn("(known gap)", text)

    def test_nothing_is_left_in_the_database(self):
        before = (Loan.objects.count(), Payment.objects.count(), UnmatchedPayment.objects.count(), AiReconcileRun.objects.count())
        self.run_eval()
        self.assertEqual((Loan.objects.count(), Payment.objects.count(), UnmatchedPayment.objects.count(), AiReconcileRun.objects.count()), before)

    def test_out_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "eval.md")
            self.run_eval("--out", path)
            self.assertIn("cases passed (stub)", open(path, encoding="utf-8").read())

    def test_live_without_keys_says_unverified_and_runs_nothing(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "", "MISTRAL_API_KEY": ""}):
            with self.assertRaisesMessage(CommandError, "UNVERIFIED"):
                call_command("reconcile_eval", "--live", stdout=StringIO())
        self.assertEqual(UnmatchedPayment.objects.count(), 0)

    def test_live_with_a_fake_provider_reports_counts_and_range(self):
        from loans.reconcile import providers
        chain = providers.Chain([providers.FakeProvider([{"role": "assistant", "content": "no json"}] * 300)])
        out = StringIO()
        cases = golden.load_cases()[:3]
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}), mock.patch.object(providers, "default_chain", return_value=chain), \
                mock.patch.object(golden, "load_cases", return_value=cases):
            call_command("reconcile_eval", "--live", "--runs", "2", "--sleep", "0", stdout=out, stderr=StringIO())
        text = out.getvalue()
        self.assertIn("x2", text)  # per case: how many runs gave which verdict
        self.assertIn("/2 |", text)  # passes out of runs
