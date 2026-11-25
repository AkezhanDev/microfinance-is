"""Possible duplicates, name + initial + installment, configurable limits and the provider's token headers. No network."""
import io
import os
import urllib.error
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.utils import timezone

from loans import services
from loans.models import AiReconcileRun, UnmatchedPayment
from loans.reconcile import config, memo, providers, rules, service
from loans.reconcile.providers import FakeProvider

from .helpers import ago, make_active_loan
from .reconcile_base import ReconcileBase, make_row
from .reconcile_fakes import final, live_env, tool_call


class DuplicateRuleTests(ReconcileBase):
    def rule(self, **kw):
        return rules.rule_suggestion(make_row(**kw))

    def assert_possible_duplicate(self, found):
        self.assertNotEqual(found["action"], "post_to_loan")
        self.assertEqual(found["confidence"], "low")
        self.assertIn("possible_duplicate", found["codes"])
        for lang, word in (("en", "uplicate"), ("ru", "дубликат"), ("kk", "Қайталану")):
            risks = memo.render(found["codes"], found["loan_id"], lang)[1]
            self.assertTrue(any(word in r for r in risks), (lang, risks))

    def test_marker_in_the_text_seitkali_marat_contract_repeat_payment(self):
        found = self.rule(description=f"Seitkali Marat contract {self.l_mar.pk} repeat payment", amount_kzt=self.installment(self.l_mar))
        self.assertEqual((found["action"], found["confidence"], found["loan_id"]), ("needs_human", "low", self.l_mar.pk))
        self.assert_possible_duplicate(found)
        self.assertIn("A person must decide", " ".join(memo.render(found["codes"], found["loan_id"], "en")[1]))

    def test_every_marker_in_every_language(self):
        for word in ("repeat", "Repeated", "duplicate", "повтор", "Повторный платёж", "дубль", "дубликат", "қайталау"):
            found = self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=self.installment(self.l_aig), description=f"оплата {word}")
            self.assert_possible_duplicate(found)

    def test_a_text_without_a_marker_is_not_flagged(self):
        found = self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=self.installment(self.l_aig), description="Aigerim Bekova monthly")
        self.assertEqual(found["action"], "post_to_loan")

    def test_another_open_row_for_the_same_loan_and_amount_within_three_days(self):
        amount = self.installment(self.l_aig)
        make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(5), bank_ref="OPEN-A")
        self.assert_possible_duplicate(self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(3)))  # 2 days later
        self.assert_possible_duplicate(self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(2)))  # 3 days: still near

    def test_an_open_row_outside_three_days_or_for_another_amount_or_loan_is_not_a_duplicate(self):
        amount = self.installment(self.l_aig)
        make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(8), bank_ref="FAR")
        make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount + 1, paid_at=ago(3), bank_ref="OTHER-AMOUNT")
        make_row(raw_loan_ref=str(self.l_mar.pk), amount_kzt=amount, paid_at=ago(3), bank_ref="OTHER-LOAN")
        found = self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(3))
        self.assertEqual(found["action"], "post_to_loan")

    def test_a_closed_row_is_not_an_open_duplicate(self):
        amount = self.installment(self.l_aig)
        old = make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(3))
        UnmatchedPayment.objects.filter(pk=old.pk).update(status="dismissed")
        self.assertEqual(self.rule(raw_loan_ref=str(self.l_aig.pk), amount_kzt=amount, paid_at=ago(3))["action"], "post_to_loan")

    def test_a_posted_payment_makes_a_low_possible_duplicate(self):
        services.post_payment(self.l_mar.pk, Decimal("10000"), ago(3), "PD-1", None)
        found = self.rule(raw_loan_ref=str(self.l_mar.pk), amount_kzt=Decimal("10000"), paid_at=ago(3))
        self.assertEqual((found["action"], found["confidence"]), ("likely_duplicate", "low"))
        self.assertIn("possible_duplicate", found["codes"])

    def test_the_model_cannot_turn_a_possible_duplicate_into_a_post(self):
        row = make_row(description=f"Seitkali Marat contract {self.l_mar.pk} repeat payment", amount_kzt=self.installment(self.l_mar))
        model = FakeProvider([tool_call("get_loan", {"loan_id": self.l_mar.pk}),
                              final("post_to_loan", self.l_mar.pk, "high", [f"Loan {self.l_mar.pk} is right."])])
        with live_env():
            result = service.suggest(self.collector, row.pk, "en", provider_chain=[model])
        self.assertEqual((result["action"], result["confidence"]), ("needs_human", "low"))
        self.assertTrue(any("uplicate" in r for r in result["risks"]))


class ManyLoanNumbersTests(ReconcileBase):
    def text(self):
        return f"Dana Omarova payment for loan {self.l_dana.pk} and loan {self.l_dana_new.pk}"

    def test_two_loan_numbers_need_a_person_in_every_language(self):
        row = make_row(description=self.text(), amount_kzt=self.installment(self.l_dana))
        found = rules.rule_suggestion(row)
        self.assertEqual((found["action"], found["confidence"], found["loan_id"]), ("needs_human", "low", None))
        self.assertIn("many_loan_numbers", found["codes"])
        for lang, word in (("en", "Several loan numbers"), ("ru", "Несколько номеров займа"), ("kk", "бірнеше несие нөмірі")):
            risks = memo.render(found["codes"], None, lang)[1]
            self.assertTrue(any(word in r for r in risks), (lang, risks))

    def test_one_number_repeated_is_still_one_loan(self):
        row = make_row(description=f"Dana Omarova loan {self.l_dana.pk} and loan {self.l_dana.pk}", amount_kzt=self.installment(self.l_dana))
        self.assertNotIn("many_loan_numbers", rules.rule_suggestion(row)["codes"])

    def test_the_model_cannot_turn_it_into_a_post(self):
        row = make_row(description=self.text(), amount_kzt=self.installment(self.l_dana))
        model = FakeProvider([tool_call("get_loan", {"loan_id": self.l_dana.pk}),
                              final("post_to_loan", self.l_dana.pk, "high", [f"Loan {self.l_dana.pk} is right."])])
        with live_env():
            result = service.suggest(self.collector, row.pk, "en", provider_chain=[model])
        self.assertEqual((result["action"], result["confidence"]), ("needs_human", "low"))
        self.assertTrue(any("Several loan numbers" in r for r in result["risks"]))


class NameInitialAmountTests(ReconcileBase):
    def rule(self, **kw):
        return rules.rule_suggestion(make_row(**kw))

    def test_surname_initial_and_russian_words_with_the_installment_amount(self):
        amount = self.installment(self.l_dana)
        for text in (f"D. Omarova ежемесячный взнос {amount}", f"Д. Omarova ежемесячный взнос {amount}", f"Омарова Д. платёж {amount}"):
            found = self.rule(description=text, amount_kzt=amount)
            self.assertEqual((found["action"], found["loan_id"], found["confidence"]), ("post_to_loan", self.l_dana.pk, "medium"), text)
            UnmatchedPayment.objects.update(status="dismissed")  # the row above is not an open duplicate of the next text

    def test_the_exact_amount_is_compared_as_decimal(self):
        amount = self.installment(self.l_dana)
        found = self.rule(description="D. Omarova ежемесячный взнос", amount_kzt=amount + Decimal("0.01"))
        self.assertEqual((found["action"], found["confidence"]), ("needs_human", "low"))
        self.assertIn("amount_not_installment", found["codes"])

    def test_two_active_loans_of_the_client_need_a_person(self):
        make_active_loan(self.s, self.dana, self.product, 100_000, 3, disbursed=ago(10))
        found = self.rule(description="D. Omarova ежемесячный взнос", amount_kzt=self.installment(self.l_dana))
        self.assertEqual((found["action"], found["loan_id"]), ("needs_human", None))

    def test_the_initial_of_another_first_name_is_not_a_match(self):
        found = self.rule(description="K. Omarova ежемесячный взнос", amount_kzt=self.installment(self.l_dana))
        self.assertEqual(found["action"], "needs_human")

    def test_a_loan_number_does_not_need_the_installment_rule(self):
        found = self.rule(raw_loan_ref=str(self.l_dana.pk), amount_kzt=Decimal("1234.56"))
        self.assertEqual(found["action"], "post_to_loan")  # only a name needs the exact installment


class LimitConfigTests(ReconcileBase):
    def test_defaults_and_env(self):
        self.assertEqual((config.calls_per_hour(), config.any_runs_per_hour(), config.batch_limit(), config.daily_token_budget()), (30, 300, 5, 150_000))
        env = {"AI_CALLS_PER_HOUR": "7", "AI_ANY_RUNS_PER_HOUR": "9", "AI_BATCH_LIMIT": "2", "AI_DAILY_TOKEN_BUDGET": "1000"}
        with mock.patch.dict(os.environ, env):
            self.assertEqual((config.calls_per_hour(), config.any_runs_per_hour(), config.batch_limit(), config.daily_token_budget()), (7, 9, 2, 1000))
        with mock.patch.dict(os.environ, {"AI_CALLS_PER_HOUR": "abc", "AI_BATCH_LIMIT": "0"}):
            self.assertEqual((config.calls_per_hour(), config.batch_limit()), (30, 1))

    def test_the_daily_budget_still_stops_the_model(self):
        row = make_row(raw_loan_ref=str(self.l_aig.pk))
        AiReconcileRun.objects.create(unmatched=row, created_by=self.collector, language="en", input_hash="h", mode="live",
                                      prompt_tokens=200, completion_tokens=0, result={})
        other = make_row(raw_loan_ref=str(self.l_aig.pk), description="other")
        with live_env(AI_DAILY_TOKEN_BUDGET=100):
            result = service.suggest(self.collector, other.pk, "en", provider_chain=[FakeProvider([])])
        self.assertEqual(result["fallback_reason"], "budget")

    def test_the_429_tells_how_many_seconds_to_wait(self):
        row = make_row(raw_loan_ref=str(self.l_aig.pk))
        run = AiReconcileRun.objects.create(unmatched=row, created_by=self.collector, language="en", input_hash="h", mode="live", result={})
        AiReconcileRun.objects.filter(pk=run.pk).update(created_at=timezone.now() - timedelta(minutes=50))
        with live_env(AI_CALLS_PER_HOUR=1), mock.patch.object(providers, "default_chain", side_effect=lambda: providers.Chain([FakeProvider([])])):
            response = self.as_user("collector").post(f"/api/payments/unmatched/{row.pk}/ai-suggest/", {"force": True}, format="json")
        self.assertEqual(response.status_code, 429)
        wait = int(response["Retry-After"])
        self.assertTrue(500 < wait <= 601, wait)  # the hour of the oldest run ends in about 10 minutes
        self.assertIn(str(wait), response.json()["detail"])


class Headers(io.BytesIO):
    """A response with headers."""

    def __init__(self, body, headers):
        super().__init__(body)
        self.headers = headers

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TokenHeaderTests(ReconcileBase):
    def setUp(self):
        super().setUp()
        providers.LIMITS.clear()
        self.addCleanup(providers.LIMITS.clear)
        self.msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "{}"}]

    def answer(self, headers):
        body = b'{"choices":[{"message":{"role":"assistant","content":"hi"}}],"usage":{"prompt_tokens":5,"completion_tokens":2}}'
        return Headers(body, headers)

    def chain(self, mistral=True):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "gk-1", "MISTRAL_API_KEY": "mk-2" if mistral else ""}):
            return providers.default_chain()

    def test_seconds_of(self):
        for text, value in (("7.66s", 7.66), ("2m59.56s", 179.56), ("1h2m3s", 3723), ("30", 30), ("250ms", 0.25), ("1m", 60)):
            self.assertAlmostEqual(providers.seconds_of(text), value, places=2, msg=text)
        for text in ("", None, "soon", "m"):
            self.assertIsNone(providers.seconds_of(text))

    def test_few_tokens_left_sends_the_next_call_straight_to_mistral(self):
        urls = []

        def fake(request, timeout=None):
            urls.append("groq" if "groq" in request.full_url else "mistral")
            low = {"x-ratelimit-remaining-tokens": "100", "x-ratelimit-reset-tokens": "20s"}
            return self.answer(low if "groq" in request.full_url else {})

        with mock.patch("urllib.request.urlopen", side_effect=fake):
            first = self.chain().complete(self.msgs, [], "auto", 5, 500)
            second = self.chain().complete(self.msgs, [], "auto", 5, 500)
        self.assertEqual((first.provider, second.provider), ("groq", "mistral"))
        self.assertEqual(urls, ["groq", "mistral"])  # the second call never asked Groq

    def test_enough_tokens_left_keeps_groq(self):
        headers = {"x-ratelimit-remaining-tokens": "7000", "x-ratelimit-reset-tokens": "5s"}
        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: self.answer(headers)):
            self.chain().complete(self.msgs, [], "auto", 5, 500)
            self.assertEqual(self.chain().complete(self.msgs, [], "auto", 5, 500).provider, "groq")

    def test_a_429_with_retry_after_blocks_groq_until_the_time_has_passed(self):
        calls = []

        def fake(request, timeout=None):
            calls.append("groq" if "groq" in request.full_url else "mistral")
            if "groq" in request.full_url:
                raise urllib.error.HTTPError(request.full_url, 429, "x", {"retry-after": "20"}, io.BytesIO(b"{}"))
            return self.answer({})

        with mock.patch("urllib.request.urlopen", side_effect=fake):
            self.assertEqual(self.chain().complete(self.msgs, [], "auto", 5, 500).provider, "mistral")
            self.assertEqual(self.chain().complete(self.msgs, [], "auto", 5, 500).provider, "mistral")
            self.assertEqual(calls, ["groq", "mistral", "mistral"])  # the second run did not call Groq
            real = providers.time.monotonic
            with mock.patch.object(providers.time, "monotonic", side_effect=lambda: real() + 25):  # 20 seconds have passed
                self.chain().complete(self.msgs, [], "auto", 5, 500)
            self.assertEqual(calls[-2:], ["groq", "mistral"])  # Groq was tried again (and gave 429 again)

    def test_without_mistral_the_error_says_how_long_to_wait(self):
        providers.LIMITS["groq"] = {"remaining": 0, "until": providers.time.monotonic() + 15}
        with self.assertRaises(providers.ProviderError) as caught:
            self.chain(mistral=False).complete(self.msgs, [], "auto", 5, 500)
        self.assertIn("out of tokens, wait", str(caught.exception))
