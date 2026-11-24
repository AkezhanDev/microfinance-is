"""Input checks for the API (what the client may send). Business rules stay in services.py."""
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from ..models import Client, LoanDecision, LoanProduct, Role
from ..text_checks import is_digits


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)
    repeat = serializers.CharField(trim_whitespace=False)


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ["iin", "full_name", "phone", "city", "monthly_income_kzt"]

    # The model validators use \d, which also accepts Arabic or full-width digits: the same person could then be
    # entered twice (the unique IIN would not see it). Here only the digits 0-9 are accepted.
    def validate_iin(self, value):
        if not (len(value) == 12 and is_digits(value)):
            raise serializers.ValidationError(_("IIN must have exactly 12 digits."))
        return value

    def validate_phone(self, value):
        if not re.fullmatch(r"\+?[0-9]{10,15}", value):
            raise serializers.ValidationError(_("Phone must have 10 to 15 digits. It may start with +."))
        return value


class LoanCreateSerializer(serializers.Serializer):
    client = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all())
    product = serializers.PrimaryKeyRelatedField(queryset=LoanProduct.objects.filter(is_active=True))
    amount_kzt = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=1)
    term_months = serializers.IntegerField(min_value=1, max_value=120)


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=LoanDecision.Decision.values)
    comment = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class RestructureRequestSerializer(serializers.Serializer):
    new_term_months = serializers.IntegerField(min_value=1, max_value=60)
    comment = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class CloseEarlySerializer(serializers.Serializer):
    amount_kzt = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=1)
    paid_at = serializers.DateField(required=False)
    bank_ref = serializers.CharField(max_length=60)


class PayIntentSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["installment", "early_close"])


class RestructureDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])


class ImportSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, f):
        if not f.name.lower().endswith(".csv"):
            raise serializers.ValidationError(_("Please upload a .csv file."))
        return f


class ResolveSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(min_value=1)


class DismissSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanProduct
        fields = ["name", "rate_percent", "min_amount_kzt", "max_amount_kzt",
                  "min_term_months", "max_term_months", "is_active", "description",
                  "description_ru", "description_kk", "early_repayment_fee_percent"]
        extra_kwargs = {  # the same limits as the CHECK constraints: no negative rate, a positive amount, a term of 1 month or more
            "rate_percent": {"min_value": 0},
            "min_amount_kzt": {"min_value": 1},
            "min_term_months": {"min_value": 1},
        }

    def validate(self, data):
        # Same two rules as the CHECK constraints in the database, so the user gets a clear text.
        get = lambda k: data.get(k, getattr(self.instance, k, None))  # noqa: E731
        if None not in (get("min_amount_kzt"), get("max_amount_kzt")) and get("min_amount_kzt") > get("max_amount_kzt"):
            raise serializers.ValidationError({"min_amount_kzt": _("Min amount must not be bigger than max amount.")})
        if None not in (get("min_term_months"), get("max_term_months")) and get("min_term_months") > get("max_term_months"):
            raise serializers.ValidationError({"min_term_months": _("Min term must not be bigger than max term.")})
        return data


class UserSerializer(serializers.Serializer):
    """Create or edit an employee: login, name, role, password."""

    username = serializers.CharField(max_length=150, validators=[UnicodeUsernameValidator()])  # letters, digits and @ . + - _ only
    full_name = serializers.CharField(max_length=200)
    role = serializers.ChoiceField(choices=[r for r, _label in Role.EMPLOYEE_CHOICES])
    password = serializers.CharField(write_only=True, trim_whitespace=False, required=False)
    is_active = serializers.BooleanField(required=False, default=True)

    def validate_username(self, value):
        users = get_user_model().objects.filter(username__iexact=value)
        if self.instance is not None:
            users = users.exclude(pk=self.instance.pk)
        if users.exists():
            raise serializers.ValidationError(_("A user with this login already exists."))
        return value

    def validate(self, data):
        if self.instance is None and not data.get("password"):
            raise serializers.ValidationError({"password": _("This field is required.")})
        return data

    def validate_password(self, value):
        # The policy (loans/password_rules.py + Django validators). The stand-in user is only used to
        # compare the password with the login and the name.
        username = str(self.initial_data.get("username") or getattr(self.instance, "username", ""))
        who = get_user_model()(username=username)
        try:
            validate_password(value, who)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(" ".join(exc.messages))
        return value
