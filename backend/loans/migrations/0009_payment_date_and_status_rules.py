"""Rules found missing by the audit of 6 December 2026 (the services have the same rules: both layers).

1. A payment cannot be dated before the loan was disbursed.
2. A loan with a "reject" decision cannot become approved; "rejected" needs a reject decision.
3. A loan becomes closed only when every installment is paid.
4. A new loan row starts as "applied", without a disbursement date (no INSERT straight into "disbursed").
The restore command sets `mf.restore` for its own transaction, because it loads old rows in any order.
"""
from django.db import migrations

FORWARD = """
CREATE OR REPLACE FUNCTION mf_payment_rules() RETURNS trigger AS $$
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
    IF NEW.paid_at < (SELECT disbursed_at FROM loans WHERE loan_id = NEW.loan_id) THEN
        RAISE EXCEPTION 'A payment cannot be dated before the loan was disbursed';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION mf_loan_rules() RETURNS trigger AS $$
DECLARE
    approvals integer;
    risk_approvals integer;
    rejects integer;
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
        SELECT COUNT(*) FILTER (WHERE d.decision = 'approve'),
               COUNT(*) FILTER (WHERE d.decision = 'approve' AND e.role = 'risk_manager'),
               COUNT(*) FILTER (WHERE d.decision = 'reject')
          INTO approvals, risk_approvals, rejects
          FROM loan_decisions d JOIN employees e ON e.employee_id = d.employee_id
         WHERE d.loan_id = NEW.loan_id;
        IF NEW.status = 'approved' THEN
            IF rejects > 0 THEN
                RAISE EXCEPTION 'A rejected loan cannot be approved';
            ELSIF NEW.amount_kzt > 1000000 AND (approvals < 2 OR risk_approvals < 1) THEN
                RAISE EXCEPTION 'A loan over 1 000 000 KZT needs two approvals, one from a risk manager';
            ELSIF approvals < 1 THEN
                RAISE EXCEPTION 'A loan needs an approval';
            END IF;
        END IF;
        IF NEW.status = 'rejected' AND rejects < 1 THEN
            RAISE EXCEPTION 'A loan needs a reject decision to be rejected';
        END IF;
        IF NEW.status = 'closed' AND EXISTS (
            SELECT 1 FROM installments WHERE loan_id = NEW.loan_id AND paid_kzt < amount_due_kzt
        ) THEN
            RAISE EXCEPTION 'A loan with unpaid installments cannot be closed';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION mf_new_loan_rules() RETURNS trigger AS $$
BEGIN
    IF current_setting('mf.restore', true) = 'on' THEN
        RETURN NEW;  -- the restore command loads loans in every status
    END IF;
    IF NEW.status <> 'applied' OR NEW.disbursed_at IS NOT NULL THEN
        RAISE EXCEPTION 'A new loan starts as applied, without a disbursement date';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_new_loan_rules
BEFORE INSERT ON loans
FOR EACH ROW EXECUTE FUNCTION mf_new_loan_rules();
"""

# Going back puts the functions of migration 0008 back and removes the new trigger.
BACKWARD = """
DROP TRIGGER IF EXISTS trg_new_loan_rules ON loans;
DROP FUNCTION IF EXISTS mf_new_loan_rules();
CREATE OR REPLACE FUNCTION mf_payment_rules() RETURNS trigger AS $$
BEGIN
    IF current_setting('mf.restore', true) = 'on' THEN
        RETURN NEW;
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
CREATE OR REPLACE FUNCTION mf_loan_rules() RETURNS trigger AS $$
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
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0008_more_database_rules")]
    operations = [migrations.RunSQL(FORWARD, BACKWARD)]
