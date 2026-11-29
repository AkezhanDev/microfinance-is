"""Bank import: a CSV file becomes payments, or rows in the Unmatched list for a person to look at.

- The same bank_ref again is skipped, so the same file can be imported twice (also by two people at the same moment).
- A bad row (no loan, bad amount, future date, too long a reference ...) goes to the Unmatched list or is counted as
  invalid. It never stops the file: every row runs in its own savepoint.
- The business rules of a payment stay in services.post_payment (and in the database).
"""
import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import DatabaseError, IntegrityError, transaction
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop

from . import services
from .models import Loan, Payment, UnmatchedPayment
from .text_checks import as_id

MAX_AMOUNT = Decimal("1000000000000")  # the money column holds 12 digits before the point
MAX_REF = 60  # the length of bank_ref in the database
REQUIRED_COLUMNS = ("bank_ref", "loan_id", "amount_kzt", "paid_at")


@dataclass
class ImportResult:
    posted: int = 0
    duplicates: int = 0
    unmatched: int = 0
    invalid: int = 0
    lines: list = field(default_factory=list)  # (line number, outcome, message)

    def add(self, line, outcome, text):
        """Count one row and remember its line. `outcome`: posted, duplicate, unmatched or invalid."""
        counter = "duplicates" if outcome == "duplicate" else outcome
        setattr(self, counter, getattr(self, counter) + 1)
        self.lines.append((line, outcome, text))


# ---------------------------------------------------------------- reading one value


def parse_amount(raw):
    """Understands '45000', '45 000 tg', '45,000', '45,000.50', '45000,50', '45000 KZT'.

    A comma before exactly three digits is a thousands sign (tenge has two decimals): '45,000' is 45000, not 45.
    """
    text = (raw or "").strip().lower().replace(" ", " ")
    text = re.sub(r"(kzt|tg|тг|₸)\s*$", "", text).strip()
    if ("," in text and "." in text) or re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", re.sub(r"\s", "", text)):
        text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    text = text.replace(" ", "")
    if not text.isascii():  # Arabic-Indic digits, full-width digits and other look-alikes are not accepted as money
        raise ValueError(gettext_noop("Amount is not a valid number"))
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(gettext_noop("Amount is not a valid number"))
    if not value.is_finite() or value <= 0:
        raise ValueError(gettext_noop("Amount must be more than zero"))
    if value >= MAX_AMOUNT:  # also stops 1e30 before it is rounded (that raised an error)
        raise ValueError(gettext_noop("Amount is too large"))
    return services.money(value)


def parse_date(raw):
    text = (raw or "").strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(gettext_noop("Date is not valid (use YYYY-MM-DD)"))


def clean_description(raw):
    """The optional bank text: one line, no control characters, at most 300 characters. It stays untrusted data."""
    text = "".join(ch if ch.isprintable() else " " for ch in (raw or ""))
    return " ".join(text.split())[:300]


# ---------------------------------------------------------------- the file


def open_reader(uploaded_file):
    """A DictReader for the file, or a ServiceError for a file that cannot be read at all."""
    if uploaded_file.size > settings.MAX_IMPORT_BYTES:
        raise services.ServiceError(_("File is too big (limit 2 MB)."))
    try:
        text = uploaded_file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise services.ServiceError(_("File must be UTF-8 text (CSV)."))
    if "\x00" in text:  # a binary file: the database cannot store a NUL byte
        raise services.ServiceError(_("File must be UTF-8 text (CSV)."))
    first_line = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    reader.fieldnames = [(name or "").strip().lower() for name in (reader.fieldnames or [])]
    if not set(REQUIRED_COLUMNS).issubset(reader.fieldnames):
        raise services.ServiceError(_("CSV must have these columns: %(cols)s.") % {"cols": ", ".join(REQUIRED_COLUMNS)})
    return reader


def import_payments_csv(uploaded_file, user):
    """Bank import. Columns: bank_ref, loan_id, amount_kzt, paid_at (and an optional "description")."""
    reader = open_reader(uploaded_file)
    result = ImportResult()
    today = timezone.localdate()
    with transaction.atomic():
        for index, row in enumerate(reader, start=2):
            if index - 1 > settings.MAX_IMPORT_ROWS:
                raise services.ServiceError(_("Too many rows (limit %(limit)s).") % {"limit": settings.MAX_IMPORT_ROWS})
            ref = (row.get("bank_ref") or "").strip()
            try:
                # A savepoint: a row that fails does not spoil the file. The reason is saved in English
                # and shown in the language of the reader (see present.translated).
                with transaction.atomic(), translation.override("en"):
                    import_row(index, row, user, today, result)
            except IntegrityError:  # the same bank_ref was saved a moment ago by another import
                if already_known(ref):
                    result.add(index, "duplicate", f"{ref[:MAX_REF]} was already imported")
                else:
                    result.add(index, "invalid", "the database refused this row")
            except DatabaseError:  # a value the database cannot hold
                result.add(index, "invalid", "the database cannot hold this row")
        services.audit(
            user, "payments.import",
            detail=f"posted {result.posted}, duplicates {result.duplicates}, "
                   f"unmatched {result.unmatched}, invalid {result.invalid}",
        )
    return result


# ---------------------------------------------------------------- one row


def already_known(ref):
    return Payment.objects.filter(bank_ref=ref).exists() or UnmatchedPayment.objects.filter(bank_ref=ref).exists()


def reason_for(row_amount, row_date, raw_loan, today):
    """(amount, paid_at, loan, reason). `reason` is empty when the row can be posted."""
    try:
        amount = parse_amount(row_amount)
    except ValueError as exc:
        return None, None, None, str(exc)
    try:
        paid_at = parse_date(row_date)
    except ValueError as exc:
        return amount, None, None, str(exc)
    if paid_at > today:
        return amount, paid_at, None, gettext_noop("Date is in the future")
    if not raw_loan:
        return amount, paid_at, None, gettext_noop("Loan number is missing")
    loan_id = as_id(raw_loan)
    loan = Loan.objects.filter(pk=loan_id).first() if loan_id else None
    if loan is None:
        return amount, paid_at, None, gettext_noop("Loan not found")
    return amount, paid_at, loan, ""


def import_row(index, row, user, today, result):
    """Post one row, or put it in the Unmatched list. Raises IntegrityError for a bank_ref that is already saved."""
    ref = (row.get("bank_ref") or "").strip()
    raw_loan = (row.get("loan_id") or "").strip()
    raw_amount = (row.get("amount_kzt") or "").strip()
    raw_date = (row.get("paid_at") or "").strip()
    if not ref or len(ref) > MAX_REF:
        result.add(index, "invalid", "bank_ref is empty" if not ref else f"bank_ref is longer than {MAX_REF} characters")
        return
    if already_known(ref):
        result.add(index, "duplicate", f"{ref} was already imported")
        return
    amount, paid_at, loan, reason = reason_for(raw_amount, raw_date, raw_loan, today)
    if not reason:
        try:
            services.post_payment(loan.pk, amount, paid_at, ref, user)
            result.add(index, "posted", f"{ref}: {amount} KZT to loan {loan.pk}")
            return
        except services.ServiceError as exc:
            reason = str(exc)
    UnmatchedPayment.objects.create(
        bank_ref=ref, raw_loan_ref=raw_loan[:60], raw_amount=raw_amount[:60], raw_date=raw_date[:30],
        amount_kzt=amount, paid_at=paid_at, reason=reason[:200], description=clean_description(row.get("description")),
    )
    result.add(index, "unmatched", f"{ref}: {reason}")
