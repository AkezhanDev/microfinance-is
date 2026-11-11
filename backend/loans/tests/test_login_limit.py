"""Protection against password guessing: 5 wrong passwords in a row block the login for 5 minutes."""
import time
from unittest import mock

from loans.api.auth_views import LOCK_SECONDS, MAX_WRONG_LOGINS

from .api_base import ApiBase
from .helpers import PASSWORD


class LoginLimitTests(ApiBase):
    def try_login(self, username="officer1", password="wrong", lang=None):
        c = self.as_user(lang=lang)
        return c.post("/api/auth/login/", {"username": username, "password": password}, format="json")

    def wrong_times(self, n, username="officer1"):
        for _ in range(n):
            self.try_login(username)

    def test_the_fifth_wrong_password_blocks_the_login(self):
        for _ in range(MAX_WRONG_LOGINS - 1):
            self.assert_error(self.try_login(), 400, "bad_credentials")
        self.assert_error(self.try_login(), 429, "too_many_attempts")

    def test_the_right_password_is_refused_while_blocked(self):
        self.wrong_times(MAX_WRONG_LOGINS)
        self.assert_error(self.try_login(password=PASSWORD), 429, "too_many_attempts")

    def test_four_wrong_then_right_works(self):
        self.wrong_times(MAX_WRONG_LOGINS - 1)
        self.assertEqual(self.try_login(password=PASSWORD).status_code, 200)

    def test_a_good_login_resets_the_counter(self):
        self.wrong_times(MAX_WRONG_LOGINS - 1)
        self.assertEqual(self.try_login(password=PASSWORD).status_code, 200)
        # four more wrong tries are fine again: the counter started from zero
        for _ in range(MAX_WRONG_LOGINS - 1):
            self.assert_error(self.try_login(), 400, "bad_credentials")

    def test_other_users_are_not_blocked(self):
        self.wrong_times(MAX_WRONG_LOGINS, "officer1")
        self.assertEqual(self.try_login("officer2", PASSWORD).status_code, 200)

    def test_unknown_names_are_blocked_the_same_way(self):
        # the answer must not tell which usernames exist
        self.wrong_times(MAX_WRONG_LOGINS - 1, "nobody")
        self.assert_error(self.try_login("nobody"), 429, "too_many_attempts")

    def test_username_case_does_not_help(self):
        self.wrong_times(MAX_WRONG_LOGINS - 1, "officer1")
        self.assert_error(self.try_login("OFFICER1"), 429, "too_many_attempts")

    def test_the_block_ends_5_minutes_after_the_last_wrong_try(self):
        start = time.time()
        self.wrong_times(MAX_WRONG_LOGINS)
        with mock.patch("time.time", return_value=start + LOCK_SECONDS - 10):
            # a try during the block does not make the block longer
            self.assert_error(self.try_login(password=PASSWORD), 429, "too_many_attempts")
        with mock.patch("time.time", return_value=start + LOCK_SECONDS + 5):
            self.assertEqual(self.try_login(password=PASSWORD).status_code, 200)

    def test_the_message_is_translated(self):
        self.wrong_times(MAX_WRONG_LOGINS - 1)
        ru = self.try_login(lang="ru").json()["detail"]
        self.assertIn("заблокирован", ru)
        kk = self.try_login(lang="kk").json()["detail"]
        self.assertIn("бұғатталды", kk)
