"""The last round of the chat sends no tools, and a 400 tool_use_failed gets one try without tools (fake HTTP, no key)."""
import json
from unittest import mock

from loans.reconcile import providers
from loans.reconcile.providers import OpenAICompatible

from .assistant_base import ChatBase, calls, live_env, says
from .test_reconcile_providers import FakeResponse, http_error, reply

TOOL_FAILED = ('{"error": {"code": "tool_use_failed", "message": "Tool choice is none, but model called a tool"}}')


class ToolsSeen(providers.FakeProvider):
    """Remembers `tools` and `tool_choice` of every call and the roles of the messages."""

    def complete(self, messages, tools, tool_choice, timeout, max_tokens):
        self.log = getattr(self, "log", []) + [(tools, tool_choice, [m["role"] for m in messages])]
        return super().complete(messages, tools, tool_choice, timeout, max_tokens)


def tool_reply():
    message = {"role": "assistant", "content": None,
               "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "get_loan", "arguments": "{}"}}]}
    return FakeResponse(json.dumps({"choices": [{"message": message}], "usage": {"prompt_tokens": 50, "completion_tokens": 5}}).encode())


class FinalRound(ChatBase):
    def test_the_last_round_has_no_tools_no_tool_choice_and_no_tool_roles(self):
        provider = ToolsSeen([calls("get_loan", {}, "1"), calls("get_loan", {}, "2"), says("You owe it.")])
        with live_env():
            self.chat("anna", "How much do I owe?", chain=[provider])
        first, second, last = provider.log
        self.assertEqual((first[1], second[1]), ("auto", "auto"))
        self.assertTrue(first[0] and second[0])  # the first rounds may use tools
        self.assertEqual((last[0], last[1]), (None, None))  # the answer round: nothing to call
        self.assertNotIn("tool", last[2])
        self.assertNotIn("assistant", last[2][2:])  # no assistant message with tool calls is left

    def chain_with_two_http_providers(self):
        groq = OpenAICompatible("groq", "https://api.groq.com/x", "GROQ_API_KEY", "openai/gpt-oss-120b", reasoning=True,
                                limit_field="max_completion_tokens")
        mistral = OpenAICompatible("mistral", "https://api.mistral.ai/x", "MISTRAL_API_KEY", "mistral-small-latest")
        return providers.Chain([groq, mistral])

    def test_400_tool_use_failed_then_a_retry_without_tools_then_an_ai_answer(self):
        bodies = []

        def fake_urlopen(request, timeout=None):
            bodies.append(json.loads(request.data))
            step = [tool_reply, lambda: (_ for _ in ()).throw(http_error(400, TOOL_FAILED)), lambda: reply("Your loan is active.")][len(bodies) - 1]
            return step()

        with live_env(GROQ_API_KEY="k1", MISTRAL_API_KEY="k2", AI_CHAT_MAX_STEPS=2), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            out = self.chat("anna", "How much do I owe?", chain=self.chain_with_two_http_providers())
        self.assertEqual((out["kind"], out["provider"]), ("ai", "groq"))
        self.assertEqual(len(bodies), 3)  # tool round, final round (400), the retry
        for body in bodies[1:]:  # both requests of the final round are plain text
            self.assertNotIn("tools", body)
            self.assertNotIn("tool_choice", body)
            self.assertNotIn("tool", [m["role"] for m in body["messages"]])
        self.assertEqual(bodies[0]["tool_choice"], "auto")
        self.assertEqual(bodies[0]["reasoning_effort"], "low")

    def test_both_providers_fail_then_fixed_rules_with_the_reason(self):
        calls_made = []

        def fake_urlopen(request, timeout=None):
            calls_made.append(request.full_url)
            if len(calls_made) == 1:
                return tool_reply()
            if "groq" in request.full_url:
                raise http_error(400, TOOL_FAILED)
            raise http_error(402, '{"message": "Payment required"}')

        with live_env(GROQ_API_KEY="k1", MISTRAL_API_KEY="k2", AI_CHAT_MAX_STEPS=2), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertLogs("loans.assistant.service", "WARNING") as logs:
                out = self.chat("anna", "How much do I owe?", chain=self.chain_with_two_http_providers())
        self.assertEqual((out["kind"], out["reason"]), ("rules", "provider_failed"))
        self.assertTrue(out["reason_text"])
        self.assertIn("reason=provider_failed", " ".join(logs.output))
        self.assertEqual(len([u for u in calls_made if "groq" in u]), 3)  # tool round + final + one retry, no loop

    def test_an_empty_answer_cut_by_the_length_is_tried_again_with_more_room(self):
        cut = json.dumps({"choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": ""}}]}).encode()
        bodies = []

        def fake_urlopen(request, timeout=None):
            bodies.append(json.loads(request.data))
            return FakeResponse(cut) if len(bodies) == 1 else reply("Your loan is active.")

        with live_env(GROQ_API_KEY="k1", AI_CHAT_MAX_STEPS=1), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            out = self.chat("anna", "How much do I owe?", chain=self.chain_with_two_http_providers())
        self.assertEqual(out["kind"], "ai")
        self.assertGreater(bodies[1]["max_completion_tokens"], bodies[0]["max_completion_tokens"])

    def test_the_default_room_for_thinking_is_large_enough(self):
        from loans.assistant import config
        self.assertGreaterEqual(config.max_output_tokens(), 1500)


class SmokeCommand(ChatBase):
    """`ai_smoke --chat --role --question --repeat` with a scripted provider (no key, no network)."""

    def run_smoke(self, steps, *args):
        from io import StringIO

        from django.core.management import call_command

        provider = ToolsSeen(steps)
        out = StringIO()
        with mock.patch("loans.assistant.config.default_chain", return_value=providers.Chain([provider])):
            call_command("ai_smoke", "--chat", *args, stdout=out)
        return out.getvalue(), provider

    def test_the_client_question_is_asked_as_client1_and_repeated(self):
        self.anna.user.username = "client1"
        self.anna.user.save()
        text, provider = self.run_smoke([says("Your loan is active."), says("Your loan is active.")], "--role", "client",
                                        "--question", "How much do I owe?", "--repeat", "2")
        self.assertIn("[1] Fallback: none", text)
        self.assertIn("[2] Fallback: none", text)
        self.assertIn("question: How much do I owe?  runs: 2", text)
        self.assertEqual(provider.calls, 2)
