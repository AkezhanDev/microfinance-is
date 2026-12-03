"""The HTTP side of the providers, with urllib replaced by a fake. No real network."""
import io
import json
import os
import urllib.error
from unittest import mock

from django.test import SimpleTestCase

from loans.reconcile import config, providers
from loans.reconcile.providers import OpenAICompatible, ProviderError


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def reply(content="hi", usage=True):
    data = {"choices": [{"message": {"role": "assistant", "content": content}}]}
    if usage:
        data["usage"] = {"prompt_tokens": 11, "completion_tokens": 7}
    return FakeResponse(json.dumps(data).encode())


def http_error(code, body=""):
    return urllib.error.HTTPError("https://x", code, "err", {}, io.BytesIO(body.encode()))


class ProviderHttpTests(SimpleTestCase):
    def setUp(self):
        providers.REASONING_REFUSED.clear()
        self.groq = OpenAICompatible("groq", "https://api.groq.com/x", "GROQ_API_KEY", "m1", reasoning=True)
        env = mock.patch.dict(os.environ, {"GROQ_API_KEY": "secret-key-123", "MISTRAL_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)

    def call(self, provider=None, tools=None):
        return (provider or self.groq).complete([{"role": "user", "content": "hi"}], tools or [], "auto", 5, 500)

    def test_a_good_answer_with_usage(self):
        with mock.patch("urllib.request.urlopen", return_value=reply()) as urlopen:
            result = self.call()
        self.assertEqual((result.prompt_tokens, result.completion_tokens, result.provider, result.model), (11, 7, "groq", "m1"))
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("User-agent"), providers.USER_AGENT)
        self.assertEqual(request.get_header("Authorization"), "Bearer secret-key-123")
        body = json.loads(request.data)
        self.assertEqual((body["reasoning_effort"], body["max_tokens"], body["tool_choice"]), ("low", 500, "auto"))

    def test_missing_usage_is_estimated(self):
        with mock.patch("urllib.request.urlopen", return_value=reply(usage=False)):
            result = self.call()
        self.assertGreater(result.prompt_tokens, 0)

    def test_429_5xx_timeout_and_network_errors_become_one_short_error_without_the_key(self):
        for failure in (http_error(429), http_error(503), TimeoutError(), urllib.error.URLError("down"), OSError("x")):
            with mock.patch("urllib.request.urlopen", side_effect=failure):
                with self.assertRaises(ProviderError) as caught:
                    self.call()
            self.assertLessEqual(len(str(caught.exception)), 200)
            self.assertNotIn("secret-key-123", str(caught.exception))

    def test_a_400_tells_the_reason_of_the_provider_without_the_key(self):
        body = json.dumps({"error": {"code": "invalid_request_error", "message": "bad request near secret-key-123\nsecond line"}})
        with mock.patch("urllib.request.urlopen", side_effect=http_error(400, body)):
            with self.assertRaises(ProviderError) as caught:
                self.call()
        text = str(caught.exception)
        self.assertTrue(text.startswith("groq: HTTP 400 invalid_request_error: bad request near"), text)
        self.assertNotIn("secret-key-123", text)
        self.assertNotIn("\n", text)
        self.assertLessEqual(len(text), 200)

    def test_a_401_gives_the_status_only(self):
        with mock.patch("urllib.request.urlopen", side_effect=http_error(401, '{"error": {"message": "Invalid API Key"}}')):
            with self.assertRaises(ProviderError) as caught:
                self.call()
        self.assertEqual(str(caught.exception), "groq: HTTP 401")

    def test_a_cut_body_still_gives_the_error_code(self):
        body = '{"error": {"message": "Failed to call a function", "code": "other_code", "failed_generation": "<tool_call>{'
        with mock.patch("urllib.request.urlopen", side_effect=http_error(400, body)):
            with self.assertRaises(ProviderError) as caught:
                self.call()
        self.assertEqual(str(caught.exception), "groq: HTTP 400 other_code")

    def test_tool_use_failed_is_tried_once_more_with_another_sample(self):
        failed = http_error(400, '{"error": {"code": "tool_use_failed", "message": "Failed to call a function"}}')
        with mock.patch("urllib.request.urlopen", side_effect=[failed, reply()]) as urlopen:
            result = self.call(tools=[{"type": "function", "function": {"name": providers.FINAL_ANSWER}}])
        self.assertEqual((urlopen.call_count, result.provider), (2, "groq"))
        second = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual((second["temperature"], second["tool_choice"]), (0.3, providers.FORCE_FINAL))  # the retry must send the answer

    def test_tool_use_failed_without_a_final_answer_tool_retries_without_tools_and_with_plain_text(self):
        """The chat has no final_answer tool: the retry sends no tools, no tool_choice and no tool roles."""
        failed = http_error(400, '{"error": {"code": "tool_use_failed", "message": "Tool choice is none, but model called a tool"}}')
        messages = [{"role": "user", "content": "How much do I owe?"},
                    {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "function": {"name": "get_loan", "arguments": "{}"}}]},
                    {"role": "tool", "tool_call_id": "c1", "content": '{"balance_kzt": "1000"}'}]
        with mock.patch("urllib.request.urlopen", side_effect=[failed, reply("You owe 1000 KZT.")]) as urlopen:
            result = self.groq.complete(messages, [{"type": "function", "function": {"name": "get_loan"}}], "auto", 5, 500)
        self.assertEqual((urlopen.call_count, result.message["content"]), (2, "You owe 1000 KZT."))
        second = json.loads(urlopen.call_args.args[0].data)
        self.assertNotIn("tools", second)
        self.assertNotIn("tool_choice", second)
        self.assertEqual([m["role"] for m in second["messages"]], ["user", "user"])
        self.assertIn("get_loan", second["messages"][1]["content"])
        self.assertIn("1000", second["messages"][1]["content"])

    def test_a_request_without_tools_sends_neither_tools_nor_tool_choice(self):
        with mock.patch("urllib.request.urlopen", return_value=reply()) as urlopen:
            self.groq.complete([{"role": "user", "content": "hi"}], None, None, 5, 500)
        body = json.loads(urlopen.call_args.args[0].data)
        self.assertNotIn("tools", body)
        self.assertNotIn("tool_choice", body)

    def test_plain_text_messages_have_no_tool_roles(self):
        messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "q"},
                    {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "function": {"name": "get_loan"}},
                                                                        {"id": "b", "function": {"name": "get_payments"}}]},
                    {"role": "tool", "tool_call_id": "a", "content": "L1"}, {"role": "tool", "tool_call_id": "b", "content": "P1"}]
        plain = providers.plain_text_messages(messages)
        self.assertEqual([m["role"] for m in plain], ["system", "user", "user"])
        self.assertTrue(all("tool_calls" not in m and "tool_call_id" not in m for m in plain))
        self.assertIn("get_loan: L1", plain[2]["content"])
        self.assertIn("get_payments: P1", plain[2]["content"])
        self.assertEqual(providers.plain_text_messages(messages[:2]), messages[:2])  # nothing to flatten: unchanged

    def test_an_empty_answer_cut_by_the_length_gets_one_try_with_more_tokens(self):
        cut = FakeResponse(json.dumps({"choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": ""}}]}).encode())
        with mock.patch("urllib.request.urlopen", side_effect=[cut, reply("Done.")]) as urlopen:
            result = self.groq.complete([{"role": "user", "content": "hi"}], None, None, 5, 500)
        self.assertEqual((urlopen.call_count, result.message["content"]), (2, "Done."))
        self.assertEqual(json.loads(urlopen.call_args.args[0].data)["max_tokens"], 1000)

    def test_a_cut_answer_with_text_is_not_retried(self):
        cut = FakeResponse(json.dumps({"choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": "Half"}}]}).encode())
        with mock.patch("urllib.request.urlopen", side_effect=[cut]) as urlopen:
            self.groq.complete([{"role": "user", "content": "hi"}], None, None, 5, 500)
        self.assertEqual(urlopen.call_count, 1)

    def test_tool_use_failed_twice_is_one_error_with_its_code(self):
        failed = '{"error": {"code": "tool_use_failed", "message": "Failed to call a function"}}'
        with mock.patch("urllib.request.urlopen", side_effect=[http_error(400, failed), http_error(400, failed)]) as urlopen:
            with self.assertRaises(ProviderError) as caught:
                self.call()
        self.assertEqual(urlopen.call_count, 2)  # one more try, not a loop
        self.assertIn("tool_use_failed", str(caught.exception))

    def test_unreadable_answers_are_an_error(self):
        for body in (b"not json", b'{"choices": []}', b'{"nothing": 1}'):
            with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
                with self.assertRaises(ProviderError):
                    self.call()

    def test_http_400_about_reasoning_is_retried_once_without_it_and_remembered(self):
        refusal = http_error(400, '{"error": {"message": "reasoning_effort is not supported"}}')
        with mock.patch("urllib.request.urlopen", side_effect=[refusal, reply()]) as urlopen:
            self.call()
        self.assertEqual(urlopen.call_count, 2)
        self.assertNotIn("reasoning_effort", json.loads(urlopen.call_args.args[0].data))
        with mock.patch("urllib.request.urlopen", return_value=reply()) as urlopen:  # remembered: not sent again
            self.call()
        self.assertEqual(urlopen.call_count, 1)
        self.assertNotIn("reasoning_effort", json.loads(urlopen.call_args.args[0].data))

    def test_another_http_400_is_not_retried(self):
        with mock.patch("urllib.request.urlopen", side_effect=[http_error(400, "bad tools")]) as urlopen:
            with self.assertRaises(ProviderError):
                self.call()
        self.assertEqual(urlopen.call_count, 1)

    def test_a_provider_without_a_key_is_skipped_by_the_chain(self):
        mistral = OpenAICompatible("mistral", "https://api.mistral.ai/x", "MISTRAL_API_KEY", "m2")
        chain = providers.Chain([mistral, self.groq])
        self.assertEqual([p.name for p in chain.providers], ["groq"])
        self.assertFalse(providers.Chain([mistral]).has_providers())

    def test_the_default_chain_has_groq_then_mistral_and_uses_the_model_names_from_the_environment(self):
        with mock.patch.dict(os.environ, {"MISTRAL_API_KEY": "k2", "AI_MODEL_GROQ": "g-model", "AI_MODEL_MISTRAL": "m-model"}):
            chain = providers.default_chain()
        self.assertEqual([(p.name, p.model) for p in chain.providers], [("groq", "g-model"), ("mistral", "m-model")])

    def test_defaults_of_the_configuration(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual((config.mode(), config.live_languages(), config.max_steps(), config.run_token_cap()),
                             ("stub", {"en", "ru"}, 4, 6000))
            self.assertEqual((config.timeout_seconds(), config.total_deadline_seconds(), config.daily_token_budget()), (12, 20, 150_000))
            self.assertEqual((config.groq_model(), config.mistral_model()), ("openai/gpt-oss-120b", "mistral-small-latest"))
        with mock.patch.dict(os.environ, {"AI_MAX_STEPS": "abc", "AI_RECONCILE_MODE": "LIVE"}):
            self.assertEqual((config.max_steps(), config.mode()), (4, "live"))


class ChainBudgetTests(SimpleTestCase):
    def chain(self, first_steps, second_steps):
        a = providers.FakeProvider(first_steps, name="a")
        b = providers.FakeProvider(second_steps, name="b")
        return providers.Chain([a, b]), a, b

    def test_all_providers_of_a_step_share_one_time_budget(self):
        chain, a, b = self.chain([ProviderError("a: timeout")], [{"role": "assistant", "content": "{}"}])
        with mock.patch("loans.reconcile.providers.time.monotonic", side_effect=[0.0, 0.0, 11.5, 11.5, 11.5]):
            chain.complete([], [], "auto", 12, 500, budget=15)
        self.assertEqual((a.seen[0]["timeout"], b.seen[0]["timeout"]), (12, 3.5))  # the second one only gets what is left

    def test_no_time_left_means_no_call_to_the_next_provider(self):
        chain, a, b = self.chain([ProviderError("a: timeout")], [{"role": "assistant", "content": "{}"}])
        with mock.patch("loans.reconcile.providers.time.monotonic", side_effect=[0.0, 0.0, 9.5, 9.5]):
            with self.assertRaises(ProviderError) as caught:
                chain.complete([], [], "auto", 12, 500, budget=10)
        self.assertEqual(b.calls, 0)
        self.assertIn("no time left", str(caught.exception))

    def test_without_a_budget_each_provider_gets_its_own_timeout(self):
        chain, a, b = self.chain([ProviderError("a: timeout")], [{"role": "assistant", "content": "{}"}])
        chain.complete([], [], "auto", 12, 500)
        self.assertEqual((a.seen[0]["timeout"], b.seen[0]["timeout"]), (12, 12))


class HalfAnswerTests(SimpleTestCase):
    def test_an_answer_that_ends_early_is_a_provider_error_not_a_crash(self):
        import http.client

        groq = OpenAICompatible("groq", "https://api.groq.com/x", "GROQ_API_KEY", "m1")
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "k"}):
            for failure in (http.client.IncompleteRead(b"half"), http.client.BadStatusLine("x"), http.client.RemoteDisconnected("gone")):
                with mock.patch("urllib.request.urlopen", side_effect=failure):
                    with self.assertRaises(ProviderError):
                        groq.complete([], [], "auto", 5, 500)
