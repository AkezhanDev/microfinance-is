"""Shared set-up for the API tests."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import translation
from rest_framework.test import APIClient

from loans.models import Role

from .helpers import PASSWORD, ago, make_active_loan, make_client, make_product, make_staff


class ApiBase(TestCase):
    def setUp(self):
        cache.clear()  # the login limit keeps its counters in the cache
        self.addCleanup(translation.deactivate)  # a request with Accept-Language must not leak into other tests
        self.s = make_staff()
        self.product = make_product()
        self.anna = make_client("Anna Client", income=5_000_000)
        self.boris = make_client("Boris Client", income=5_000_000)
        self.anna.user = get_user_model().objects.create_user("anna", password=PASSWORD)
        self.anna.save()
        self.loan_a = make_active_loan(self.s, self.anna, self.product, 300_000, 6, disbursed=ago(70))
        self.loan_b = make_active_loan(self.s, self.boris, self.product, 200_000, 6, disbursed=ago(20))

    def as_user(self, username=None, lang=None):
        """A fresh API client, logged in (or anonymous when username is None)."""
        c = APIClient()
        if lang:
            c.defaults["HTTP_ACCEPT_LANGUAGE"] = lang
        if username:
            self.assertTrue(c.login(username=username, password=PASSWORD))
        return c

    def assert_error(self, response, status, code=None):
        """Every error has the same body: detail, code, fields."""
        self.assertEqual(response.status_code, status, response.content[:300])
        self.assertEqual(set(response.json()), {"detail", "code", "fields"})
        if code:
            self.assertEqual(response.json()["code"], code)
        return response.json()


EMPLOYEE_ROLES = {Role.LOAN_OFFICER, Role.RISK_MANAGER, Role.COLLECTOR, Role.ADMIN}
