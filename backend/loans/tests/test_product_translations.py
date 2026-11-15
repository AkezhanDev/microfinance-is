"""Product descriptions in three languages (English is the fallback)."""
from .api_base import ApiBase


class ProductTranslationTests(ApiBase):
    def setUp(self):
        super().setUp()
        self.product.description = "Main product"
        self.product.description_ru = "Основной продукт"
        self.product.description_kk = ""
        self.product.save()

    def text(self, lang, user="officer1"):
        rows = self.as_user(user, lang=lang).get("/api/products/").json()
        return next(p for p in rows if p["id"] == self.product.pk)

    def test_description_follows_the_request_language(self):
        self.assertEqual(self.text("en")["description"], "Main product")
        self.assertEqual(self.text("ru")["description"], "Основной продукт")

    def test_a_blank_translation_falls_back_to_english(self):
        self.assertEqual(self.text("kk")["description"], "Main product")

    def test_no_language_header_gives_english(self):
        self.assertEqual(self.text(None)["description"], "Main product")

    def test_the_three_raw_texts_are_returned_for_the_admin_page(self):
        p = self.text("ru", user="admin")
        self.assertEqual((p["description_en"], p["description_ru"], p["description_kk"]), ("Main product", "Основной продукт", ""))

    def test_admin_edits_all_three(self):
        r = self.as_user("admin").patch(f"/api/products/{self.product.pk}/", {
            "description": "A", "description_ru": "Б", "description_kk": "В"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual((self.product.description, self.product.description_ru, self.product.description_kk), ("A", "Б", "В"))
        self.assertEqual(self.text("kk")["description"], "В")

    def test_texts_are_limited_to_300_characters(self):
        r = self.as_user("admin").patch(f"/api/products/{self.product.pk}/", {"description_kk": "x" * 301}, format="json")
        self.assertIn("description_kk", self.assert_error(r, 400, "validation_error")["fields"])
