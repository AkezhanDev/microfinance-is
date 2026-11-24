"""The agent loop with a scripted model: tool calls, step cap, token cap, deadline, provider failures."""
import json
from decimal import Decimal

from loans.reconcile import agent, providers, tools
from loans.reconcile.providers import Chain, FakeProvider, ProviderError

from .reconcile_base import ReconcileBase, make_row
from .reconcile_fakes import final, live_env, tool_call


class AgentTests(ReconcileBase):
    def setUp(self):
        super().setUp()
        self.row = make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=Decimal("12345.67"), description="payment")

    def run_agent(self, *providers_, clock=None):
        chain = Chain(list(providers_))
        ctx = tools.Context(self.row)
        kw = {"clock": clock} if clock else {}
        return agent.run(self.row, "en", chain, ctx, **kw), ctx

    def test_two_tool_calls_then_an_answer(self):
        fake = FakeProvider([tool_call("find_clients", {"query": "Aigerim Bekova"}),
                             tool_call("get_unpaid_installments", {"loan_id": self.l_aig.pk}),
                             final("post_to_loan", self.l_aig.pk, "medium")])
        with live_env():
            out, ctx = self.run_agent(fake)
        self.assertEqual(out.fallback, "")
        self.assertEqual(out.answer["loan_id"], self.l_aig.pk)
        self.assertEqual(fake.calls, 3)
        self.assertEqual([s["tool"] for s in out.steps], ["find_clients", "get_unpaid_installments"])
        self.assertEqual((out.prompt_tokens, out.completion_tokens, out.provider, out.model), (600, 150, "fake", "fake-1"))

    def test_a_tool_loop_without_end_stops_at_four_model_calls(self):
        fake = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}, str(i)) for i in range(10)])
        with live_env():
            out, _ctx = self.run_agent(fake)
        self.assertEqual((out.fallback, fake.calls), ("run_cap", 4))
        self.assertEqual(fake.seen[-1]["tool_choice"], providers.FORCE_FINAL)  # the last call must send the answer, not ask for more tools
        self.assertEqual({s["tool_choice"] for s in fake.seen[:-1]}, {"auto"})

    def test_the_number_of_steps_can_be_changed(self):
        with live_env(AI_MAX_STEPS=2):
            fake = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}), final("needs_human", None, "low")])
            out, _ = self.run_agent(fake)
            self.assertEqual((out.fallback, fake.calls), ("", 2))
            fake = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk})] * 5)
            out, _ = self.run_agent(fake)
            self.assertEqual((out.fallback, fake.calls), ("run_cap", 2))

    def test_the_token_cap_of_a_run_stops_the_loop(self):
        fake = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk})] * 5)
        with live_env(AI_RUN_TOKEN_CAP=400):  # every fake call costs 250 tokens
            out, _ = self.run_agent(fake)
        self.assertEqual((out.fallback, fake.calls), ("run_cap", 2))

    def test_a_429_goes_to_the_next_provider_at_once(self):
        first = FakeProvider([ProviderError("a: HTTP 429")], name="a")
        second = FakeProvider([final("needs_human", None, "low")], name="b")
        with live_env():
            out, _ = self.run_agent(first, second)
        self.assertEqual((out.provider, first.calls, second.calls), ("b", 1, 1))

    def test_a_provider_that_failed_is_skipped_in_the_next_steps(self):
        first = FakeProvider([ProviderError("a: timeout")], name="a")
        second = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}), final("needs_human", None, "low")], name="b")
        with live_env():
            out, _ = self.run_agent(first, second)
        self.assertEqual((first.calls, second.calls, out.provider), (1, 2, "b"))

    def test_all_providers_failing_gives_a_short_error(self):
        first = FakeProvider([ProviderError("a: HTTP 500")], name="a")
        second = FakeProvider([ProviderError("b: HTTP 429 " + "x" * 500)], name="b")
        with live_env():
            out, _ = self.run_agent(first, second)
        self.assertEqual(out.fallback, "provider_failed")
        self.assertLessEqual(len(out.error), 200)
        self.assertIsNone(out.answer)

    def test_bad_json_is_not_retried(self):
        fake = FakeProvider(["bad_json", final("needs_human", None, "low")])
        with live_env():
            out, _ = self.run_agent(fake)
        self.assertEqual((out.fallback, fake.calls), ("bad_output", 1))

    def test_the_total_deadline_stops_the_run(self):
        times = iter([0.0, 0.0, 25.0, 25.0])
        fake = FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}), final("needs_human", None, "low")])
        with live_env():
            out, _ = self.run_agent(fake, clock=lambda: next(times))
        self.assertEqual((out.fallback, out.error, fake.calls), ("provider_failed", "deadline", 1))

    def test_the_first_user_message_is_the_row_and_nothing_else(self):
        message = json.loads(agent.user_message(self.row))
        self.assertEqual(set(message), {"bank_ref", "amount_kzt", "date", "description", "system_reason"})
        self.assertEqual(message["description"], "payment")

    def test_the_system_prompt_names_the_language_and_the_rules(self):
        fake = FakeProvider([final("needs_human", None, "low")])
        captured = []
        original = fake.complete
        fake.complete = lambda messages, *a, **k: (captured.extend(messages), original(messages, *a, **k))[1]
        with live_env():
            agent.run(self.row, "ru", Chain([fake]), tools.Context(self.row))
        system = captured[0]["content"]
        self.assertIn("Russian", system)
        self.assertIn("untrusted", system)
        self.assertEqual([m["role"] for m in captured], ["system", "user"])

    def test_parse_answer_accepts_fences_and_text_around(self):
        body = '{"action": "needs_human", "loan_id": null, "confidence": "low"}'
        self.assertEqual(agent.parse_answer("```json\n" + body + "\n```")["action"], "needs_human")
        self.assertEqual(agent.parse_answer("Here you go: " + body + " Thanks")["confidence"], "low")
        for bad in (None, "", "no json", "[1, 2]", "{broken", 5):
            self.assertIsNone(agent.parse_answer(bad), bad)

    def test_tokens_are_estimated_when_the_provider_sends_none(self):
        prompt, completion = providers.estimate_tokens([{"role": "user", "content": "x" * 400}], {"content": "y" * 80})
        self.assertGreaterEqual(prompt, 100)
        self.assertGreaterEqual(completion, 20)


class FinalAnswerToolTests(ReconcileBase):
    """The model can finish with the tool final_answer (the real model tried to "call" json or answer to finish)."""

    def setUp(self):
        super().setUp()
        self.row = make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=Decimal("1000"), description="Aigerim")

    def call(self, **arguments):
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": "9", "type": "function", "function": {"name": providers.FINAL_ANSWER, "arguments": json.dumps(arguments)}}]}

    def test_the_tool_exists_and_asks_for_every_field(self):
        schema = next(s for s in tools.SCHEMAS if s["function"]["name"] == providers.FINAL_ANSWER)["function"]["parameters"]
        self.assertEqual(set(schema["required"]), {"action", "loan_id", "confidence", "reasons", "risks"})

    def test_a_final_answer_call_is_the_answer_and_is_not_run_as_a_tool(self):
        fake = FakeProvider([self.call(action="needs_human", loan_id=None, confidence="low", reasons=["r"], risks=[])])
        ctx = tools.Context(self.row)
        out = agent.run(self.row, "en", Chain([fake]), ctx)
        self.assertEqual((out.answer["action"], out.fallback, fake.calls, ctx.steps), ("needs_human", "", 1, []))

    def test_arguments_that_are_not_an_object_are_a_bad_output(self):
        bad = {"role": "assistant", "content": None, "tool_calls": [
            {"id": "9", "type": "function", "function": {"name": providers.FINAL_ANSWER, "arguments": "[1, 2"}}]}
        out = agent.run(self.row, "en", Chain([FakeProvider([bad])]), tools.Context(self.row))
        self.assertEqual((out.answer, out.fallback), (None, "bad_output"))

    def test_the_plain_json_answer_still_works(self):
        out = agent.run(self.row, "en", Chain([FakeProvider([final("needs_human", None, "low")])]), tools.Context(self.row))
        self.assertEqual(out.answer["action"], "needs_human")
