"""Shared set-up for the loan review tests: clients with chosen history, and scripted model answers."""
import json
import os
from decimal import Decimal
from unittest import mock

from django.utils import timezone

from loans import services
from loans.models import AuditLog, Loan, LoanDecision
from loans.reconcile import providers
from loans.review import service

from .api_base import ApiBase
from .helpers import ago, closed_loan, make_active_loan, make_client, make_product, make_staff


def model_says(**fields):
    """A scripted model message: the tool final_answer with these fields."""
    body = {"verdict": "ok", "summary": "", "flags": [], "questions_for_client": []}
    body.update(fields)
    call = {"id": "1", "type": "function", "function": {"name": "final_answer", "arguments": json.dumps(body)}}
    return {"role": "assistant", "content": None, "tool_calls": [call]}


class Recorder(providers.FakeProvider):
    """A fake provider that keeps every message it was sent (to check what the model can see)."""

    def complete(self, messages, tools, tool_choice, timeout, max_tokens):
        self.sent = getattr(self, "sent", []) + [json.dumps(messages, ensure_ascii=False)]
        return super().complete(messages, tools, tool_choice, timeout, max_tokens)


def live_env(**extra):
    values = {"AI_RECONCILE_MODE": "live", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""}
    values.update({k: str(v) for k, v in extra.items()})
    return mock.patch.dict(os.environ, values)


class ReviewBase(ApiBase):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)

    def applied(self, name="Dana Client", income=1_000_000, amount=100_000, term=6, city="Almaty", product=None):
        """An application waiting for a decision, made by officer1 (so officer2 may decide)."""
        client = make_client(name, income=income)
        if city != "Almaty":
            client.city = city
            client.save()
        loan = services.create_loan(client, self.s["officer1"], product or self.product, amount, term)
        return loan

    def review(self, loan, user="officer2", lang="en", chain=None):
        return service.review(self.s[user].user, loan.pk, lang, provider_chain=chain)

    def live_review(self, loan, *steps, lang="en", user="officer2"):
        provider = Recorder(list(steps))
        with live_env():
            out = self.review(loan, user=user, lang=lang, chain=[provider])
        return out, provider

    def fresh_live(self, *steps):
        """A review of a NEW application (so nothing is shared between two calls) with a scripted model."""
        self.counter = getattr(self, "counter", 0) + 1
        return self.review(self.applied(name=f"Fresh {self.counter}"), chain=[Recorder(list(steps))])
