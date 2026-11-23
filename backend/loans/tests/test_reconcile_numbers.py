"""Numbers and names in the text that the model writes must come from the row or from the tools of this run."""
import json
from decimal import Decimal

from django.test import SimpleTestCase

from loans.reconcile import numbers, tools

from .reconcile_base import ReconcileBase, make_row


class NumberFormatTests(SimpleTestCase):
    def test_normalize(self):
        for raw, plain in (("47 279.80", "47279.8"), ("47,279.80", "47279.8"), ("47279,80", "47279.8"), ("47,279", "47279"),
                           ("1000.0", "1000"), ("007", "7"), ("0.50", "0.5"), ("0", "0")):
            self.assertEqual(numbers.normalize(numbers._GROUP.sub("", raw) if " " in raw else raw), plain, raw)

    def test_numbers_in_a_text(self):
        self.assertEqual(numbers.numbers_in("Paid 47 279.80 KZT on loan 103, 2026-11-22"), {"47279.8", "103", "2026", "11", "22"})
        self.assertEqual(numbers.numbers_in("no digits here"), set())


class TextCheckTests(ReconcileBase):
    def setUp(self):
        super().setUp()
        self.row = make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=Decimal("47279.80"), description="Aigerim Bekovaa")
        self.ctx = tools.Context(self.row)
        tools.run_tool(self.ctx, "find_clients", {"query": "Aigerim Bekova"})
        tools.run_tool(self.ctx, "get_unpaid_installments", {"loan_id": self.l_aig.pk})

    def allowed(self):
        return numbers.allowed_numbers(self.row, self.ctx.calls, self.ctx.results)

    def test_numbers_of_the_row_the_arguments_and_the_results_are_allowed(self):
        allowed = self.allowed()
        self.assertIn(str(self.l_aig.pk), allowed)  # the loan number in the row and in the results
        self.assertIn("47279.8", allowed)  # the amount of the row
        self.assertIn("1", allowed)  # an installment number from a tool result

    def test_a_text_with_known_numbers_passes(self):
        clean, bad = numbers.check_texts([f"The amount 47 279.80 fits loan {self.l_aig.pk}."], self.allowed(), set())
        self.assertEqual((len(clean), bad), (1, 0))
        self.assertIsNotNone(clean[0])

    def test_an_invented_loan_number_or_amount_fails(self):
        clean, bad = numbers.check_texts(["Loan 987654 matches.", "The balance is 123 456.78 KZT.", "Fine, no numbers."],
                                         self.allowed(), set())
        self.assertEqual(clean, [None, None, "Fine, no numbers."])
        self.assertEqual(bad, 2)

    def test_names_that_came_from_the_database_are_not_allowed_in_the_text(self):
        banned = numbers.forbidden_names(self.row, self.ctx.results)
        self.assertIn("bekova", banned)  # the database spelling
        self.assertNotIn("aigerim", banned)  # written in the bank text too
        clean, bad = numbers.check_texts(["The client is Bekova.", "Name seen in the bank text: Aigerim."], self.allowed(), banned)
        self.assertEqual((clean[0], bad), (None, 1))
        self.assertIsNotNone(clean[1])

    def test_a_cyrillic_name_is_caught_too(self):
        clean, _bad = numbers.check_texts(["Клиент Бекова"], self.allowed(), {"bekova"})
        self.assertEqual(clean, [None])

    def test_money_of_the_tools_cannot_be_quoted_but_the_amount_of_the_row_can(self):
        installments = json.loads(self.ctx.results[-1])["installments"]
        other = next(i["remaining_kzt"] for i in installments if i["remaining_kzt"] != "47279.80")  # a number that only a tool has
        texts = [f"The installment is {other}.", "The amount 47 279.80 is the installment.", "It is installment 1 of loan %d." % self.l_aig.pk]
        clean, bad = numbers.check_texts(texts, self.allowed(), set())
        self.assertEqual((clean[0], bad), (None, 1))
        self.assertIsNotNone(clean[1])
        self.assertIsNotNone(clean[2])  # loan numbers and installment numbers are fine

    def test_a_name_with_a_case_ending_is_caught_and_the_spelling_of_the_bank_text_is_kept(self):
        banned = {"bekova"}
        clean, bad = numbers.check_texts(["Клиент Бековой", "The text says Bekovaa.", "Seitkali is not a database name."], self.allowed(), banned, keep={"bekovaa"})
        self.assertEqual((clean[0], bad), (None, 1))
        self.assertIsNotNone(clean[1])
        self.assertIsNotNone(clean[2])
