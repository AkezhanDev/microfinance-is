"""A model that sends loan_id null (seen on the real site), the hint to the retry, and the loan-number rules of the tools."""
import json

from loans.reconcile import providers

from .assistant_base import ChatBase
from .test_assistant_final_round import FakeResponse, SmokeThroughHttp

# The exact answer of Groq seen on the real site: gpt-oss-120b called get_loan with loan_id null.
NULL_LOAN_ID = json.dumps({"error": {
    "message": "parameters for tool get_loan did not match schema: errors: [`/loan_id`: expected integer or string, but got null]",
    "type": "invalid_request_error", "code": "tool_use_failed",
    "failed_generation": '{"name": "get_loan", "arguments": { "loan_id": null }}'}})


def call_reply(name, args=None):
    message = {"role": "assistant", "content": None,
               "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args or {})}}]}
    return lambda: FakeResponse(json.dumps({"choices": [{"message": message}], "usage": {"prompt_tokens": 50, "completion_tokens": 5}}).encode())


class NullLoanId(SmokeThroughHttp):
    def test_null_then_a_valid_call_then_an_ai_answer(self):
        """Through call_command: 400 with the exact body, the retry gets a hint, calls get_my_loans, then the answer."""
        bodies, text, error = self.run_smoke([NULL_LOAN_ID, call_reply("get_my_loans"), "Your loan is active."])
        self.assertIsNone(error)
        self.assertEqual(len(bodies), 3)
        retry_system = bodies[1]["messages"][0]["content"]
        self.assertIn("Call the tool get_my_loans now", retry_system)
        self.assertIn("never send null", retry_system)
        self.assertEqual(len(bodies[1]["tools"]), 5)  # the retry still has the tools
        self.assertIn("get_my_loans", [t["function"]["name"] for t in bodies[0]["tools"]])
        self.assertIn("Fallback: none", text)
        self.assertNotIn("Call the tool", bodies[0]["messages"][0]["content"])  # the first request had no hint

    def test_the_hint_names_the_failing_tool_when_there_is_no_summary_tool(self):
        tools = [{"type": "function", "function": {"name": "get_loan"}}]
        messages = providers.schema_hint([{"role": "system", "content": "S"}, {"role": "user", "content": "q"}], tools, NULL_LOAN_ID)
        self.assertIn("Call the tool get_loan now", messages[0]["content"])

    def test_the_hint_does_not_change_the_messages_of_the_caller(self):
        original = [{"role": "system", "content": "S"}]
        providers.schema_hint(original, [], NULL_LOAN_ID)
        self.assertEqual(original[0]["content"], "S")


class LoanIdTools(ChatBase):
    def scope(self, who):
        from loans.assistant import tools

        user = __import__("django.contrib.auth", fromlist=["x"]).get_user_model().objects.get(username=who)
        from loans.permissions import get_client, get_role
        role = get_role(user)
        return tools.Scope(user=user, role=role, client=get_client(user) if role == "client" else None)

    def test_a_missing_or_null_loan_id_is_a_plain_text_for_the_model_for_every_per_loan_tool(self):
        from loans.assistant import tools

        scope = self.scope("anna")
        for name in tools.PER_LOAN:
            for arguments in ('{"loan_id": null}', "{}", '{"loan_id": ""}', '{"loan_id": "abc"}'):
                result = json.loads(tools.run_tool(scope, name, arguments))
                self.assertEqual(result, {"error": "loan id is required, use get_my_loans for a summary"}, (name, arguments))
        self.assertFalse(scope.denied)  # asking without a number is not an attempt to read somebody else's loan

    def test_a_good_loan_id_still_works_and_another_persons_loan_is_still_denied(self):
        from loans.assistant import tools

        scope = self.scope("anna")
        self.assertEqual(json.loads(tools.run_tool(scope, "get_loan", json.dumps({"loan_id": self.loan_a.pk})))[0]["loan_id"], self.loan_a.pk)
        tools.run_tool(scope, "get_loan", json.dumps({"loan_id": self.loan_b.pk}))
        self.assertTrue(scope.denied)

    def test_the_summary_tool_has_the_loans_totals_and_the_next_installment(self):
        from loans.assistant import tools

        scope = self.scope("anna")
        data = json.loads(tools.run_tool(scope, "get_my_loans", "{}"))
        self.assertGreaterEqual(data["loans_count"], 1)
        self.assertEqual({"loans_count", "total_balance_kzt", "total_overdue_kzt", "loans"}, set(data))
        self.assertIn(self.loan_a.pk, [l["loan_id"] for l in data["loans"]])
        self.assertNotIn(self.loan_b.pk, [l["loan_id"] for l in data["loans"]])  # only the own loans
        self.assertIn("next_installment", data["loans"][0])
        self.assertIn("get_my_loans", scope.used)

    def test_the_summary_tool_is_for_borrowers_only(self):
        from loans.assistant import tools

        staff = tools.Scope(user=None, role="admin", client=None)
        self.assertNotIn("get_my_loans", tools.registry(staff))
        self.assertEqual(tools.get_my_loans(staff), {"error": "not_a_borrower"})
        self.assertIn("get_my_loans", tools.registry(self.scope("anna")))

    def test_the_schema_accepts_null_so_the_provider_no_longer_refuses_the_call(self):
        from loans.assistant import tools

        for name in tools.PER_LOAN:
            schema = tools.BORROWER[name][1]["function"]["parameters"]
            self.assertIn("null", schema["properties"]["loan_id"]["type"])
            self.assertEqual(schema["required"], [])
