"""Builds locale/ru and locale/kk (.po and .mo) without the gettext tools.

    python scripts/build_translations.py

It reads every text found by extract_messages.py and takes the translation from
scripts/translations.py. If a text has no translation, the script stops and lists it.
"""
import sys
from pathlib import Path

import polib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_messages import ROOT, collect, template_messages  # noqa: E402
from translations import T  # noqa: E402

LANGS = {"ru": 0, "kk": 1}
PLURAL = {
    "ru": "nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);",
    "kk": "nplurals=2; plural=(n != 1);",
}


def main():
    found = collect()
    template_texts = set()
    for path in sorted((ROOT / "loans").rglob("*.html")):
        template_texts.update(template_messages(path))
    missing = [m for m in found if m not in T]
    unused = [m for m in T if m not in found]
    if missing:
        print("MISSING translations:")
        for m in missing:
            print("  -", m)
        sys.exit(1)
    for m in unused:
        print("note: unused translation:", m)
    for lang, index in LANGS.items():
        po = polib.POFile()
        po.metadata = {
            "Project-Id-Version": "microfinance 1.0",
            "Language": lang,
            "MIME-Version": "1.0",
            "Content-Type": "text/plain; charset=UTF-8",
            "Content-Transfer-Encoding": "8bit",
            "Plural-Forms": PLURAL[lang],
        }
        for msgid, where in found.items():
            po.append(polib.POEntry(msgid=msgid, msgstr=T[msgid][index], occurrences=[(where, "")]))
            if msgid in template_texts and "%" in msgid:
                # Django looks up template texts with every % doubled, so we add that form too.
                po.append(
                    polib.POEntry(
                        msgid=msgid.replace("%", "%%"),
                        msgstr=T[msgid][index].replace("%", "%%"),
                        occurrences=[(where, "")],
                    )
                )
        folder = ROOT / "locale" / lang / "LC_MESSAGES"
        folder.mkdir(parents=True, exist_ok=True)
        po.save(str(folder / "django.po"))
        po.save_as_mofile(str(folder / "django.mo"))
        print(f"{lang}: {len(po)} messages -> {folder}")


if __name__ == "__main__":
    main()
