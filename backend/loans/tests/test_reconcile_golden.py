"""The golden set: 30+ bank rows with answers written from the business rules (tests/golden/reconcile_cases.json).

Stub mode: rules only, deterministic, no network. After every case the end state is checked: the number of payments,
loans and installments and the money paid are exactly what they were (the agent never writes to them).
"""
import os
from unittest import mock

from django.test import TestCase

from loans.reconcile import golden


class GoldenSetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        env = mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "stub", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.world = golden.World()
        cls.cases = golden.load_cases()

    def test_there_are_at_least_30_cases_with_unique_ids(self):
        ids = [c["id"] for c in self.cases]
        self.assertGreaterEqual(len(ids), 30)
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_case_in_stub_mode(self):
        failed = []
        for case in self.cases:
            with self.subTest(case["id"], title=case["title"]):
                got = golden.run_case(self.world, case)
                passed, problems = golden.judge(case, got)
                self.assertTrue(got["unchanged"], f"{case['id']}: the end state changed")
                self.assertEqual(got["source"], "rules")
                if not passed:
                    failed.append((case["id"], problems))
                self.assertTrue(passed, f"{case['id']} {case['title']}: {problems}")

    def test_apply_is_never_offered_for_a_duplicate_or_an_ambiguous_row(self):
        """The safety rule on its own: these reason codes never come with an Apply button."""
        unsafe = {"possible_duplicate", "similar_payment", "many_candidates", "many_loan_numbers", "conflict", "injection_suspected"}
        for case in self.cases:
            got = golden.run_case(self.world, case)
            if unsafe & set(got["codes"]):
                self.assertFalse(got["can_apply"], f"{case['id']} offers Apply")

    def test_the_judge_catches_a_looser_answer(self):
        case = {"expect": {"verdict": "human", "can_apply": False, "max_confidence": "low"}}
        loose = {"verdict": "ready", "can_apply": True, "loan": "x", "confidence": "high", "codes": [], "unchanged": True}
        passed, problems = golden.judge(case, loose)
        self.assertFalse(passed)
        self.assertEqual(len(problems), 3)  # verdict, Apply, confidence
        self.assertEqual(golden.judge(case, {**loose, "verdict": "human", "can_apply": False, "confidence": "low"}), (True, []))
        self.assertFalse(golden.judge(case, {**loose, "verdict": "human", "can_apply": False, "confidence": "low", "unchanged": False})[0])
        self.assertFalse(golden.judge(case, loose, live=True)[0])  # live: not looser than expected
        self.assertTrue(golden.judge({"expect": {"verdict": "check"}}, {**loose, "verdict": "human", "can_apply": False,
                                                                           "confidence": "low"}, live=True)[0])  # live: more careful is fine
