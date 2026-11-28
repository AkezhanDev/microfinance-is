"""Every text of the backend that goes through gettext has a Russian and a Kazakh translation in the compiled .mo files."""
import gettext
import sys
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

sys.path.insert(0, str(Path(settings.BASE_DIR) / "scripts"))
from extract_messages import collect  # noqa: E402


class TranslationsCompleteTests(SimpleTestCase):
    def test_no_text_is_left_in_english(self):
        found = collect()
        self.assertGreater(len(found), 200)
        for lang in ("ru", "kk"):
            catalog = gettext.translation("django", str(Path(settings.BASE_DIR) / "locale"), languages=[lang])
            missing = sorted(msg for msg in found if catalog.gettext(msg) == msg and msg not in ALLOWED_SAME)
            self.assertEqual(missing, [], f"{lang}: run scripts/build_translations.py after you add these texts to the translation files")


# A few texts are the same in every language (a unit, a name, a format). Nothing else may be.
ALLOWED_SAME = {"%(amount)s KZT, %(date)s"}
