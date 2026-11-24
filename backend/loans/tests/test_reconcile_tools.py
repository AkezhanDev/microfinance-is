"""The read-only tools of the model: shape, size, no personal data, no other loans, no exceptions."""
import json

from loans.models import Client
from loans.reconcile import tools

from .helpers import ago, make_client
from .reconcile_base import ReconcileBase, make_row

SECRET_WORDS = ("iin", "phone", "city", "income")


class ToolTests(ReconcileBase):
    def ctx(self, **kw):
        return tools.Context(make_row(**kw))

    def call(self, ctx, name, args):
        return json.loads(tools.run_tool(ctx, name, args))

    def test_find_clients_returns_opaque_refs_names_and_loans(self):
        ctx = self.ctx(description="Aigerim Bekova")
        out = self.call(ctx, "find_clients", {"query": "Aigerim Bekova"})
        self.assertEqual(len(out["candidates"]), 1)
        found = out["candidates"][0]
        self.assertEqual(set(found), {"client_ref", "name", "loans"})
        self.assertEqual(found["client_ref"], "c1")
        self.assertEqual(found["loans"], [{"loan_id": self.l_aig.pk, "product": "Standard", "status": "disbursed"}])

    def test_find_clients_handles_typos_cyrillic_and_initials(self):
        for text, query in (("Bekovaa Aigerim", "Bekovaa Aigerim"), ("Бекова Айгерим", "Бекова Айгерим"), ("A. Bekova", "A. Bekova"), ("Seitkali", "Seitkali")):
            self.assertTrue(self.call(self.ctx(description=text), "find_clients", {"query": query})["candidates"], query)
        self.assertEqual(self.call(self.ctx(description="Nobody Atall"), "find_clients", {"query": "Nobody Atall"})["candidates"], [])

    def test_the_model_can_only_search_for_names_that_the_bank_text_has(self):
        ctx = self.ctx(description="Payment from Seitkali")
        self.assertEqual(self.call(ctx, "find_clients", {"query": "Aigerim Bekova"}), {"error": "query_not_in_text"})
        self.assertEqual(self.call(ctx, "find_clients", {"query": "Bekova"}), {"error": "query_not_in_text"})
        self.assertEqual(self.call(ctx, "find_clients", {"query": "Seitkalii"})["candidates"][0]["loans"][0]["loan_id"], self.l_mar.pk)  # a typo is fine
        self.assertEqual(self.call(self.ctx(description=""), "find_clients", {"query": "Seitkali"}), {"error": "query_not_in_text"})
        self.assertEqual(self.call(self.ctx(description="M. Seitkali"), "find_clients", {"query": "M. Seitkali"})["candidates"][0]["client_ref"], "c1")

    def test_numbers_that_the_database_cannot_take_give_an_error_object(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        for amount in ("NaN", "Infinity", "-5", "0", "1e999999", "1e12"):
            self.assertEqual(self.call(ctx, "find_similar_payments", {"loan_id": self.l_aig.pk, "amount_kzt": amount, "days": 3}),
                             {"error": "bad_arguments"}, amount)

    def test_a_tool_that_breaks_gives_an_error_object_not_an_exception(self):
        from unittest import mock

        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        with mock.patch.dict(tools.TOOLS, {"get_loan": mock.Mock(side_effect=RuntimeError("boom"))}):
            self.assertEqual(self.call(ctx, "get_loan", {"loan_id": self.l_aig.pk}), {"error": "tool_failed"})
        self.assertEqual(ctx.steps[-1]["tool"], "get_loan")

    def test_find_clients_returns_at_most_five(self):
        for i in range(7):
            make_client(f"Person{i} Samplov", income=100_000)
        out = self.call(self.ctx(description="Samplov"), "find_clients", {"query": "Samplov"})
        self.assertEqual(len(out["candidates"]), 5)

    def test_no_result_contains_personal_data(self):
        client = Client.objects.get(pk=self.aigerim.pk)
        client.phone, client.city, client.monthly_income_kzt = "+77019998877", "Kostanay", 1_234_567
        client.save()
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk), description="Aigerim Bekova")
        texts = [
            tools.run_tool(ctx, "find_clients", {"query": "Aigerim Bekova"}),
            tools.run_tool(ctx, "get_loan", {"loan_id": self.l_aig.pk}),
            tools.run_tool(ctx, "get_unpaid_installments", {"loan_id": self.l_aig.pk}),
            tools.run_tool(ctx, "get_payoff_quote", {"loan_id": self.l_aig.pk}),
            tools.run_tool(ctx, "find_similar_payments", {"loan_id": self.l_aig.pk, "amount_kzt": "1", "days": 3}),
        ]
        blob = " ".join(texts).lower()
        for secret in (client.iin, "77019998877", "kostanay", "1234567") + SECRET_WORDS:
            self.assertNotIn(secret.lower(), blob, secret)

    def test_every_result_is_short(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk), description="Aigerim Bekova")
        for name, args in (("find_clients", {"query": "Aigerim Bekova"}), ("get_loan", {"loan_id": self.l_aig.pk}),
                           ("get_unpaid_installments", {"loan_id": self.l_aig.pk})):
            self.assertLessEqual(len(tools.run_tool(ctx, name, args)), tools.MAX_RESULT_CHARS)

    def test_a_long_result_loses_its_last_items_and_stays_valid_json(self):
        big = {"candidates": [{"client_ref": f"c{i}", "name": "N" * 100, "loans": []} for i in range(30)]}
        text = tools._fit(big)
        self.assertLessEqual(len(text), tools.MAX_RESULT_CHARS)
        self.assertTrue(json.loads(text)["candidates"])

    def test_unknown_tool_and_bad_arguments_give_an_error_object(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        self.assertEqual(self.call(ctx, "delete_everything", {}), {"error": "unknown_tool"})
        self.assertEqual(self.call(ctx, "get_loan", "this is not json"), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "get_loan", "[1, 2]"), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "get_loan", {}), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "get_loan", {"loan_id": True}), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "get_loan", {"loan_id": 1.5}), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "find_clients", {"query": "ab"}), {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "find_similar_payments", {"loan_id": self.l_aig.pk, "amount_kzt": "x", "days": 3}),
                         {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "find_similar_payments", {"loan_id": self.l_aig.pk, "amount_kzt": "1", "days": 8}),
                         {"error": "bad_arguments"})
        self.assertEqual(self.call(ctx, "find_similar_payments", {"loan_id": self.l_aig.pk, "amount_kzt": "1", "days": 0}),
                         {"error": "bad_arguments"})

    def test_a_loan_the_run_did_not_touch_is_not_shown(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        self.assertEqual(self.call(ctx, "get_loan", {"loan_id": self.l_mar.pk}), {"error": "loan_not_available"})
        self.assertEqual(self.call(ctx, "get_loan", {"loan_id": 999999}), {"error": "loan_not_available"})
        self.assertNotIn(self.l_mar.pk, ctx.returned)
        # a loan of a client that the bank text names is touched from the start
        named = self.ctx(raw_loan_ref=str(self.l_aig.pk), description="Marat Seitkali")
        self.assertEqual(self.call(named, "get_loan", {"loan_id": self.l_mar.pk})["loan_id"], self.l_mar.pk)

    def test_a_loan_number_sent_as_text_is_accepted(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        self.assertEqual(self.call(ctx, "get_loan", {"loan_id": str(self.l_aig.pk)})["loan_id"], self.l_aig.pk)

    def test_loan_installments_and_payoff(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        loan = self.call(ctx, "get_loan", {"loan_id": self.l_aig.pk})
        self.assertEqual((loan["status"], loan["days_past_due"] > 0), ("disbursed", True))
        rows = self.call(ctx, "get_unpaid_installments", {"loan_id": self.l_aig.pk})["installments"]
        self.assertLessEqual(len(rows), 4)
        self.assertEqual(rows[0]["number"], 1)
        quote = self.call(ctx, "get_payoff_quote", {"loan_id": self.l_aig.pk})
        self.assertIn("payoff_total_kzt", quote)

    def test_payoff_of_a_loan_that_is_not_active_is_an_error(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_dana_new.pk))
        self.assertEqual(self.call(ctx, "get_payoff_quote", {"loan_id": self.l_dana_new.pk}), {"error": "loan_not_active"})
        self.assertNotIn("balance_kzt", self.call(ctx, "get_loan", {"loan_id": self.l_dana_new.pk}))

    def test_similar_payments_are_found_around_the_date_of_the_row(self):
        from decimal import Decimal

        from loans import services

        services.post_payment(self.l_mar.pk, Decimal("7000"), ago(5), "SIM-1", None)
        ctx = self.ctx(raw_loan_ref=str(self.l_mar.pk), paid_at=ago(4))
        out = self.call(ctx, "find_similar_payments", {"loan_id": self.l_mar.pk, "amount_kzt": "7000", "days": 2})
        self.assertEqual([p["bank_ref"] for p in out["payments"]], ["SIM-1"])
        none = self.call(ctx, "find_similar_payments", {"loan_id": self.l_mar.pk, "amount_kzt": "7001", "days": 2})
        self.assertEqual(none["payments"], [])

    def test_steps_and_calls_are_recorded_for_the_log(self):
        ctx = self.ctx(raw_loan_ref=str(self.l_aig.pk))
        tools.run_tool(ctx, "get_loan", {"loan_id": self.l_aig.pk})
        tools.run_tool(ctx, "nope", {})
        self.assertEqual([s["tool"] for s in ctx.steps], ["get_loan", "unknown"])
        self.assertEqual(len(ctx.calls), 2)
        self.assertEqual(len(ctx.results), 2)

    def test_the_schemas_describe_the_five_tools_and_the_final_answer(self):
        names = [s["function"]["name"] for s in tools.SCHEMAS]
        self.assertEqual(names, ["find_clients", "get_loan", "get_unpaid_installments", "get_payoff_quote", "find_similar_payments", "final_answer"])
        self.assertEqual(set(names) - {"final_answer"}, set(tools.TOOLS))  # final_answer is not a tool that is run: the agent reads it
