"""Scripted model answers for the reconciliation tests (no network anywhere)."""
import json
import os
from unittest import mock


def tool_call(name, args, call_id="1"):
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


def final(action, loan_id, confidence, reasons=(), risks=()):
    body = {"action": action, "loan_id": loan_id, "confidence": confidence, "reasons": list(reasons), "risks": list(risks)}
    return {"role": "assistant", "content": json.dumps(body)}


def live_env(**extra):
    """The environment of a live run (keys are empty: tests give the providers by argument)."""
    values = {"AI_RECONCILE_MODE": "live", "GROQ_API_KEY": "", "MISTRAL_API_KEY": ""}
    values.update({k: str(v) for k, v in extra.items()})
    return mock.patch.dict(os.environ, values)
