"""Rules that live INSIDE the database, so no program can break them:

1. Decisions can never be changed or deleted (NFR-02).
2. An employee cannot decide on the loan they created (maker-checker, Lab 04).
3. Payments are never edited or deleted (Task 7 rule: only the bank import creates them).
4. VIEW loan_balances: the balance is calculated, not stored (problem from Task 9).
5. VIEW collector_late_list: collectors see only name, phone and late amount.
"""
from django.db import migrations

FORWARD = """
CREATE FUNCTION mf_decisions_locked() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Decisions cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_decisions_locked
BEFORE UPDATE OR DELETE ON loan_decisions
FOR EACH ROW EXECUTE FUNCTION mf_decisions_locked();

CREATE FUNCTION mf_no_self_decision() RETURNS trigger AS $$
BEGIN
    IF NEW.employee_id = (SELECT officer_id FROM loans WHERE loan_id = NEW.loan_id) THEN
        RAISE EXCEPTION 'The loan officer cannot decide on their own loan';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_no_self_decision
BEFORE INSERT ON loan_decisions
FOR EACH ROW EXECUTE FUNCTION mf_no_self_decision();

CREATE FUNCTION mf_payments_locked() RETURNS trigger AS $$
BEGIN
    -- The only allowed change: removing the link to a deleted user account.
    IF TG_OP = 'UPDATE'
       AND NEW.loan_id = OLD.loan_id AND NEW.amount_kzt = OLD.amount_kzt
       AND NEW.paid_at = OLD.paid_at AND NEW.bank_ref = OLD.bank_ref
       AND NEW.posted_by_id IS NULL THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Payments cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_payments_locked
BEFORE UPDATE OR DELETE ON payments
FOR EACH ROW EXECUTE FUNCTION mf_payments_locked();

CREATE VIEW loan_balances AS
SELECT
    l.loan_id AS loan_id,
    COALESCE(SUM(i.amount_due_kzt), 0)::numeric(14,2) AS total_due,
    COALESCE(SUM(i.paid_kzt), 0)::numeric(14,2) AS total_paid,
    COALESCE(SUM(i.amount_due_kzt - i.paid_kzt), 0)::numeric(14,2) AS balance,
    COALESCE(SUM(CASE WHEN i.due_date < CURRENT_DATE
                      THEN i.amount_due_kzt - i.paid_kzt ELSE 0 END), 0)::numeric(14,2) AS overdue_amount,
    COALESCE(MAX(CASE WHEN i.due_date < CURRENT_DATE AND i.amount_due_kzt > i.paid_kzt
                      THEN CURRENT_DATE - i.due_date END), 0)::integer AS days_past_due
FROM loans l
LEFT JOIN installments i ON i.loan_id = l.loan_id
GROUP BY l.loan_id;

CREATE VIEW collector_late_list AS
SELECT b.loan_id, c.full_name, c.phone, b.overdue_amount, b.days_past_due
FROM loan_balances b
JOIN loans l ON l.loan_id = b.loan_id
JOIN clients c ON c.client_id = l.client_id
WHERE l.status = 'disbursed' AND b.overdue_amount > 0;
"""

BACKWARD = """
DROP VIEW IF EXISTS collector_late_list;
DROP VIEW IF EXISTS loan_balances;
DROP TRIGGER IF EXISTS trg_payments_locked ON payments;
DROP FUNCTION IF EXISTS mf_payments_locked();
DROP TRIGGER IF EXISTS trg_no_self_decision ON loan_decisions;
DROP FUNCTION IF EXISTS mf_no_self_decision();
DROP TRIGGER IF EXISTS trg_decisions_locked ON loan_decisions;
DROP FUNCTION IF EXISTS mf_decisions_locked();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0001_initial")]
    operations = [migrations.RunSQL(FORWARD, BACKWARD)]
