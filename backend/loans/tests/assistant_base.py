"""Shared set-up for the chat tests: two borrowers with their own users, scripted model answers."""
import json
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache

from loans.assistant import service
from loans.reconcile import providers

from .api_base import ApiBase
from .helpers import PASSWORD, ago, make_active_loan


def says(text):
    return {"role": "assistant", "content": text}


def calls(name, args, call_id="1"):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


class Recorder(providers.FakeProvider):
    """Keeps everything it is sent: the tests read what the model could see."""

    def complete(self, messages, tools, tool_choice, timeout, max_tokens):
        self.sent = getattr(self, "sent", []) + [json.dumps(messages, ensure_ascii=False)]
        return super().complete(messages, tools, tool_choice, timeout, max_tokens)


def live_env(**extra):
    values = {"AI_RECONCILE_MODE": "live", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""}
    values.update({k: str(v) for k, v in extra.items()})
    return mock.patch.dict(os.environ, values)


class ChatBase(ApiBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        env = mock.patch.dict(os.environ, {"AI_RECONCILE_MODE": "", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""})
        env.start()
        self.addCleanup(env.stop)
        self.anna.full_name = "Anna Petrova"
        self.anna.save()
        self.boris.full_name = "Boris Karimov"
        self.boris.save()
        self.boris.user = get_user_model().objects.create_user("boris", password=PASSWORD)
        self.boris.save()

    def chat(self, username, message, lang="en", history=None, chain=None):
        user = get_user_model().objects.get(username=username)
        return service.chat(user, message, history or [], lang, provider_chain=chain)

    def live(self, username, message, *steps, lang="en", history=None, **env):
        provider = Recorder(list(steps))
        with live_env(**env):
            return self.chat(username, message, lang, history, chain=[provider]), provider
