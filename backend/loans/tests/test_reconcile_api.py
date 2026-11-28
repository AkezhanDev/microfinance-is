"""The API of the AI suggestions and the import column "description"."""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from loans.models import AiReconcileRun, Payment, UnmatchedPayment
from loans.reconcile import providers
from loans.reconcile.providers import Chain, FakeProvider

from .helpers import ago
from .reconcile_base import ReconcileBase, make_row, snapshot
from .reconcile_fakes import final, live_env, tool_call


class AiApiTests(ReconcileBase):
    def setUp(self):
        super().setUp()
        self.row = make_row(raw_loan_ref=str(self.l_aig.pk), amount_kzt=Decimal("12345.67"), description="Aigerim Bekova")
        self.url = f"/api/payments/unmatched/{self.row.pk}/ai-suggest/"

    def fake_chain(self, *a, **k):
        return Chain([FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}),
                                    final("post_to_loan", self.l_aig.pk, "medium", [f"The row names loan {self.l_aig.pk}."])])])

    def test_only_the_collector_and_the_admin_may_use_it(self):
        for user, status in (("collector", 200), ("admin", 200), ("officer1", 403), ("risk", 403), ("anna", 403), ("anon", 403)):
            c = self.as_user(None if user == "anon" else user)
            self.assertEqual(c.post(self.url, {}, format="json").status_code, status, user)
            self.assertEqual(c.get(self.url).status_code, status, user)

    def test_post_returns_a_suggestion_and_saves_it(self):
        response = self.as_user("collector").post(self.url, {}, format="json")
        data = response.json()["suggestion"]
        self.assertEqual((data["action"], data["loan_id"], data["mode"], data["fallback_reason"]), ("post_to_loan", self.l_aig.pk, "stub", "mode_off"))
        self.assertEqual(set(data), {"action", "loan_id", "confidence", "reasons", "risks", "mode", "fallback_reason", "provider",
                                     "model", "steps", "rules", "run_id", "created_at", "cached", "codes", "view"})  # codes: for the template text
        self.assertEqual(AiReconcileRun.objects.count(), 1)

    def test_get_returns_the_last_saved_result_and_never_asks_a_model(self):
        c = self.as_user("collector")
        self.assertEqual(c.get(self.url).json(), {"suggestion": None})
        c.post(self.url, {}, format="json")
        with live_env(), mock.patch.object(providers, "default_chain", side_effect=AssertionError("a model was asked")):
            data = c.get(self.url).json()["suggestion"]
        self.assertEqual((data["action"], data["cached"]), ("post_to_loan", True))
        self.assertEqual(AiReconcileRun.objects.count(), 1)

    def test_a_live_run_through_the_api(self):
        with live_env(), mock.patch.object(providers, "default_chain", side_effect=self.fake_chain):
            data = self.as_user("collector").post(self.url, {"force": True}, format="json").json()["suggestion"]
        self.assertEqual((data["mode"], data["provider"], len(data["steps"])), ("live", "fake", 1))

    def test_texts_follow_the_language_of_the_request(self):
        data = self.as_user("collector", lang="ru").post(self.url, {}, format="json").json()["suggestion"]
        self.assertIn("кредит", " ".join(data["reasons"]))
        data = self.as_user("collector", lang="kk").post(self.url, {"force": True}, format="json").json()["suggestion"]
        self.assertIn("несие", " ".join(data["reasons"]))

    def test_a_saved_template_follows_the_language_switch(self):
        self.as_user("collector", lang="en").post(self.url, {}, format="json")
        for lang, word in (("ru", "кредит"), ("kk", "несие")):
            got = self.as_user("collector", lang=lang).get(self.url).json()["suggestion"]
            self.assertIn(word, " ".join(got["reasons"]), lang)
            row = self.as_user("collector", lang=lang).get("/api/payments/unmatched/").json()["results"][0]
            self.assertIn(word, " ".join(row["suggestion"]["reasons"]), lang)
        back = self.as_user("collector", lang="en").get(self.url).json()["suggestion"]
        self.assertIn("The bank row names loan", " ".join(back["reasons"]))
        self.assertEqual(AiReconcileRun.objects.count(), 1)  # reading in another language saves nothing

    def test_the_text_of_a_model_run_keeps_its_language(self):
        with live_env(), mock.patch.object(providers, "default_chain", side_effect=self.fake_chain):
            self.as_user("collector").post(self.url, {}, format="json")
        got = self.as_user("collector", lang="ru").get(self.url).json()["suggestion"]
        self.assertEqual(got["reasons"], [f"The row names loan {self.l_aig.pk}."])

    def test_an_unknown_row_is_404_and_a_closed_row_is_400(self):
        c = self.as_user("collector")
        self.assertEqual(c.post("/api/payments/unmatched/999999/ai-suggest/", {}, format="json").status_code, 404)
        UnmatchedPayment.objects.filter(pk=self.row.pk).update(status="dismissed")
        self.assert_error(c.post(self.url, {}, format="json"), 400, "rule_broken")

    def test_a_wrong_force_value_is_a_form_error(self):
        self.assert_error(self.as_user("collector").post(self.url, {"force": "maybe"}, format="json"), 400, "validation_error")

    def test_too_many_model_calls_give_a_translated_429(self):
        c = self.as_user("collector", lang="ru")
        with live_env(AI_CALLS_PER_HOUR=10), mock.patch.object(providers, "default_chain", side_effect=self.fake_chain):
            for i in range(10):
                row = make_row(raw_loan_ref=str(self.l_aig.pk), description=f"n{i}")
                self.assertEqual(c.post(f"/api/payments/unmatched/{row.pk}/ai-suggest/", {}, format="json").status_code, 200)
            response = c.post(f"/api/payments/unmatched/{self.row.pk}/ai-suggest/", {}, format="json")
        self.assertEqual(response.status_code, 429)
        self.assertIn("Слишком много", response.json()["detail"])

    def test_the_business_tables_do_not_change(self):
        before = snapshot()
        self.as_user("collector").post(self.url, {}, format="json")
        self.as_user("admin").get(self.url)
        self.assertEqual(snapshot(), before)

    # ---- the list of unmatched rows

    def test_the_list_shows_the_description_and_the_last_suggestion(self):
        c = self.as_user("collector")
        before = c.get("/api/payments/unmatched/").json()["results"]
        self.assertEqual([r["suggestion"] for r in before], [None])
        c.post(self.url, {}, format="json")
        row = c.get("/api/payments/unmatched/").json()["results"][0]
        self.assertEqual((row["description"], row["suggestion"]["action"]), ("Aigerim Bekova", "post_to_loan"))

    # ---- batch

    def test_batch_takes_at_most_five_rows_without_a_suggestion(self):
        for i in range(6):
            make_row(description=f"extra {i}")
        c = self.as_user("collector")
        first = c.post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual((len(first["suggestions"]), first["stopped"]), (5, ""))
        second = c.post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual(len(second["suggestions"]), 2)  # 7 rows in all: 5 done, 2 left
        third = c.post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual(third["suggestions"], {})

    def test_batch_stops_when_the_daily_budget_is_used(self):
        for i in range(3):
            make_row(description=f"extra {i}")
        AiReconcileRun.objects.create(unmatched=self.row, language="en", input_hash="x", mode="live", rule_action="a",
                                      rule_confidence="low", action="needs_human", confidence="low", prompt_tokens=200_000)
        AiReconcileRun.objects.filter(unmatched=self.row).update(unmatched=make_row())  # keep self.row without a run
        with live_env(), mock.patch.object(providers, "default_chain", side_effect=self.fake_chain):
            data = self.as_user("admin").post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual(data["stopped"], "budget")
        self.assertEqual(len(data["suggestions"]), 1)  # it stops after the first row that hit the budget

    def test_batch_stops_when_the_time_for_one_request_is_used(self):
        for i in range(3):
            make_row(description=f"extra {i}")
        with live_env(AI_BATCH_SECONDS=0), mock.patch.object(providers, "default_chain", side_effect=self.fake_chain):
            data = self.as_user("collector").post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual((len(data["suggestions"]), data["stopped"]), (1, "time"))  # the first row is always done

    def test_batch_time_limit_does_not_matter_for_quick_template_runs(self):
        for i in range(3):
            make_row(description=f"extra {i}")
        data = self.as_user("collector").post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json").json()
        self.assertEqual((len(data["suggestions"]), data["stopped"]), (4, ""))

    # ---- the log of runs

    def test_the_run_log_is_for_the_admin_only_and_has_no_result_text(self):
        self.as_user("collector").post(self.url, {}, format="json")
        self.assert_error(self.as_user("collector").get("/api/ai-runs/"), 403)
        page = self.as_user("admin").get("/api/ai-runs/").json()
        rows = page["results"]
        self.assertEqual((len(rows), page["count"]), (1, 1))
        self.assertNotIn("result", rows[0])
        self.assertEqual((rows[0]["bank_ref"], rows[0]["user"], rows[0]["mode"], rows[0]["tokens"]), (self.row.bank_ref, "collector", "stub", 0))

    def test_the_run_log_is_paged(self):
        for i in range(32):
            AiReconcileRun.objects.create(unmatched=self.row, language="en", input_hash=str(i), mode="stub", rule_action="a",
                                          rule_confidence="low", action="needs_human", confidence="low")
        page = self.as_user("admin").get("/api/ai-runs/").json()
        self.assertEqual((len(page["results"]), page["count"], page["pages"]), (15, 32, 3))  # pages of 15, newest first


class ImportDescriptionTests(ReconcileBase):
    def upload(self, text):
        file = SimpleUploadedFile("bank.csv", text.encode("utf-8"), content_type="text/csv")
        return self.as_user("collector").post("/api/payments/import/", {"file": file}, format="multipart")

    def test_an_old_file_without_the_column_still_works(self):
        day = ago(3).isoformat()
        response = self.upload(f"bank_ref,loan_id,amount_kzt,paid_at\nOLD-1,{self.l_aig.pk},1000,{day}\nOLD-2,,500,{day}\n")
        self.assertEqual((response.status_code, response.json()["posted"], response.json()["unmatched"]), (200, 1, 1))
        self.assertEqual(UnmatchedPayment.objects.get(bank_ref="OLD-2").description, "")

    def test_the_description_is_saved_for_unmatched_rows_only(self):
        day = ago(3).isoformat()
        self.upload(f'bank_ref,loan_id,amount_kzt,paid_at,description\nNEW-1,{self.l_aig.pk},1000,{day},"for the loan"\nNEW-2,,500,{day},"Aigerim Bekova"\n')
        self.assertEqual(UnmatchedPayment.objects.get(bank_ref="NEW-2").description, "Aigerim Bekova")
        self.assertFalse(UnmatchedPayment.objects.filter(bank_ref="NEW-1").exists())  # posted: no unmatched row
        self.assertTrue(Payment.objects.filter(bank_ref="NEW-1").exists())

    def test_the_description_is_one_clean_line_of_at_most_300_characters(self):
        day = ago(3).isoformat()
        long_text = "x" * 400
        self.upload(f'bank_ref,loan_id,amount_kzt,paid_at,description\nCLEAN-1,,500,{day},"line one\nline two\ttab\x07bell"\nCLEAN-2,,500,{day},{long_text}\n')
        self.assertEqual(UnmatchedPayment.objects.get(bank_ref="CLEAN-1").description, "line one line two tab bell")
        self.assertEqual(len(UnmatchedPayment.objects.get(bank_ref="CLEAN-2").description), 300)

    def test_a_loan_number_with_an_unusual_digit_is_an_unmatched_row_not_a_crash(self):
        day = ago(3).isoformat()
        response = self.upload(f"bank_ref,loan_id,amount_kzt,paid_at\nSUP-1,²,500,{day}\nSUP-2,１２,500,{day}\n")
        self.assertEqual((response.status_code, response.json()["unmatched"]), (200, 2))

    def test_importing_the_same_file_twice_adds_nothing(self):
        text = "bank_ref,loan_id,amount_kzt,paid_at,description\nTWICE-1,,500,%s,\"Aigerim\"\n" % ago(3).isoformat()
        self.upload(text)
        count = UnmatchedPayment.objects.count()
        self.assertEqual(self.upload(text).json()["duplicates"], 1)
        self.assertEqual(UnmatchedPayment.objects.count(), count)


class BatchLimitTests(ReconcileBase):
    def test_the_hourly_limit_in_the_middle_of_a_batch_keeps_the_rows_that_were_done(self):
        for i in range(4):
            make_row(raw_loan_ref=str(self.l_aig.pk), description=f"batch {i}")
        old = make_row(description="old runs")
        for i in range(8):  # eight model calls in the last hour: two more are allowed
            AiReconcileRun.objects.create(unmatched=old, created_by=self.collector, language="en", input_hash=f"h{i}", mode="live",
                                          rule_action="a", rule_confidence="low", action="needs_human", confidence="low")
        fake = lambda *a, **k: Chain([FakeProvider([tool_call("get_loan", {"loan_id": self.l_aig.pk}), final("needs_human", None, "low")])])  # noqa: E731
        with live_env(AI_CALLS_PER_HOUR=10), mock.patch.object(providers, "default_chain", side_effect=fake):
            response = self.as_user("collector").post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual((len(data["suggestions"]), data["stopped"]), (2, "limit"))
        self.assertEqual(AiReconcileRun.objects.filter(created_at__gte=timezone.now() - timedelta(minutes=5)).count(), 10)

    def test_a_person_already_at_the_limit_still_gets_the_plain_429(self):
        make_row(description="first")
        old = make_row(description="old runs")
        for i in range(10):
            AiReconcileRun.objects.create(unmatched=old, created_by=self.collector, language="en", input_hash=f"h{i}", mode="live",
                                          rule_action="a", rule_confidence="low", action="needs_human", confidence="low")
        with live_env(AI_CALLS_PER_HOUR=10), mock.patch.object(providers, "default_chain", side_effect=lambda: Chain([FakeProvider([])])):
            response = self.as_user("collector").post("/api/payments/unmatched/ai-suggest-batch/", {}, format="json")
        self.assertEqual(response.status_code, 429)
