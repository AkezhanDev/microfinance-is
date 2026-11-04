"""Finds every text that must be translated (no gettext tools needed).

Used by scripts/build_translations.py. Run it alone to print the list:
    python scripts/extract_messages.py
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_NAMES = {"_", "gettext", "gettext_lazy", "gettext_noop", "pgettext", "ngettext"}
TRANS_RE = re.compile(r"""\{%\s*trans\s+(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')""")
BLOCK_RE = re.compile(r"\{%\s*blocktrans[^%]*%\}(.*?)\{%\s*endblocktrans\s*%\}", re.S)
# {% trans 'a' %} is also used inside attributes like placeholder="{% trans 'x' %}"


def python_messages(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", getattr(node.func, "attr", None))
            if name in PY_NAMES and node.args and isinstance(node.args[0], ast.Constant):
                if isinstance(node.args[0].value, str):
                    yield node.args[0].value


def template_messages(path):
    text = path.read_text(encoding="utf-8")
    for m in TRANS_RE.finditer(text):
        yield (m.group(1) if m.group(1) is not None else m.group(2)).replace("\\'", "'").replace('\\"', '"')
    for m in BLOCK_RE.finditer(text):
        yield re.sub(r"\s+", " ", m.group(1)).strip()


def collect():
    found = {}
    for path in sorted((ROOT / "loans").rglob("*.py")):
        if "tests" in path.parts or "migrations" in path.parts:
            continue
        for msg in python_messages(path):
            found.setdefault(msg, str(path.relative_to(ROOT)))
    for path in sorted((ROOT / "loans").rglob("*.html")):
        for msg in template_messages(path):
            found.setdefault(msg, str(path.relative_to(ROOT)))
    for path in sorted((ROOT / "config").rglob("*.py")):
        for msg in python_messages(path):
            found.setdefault(msg, str(path.relative_to(ROOT)))
    return found


if __name__ == "__main__":
    items = collect()
    for msg, where in items.items():
        print(f"{where}\t{msg}")
    print(len(items), "messages")
