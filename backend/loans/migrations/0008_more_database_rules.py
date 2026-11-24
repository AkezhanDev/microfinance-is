"""More rules inside the database (the services keep the same rules too: both layers).

1. A decision can only be added for a loan that waits for a decision, by a loan officer or a risk manager.
2. A loan can change its status only along the known way: applied -> approved or rejected, approved -> disbursed,
   disbursed -> closed. "approved" needs the approvals of BR-01 (more than 1 000 000 KZT: two, one from a risk manager).
3. The amount of a loan cannot change after the decision.
4. A payment is only for a disbursed loan and not dated in the future (one day of room for the time zone).
The restore command sets `mf.restore` for its own transaction, because it loads old rows in any order.
5. A product has no negative rate, a positive minimum amount and a term of at least one month.
The triggers fire only on new writes, so the rows that are already in the database cannot stop the migration.
"""
from django.db import migrations, models
from django.db.models import Q

FORWARD = """
CREATE FUNCTION mf_decision_rules() RETURNS trigger AS $$
BEGIN
    IF current_setting('mf.restore', true) = 'on' THEN
        RETURN NEW;  -- the restore command loads old rows in any order
    END IF;
    IF (SELECT status FROM loans WHERE loan_id = NEW.loan_id) <> 'applied' THEN
        RAISE EXCEPTION 'This loan is not waiting for a decision';
    END IF;
    IF (SELECT role FROM employees WHERE employee_id = NEW.employee_id) NOT IN ('loan_officer', 'risk_manager') THEN
        RAISE EXCEPTION 'Only a loan officer or a risk manager can decide';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_decision_rules
BEFORE INSERT ON loan_decisions
FOR EACH ROW EXECUTE FUNCTION mf_decision_rules();

CREATE FUNCTION mf_loan_rules() RETURNS trigger AS $$
DECLARE
    approvals integer;
    risk_approvals integer;
BEGIN
    IF NEW.amount_kzt IS DISTINCT FROM OLD.amount_kzt AND OLD.status <> 'applied' THEN
        RAISE EXCEPTION 'The amount of a loan cannot change after the decision';
    END IF;
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        IF NOT ((OLD.status = 'applied' AND NEW.status IN ('approved', 'rejected'))
             OR (OLD.status = 'approved' AND NEW.status = 'disbursed')
             OR (OLD.status = 'disbursed' AND NEW.status = 'closed')) THEN
            RAISE EXCEPTION 'A loan cannot go from % to %', OLD.status, NEW.status;
        END IF;
        IF NEW.status = 'approved' THEN
            SELECT COUNT(*), COUNT(*) FILTER (WHERE e.role = 'risk_manager') INTO approvals, risk_approvals
            FROM loan_decisions d JOIN employees e ON e.employee_id = d.employee_id
            WHERE d.loan_id = NEW.loan_id AND d.decision = 'approve';
            IF NEW.amount_kzt > 1000000 AND (approvals < 2 OR risk_approvals < 1) THEN
                RAISE EXCEPTION 'A loan over 1 000 000 KZT needs two approvals, one from a risk manager';
            ELSIF approvals < 1 THEN
                RAISE EXCEPTION 'A loan needs an approval';
            END IF;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_loan_rules
BEFORE UPDATE ON loans
FOR EACH ROW EXECUTE FUNCTION mf_loan_rules();

CREATE FUNCTION mf_payment_rules() RETURNS trigger AS $$
BEGIN
    IF current_setting('mf.restore', true) = 'on' THEN
        RETURN NEW;  -- the restore command loads old payments of loans that are closed now
    END IF;
    IF (SELECT status FROM loans WHERE loan_id = NEW.loan_id) <> 'disbursed' THEN
        RAISE EXCEPTION 'A payment is only for a disbursed loan';
    END IF;
    IF NEW.paid_at > CURRENT_DATE + 1 THEN
        RAISE EXCEPTION 'A payment cannot be dated in the future';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_payment_rules
BEFORE INSERT ON payments
FOR EACH ROW EXECUTE FUNCTION mf_payment_rules();
"""

BACKWARD = """
DROP TRIGGER IF EXISTS trg_payment_rules ON payments;
DROP FUNCTION IF EXISTS mf_payment_rules();
DROP TRIGGER IF EXISTS trg_loan_rules ON loans;
DROP FUNCTION IF EXISTS mf_loan_rules();
DROP TRIGGER IF EXISTS trg_decision_rules ON loan_decisions;
DROP FUNCTION IF EXISTS mf_decision_rules();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0007_ai_reconcile")]
    operations = [
        migrations.AddConstraint("loanproduct", models.CheckConstraint(condition=Q(rate_percent__gte=0), name="product_rate_not_negative")),
        migrations.AddConstraint("loanproduct", models.CheckConstraint(condition=Q(min_amount_kzt__gt=0), name="product_min_amount_positive")),
        migrations.AddConstraint("loanproduct", models.CheckConstraint(condition=Q(min_term_months__gte=1), name="product_min_term_positive")),
        migrations.RunSQL(FORWARD, BACKWARD),
    ]
