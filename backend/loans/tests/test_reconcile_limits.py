"""Limits of the helper that the audit asked for: force, the hourly cap, the list of latest runs, the batch time."""
import os
from unittest import mock

from rest_framework.exceptions import Throttled

from loans.models import AiReconcileRun
from loans.reconcile import config, service
from loans.reconcile.providers import FakeProvider

from .reconcile_base import ReconcileBase, make_row
from .reconcile_fakes import final, live_env, tool_call


class LimitTests(ReconcileBase):
    def setUp(self):
        super().setUp()
        self.row = make_row(raw_loan_ref=str(self.l_aig.pk), description="Aigerim")

    def model(self):
        return FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}),
                             final("post_to_loan", self.l_aig.pk, "medium", [f"The row names loan {self.l_aig.pk}."])])

    def suggest(self, chain, **kw):
        return service.suggest(self.collector, self.row.pk, "en", provider_chain=chain, **kw)

    def test_force_cannot_make_new_template_runs(self):
        first = self.suggest([])
        for _ in range(5):
            again = self.suggest([], force=True)  # the model is not used: the answer cannot change
            self.assertEqual(again["run_id"], first["run_id"])
        self.assertEqual(AiReconcileRun.objects.filter(unmatched=self.row).count(), 1)

    def test_force_on_a_model_run_makes_a_new_run_and_the_list_shows_only_the_newest(self):
        with live_env():
            self.suggest([self.model()])
            newest = self.suggest([self.model()], force=True)
            found = service.latest_results([self.row.pk], "en")
        self.assertEqual(AiReconcileRun.objects.filter(unmatched=self.row).count(), 2)
        self.assertEqual(list(found), [self.row.pk])
        self.assertEqual(found[self.row.pk]["run_id"], newest["run_id"])

    def test_every_kind_of_run_has_an_hourly_cap(self):
        rows = [make_row(raw_loan_ref=str(self.l_aig.pk)) for _ in range(3)]
        with mock.patch.dict(os.environ, {"AI_ANY_RUNS_PER_HOUR": "2"}):
            for row in rows[:2]:
                service.suggest(self.collector, row.pk, "en", provider_chain=[])
            with self.assertRaises(Throttled):
                service.suggest(self.collector, rows[2].pk, "en", provider_chain=[])

    def test_the_batch_time_cannot_be_set_above_what_the_worker_can_take(self):
        with mock.patch.dict(os.environ, {"AI_BATCH_SECONDS": "15"}):
            self.assertEqual(config.batch_seconds(), 8)
        with mock.patch.dict(os.environ, {"AI_BATCH_SECONDS": "3"}):
            self.assertEqual(config.batch_seconds(), 3)

    def test_when_every_text_of_the_model_is_removed_the_template_reasons_are_shown(self):
        lying = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}),
                              final("post_to_loan", self.l_aig.pk, "medium", ["The balance is exactly 555 555.55 KZT."])])
        with live_env():
            result = self.suggest([lying])
        self.assertEqual(result["fallback_reason"], "unverified_text")
        self.assertTrue(result["reasons"])
        self.assertNotIn("could not be verified", " ".join(result["reasons"]))
        self.assertTrue(any("could not be verified" in r for r in result["risks"]))
