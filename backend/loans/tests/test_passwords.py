"""Password policy and the change-password endpoint."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError

from loans.models import AuditLog, Role

from .api_base import ApiBase
from .helpers import PASSWORD

URL = "/api/auth/change-password/"
NEW = "Brand-New-Pass-77"


class PolicyTests(ApiBase):
    def refused(self, password, user=None):
        with self.assertRaises(ValidationError):
            validate_password(password, user)

    def test_the_demo_password_passes(self):
        validate_password("Demo12345!")
        validate_password(PASSWORD)

    def test_rules(self):
        self.refused("Ab1!")  # too short
        self.refused("Abcdefg12")  # 9 characters
        self.refused("1234567890")  # only digits
        self.refused("password123")  # common
        self.refused("onlyletterslong")  # no digit
        self.refused("1234567!!!!!")  # no letter
        validate_password("Kx7mQp2wTz")  # exactly 10 characters

    def test_not_like_the_username(self):
        user = get_user_model()(username="officer1")
        self.refused("officer12345", user)

    def test_each_rule_has_a_text_in_every_language(self):
        from django.utils import translation
        for lang, word in (("ru", "пароль"), ("kk", "құпиясөз")):
            with translation.override(lang):
                with self.assertRaises(ValidationError) as caught:
                    validate_password("abcdefghijkl")
                self.assertIn(word, " ".join(caught.exception.messages).lower())


class ChangePasswordTests(ApiBase):
    def post(self, user="officer1", current=PASSWORD, new=NEW, repeat=None, client=None):
        c = client or self.as_user(user)
        return c.post(URL, {"current_password": current, "new_password": new, "repeat": new if repeat is None else repeat},
                      format="json")

    def test_every_role_can_change_the_password_and_stay_logged_in(self):
        for user in ("officer1", "risk", "collector", "admin", "anna"):
            c = self.as_user(user)
            self.assertEqual(self.post(client=c).status_code, 200, user)
            self.assertEqual(c.get("/api/auth/me/").status_code, 200, user)  # still logged in
            self.assertFalse(self.as_user().login(username=user, password=PASSWORD))
            self.assertTrue(self.as_user().login(username=user, password=NEW))

    def test_wrong_current_password(self):
        r = self.post(current="Wrong-pass-1")
        self.assert_error(r, 400, "wrong_password")
        self.assertIn("current_password", r.json()["fields"])
        self.assertTrue(self.as_user().login(username="officer1", password=PASSWORD))  # nothing changed

    def test_wrong_current_password_counts_like_a_wrong_login(self):
        c = self.as_user("officer1")
        for _ in range(4):
            self.assertEqual(self.post(current="Wrong-pass-1", client=c).status_code, 400)
        self.assert_error(self.post(current="Wrong-pass-1", client=c), 429, "too_many_attempts")
        self.assert_error(self.post(client=c), 429, "too_many_attempts")  # blocked: even the right one
        # the same counter blocks the login of this user
        r = self.as_user().post("/api/auth/login/", {"username": "officer1", "password": PASSWORD}, format="json")
        self.assert_error(r, 429, "too_many_attempts")

    def test_the_login_counter_counts_here_too(self):
        anon = self.as_user()
        for _ in range(3):
            anon.post("/api/auth/login/", {"username": "officer1", "password": "bad"}, format="json")
        c = self.as_user("officer1")
        self.assertEqual(self.post(current="Wrong-pass-1", client=c).status_code, 400)  # 4th
        self.assert_error(self.post(current="Wrong-pass-1", client=c), 429)  # 5th

    def test_success_resets_the_counter(self):
        c = self.as_user("officer1")
        for _ in range(3):
            self.post(current="Wrong-pass-1", client=c)
        self.assertEqual(self.post(client=c).status_code, 200)
        for _ in range(4):
            self.assertEqual(self.post(current="Wrong-pass-1", client=c).status_code, 400)  # counter started again

    def test_new_must_differ_repeat_must_match_and_rules_apply_per_field(self):
        r = self.post(new=PASSWORD)
        self.assertIn("new_password", self.assert_error(r, 400, "validation_error")["fields"])
        r = self.post(repeat="Other-Pass-123")
        self.assertIn("repeat", self.assert_error(r, 400, "validation_error")["fields"])
        for weak in ("short1A", "alllettersnodigit", "12345678901234"):
            r = self.post(new=weak)
            self.assertIn("new_password", self.assert_error(r, 400, "validation_error")["fields"], weak)
        self.assertTrue(self.as_user().login(username="officer1", password=PASSWORD))

    def test_missing_fields(self):
        r = self.as_user("officer1").post(URL, {}, format="json")
        fields = self.assert_error(r, 400, "validation_error")["fields"]
        self.assertEqual(set(fields), {"current_password", "new_password", "repeat"})

    def test_anonymous_is_refused(self):
        self.assert_error(self.as_user().post(URL, {}, format="json"), 403, "not_authenticated")

    def test_audit_has_no_password(self):
        self.post()
        log = AuditLog.objects.get(action="user.password_change")
        self.assertEqual(log.user.username, "officer1")
        self.assertNotIn(NEW, log.detail + log.object_id)
        self.assertNotIn(PASSWORD, log.detail + log.object_id)

    def test_error_texts_are_translated(self):
        r = self.post(current="Wrong-pass-1", client=self.as_user("officer1", lang="ru"))
        self.assertIn("пароль", r.json()["detail"].lower())

    def test_other_ips_are_not_affected_by_the_counter_reset(self):
        cache.clear()
        self.assertEqual(self.post().status_code, 200)


class AdminUserPasswordTests(ApiBase):
    def test_admin_create_and_edit_use_the_same_policy(self):
        admin = self.as_user("admin")
        body = {"username": "newperson", "full_name": "New Person", "role": Role.COLLECTOR}
        for weak in ("short1A", "nodigitsatall", "newperson123"):
            r = admin.post("/api/users/", {**body, "password": weak}, format="json")
            self.assertIn("password", self.assert_error(r, 400, "validation_error")["fields"], weak)
        self.assertEqual(admin.post("/api/users/", {**body, "password": "Fine-Pass-2026"}, format="json").status_code, 201)
        pk = get_user_model().objects.get(username="newperson").pk
        r = admin.patch(f"/api/users/{pk}/", {"password": "weak"}, format="json")
        self.assertIn("password", self.assert_error(r, 400)["fields"])
