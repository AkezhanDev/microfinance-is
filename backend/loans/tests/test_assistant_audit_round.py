"""Chat bugs found by the audit of 6 December 2026: fixed-rules answers for employees, money text, statuses, time limit."""
import json
from unittest import mock

from loans import services
from loans.assistant import agent, intents
from loans.reconcile import numbers, providers

from .assistant_base import ChatBase, calls, live_env


class StaffRulesTests(ChatBase):
    def test_a_loan_number_gets_the_answer_about_that_loan(self):
        out = self.chat("officer1", f"balance of loan {self.loan_a.pk}")
        self.assertIn(f"Loan {self.loan_a.pk}", out["answer"])
        self.assertNotIn("No loans found", out["answer"])

    def test_a_client_name_with_other_words_is_found(self):
        out = self.chat("officer1", "How much does Anna Petrova owe?")
        self.assertIn("Anna Petrova", out["answer"])

    def test_only_a_client_name_is_a_question_about_the_client(self):
        out = self.chat("officer1", "Boris Karimov")
        self.assertFalse(out["refused"])
        self.assertIn("Boris Karimov", out["answer"])

    def test_a_question_without_a_loan_or_a_name_gets_the_hint(self):
        out = self.chat("officer1", "what is the balance?")
        self.assertIn("I can answer", out["answer"])

    def test_the_status_is_in_the_reader_language(self):
        out = self.chat("officer1", "Anna Petrova", lang="ru")
        self.assertNotIn("disbursed", out["answer"])
        self.assertIn("Выдан", out["answer"])


class MoneyTextTests(ChatBase):
    def test_money_has_spaces_and_no_float(self):
        self.assertEqual(intents.kzt("333484.23"), "333 484.23")
        self.assertEqual(intents.kzt("1730862.00"), "1 730 862")
        self.assertEqual(intents.kzt("0.10"), "0.10")

    def test_a_loan_not_paid_out_yet_owes_nothing_and_says_so(self):
        loan = services.create_loan(self.anna, self.s["officer1"], self.product, 100_000, 6)
        services.decide(loan.pk, self.s["officer2"], "approve")
        out = self.chat("anna", f"How much do I owe on loan {loan.pk}?")
        self.assertNotIn("0 KZT", out["answer"])
        self.assertIn("no active loan", out["answer"])


class TimeAndRetryTests(ChatBase):
    def test_all_rounds_share_one_deadline(self):
        provider = providers.FakeProvider([calls("get_my_loans", {}, "1"), calls("get_my_loans", {}, "2"), calls("get_my_loans", {}, "3")])
        clock = iter([0, 0, 15, 15, 30, 30, 45, 45])  # each round "takes" 15 s; the limit is 20 s for all of them
        with live_env(), mock.patch.object(agent.time, "monotonic", lambda: next(clock, 60)):
            out = agent.run(self.scope_of("anna"), "how much do I owe", [], "en", providers.Chain([provider]))
        self.assertEqual(out.fallback, "provider_failed")
        self.assertLess(provider.calls, 3)

    def test_no_hint_to_call_a_tool_when_the_tools_are_taken_away(self):
        payload = {"messages": [{"role": "system", "content": "s"}, {"role": "tool", "content": "{}"}],
                   "tools": [{"type": "function", "function": {"name": "get_loan"}}], "tool_choice": "auto"}
        body = json.dumps({"error": {"code": "tool_use_failed", "message": "tool get_loan did not match schema"}})
        sent = []
        provider = providers.OpenAICompatible("groq", "https://example.invalid", "GROQ_API_KEY", "m")

        def post(data, timeout):
            sent.append(json.loads(json.dumps(data)))
            if len(sent) == 1:
                raise providers.HTTPFailure(400, body)
            return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        with mock.patch.object(provider, "_post", post):
            provider._send(payload, 10)
        self.assertNotIn("tools", sent[1])
        self.assertNotIn("Call the tool", json.dumps(sent[1]["messages"]))

    def scope_of(self, username):
        from django.contrib.auth import get_user_model
        from loans.assistant import service
        return service.scope_of(get_user_model().objects.get(username=username))


class NumberWordsTests(ChatBase):
    def test_an_employee_is_not_a_number_word(self):
        self.assertIsNone(numbers.NUMBER_WORDS.search("Обратитесь к сотруднику банка."))
        self.assertIsNotNone(numbers.NUMBER_WORDS.search("пять сотен тенге"))
        self.assertIsNotNone(numbers.NUMBER_WORDS.search("сто тысяч"))


class AnswerTextTests(ChatBase):
    def test_narrow_spaces_stay_spaces_and_markdown_and_iso_dates_are_tidied(self):
        from loans.assistant import validate
        raw = "Your next payment is installment 2 of loan 106, due on **2027‑01‑26**."
        self.assertEqual(validate.tidy(validate.clean_text(raw)),
                         "Your next payment is installment 2 of loan 106, due on 26.01.2027.")


class OverdueCountTests(ChatBase):
    def test_an_answer_with_the_number_of_overdue_loans_passes_the_check(self):
        from loans.assistant import tools, validate
        from loans.assistant import service
        from django.contrib.auth import get_user_model
        scope = service.scope_of(get_user_model().objects.get(username="officer1"))
        tools.run_tool(scope, "list_overdue", "{}")
        count = tools.list_overdue(scope)["count"]
        self.assertIsNotNone(validate.verify(f"Просрочено кредитов: {count}.", scope, "Сколько кредитов просрочено?"))


class ProductionRoundTests(ChatBase):
    def test_a_russian_question_on_an_english_page_gets_a_russian_answer(self):
        out = self.chat("officer1", "Сводка по портфелю", lang="en")
        self.assertIn("Действующих кредитов", out["answer"])

    def test_a_kazakh_question_gets_a_kazakh_answer(self):
        from loans.assistant.service import language_of
        self.assertEqual(language_of("Менің қарызым қанша?", "en"), "kk")
        self.assertEqual(language_of("How much do I owe?", "ru"), "ru")

    def test_rule_answers_and_model_answers_use_the_page_formats(self):
        from loans.assistant import intents, validate
        self.assertEqual(intents.day("2026-08-17"), "17.08.2026")
        self.assertEqual(validate.tidy("Outstanding KZT 1,730,862.29 on 2026-08-17."),
                         "Outstanding KZT 1 730 862.29 on 17.08.2026.")
        self.assertEqual(validate.tidy("Loan 101: 47279.80 KZT in 2027."), "Loan 101: 47 279.80 KZT in 2027.")
