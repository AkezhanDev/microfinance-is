"""Password policy. Django's own validators check the length (10), common passwords, only digits and
similarity to the username (see AUTH_PASSWORD_VALIDATORS in config/settings.py).
This validator adds one rule: at least one letter and at least one digit.
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class LetterAndDigitValidator:
    def validate(self, password, user=None):
        errors = []
        if not any(ch.isalpha() for ch in password):
            errors.append(ValidationError(_("The password must contain at least one letter."), code="no_letter"))
        if not any(ch.isdigit() for ch in password):
            errors.append(ValidationError(_("The password must contain at least one digit."), code="no_digit"))
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return _("Your password must contain at least one letter and one digit.")
