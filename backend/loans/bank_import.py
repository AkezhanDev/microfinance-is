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
    lines: list = field(default_factory=list)  # (line number, outcome, English text, its values)
    loans: set = field(default_factory=set)  # loans that got a payment: their statuses are refreshed at the end

    def add(self, line, outcome, text, **values):
        """Count one row and remember its line. `outcome`: posted, duplicate, unmatched or invalid.

        `text` is English with %(name)s places. The API shows it in the reader's language (present.import_result).
        """
        counter = "duplicates" if outcome == "duplicate" else outcome
        setattr(self, counter, getattr(self, counter) + 1)
        self.lines.append((line, outcome, text, values))


# ---------------------------------------------------------------- reading one value


def parse_amount(raw):
    """Understands '45000', '45 000 tg', '45,000', '45,000.50', '45000,50', '1.000,50', '45000 KZT'.

    A comma before exactly three digits is a thousands sign (tenge has two decimals): '45,000' is 45000, not 45.
    With both signs, the LAST one is the decimal sign: '45,000.50' and '45.000,50' are both 45000.50.
    '45.000' (a dot before exactly three digits) cannot be read safely: is it 45 or 45000? It goes to Unmatched.
    """
    text = (raw or "").strip().lower().replace("\u00a0", " ")
    text = re.sub(r"(kzt|tg|тг|₸)\s*$", "", text).strip()
    text = text.replace(" ", "")
    if "," in text and "." in text:
        decimal_sign = "," if text.rfind(",") > text.rfind(".") else "."
        thousands_sign = "." if decimal_sign == "," else ","
        text = text.replace(thousands_sign, "").replace(decimal_sign, ".")
    elif re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", text):
        text = text.replace(",", "")
    elif re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", text):
        raise ValueError(gettext_noop("Amount is not clear: use 45000 or 45000.00"))
    else:
        text = text.replace(",", ".")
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
    text = text.replace("\r\n", "\n").replace("\r", "\n")  # old Mac and Windows line ends
    first_line = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    reader.fieldnames = [(name or "").strip().lower() for name in (reader.fieldnames or [])]
    if not set(REQUIRED_COLUMNS).issubset(reader.fieldnames):
        raise services.ServiceError(_("CSV must have these columns: %(cols)s.") % {"cols": ", ".join(REQUIRED_COLUMNS)})
    return reader


def read_rows(reader):
    """All rows as (line number, row), oldest payment date first. A broken file is refused before anything is saved.

    Oldest first: a September payment must be posted before the October one, so October is not marked late.
    """
    rows = []
    index = 1
    try:
        for index, row in enumerate(reader, start=2):
            if index - 1 > settings.MAX_IMPORT_ROWS:
                raise services.ServiceError(_("Too many rows (limit %(limit)s).") % {"limit": settings.MAX_IMPORT_ROWS})
            if any("\n" in (row.get(name) or "") for name in REQUIRED_COLUMNS):
                # a quote that is never closed swallows the next lines into one value: refuse, do not lose them
                # (a quoted description may have a line break: that is normal CSV)
                raise csv.Error("open quote")
            rows.append((index, row))
    except csv.Error:
        raise services.ServiceError(_("The file is broken near line %(line)s (check the quotes).")
                                    % {"line": index})

    def oldest_first(item):
        index, row = item
        try:
            return (0, parse_date(row.get("paid_at")).isoformat(), index)
        except ValueError:
            return (1, "", index)  # rows without a valid date go last, in file order
    return sorted(rows, key=oldest_first)


def lock_loans(rows):
    """Locks every loan of the file in the order of its number. Two imports at the same moment wait for each other
    instead of locking the same loans in a different order (that was a deadlock)."""
    ids = sorted({as_id((row.get("loan_id") or "").strip()) for _, row in rows} - {None})
    list(Loan.objects.select_for_update().filter(pk__in=ids).order_by("pk").values_list("pk", flat=True))


def import_payments_csv(uploaded_file, user):
    """Bank import. Columns: bank_ref, loan_id, amount_kzt, paid_at (and an optional "description")."""
    reader = open_reader(uploaded_file)
    rows = read_rows(reader)
    result = ImportResult()
    today = timezone.localdate()
    with transaction.atomic():
        lock_loans(rows)
        for index, row in rows:
            ref = (row.get("bank_ref") or "").strip()
            try:
                # A savepoint: a row that fails does not spoil the file. The reason is saved in English
                # and shown in the language of the reader (see present.translated).
                with transaction.atomic(), translation.override("en"):
                    import_row(index, row, user, today, result)
            except IntegrityError:  # the same bank_ref was saved a moment ago by another import
                if already_known(ref):
                    result.add(index, "duplicate", gettext_noop("%(ref)s was already imported"), ref=ref[:MAX_REF])
                else:
                    result.add(index, "invalid", gettext_noop("The database refused this row"))
            except DatabaseError:  # a value the database cannot hold
                result.add(index, "invalid", gettext_noop("The database cannot hold this row"))
        for loan in Loan.objects.filter(pk__in=result.loans):
            services.refresh_installment_statuses(today=today, loan=loan)
        result.lines.sort(key=lambda line: line[0])
        services.audit(
            user, "payments.import",
            detail=f"posted {result.posted}, duplicates {result.duplicates}, "
                   f"unmatched {result.unmatched}, invalid {result.invalid}",
        )
    return result


# ---------------------------------------------------------------- one row


def already_known(ref):
    """The same bank operation, also written in other letters ("kaspi-101-01" and "KASPI-101-01")."""
    return (Payment.objects.filter(bank_ref__iexact=ref).exists()
            or UnmatchedPayment.objects.filter(bank_ref__iexact=ref).exists())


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
    if not ref:
        result.add(index, "invalid", gettext_noop("bank_ref is empty"))
        return
    if len(ref) > MAX_REF:
        result.add(index, "invalid", gettext_noop("bank_ref is longer than %(max)s characters"), max=MAX_REF)
        return
    if already_known(ref):
        result.add(index, "duplicate", gettext_noop("%(ref)s was already imported"), ref=ref)
        return
    amount, paid_at, loan, reason = reason_for(raw_amount, raw_date, raw_loan, today)
    if not reason:
        try:
            services.post_payment(loan.pk, amount, paid_at, ref, user, refresh=False)
            result.loans.add(loan.pk)
            result.add(index, "posted", gettext_noop("%(ref)s: %(amount)s KZT to loan %(loan)s"),
                       ref=ref, amount=amount, loan=loan.pk)
            return
        except services.ServiceError as exc:
            reason = str(exc)
    UnmatchedPayment.objects.create(
        bank_ref=ref, raw_loan_ref=raw_loan[:60], raw_amount=raw_amount[:60], raw_date=raw_date[:30],
        amount_kzt=amount, paid_at=paid_at, reason=reason[:200], description=clean_description(row.get("description")),
    )
    result.add(index, "unmatched", gettext_noop("%(ref)s went to Unmatched: %(reason)s"), ref=ref, reason=reason)
