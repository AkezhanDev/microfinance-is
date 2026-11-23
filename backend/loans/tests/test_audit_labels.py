"""Every action code written to the audit log has a translated label in the React app."""
import ast
import json
import os
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BACKEND = Path(settings.BASE_DIR)
I18N = BACKEND.parent / "frontend" / "src" / "i18n"


def audit_codes():
    """Walk the source of the backend (not the tests) and collect the 2nd argument of every audit(...) call."""
    codes = {}
    for path in BACKEND.rglob("*.py"):
        parts = path.relative_to(BACKEND).parts
        if parts[0] in ("venv", ".venv", "staticfiles", "scripts") or "tests" in parts or "migrations" in parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "audit":
                arg = node.args[1] if len(node.args) > 1 else None
                codes[f"{path.name}:{node.lineno}"] = arg.value if isinstance(arg, ast.Constant) else None
    return codes


def flatten(data, prefix=""):
    for key, value in data.items():
        if isinstance(value, dict):
            yield from flatten(value, f"{prefix}{key}.")
        else:
            yield f"{prefix}{key}", value


class AuditLabelTests(SimpleTestCase):
    def test_we_found_the_audit_calls(self):
        self.assertGreater(len(audit_codes()), 20)

    def test_every_action_is_a_plain_string(self):
        """A code made at run time (an f-string) cannot be checked, so it is not allowed."""
        dynamic = [where for where, code in audit_codes().items() if code is None]
        self.assertEqual(dynamic, [], "write the action code as a plain string")

    def test_every_code_has_a_label_in_every_language(self):
        if not I18N.is_dir():
            # The compose file mounts the folder. Without it we skip on a laptop, but CI must never skip.
            if os.environ.get("CI"):
                self.fail(f"CI is set but {I18N} does not exist, so the labels were not checked")
            self.skipTest(f"{I18N} is not mounted in this environment")
        for lang in ("en", "ru", "kk"):
            labels = dict(flatten(json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8"))))
            missing = sorted({code for code in audit_codes().values() if code and f"audit.action.{code}" not in labels})
            self.assertEqual(missing, [], f"add audit.action.<code> to {lang}.json")
