"""The labels "AI helped" / "AI confirmed": only a checked answer that DIFFERS from rules only says "helped"."""
import os
from unittest import mock

from django.test import TestCase

from loans.reconcile import golden, providers

from .reconcile_fakes import final


class AiEffectTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        env = mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "live", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.world = golden.World()
        cls.cases = {c["id"]: c for c in golden.load_cases()}

    def run_case(self, case_id, *steps):
        chain = providers.Chain([providers.FakeProvider(list(steps))])
        with mock.patch("loans.reconcile.config.calls_per_hour", return_value=1000):
            return golden.compare_case(self.world, self.cases[case_id], chain=chain)

    def test_a_model_that_agrees_with_the_rules_confirms(self):
        row = self.run_case("G03", final("needs_human", None, "low", ["Other amount."], []))  # rules: a person decides
        self.assertEqual((row["rules"], row["ai"], row["effect"]), ("human", "human", "confirmed"))

    def test_a_model_that_makes_it_more_careful_helped(self):
        row = self.run_case("G02", final("needs_human", None, "low", ["Not sure."], []))  # rules: check (post to loan)
        self.assertEqual((row["rules"], row["ai"], row["effect"]), ("check", "human", "helped"))
        self.assertFalse(row["looser"])

    def test_a_template_run_has_no_effect(self):
        with mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "stub"}):
            row = golden.compare_case(self.world, self.cases["G02"])
        self.assertEqual((row["effect"], row["source"]), ("none", "rules"))
