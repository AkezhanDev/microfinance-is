"""Database models.

The first six tables are the ones Team 55 defended in Task 9 (same table names,
same primary key names). Four more tables solve the problems from our Task 9
problem table: LOAN_PRODUCTS, LOAN_CHANGES, UNMATCHED_PAYMENTS and AUDIT_LOG.
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

IIN_VALIDATOR = RegexValidator(r"^\d{12}$", _("IIN must have exactly 12 digits."))
PHONE_VALIDATOR = RegexValidator(
    r"^\+?\d{10,15}$", _("Phone must have 10 to 15 digits. It may start with +.")
)

# Rule BR-01 from Lab 04: bigger loans need two approvers, one is the Risk Manager.
TWO_APPROVER_LIMIT = Decimal("1000000")
MONEY = {"max_digits": 14, "decimal_places": 2}


class Role:
    LOAN_OFFICER = "loan_officer"
    RISK_MANAGER = "risk_manager"
    COLLECTOR = "collector"
    ADMIN = "admin"
    CLIENT = "client"

    EMPLOYEE_CHOICES = [
        (LOAN_OFFICER, _("Loan officer")),
        (RISK_MANAGER, _("Risk manager")),
        (COLLECTOR, _("Collector / Operations")),
        (ADMIN, _("Admin")),
    ]
    LABELS = dict(EMPLOYEE_CHOICES) | {CLIENT: _("Client")}


class Client(models.Model):
    """CLIENTS: people who take loans."""

    client_id = models.AutoField(primary_key=True)
    iin = models.CharField(_("IIN"), max_length=12, unique=True, validators=[IIN_VALIDATOR])
    full_name = models.CharField(_("Full name"), max_length=200)
    phone = models.CharField(_("Phone"), max_length=16, validators=[PHONE_VALIDATOR])
    city = models.CharField(_("City"), max_length=100)
    monthly_income_kzt = models.DecimalField(
        _("Monthly income (KZT)"), default=0, validators=[MinValueValidator(0)], **MONEY
    )
    created_at = models.DateTimeField(_("Created"), default=timezone.now)
    # Optional login for the client portal (the client sees only their own loans).
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="client_profile",
    )

    class Meta:
        db_table = "clients"
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} (#{self.client_id})"

    @property
    def masked_iin(self):
        return "********" + self.iin[-4:]


class Employee(models.Model):
    """EMPLOYEES: our staff. One employee = one login (Django user) + one role."""

    employee_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employee"
    )
    full_name = models.CharField(_("Full name"), max_length=200)
    role = models.CharField(_("Role"), max_length=20, choices=Role.EMPLOYEE_CHOICES)

    class Meta:
        db_table = "employees"
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.get_role_display()})"

    @property
    def login(self):
        return self.user.username

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Only the Admin role may use the Django admin site.
        is_admin = self.role == Role.ADMIN
        if self.user.is_staff != is_admin or self.user.is_superuser != is_admin:
            self.user.is_staff = is_admin
            self.user.is_superuser = is_admin
            self.user.save(update_fields=["is_staff", "is_superuser"])


class LoanProduct(models.Model):
    """LOAN_PRODUCTS: rate and limits are set once per product, not typed for every loan."""

    product_id = models.AutoField(primary_key=True)
    name = models.CharField(_("Name"), max_length=100, unique=True)
    rate_percent = models.DecimalField(_("Rate per year (%)"), max_digits=5, decimal_places=2)
    min_amount_kzt = models.DecimalField(_("Min amount (KZT)"), **MONEY)
    max_amount_kzt = models.DecimalField(_("Max amount (KZT)"), **MONEY)
    min_term_months = models.PositiveSmallIntegerField(_("Min term (months)"))
    max_term_months = models.PositiveSmallIntegerField(_("Max term (months)"))
    is_active = models.BooleanField(_("Active"), default=True)
    # More detail about the product (shown to staff when they choose a product).
    description = models.CharField(_("Description"), max_length=300, blank=True)
    # The same text in Russian and Kazakh (blank = show the English one).
    description_ru = models.CharField(_("Description (Russian)"), max_length=300, blank=True)
    description_kk = models.CharField(_("Description (Kazakh)"), max_length=300, blank=True)
    early_repayment_fee_percent = models.DecimalField(
        _("Early repayment fee (%)"), max_digits=5, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    class Meta:
        db_table = "loan_products"
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(min_amount_kzt__lte=F("max_amount_kzt")), name="product_amount_range"
            ),
            models.CheckConstraint(
                condition=Q(min_term_months__lte=F("max_term_months")), name="product_term_range"
            ),
            models.CheckConstraint(
                condition=Q(early_repayment_fee_percent__gte=0) & Q(early_repayment_fee_percent__lte=100),
                name="product_fee_range",
            ),
            models.CheckConstraint(condition=Q(rate_percent__gte=0), name="product_rate_not_negative"),
            models.CheckConstraint(condition=Q(min_amount_kzt__gt=0), name="product_min_amount_positive"),
            models.CheckConstraint(condition=Q(min_term_months__gte=1), name="product_min_term_positive"),
        ]

    def __str__(self):
        return f"{self.name} ({self.rate_percent}%)"


class Loan(models.Model):
    """LOANS: one row = one loan. The center of the database."""

    class Status(models.TextChoices):
        APPLIED = "applied", _("Applied")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        DISBURSED = "disbursed", _("Disbursed")
        CLOSED = "closed", _("Closed")

    loan_id = models.AutoField(primary_key=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="loans")
    officer = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="created_loans"
    )
    product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT, related_name="loans")
    amount_kzt = models.DecimalField(_("Amount (KZT)"), validators=[MinValueValidator(1)], **MONEY)
    term_months = models.PositiveSmallIntegerField(_("Term (months)"))
    rate_percent = models.DecimalField(_("Rate per year (%)"), max_digits=5, decimal_places=2)
    status = models.CharField(
        _("Status"), max_length=10, choices=Status.choices, default=Status.APPLIED
    )
    applied_at = models.DateTimeField(_("Applied"), default=timezone.now)
    disbursed_at = models.DateField(_("Disbursed"), null=True, blank=True)
    score = models.PositiveSmallIntegerField(_("Score"), null=True, blank=True)
    score_notes = models.TextField(_("Score explanation"), blank=True)

    class Meta:
        db_table = "loans"
        ordering = ["-loan_id"]
        constraints = [
            models.CheckConstraint(condition=Q(amount_kzt__gt=0), name="loan_amount_positive"),
            models.CheckConstraint(condition=Q(term_months__gt=0), name="loan_term_positive"),
        ]

    def __str__(self):
        return f"Loan #{self.loan_id}"

    @property
    def required_approvals(self):
        return 2 if self.amount_kzt > TWO_APPROVER_LIMIT else 1

    @property
    def needs_risk_manager(self):
        return self.amount_kzt > TWO_APPROVER_LIMIT


class LoanDecision(models.Model):
    """LOAN_DECISIONS: every approve or reject. Bridge table loans <-> employees.

    Rows are never changed or deleted (NFR-02). The database enforces this with a trigger.
    """

    class Decision(models.TextChoices):
        APPROVE = "approve", _("Approve")
        REJECT = "reject", _("Reject")

    decision_id = models.AutoField(primary_key=True)
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="decisions")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="decisions")
    decision = models.CharField(max_length=10, choices=Decision.choices)
    comment = models.CharField(_("Comment"), max_length=300, blank=True)
    decided_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "loan_decisions"
        ordering = ["decided_at"]
        constraints = [
            models.UniqueConstraint(fields=["loan", "employee"], name="one_decision_per_person")
        ]


class Installment(models.Model):
    """INSTALLMENTS: the payment plan. One row = one monthly payment the client must make."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PAID = "paid", _("Paid")
        LATE = "late", _("Late")
        RESTRUCTURED = "restructured", _("Restructured")

    installment_id = models.AutoField(primary_key=True)
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="installments")
    number = models.PositiveSmallIntegerField()
    due_date = models.DateField(_("Due date"))
    principal_kzt = models.DecimalField(**MONEY)
    interest_kzt = models.DecimalField(**MONEY)
    amount_due_kzt = models.DecimalField(_("Amount due (KZT)"), **MONEY)
    paid_kzt = models.DecimalField(_("Paid (KZT)"), default=0, **MONEY)
    status = models.CharField(
        _("Status"), max_length=12, choices=Status.choices, default=Status.PENDING
    )
    # Sticky memory for the trust ladder: true once the installment was late. A trigger forbids true -> false.
    was_late = models.BooleanField(default=False)

    class Meta:
        db_table = "installments"
        ordering = ["loan_id", "number"]
        constraints = [
            models.UniqueConstraint(fields=["loan", "number"], name="installment_number_unique"),
            models.CheckConstraint(
                condition=Q(paid_kzt__gte=0) & Q(paid_kzt__lte=F("amount_due_kzt")),
                name="installment_paid_range",
            ),
        ]

    @property
    def remaining_kzt(self):
        return self.amount_due_kzt - self.paid_kzt


class Payment(models.Model):
    """PAYMENTS: money that really came in. Only from the bank import, never edited."""

    payment_id = models.AutoField(primary_key=True)
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="payments")
    amount_kzt = models.DecimalField(_("Amount (KZT)"), **MONEY)
    paid_at = models.DateField(_("Paid on"))
    # The bank's own number. It is unique, so the same payment cannot be saved twice.
    bank_ref = models.CharField(_("Bank reference"), max_length=60, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        db_table = "payments"
        ordering = ["-paid_at", "-payment_id"]
        constraints = [
            models.CheckConstraint(condition=Q(amount_kzt__gt=0), name="payment_amount_positive")
        ]


class UnmatchedPayment(models.Model):
    """UNMATCHED_PAYMENTS: bank rows we could not post. Operations checks them by hand."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Resolved")
        DISMISSED = "dismissed", _("Dismissed")

    unmatched_id = models.AutoField(primary_key=True)
    bank_ref = models.CharField(_("Bank reference"), max_length=60, unique=True)
    raw_loan_ref = models.CharField(max_length=60, blank=True)
    raw_amount = models.CharField(max_length=60, blank=True)
    raw_date = models.CharField(max_length=30, blank=True)
    amount_kzt = models.DecimalField(null=True, blank=True, **MONEY)
    paid_at = models.DateField(null=True, blank=True)
    reason = models.CharField(_("Reason"), max_length=200)
    status = models.CharField(
        _("Status"), max_length=10, choices=Status.choices, default=Status.OPEN
    )
    note = models.CharField(max_length=300, blank=True)
    # The bank "purpose of payment" (free text from the optional CSV column). Untrusted: it is data, never instructions.
    description = models.CharField(max_length=300, blank=True, default="", db_default="")  # db_default: old code can still insert
    created_at = models.DateTimeField(default=timezone.now)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    resolved_payment = models.OneToOneField(
        Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name="from_unmatched"
    )

    class Meta:
        db_table = "unmatched_payments"
        ordering = ["-created_at", "-unmatched_id"]


class PaymentIntent(models.Model):
    """PAYMENT_INTENTS: "I want to pay" made by a client, to be confirmed in the demo bank.

    The demo bank only plays the bank. When the client confirms, a normal PAYMENTS row is created
    with bank_ref = code. A paid row is locked by a trigger.
    """

    class Kind(models.TextChoices):
        INSTALLMENT = "installment", _("Next payment")
        EARLY_CLOSE = "early_close", _("Close the loan early")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PAID = "paid", _("Paid")
        EXPIRED = "expired", _("Expired")
        CANCELLED = "cancelled", _("Cancelled")

    intent_id = models.AutoField(primary_key=True)
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="intents")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    amount_kzt = models.DecimalField(_("Amount (KZT)"), **MONEY)
    code = models.CharField(max_length=20, unique=True)  # "MB-" + 12 random characters
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    payment = models.OneToOneField(
        Payment, null=True, blank=True, on_delete=models.PROTECT, related_name="intent"
    )

    class Meta:
        db_table = "payment_intents"
        ordering = ["-created_at", "-intent_id"]
        constraints = [
            models.CheckConstraint(condition=Q(amount_kzt__gt=0), name="intent_amount_positive"),
            models.CheckConstraint(
                condition=Q(status__in=["pending", "paid", "expired", "cancelled"]), name="intent_status_values"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=["installment", "early_close"]), name="intent_kind_values"
            ),
            models.CheckConstraint(
                condition=~Q(status="paid") | Q(payment__isnull=False), name="intent_paid_has_payment"
            ),
            # One open request per loan and kind.
            models.UniqueConstraint(
                fields=["loan", "kind"], condition=Q(status="pending"), name="intent_one_open_per_kind"
            ),
        ]


class LoanChange(models.Model):
    """LOAN_CHANGES: restructuring. The loan keeps its loan_id; this table remembers the change.

    Two people are needed: the officer asks, the risk manager approves.
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")

    change_id = models.AutoField(primary_key=True)
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="changes")
    requested_by = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="restructure_requests"
    )
    decided_by = models.ForeignKey(
        Employee, null=True, blank=True, on_delete=models.PROTECT, related_name="restructure_decisions"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    old_term_months = models.PositiveSmallIntegerField(
        help_text="Months left before the change"
    )
    new_term_months = models.PositiveSmallIntegerField(help_text="Months left after the change")
    remaining_kzt = models.DecimalField(**MONEY)
    comment = models.CharField(max_length=300, blank=True)
    requested_at = models.DateTimeField(default=timezone.now)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "loan_changes"
        ordering = ["-requested_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(decided_by__isnull=True) | ~Q(decided_by=F("requested_by")),
                name="restructure_two_people",
            )
        ]


class AuditLog(models.Model):
    """AUDIT_LOG: who did what and when."""

    log_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    action = models.CharField(max_length=60)
    object_type = models.CharField(max_length=40, blank=True)
    object_id = models.CharField(max_length=40, blank=True)
    detail = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "audit_log"
        ordering = ["-created_at", "-log_id"]


class AiReconcileRun(models.Model):
    """AI_RECONCILE_RUNS: one suggestion for one unmatched bank row (template or model).

    A run only suggests. It never changes payments, installments, loans or the unmatched row.
    Prompts, answers and keys are not stored: only the tool names, times, token counts and the result.
    """

    class Mode(models.TextChoices):
        STUB = "stub", _("Template")
        LIVE = "live", _("AI")

    run_id = models.AutoField(primary_key=True)
    unmatched = models.ForeignKey(UnmatchedPayment, on_delete=models.PROTECT, related_name="ai_runs")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(default=timezone.now)
    language = models.CharField(max_length=2)
    input_hash = models.CharField(max_length=64)
    mode = models.CharField(max_length=4, choices=Mode.choices)
    fallback_reason = models.CharField(max_length=20, blank=True)
    provider = models.CharField(max_length=30, blank=True)
    model = models.CharField(max_length=60, blank=True)
    prompt_tokens = models.IntegerField(default=0)
    completion_tokens = models.IntegerField(default=0)
    latency_ms = models.IntegerField(default=0)
    rule_action = models.CharField(max_length=20)
    rule_confidence = models.CharField(max_length=6)
    action = models.CharField(max_length=20)
    loan_id = models.IntegerField(null=True, blank=True)  # a plain number on purpose: no link to the loans table
    confidence = models.CharField(max_length=6)
    steps = models.JSONField(default=list)
    result = models.JSONField(default=dict)
    error = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "ai_reconcile_runs"
        ordering = ["-created_at", "-run_id"]
        indexes = [models.Index(fields=["unmatched", "input_hash"], name="ai_run_unmatched_hash")]
        constraints = [
            models.CheckConstraint(condition=Q(mode__in=["stub", "live"]), name="ai_run_mode_values"),
            models.CheckConstraint(
                condition=Q(prompt_tokens__gte=0, completion_tokens__gte=0, latency_ms__gte=0),
                name="ai_run_numbers_not_negative",
            ),
        ]


class LoanBalance(models.Model):
    """Read-only model on top of the database VIEW loan_balances (see migration 0002).

    The balance is not stored anywhere. The view calculates it from INSTALLMENTS.
    """

    loan = models.OneToOneField(
        Loan, primary_key=True, db_column="loan_id", on_delete=models.DO_NOTHING,
        related_name="balance_row",
    )
    total_due = models.DecimalField(**MONEY)
    total_paid = models.DecimalField(**MONEY)
    balance = models.DecimalField(**MONEY)
    overdue_amount = models.DecimalField(**MONEY)
    days_past_due = models.IntegerField()

    class Meta:
        managed = False
        db_table = "loan_balances"
