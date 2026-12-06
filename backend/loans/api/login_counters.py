"""The wrong-password counters of a login, shared by the API login and the Django admin login.

Two rules (the numbers are below and in settings.LOGIN_IP_LIMIT):
1. Per username and IP: after 5 wrong passwords in a row the login of this username from this IP is blocked for
   5 minutes. The count is kept per username text (also for names that do not exist, so nobody can find out which
   usernames are real). A good login resets it. With the IP in the key a stranger cannot lock out a real user
   (the demo usernames are public) - the person at the real computer can still log in.
2. Per IP: after LOGIN_IP_LIMIT wrong passwords (any usernames) from one IP in 5 minutes the login is blocked for
   that IP. A good login does not reset it. This stops a robot that tries many usernames.
The counters live in the cache table of the database, so all workers see the same numbers.
"""
import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.translation import gettext as _

from .client_ip import client_ip

MAX_WRONG_LOGINS = 5
MAX_WRONG_PER_ACCOUNT = 50  # from all IPs together: many addresses cannot guess one password without end
LOCK_SECONDS = 5 * 60


def wrong_login_key(username, ip=""):
    return "wrong_logins:" + hashlib.sha256(f"{username.strip().lower()}|{ip}".encode()).hexdigest()


def wrong_ip_key(ip):
    return "wrong_ip:" + hashlib.sha256(ip.encode()).hexdigest()


class LoginCounters:
    """The counters for one login attempt: read them, ask if the login is blocked, count a wrong or a good password."""

    def __init__(self, request, username):
        self.ip = client_ip(request)
        self.user_key = wrong_login_key(username, self.ip or "")
        self.account_key = wrong_login_key(username, "*all*")
        # No IP (or the rule is off with LOGIN_IP_LIMIT=0): only the username rule works.
        self.ip_key = wrong_ip_key(self.ip) if self.ip and settings.LOGIN_IP_LIMIT > 0 else None
        self.by_user = cache.get(self.user_key, 0)
        self.by_account = cache.get(self.account_key, 0)
        self.by_ip = cache.get(self.ip_key, 0) if self.ip_key else 0

    def blocked_by(self):
        """"username", "ip", or None when the login may go on. A blocked login is not checked and the block is not extended."""
        if self.by_user >= MAX_WRONG_LOGINS or self.by_account >= MAX_WRONG_PER_ACCOUNT:
            return "username"
        if self.ip_key and self.by_ip >= settings.LOGIN_IP_LIMIT:
            return "ip"
        return None

    def wrong_password(self):
        """Count one wrong try (the block ends 5 minutes after the last one). Returns the rule that blocks now, or None."""
        self.by_user += 1
        cache.set(self.user_key, self.by_user, LOCK_SECONDS)
        self.by_account += 1
        cache.set(self.account_key, self.by_account, LOCK_SECONDS)
        if self.ip_key:
            self.by_ip += 1
            cache.set(self.ip_key, self.by_ip, LOCK_SECONDS)
        return self.blocked_by()

    def good_password(self):
        cache.delete(self.user_key)  # only the username counters: the IP counter is not reset
        cache.delete(self.account_key)


def guarded_admin_login(request):
    """/admin/login/ with the same limit as the API login (it was open for any number of wrong passwords)."""
    from django.contrib import admin  # here, so this module can be imported before the admin is ready

    if request.method != "POST":
        return admin.site.login(request)
    counters = LoginCounters(request, request.POST.get("username", ""))
    if counters.blocked_by():
        return HttpResponse(_("Too many wrong attempts. Login is blocked for 5 minutes."), status=429, content_type="text/plain")
    response = admin.site.login(request)
    if response.status_code == 302:  # the admin redirects after a good login
        counters.good_password()
    elif counters.wrong_password():  # this wrong password was the last one allowed: the same answer as the API login
        return HttpResponse(_("Too many wrong attempts. Login is blocked for 5 minutes."), status=429, content_type="text/plain")
    return response
