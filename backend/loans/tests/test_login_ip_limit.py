"""Login limit, second rule: wrong passwords are also counted per client IP."""
import hashlib
import time
from unittest import mock

from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, override_settings

from loans.api.auth_views import LOCK_SECONDS
from loans.api.client_ip import client_ip

from .api_base import ApiBase
from .helpers import PASSWORD

PROXY = "203.0.113.7"  # the address a trusted proxy wrote into X-Forwarded-For


def request_with(forwarded=None, remote="10.0.0.1"):
    extra = {"REMOTE_ADDR": remote}
    if forwarded is not None:
        extra["HTTP_X_FORWARDED_FOR"] = forwarded
    return RequestFactory().get("/", **extra)


class ClientIpTests(SimpleTestCase):
    def test_without_the_header_it_is_the_remote_address(self):
        self.assertEqual(client_ip(request_with(None, "198.51.100.9")), "198.51.100.9")

    def test_one_trusted_proxy_the_last_entry_counts(self):
        self.assertEqual(client_ip(request_with(f"1.1.1.1, {PROXY}")), PROXY)

    def test_the_forged_left_side_is_ignored(self):
        self.assertEqual(client_ip(request_with(f"6.6.6.6, 7.7.7.7, {PROXY}")), PROXY)

    @override_settings(TRUSTED_PROXY_HOPS=2)
    def test_two_hops_pick_the_second_entry_from_the_right(self):
        self.assertEqual(client_ip(request_with(f"6.6.6.6, 198.51.100.1, {PROXY}")), "198.51.100.1")

    @override_settings(TRUSTED_PROXY_HOPS=3)
    def test_a_header_that_is_too_short_falls_back_to_the_remote_address(self):
        self.assertEqual(client_ip(request_with(f"1.1.1.1, {PROXY}", "198.51.100.9")), "198.51.100.9")

    @override_settings(TRUSTED_PROXY_HOPS=0)
    def test_no_trusted_proxy_means_the_header_is_never_used(self):
        self.assertEqual(client_ip(request_with("1.1.1.1", "198.51.100.9")), "198.51.100.9")

    def test_nothing_usable_gives_none(self):
        self.assertIsNone(client_ip(request_with("not an ip")))
        self.assertIsNone(client_ip(request_with(None, "")))
        self.assertIsNone(client_ip(request_with(None, "garbage")))

    def test_ipv6_is_written_in_one_form(self):
        self.assertEqual(client_ip(request_with("2001:DB8:0:0:0:0:0:1")), "2001:db8::1")


class LoginIpLimitTests(ApiBase):
    def attempt(self, username="officer1", password="wrong", forwarded=f"9.9.9.9, {PROXY}", **extra):
        c = self.as_user(lang=extra.pop("lang", None))
        if forwarded is not None:
            extra["HTTP_X_FORWARDED_FOR"] = forwarded
        return c.post("/api/auth/login/", {"username": username, "password": password}, format="json", **extra)

    def wrong_from_many_names(self, n, start=0, **kw):
        """n wrong tries, each with another username (so the username rule never fires)."""
        return [self.attempt(f"robot{i}", **kw) for i in range(start, start + n)]

    def test_the_default_limit_is_20(self):
        answers = self.wrong_from_many_names(19)
        self.assertEqual({r.status_code for r in answers}, {400})
        self.assert_error(self.attempt("robot-last"), 429, "too_many_attempts")  # the 20th wrong try

    def test_blocks_after_the_limit_across_different_usernames(self):
        with override_settings(LOGIN_IP_LIMIT=5):
            self.assertEqual({r.status_code for r in self.wrong_from_many_names(4)}, {400})
            self.assert_error(self.attempt("robot4"), 429, "too_many_attempts")
            # blocked: a new name and even the right password are refused, before the password is checked
            self.assert_error(self.attempt("robot5"), 429, "too_many_attempts")
            self.assert_error(self.attempt("officer1", PASSWORD), 429, "too_many_attempts")

    def test_the_message_is_the_same_as_for_the_username_rule(self):
        with override_settings(LOGIN_IP_LIMIT=2):
            self.wrong_from_many_names(2)
            ru = self.attempt("officer1", PASSWORD, lang="ru").json()
        self.assertEqual(ru["code"], "too_many_attempts")
        self.assertIn("заблокирован", ru["detail"])

    def test_another_ip_is_not_blocked(self):
        with override_settings(LOGIN_IP_LIMIT=3):
            self.wrong_from_many_names(3)
            self.assertEqual(self.attempt("officer1", PASSWORD, forwarded="9.9.9.9, 198.51.100.5").status_code, 200)

    def test_a_good_login_does_not_reset_the_ip_counter(self):
        with override_settings(LOGIN_IP_LIMIT=6):
            self.wrong_from_many_names(3)
            self.assertEqual(self.attempt("officer1", PASSWORD).status_code, 200)
            # if the good login had reset the counter, these would be 400, 400, 400
            self.assertEqual([r.status_code for r in self.wrong_from_many_names(3, start=10)], [400, 400, 429])

    def test_a_forged_left_most_value_does_not_help_the_robot(self):
        with override_settings(LOGIN_IP_LIMIT=4):
            answers = [self.attempt(f"robot{i}", forwarded=f"10.0.0.{i}, {PROXY}") for i in range(4)]
        self.assertEqual([r.status_code for r in answers], [400, 400, 400, 429])

    @override_settings(TRUSTED_PROXY_HOPS=2, LOGIN_IP_LIMIT=3)
    def test_two_hops_count_by_the_second_entry_from_the_right(self):
        # same client (second from the right), other proxy address at the end: still one counter
        answers = [self.attempt(f"robot{i}", forwarded=f"198.51.100.1, 192.0.2.{i}") for i in range(3)]
        self.assertEqual([r.status_code for r in answers], [400, 400, 429])
        # another client behind the same proxies is a different counter
        self.assertEqual(self.attempt("robot9", forwarded="198.51.100.2, 192.0.2.1").status_code, 400)

    def test_limit_zero_turns_the_rule_off(self):
        with override_settings(LOGIN_IP_LIMIT=0):
            answers = self.wrong_from_many_names(40)
        self.assertEqual({r.status_code for r in answers}, {400})
        self.assertIsNone(cache.get("wrong_ip:" + hashlib.sha256(PROXY.encode()).hexdigest()))  # nothing counted

    def test_no_ip_means_the_ip_rule_is_skipped(self):
        with override_settings(LOGIN_IP_LIMIT=2):
            answers = self.wrong_from_many_names(6, forwarded="garbage", REMOTE_ADDR="unknown")
        self.assertEqual({r.status_code for r in answers}, {400})

    def test_the_username_rule_still_works_with_the_ip_rule(self):
        for _ in range(4):
            self.assert_error(self.attempt("officer1"), 400, "bad_credentials")
        self.assert_error(self.attempt("officer1"), 429, "too_many_attempts")

    def test_the_counter_is_kept_under_a_hashed_key(self):
        self.wrong_from_many_names(3)
        key = "wrong_ip:" + hashlib.sha256(PROXY.encode()).hexdigest()
        self.assertEqual(cache.get(key), 3)

    def test_the_block_ends_5_minutes_after_the_last_wrong_try(self):
        start = time.time()
        with override_settings(LOGIN_IP_LIMIT=3):
            self.wrong_from_many_names(3)
            with mock.patch("time.time", return_value=start + LOCK_SECONDS - 10):
                self.assert_error(self.attempt("officer1", PASSWORD), 429, "too_many_attempts")
            with mock.patch("time.time", return_value=start + LOCK_SECONDS + 5):
                self.assertEqual(self.attempt("officer1", PASSWORD).status_code, 200)


class SecurityLogTests(ApiBase):
    def post(self, username, password="wrong", forwarded=f"9.9.9.9, {PROXY}"):
        return self.as_user().post(
            "/api/auth/login/", {"username": username, "password": password}, format="json",
            HTTP_X_FORWARDED_FOR=forwarded,
        )

    def test_an_ip_block_writes_one_line_without_the_username(self):
        with override_settings(LOGIN_IP_LIMIT=2):
            self.post("first-name")
            with self.assertLogs("loans.security", level="WARNING") as logs:
                self.post("secret-user-name", "secret-password")  # the 2nd wrong try reaches the limit
        self.assertEqual(len(logs.records), 1)
        line = logs.output[0]
        self.assertIn("ip rule", line)
        self.assertIn(PROXY, line)
        self.assertIn("9.9.9.9, " + PROXY, line)  # the raw header, to tune TRUSTED_PROXY_HOPS
        self.assertNotIn("secret-user-name", line)
        self.assertNotIn("secret-password", line)

    def test_a_username_block_writes_one_line_without_the_username(self):
        for _ in range(4):
            self.post("secret-user-name", "secret-password")
        with self.assertLogs("loans.security", level="WARNING") as logs:
            self.post("secret-user-name", "secret-password")
        self.assertEqual(len(logs.records), 1)
        self.assertIn("username rule", logs.output[0])
        self.assertNotIn("secret", logs.output[0])

    def test_the_header_is_written_safely(self):
        with override_settings(LOGIN_IP_LIMIT=1):
            with self.assertLogs("loans.security", level="WARNING") as logs:
                self.post("x", forwarded="1.2.3.4\nFAKE LOG LINE, " + PROXY)
        self.assertEqual(len(logs.output[0].splitlines()), 1)  # no new line can be injected

    def test_no_line_when_nobody_is_blocked(self):
        with self.assertNoLogs("loans.security", level="WARNING"):
            self.post("officer1", PASSWORD)
            self.post("officer1")
