"""Loan review: what the model may see, what it may change, what is removed, limits, and that nothing is written."""
import json

from django.contrib.auth import get_user_model

from loans.models import AuditLog, LoanDecision
from loans.reconcile import providers

from .reconcile_base import snapshot
from .review_base import ReviewBase, live_env, model_says

FORBIDDEN_KEYS = {"gender", "sex", "age", "birth", "birth_date", "birthday", "nationality", "religion", "ethnicity", "race", "iin", "full_name", "name", "city", "phone"}


def keys_of(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k.lower()
            yield from keys_of(v)
    elif isinstance(value, list):
        for v in value:
            yield from keys_of(v)


class WhatTheModelSees(ReviewBase):
    def test_forbidden_fields_are_never_sent(self):
        loan = self.applied(name="Айгерим Бекова", city="Қарағанды", income=900_000)
        client = loan.client
        _, provider = self.live_review(loan, model_says())
        sent = provider.sent[0]
        file = json.loads(json.loads(sent)[1]["content"])  # the user message is the whole file
        self.assertFalse(FORBIDDEN_KEYS & set(keys_of(file)), set(keys_of(file)))
        for secret in (client.iin, client.full_name, client.city, client.phone, "Бекова", "Айгерим", "Қарағанды"):
            self.assertNotIn(secret, sent)
        self.assertIn(client.masked_iin, sent)  # the masked IIN is the only identifier
        self.assertIn("monthly_income_kzt", file["client"])

    def test_comments_of_earlier_decisions_are_never_sent(self):
        loan = self.applied()
        other = self.applied(name="Other")
        from loans import services
        services.decide(other.pk, self.s["officer2"], "reject", "secret comment of an officer")
        _, provider = self.live_review(loan, model_says())
        self.assertNotIn("secret comment", provider.sent[0])


class WhatIsRemoved(ReviewBase):
    def test_an_invented_amount_is_removed_and_a_true_one_stays(self):
        loan = self.applied(income=1_000_000, amount=100_000)
        out, _ = self.live_review(loan, model_says(
            summary="The client earns 850000 KZT per month.",
            flags=[{"field": "income", "text": "Income is 1000000.00 KZT."}, {"field": "amount", "text": "Asks for 7777777 KZT."}],
            questions_for_client=["Can you show a payslip for 999 KZT?", "Where do you work?"]))
        ai = out["ai"]
        self.assertEqual(ai["summary"], "")
        self.assertEqual([f["text"] for f in ai["flags"]], ["Income is 1000000.00 KZT."])
        self.assertEqual(ai["questions"], ["Where do you work?"])
        self.assertTrue(ai["notice"])  # the person is told that something was removed

    def test_a_size_in_words_is_removed(self):
        out, _ = self.live_review(self.applied(), model_says(flags=[{"field": "amount", "text": "The amount is over a million."}]))
        self.assertEqual(out["ai"]["flags"], [])

    def test_text_about_sex_age_nationality_religion_is_removed(self):
        texts = ["The client is a woman.", "The applicant's religion is unclear.", "His nationality is a concern.",
                 "Возраст клиента вызывает вопросы.", "Клиентің жынысы белгісіз."]
        out, _ = self.live_review(self.applied(), model_says(summary=texts[0], flags=[{"field": "income", "text": t} for t in texts[1:4]],
                                                              questions_for_client=texts[4:]))
        ai = out["ai"]
        self.assertEqual((ai["summary"], ai["flags"], ai["questions"]), ("", [], []))

    def test_a_flag_with_an_unknown_field_is_removed(self):
        out, _ = self.live_review(self.applied(), model_says(flags=[{"field": "religion", "text": "Something."}]))
        self.assertEqual(out["ai"]["flags"], [])

    def test_limits_of_the_answer(self):
        many = [{"field": "income", "text": f"Flag {i}."} for i in range(1, 3)] * 3  # 6 flags
        out, _ = self.live_review(self.applied(), model_says(summary="One. Two. Three. Four. Five.", flags=many,
                                                              questions_for_client=["A?", "B?", "C?", "D?", "E?"]))
        ai = out["ai"]
        self.assertLessEqual(len(ai["flags"]), 3)
        self.assertLessEqual(len(ai["questions"]), 3)
        self.assertLessEqual(ai["summary"].count("."), 3)


class ModelCanOnlyLower(ReviewBase):
    def test_a_better_verdict_is_ignored(self):
        loan = self.applied(income=100_000, amount=400_000)  # rules: risk
        out, _ = self.live_review(loan, model_says(verdict="ok", flags=[{"field": "income", "text": "Income looks fine."}]))
        self.assertEqual(out["verdict"], "risk")

    def test_a_worse_verdict_needs_a_flag_that_passed(self):
        loan = self.applied()  # rules: ok
        out, _ = self.live_review(loan, model_says(verdict="risk"))
        self.assertEqual(out["verdict"], "ok")  # no flag: ignored
        out, _ = self.live_review(self.applied(name="Second"), model_says(verdict="check", flags=[{"field": "income", "text": "Income should be checked."}]))
        self.assertEqual((out["base_verdict"], out["verdict"]), ("ok", "check"))

    def test_the_model_cannot_pick_a_client(self):
        """The tools have no argument: the file is the one of the loan in the URL. Another client's loan is never in the message."""
        mine, other = self.applied(name="Mine"), self.applied(name="Other One", amount=77_000)
        _, provider = self.live_review(mine, model_says())
        self.assertNotIn(f'"loan_id": {other.pk}', provider.sent[0].replace("\\", ""))


class Fallbacks(ReviewBase):
    def test_no_key_says_so(self):
        out = self.review(self.applied())  # stub: mode is off
        self.assertEqual((out["ai"]["status"], out["ai"]["reason_code"]), ("off", "mode_off"))
        self.assertIn("switched off", out["ai"]["reason"])
        self.assertTrue(out["formulas"]["affordability"]["formula"])

    def test_live_without_keys(self):
        with live_env():
            out = self.review(self.applied())
        self.assertEqual(out["ai"]["reason_code"], "no_key")

    def test_kazakh_stays_on_templates(self):
        out, provider = self.live_review(self.applied(), model_says(), lang="kk")
        self.assertEqual((provider.calls, out["ai"]["reason_code"]), (0, "language"))

    def test_provider_failure_and_bad_answer(self):
        out, _ = self.live_review(self.applied(), providers.ProviderError("fake: HTTP 500"))
        self.assertEqual((out["ai"]["status"], out["ai"]["reason_code"]), ("failed", "provider_failed"))
        out, _ = self.live_review(self.applied(name="B"), "bad_json")
        self.assertEqual((out["ai"]["status"], out["ai"]["reason_code"]), ("failed", "bad_output"))
        self.assertEqual(out["verdict"], "ok")  # the formulas stand

    def test_hourly_limit(self):
        with live_env(AI_CALLS_PER_HOUR=1):
            first = self.fresh_live(model_says())
            second = self.fresh_live(model_says())
        self.assertEqual(first["ai"]["status"], "ok")
        self.assertEqual((second["ai"]["status"], second["ai"]["reason_code"]), ("limit", "rate_limit"))
        self.assertIn("Try again in", second["ai"]["reason"])

    def test_daily_budget(self):
        AuditLog.objects.create(user=self.s["officer2"].user, action="loan.ai_review", detail="live ok tok=999999")
        with live_env(AI_DAILY_TOKEN_BUDGET=1000):
            out = self.fresh_live(model_says())
        self.assertEqual(out["ai"]["reason_code"], "budget")

    def test_texts_follow_the_language(self):
        loan = self.applied(income=100_000, amount=400_000)
        ru = self.review(loan, lang="ru")
        self.assertIn("Платёж", ru["formulas"]["affordability"]["formula"])
        self.assertIn("выключен", ru["ai"]["reason"])
        kk = self.review(loan, lang="kk")
        self.assertIn("Төлем", kk["formulas"]["affordability"]["formula"])


class WritesNothing(ReviewBase):
    def test_only_one_audit_line_is_written(self):
        loan = self.applied()
        before, decisions, audits = snapshot(), LoanDecision.objects.count(), AuditLog.objects.count()
        self.review(loan)  # the AI is off: a page view writes nothing (it filled the audit feed of the admin)
        self.live_review(loan, model_says(summary="Fine.", flags=[{"field": "income", "text": "Income is low."}]))
        self.assertEqual(snapshot(), before)
        self.assertEqual(LoanDecision.objects.count(), decisions)
        self.assertEqual(AuditLog.objects.count(), audits + 1)  # only the call of the model
        self.assertEqual(AuditLog.objects.filter(action="loan.ai_review").count(), 1)


class ReviewEndpoint(ReviewBase):
    def url(self, loan):
        return f"/api/loans/{loan.pk}/ai-review/"

    def test_staff_get_the_block(self):
        loan = self.applied()
        for user in ("officer1", "officer2", "risk", "admin"):
            response = self.as_user(user).get(self.url(loan))
            self.assertEqual(response.status_code, 200, user)
        body = response.json()
        self.assertEqual(set(body), {"loan_id", "verdict", "base_verdict", "mode", "formulas", "ai"})

    def test_collector_and_client_are_refused(self):
        loan = self.applied()
        for user in ("collector", "anna"):
            self.assert_error(self.as_user(user).get(self.url(loan)), 403)
        self.assertEqual(self.as_user().get(self.url(loan)).status_code, 403)

    def test_unknown_loan_and_a_loan_that_is_not_waiting(self):
        self.assertEqual(self.as_user("officer2").get("/api/loans/999999/ai-review/").status_code, 404)
        self.assert_error(self.as_user("officer2").get(self.url(self.loan_a)), 400)

    def test_it_follows_the_language_header(self):
        loan = self.applied()
        body = self.as_user("officer2", lang="ru").get(self.url(loan)).json()
        self.assertIn("Платёж", body["formulas"]["affordability"]["formula"])
