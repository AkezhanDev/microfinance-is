"""Model providers: Groq first, then Mistral. Both speak the OpenAI chat format, so plain urllib is enough.

Rules of this file:
- no retry loops and no sleeping: on 429, 5xx, a time-out or a network error we go to the next provider at once;
- a bad JSON answer is not retried here (the agent treats it as `bad_output`);
- keys, prompts and raw answers are never logged or stored; an error text is short (200 characters at most).
"""
import http.client
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from . import config

USER_AGENT = "mf55-reconcile/1.0"  # some providers refuse the default Python agent with 403


REASONING_REFUSED = set()  # provider names that answered HTTP 400 about reasoning_effort (remembered until restart)


class ProviderError(Exception):
    """One provider failed. The text is short and has no secrets."""


@dataclass
class Reply:
    message: dict
    prompt_tokens: int
    completion_tokens: int
    provider: str
    model: str


def estimate_tokens(messages, message):
    """When the provider sends no usage numbers: characters / 4."""
    chars = sum(len(json.dumps(m, ensure_ascii=False)) for m in messages)
    return chars // 4, len(json.dumps(message, ensure_ascii=False)) // 4


class OpenAICompatible:
    def __init__(self, name, url, key_name, model, reasoning=False):
        self.name, self.url, self.key_name, self.model, self.reasoning = name, url, key_name, model, reasoning

    def configured(self):
        return bool(config.key(self.key_name))

    def _post(self, payload, timeout):
        request = urllib.request.Request(
            self.url, data=json.dumps(payload).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {config.key(self.key_name)}", "Content-Type": "application/json",
                     "User-Agent": USER_AGENT},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (fixed https address)
            return json.loads(response.read().decode("utf-8"))

    def complete(self, messages, tools, tool_choice, timeout, max_tokens):
        payload = {"model": self.model, "messages": messages, "tools": tools, "tool_choice": tool_choice,
                   "max_tokens": max_tokens, "temperature": 0}
        if self.reasoning and self.name not in REASONING_REFUSED:
            payload["reasoning_effort"] = "low"
        try:
            try:
                data = self._post(payload, timeout)
            except urllib.error.HTTPError as exc:
                body = exc.read(600).decode("utf-8", "replace") if exc.code == 400 else ""
                if "reasoning_effort" not in payload or "reasoning" not in body:
                    raise
                REASONING_REFUSED.add(self.name)  # try once more, without the parameter
                payload.pop("reasoning_effort")
                data = self._post(payload, timeout)
            message = data["choices"][0]["message"]
            usage = data.get("usage") or {}
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"{self.name}: HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException) as exc:
            raise ProviderError(f"{self.name}: {type(exc).__name__}") from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError(f"{self.name}: unreadable answer") from None
        prompt, completion = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if not isinstance(prompt, int) or not isinstance(completion, int):
            prompt, completion = estimate_tokens(messages, message)
        return Reply(message, prompt, completion, self.name, self.model)


@dataclass
class FakeProvider:
    """For tests. `steps` is a list: a message dict, an exception, or the text "bad_json". It is chosen by an argument, never by env."""

    steps: list
    name: str = "fake"
    model: str = "fake-1"
    calls: int = 0
    seen: list = field(default_factory=list)

    def configured(self):
        return True

    def complete(self, messages, tools, tool_choice, timeout, max_tokens):
        self.calls += 1
        self.seen.append({"messages": len(messages), "tool_choice": tool_choice, "timeout": timeout})
        if not self.steps:
            raise ProviderError(f"{self.name}: no more steps")
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        message = {"role": "assistant", "content": "this is not json"} if step == "bad_json" else step
        return Reply(message, 200, 50, self.name, self.model)


class Chain:
    """Providers in order. A provider that failed in this run is skipped for the rest of the run."""

    def __init__(self, providers):
        self.providers = [p for p in providers if p.configured()]
        self.failed = set()

    def has_providers(self):
        return bool(self.providers)

    def complete(self, messages, tools, tool_choice, timeout, max_tokens, budget=None):
        """`timeout` is for one provider. `budget` is the time for the whole step: all providers together stay inside it."""
        errors = []
        started = time.monotonic()
        for provider in self.providers:
            if provider.name in self.failed:
                continue
            left = timeout if budget is None else min(timeout, budget - (time.monotonic() - started))
            if left < 1:
                errors.append("no time left")
                break
            try:
                return provider.complete(messages, tools, tool_choice, left, max_tokens)
            except ProviderError as exc:
                self.failed.add(provider.name)
                errors.append(str(exc)[:80])
        raise ProviderError("; ".join(errors)[:200] or "no provider")


def default_chain():
    groq = OpenAICompatible("groq", "https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY",
                            config.groq_model(), reasoning=True)
    mistral = OpenAICompatible("mistral", "https://api.mistral.ai/v1/chat/completions", "MISTRAL_API_KEY",
                               config.mistral_model())
    return Chain([groq, mistral])


def now():
    return time.monotonic()
