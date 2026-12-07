"""A failed provider call: the log line, the Groq to Mistral switch, the hourly limit and the name text. No network."""
import io
import json
import os
import urllib.error
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase

from loans.models import AiReconcileRun
from loans.reconcile import config, memo, providers, service
from loans.reconcile.providers import ProviderError

from .reconcile_base import ReconcileBase, make_row
from .reconcile_fakes import live_env
from .test_reconcile_providers import FakeResponse, http_error, reply

# Made-up keys, built from parts so the repository has no string that looks like a real key.
KEY = "gsk_" + "fake" + "-123"
TEXT = "Madina Tokova za zaim"
MESSAGES = [{"role": "system", "content": "s"}, {"role": "user", "content": json.dumps({"description": TEXT, "bank_ref": "BR-77"})}]


class FailureLogTests(SimpleTestCase):
    def setUp(self):
        providers.REASONING_REFUSED.clear()
        env = mock.patch.dict(os.environ, {"GROQ_API_KEY": KEY, "MISTRAL_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)
        self.groq = providers.default_chain().providers[0]

    def fail_with(self, failure):
        with mock.patch("urllib.request.urlopen", side_effect=failure), self.assertLogs("loans.reconcile.providers", "WARNING") as logs:
            with self.assertRaises(ProviderError):
                self.groq.complete(MESSAGES, [], "auto", 5, 500)
        return logs.output[0]

    def test_a_429_is_logged_with_status_provider_model_and_reason(self):
        body = json.dumps({"error": {"code": "rate_limit_exceeded", "message": "Rate limit reached ... TPM: Limit 8000, Used 7000"}})
        line = self.fail_with(http_error(429, body))
        for part in ("WARNING", "provider=groq", "model=openai/gpt-oss-120b", "status=429", "error=HTTPError", "ms=", "rate_limit_exceeded"):
            self.assertIn(part, line)

    def test_the_log_has_no_key_and_no_bank_text(self):
        body = json.dumps({"error": {"code": "bad", "message": f"key {KEY} and text {TEXT} and ref BR-77"},
                           "failed_generation": TEXT})
        line = self.fail_with(http_error(400, body))
        for secret in (KEY, TEXT, "BR-77", "Madina"):
            self.assertNotIn(secret, line)

    def test_the_reason_is_cut_to_200_characters(self):
        line = self.fail_with(http_error(500, "x y " * 500))
        self.assertLess(len(line.split("reason=")[1]), 201)

    def test_a_timeout_logs_the_exception_class(self):
        line = self.fail_with(TimeoutError())
        self.assertIn("status=-", line)
        self.assertIn("error=TimeoutError", line)

    def test_groq_gets_max_completion_tokens_and_mistral_max_tokens(self):
        with mock.patch.dict(os.environ, {"MISTRAL_API_KEY": "mistral-" + "fake-456"}):
            chain = providers.default_chain().providers
        self.assertEqual((chain[0].limit_field, chain[1].limit_field), ("max_completion_tokens", "max_tokens"))
        with mock.patch("urllib.request.urlopen", return_value=reply()) as urlopen:
            chain[0].complete(MESSAGES, [], "auto", 5, 500)
        body = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(body["max_completion_tokens"], 500)
        self.assertNotIn("max_tokens", body)


class SwitchToMistralTests(SimpleTestCase):
    def run_chain(self, groq_failure):
        calls = []

        def fake_urlopen(request, timeout=None):
            calls.append(request.full_url)
            if "groq" in request.full_url:
                raise groq_failure
            return reply("from mistral")

        env = {"GROQ_API_KEY": KEY, "MISTRAL_API_KEY": "mistral-key-456"}
        with mock.patch.dict(os.environ, env), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = providers.default_chain().complete(MESSAGES, [], "auto", 5, 500)
        return result, calls

    def test_groq_429_5xx_timeout_and_network_errors_go_to_mistral(self):
        for failure in (http_error(429), http_error(503), TimeoutError(), urllib.error.URLError("down")):
            result, calls = self.run_chain(failure)
            self.assertEqual((result.provider, result.message["content"]), ("mistral", "from mistral"))
            self.assertEqual(len(calls), 2)
            self.assertIn("groq", calls[0])
            self.assertIn("mistral", calls[1])

    def test_without_a_mistral_key_the_error_is_the_groq_error(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": KEY, "MISTRAL_API_KEY": ""}), \
                mock.patch("urllib.request.urlopen", side_effect=http_error(429)):
            with self.assertRaises(ProviderError) as caught:
                providers.default_chain().complete(MESSAGES, [], "auto", 5, 500)
        self.assertIn("groq: HTTP 429", str(caught.exception))


class LimitAndTextTests(ReconcileBase):
    def test_runs_where_the_provider_failed_do_not_count_in_the_hourly_limit(self):
        row = make_row(raw_loan_ref=str(self.l_aig.pk))
        for _ in range(config.calls_per_hour() + 3):
            AiReconcileRun.objects.create(unmatched=row, created_by=self.collector, language="en", input_hash="h", mode="stub",
                                          fallback_reason="provider_failed", result={})
        service.check_rate(self.collector)  # no Throttled
        for _ in range(config.calls_per_hour()):  # real model runs do count
            AiReconcileRun.objects.create(unmatched=row, created_by=self.collector, language="en", input_hash="h", mode="live", result={})
        with self.assertRaises(Exception) as caught:
            service.check_rate(self.collector)
        self.assertEqual(caught.exception.status_code, 429)

    def test_a_failed_live_run_writes_the_reason_in_the_run(self):
        row = make_row(raw_loan_ref=str(self.l_aig.pk))
        with live_env(GROQ_API_KEY=KEY), mock.patch("urllib.request.urlopen", side_effect=http_error(429)):
            result = service.suggest(self.collector, row.pk, "en", provider_chain=providers.default_chain())
        run = AiReconcileRun.objects.get(pk=result["run_id"])
        self.assertEqual((run.fallback_reason, run.error), ("provider_failed", "groq: HTTP 429"))

    def test_name_text_without_a_loan_number(self):
        for code in ("no_active_loan", "many_candidates"):
            for lang in ("en", "ru", "kk"):
                reasons, _risks = memo.render(["name_match", code], None, lang)
                self.assertTrue(reasons and " -." not in reasons[0], (lang, reasons))
        en = memo.render(["name_match", "no_active_loan"], None, "en")[0][0]
        self.assertIn("no active loan", en)
        ru = memo.render(["name_match", "no_active_loan"], None, "ru")[0][0]
        self.assertIn("нет активного займа", ru)
        kk = memo.render(["name_match", "no_active_loan"], None, "kk")[0][0]
        self.assertIn("несиесі жоқ", kk)
        self.assertIn("loan 7.", memo.render(["name_match"], 7, "en")[0][0])  # with a loan the old text stays
