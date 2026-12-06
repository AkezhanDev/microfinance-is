# Database

PostgreSQL 16. The tables are created by Django migrations
(`backend/loans/migrations/0001_initial.py`). The first triggers and the views are in
`backend/loans/migrations/0002_database_rules.py`. Later migrations: `0003` product details,
`0004` product texts in Russian and Kazakh, `0005` `installments.was_late` (with its trigger),
`0006` the table `payment_intents` (with its trigger), `0007` the table `ai_reconcile_runs` and the column
`unmatched_payments.description` (only new objects: nothing old is changed), `0008` more database rules (3 triggers, 3 CHECKs),
`0009` the date of a payment and the status rules found missing by the audit of 6 December 2026 (1 new trigger, 2 changed).
The column `description` has a **database default** (empty text), so the old code,
which does not know the column, can still insert rows during a deploy or after a rollback. The picture is in `docs/erd.png`.

The database protects the main rules by itself: decisions and payments cannot be changed, maker-checker, BR-01, the way of
a status, the date of a payment, unique bank references. Some smaller rules live only in the Python code (see "Rules only in
the code" below), so a direct SQL statement could still break them.

## The 12 tables

| Table | What it holds | Key columns |
|---|---|---|
| `clients` | People who take loans. | `client_id` PK, `iin` (unique), `full_name`, `phone`, `monthly_income_kzt`, `user_id` (optional login) |
| `employees` | Staff and their role (loan officer, risk manager, collector, admin). | `employee_id` PK, `user_id`, `role` |
| `loan_products` | The loan products: rate, amount and term limits, a short description (English, Russian, Kazakh) and the early repayment fee. | `product_id` PK, `name` (unique), `rate_percent`, `min/max_amount_kzt`, `min/max_term_months`, `is_active`, `description`, `description_ru`, `description_kk`, `early_repayment_fee_percent` |
| `loans` | One row = one loan. The center of the database. | `loan_id` PK, `client_id`, `officer_id`, `product_id`, `amount_kzt`, `term_months`, `status`, `score` |
| `loan_decisions` | Every approve or reject. Never changed. | `decision_id` PK, `loan_id`, `employee_id`, `decision` |
| `installments` | The payment plan: one row = one monthly payment. | `installment_id` PK, `loan_id`, `number`, `due_date`, `amount_due_kzt`, `paid_kzt`, `status`, `was_late` (sticky: once true, never false again) |
| `payments` | Money that came from the bank. Never changed. | `payment_id` PK, `loan_id`, `amount_kzt`, `paid_at`, `bank_ref` (unique) |
| `unmatched_payments` | Bank rows that could not be posted. Staff check them by hand. | `unmatched_id` PK, `bank_ref` (unique), `reason`, `description` (the bank text, optional, at most 300 characters, untrusted), `status`, `resolved_payment_id` |
| `loan_changes` | Restructuring history. The loan keeps its `loan_id`. | `change_id` PK, `loan_id`, `requested_by_id`, `decided_by_id`, `old_term_months`, `new_term_months`, `status` |
| `audit_log` | Who did what and when. | `log_id` PK, `user_id`, `action`, `object_type`, `object_id` |
| `payment_intents` | "I want to pay" requests of clients, confirmed in the demo bank. A confirmed request creates a normal payment with `bank_ref` = `code`. | `intent_id` PK, `loan_id`, `kind` (`installment` or `early_close`), `amount_kzt`, `code` (unique, `MB-` + 12 characters), `status` (`pending`, `paid`, `expired`, `cancelled`), `created_by_id`, `expires_at`, `paid_at`, `payment_id` |
| `ai_reconcile_runs` | One AI (or template) suggestion for one unmatched row. It only suggests: it never changes payments or loans. It keeps no prompt, no raw answer and no key. | `run_id` PK, `unmatched_id` FK, `created_by_id`, `mode` (`stub` or `live`), `fallback_reason`, `provider`, `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `rule_action`, `rule_confidence`, `action`, `loan_id` (a plain number, no link), `confidence`, `steps` (tool names and times), `result`, `error`, `input_hash` |

Loan status values: `applied`, `approved`, `rejected`, `disbursed`, `closed`.

Django also creates its own tables (`auth_user`, sessions, and so on). They are not part of this list.

## The 2 views

| View | What it shows |
|---|---|
| `loan_balances` | For each loan: `total_due`, `total_paid`, `balance`, `overdue_amount`, `days_past_due`. The balance is **calculated** from `installments`. It is never stored. |
| `collector_late_list` | Disbursed loans with late money: `loan_id`, `full_name`, `phone`, `overdue_amount`, `days_past_due`. Nothing else. |

## The 9 triggers

| Trigger | Table | What it does |
|---|---|---|
| `trg_decisions_locked` | `loan_decisions` | Refuses every UPDATE and DELETE: "Decisions cannot be changed or deleted". |
| `trg_no_self_decision` | `loan_decisions` | Refuses an INSERT when the employee is the officer who created the loan (maker-checker). |
| `trg_payments_locked` | `payments` | Refuses every UPDATE and DELETE: "Payments cannot be changed or deleted". The only exception: removing the link to a deleted user account. |
| `trg_was_late_sticky` | `installments` | Refuses an UPDATE that changes `was_late` from true to false. A late payment cannot be forgotten. |
| `trg_decision_rules` | `loan_decisions` | Refuses an INSERT when the loan is not waiting for a decision or the employee is not a loan officer or a risk manager. |
| `trg_loan_rules` | `loans` | Fixes the way of a status (applied, approved or rejected; approved, disbursed; disbursed, closed). "approved" needs the approvals of BR-01 (over 1 000 000 KZT: two, one from a risk manager) and no reject decision. "rejected" needs a reject decision. "closed" needs every installment paid. The amount cannot change after the decision. |
| `trg_new_loan_rules` | `loans` | A new loan row starts as `applied`, without a disbursement date (no INSERT straight into `disbursed`). |
| `trg_payment_rules` | `payments` | Refuses an INSERT for a loan that is not disbursed, dated more than one day in the future, or dated before the loan was disbursed. The restore command switches this, `trg_decision_rules` and `trg_new_loan_rules` off for its own transaction (`mf.restore`). |
| `trg_intents_paid_locked` | `payment_intents` | A row with status `paid` cannot be updated or deleted. The only exception: removing the link to a deleted user account. |

To reset demo data, use `TRUNCATE` (or `manage.py seed_demo --reset`). Do not use DELETE.

### Rules only in the code

These rules are checked in `services.py` but not by a trigger, so a direct SQL statement (not the website) could break them:
a payment bigger than the balance, a change of rate, term, client or officer of a disbursed loan, the sum of an installment
(principal + interest = amount due), the list of allowed values of `status`, `role` and `decision`, the format of the IIN.
The local Docker database user is a superuser (the demo compose file), so it can switch the restore setting itself;
a real server should use a normal user (see `manage.py db_roles`).

## CHECK and UNIQUE rules

| Table | Rule | Meaning |
|---|---|---|
| `clients` | `UNIQUE iin` | One client per IIN. |
| `loan_products` | `UNIQUE name` | No two products with the same name. |
| `loan_products` | `CHECK min_amount <= max_amount`, `CHECK min_term <= max_term` | The limits make sense. |
| `loan_products` | `CHECK 0 <= early_repayment_fee_percent <= 100` | The fee is a real percent. |
| `loan_products` | `CHECK rate_percent >= 0`, `CHECK min_amount_kzt > 0`, `CHECK min_term_months >= 1` | No negative interest, no empty product. |
| `loans` | `CHECK amount_kzt > 0`, `CHECK term_months > 0` | No empty loans. |
| `loan_decisions` | `UNIQUE (loan_id, employee_id)` | One person decides only once on a loan. |
| `installments` | `UNIQUE (loan_id, number)` | No duplicate installment numbers. |
| `installments` | `CHECK 0 <= paid_kzt <= amount_due_kzt` | Nobody pays more than the installment. |
| `payments` | `UNIQUE bank_ref` | The same bank reference is saved only once. A double import is safe. |
| `payments` | `CHECK amount_kzt > 0` | Payments are positive. |
| `unmatched_payments` | `UNIQUE bank_ref` | A bad bank row is listed only once. |
| `loan_changes` | `CHECK decided_by <> requested_by` | Restructuring needs two different people. |
| `payment_intents` | `UNIQUE code` | A demo bank code is used for one request only. Its code is also the `bank_ref` of the payment, so a double confirm cannot pay twice. |
| `payment_intents` | `UNIQUE (loan_id, kind) WHERE status = 'pending'` | One open request per loan and kind. |
| `payment_intents` | `CHECK amount_kzt > 0`, `CHECK status IN (...)`, `CHECK kind IN (...)` | Real amounts and known values only. |
| `payment_intents` | `CHECK status <> 'paid' OR payment_id IS NOT NULL` | A paid request always points to its payment. |
| `ai_reconcile_runs` | `CHECK mode IN ('stub', 'live')`, `CHECK prompt_tokens >= 0 AND completion_tokens >= 0 AND latency_ms >= 0` | Known values and real numbers only. |
| `ai_reconcile_runs` | `FOREIGN KEY unmatched_id` (protect), index on `(unmatched_id, input_hash)` | A row with runs cannot be deleted. The same input finds its saved answer fast. |

## Database roles

Created by `docker compose exec backend python manage.py db_roles` (script: `backend/sql/db_roles.sql`).
Both roles are `NOLOGIN`. They are for people who connect to the database directly. The Django app does not use them.

| Role | Can | Cannot |
|---|---|---|
| `mf_collector` | `SELECT` on the view `collector_late_list` only (name, phone, late amount, days late). | Read `clients`, `loans`, `payments` or any other table. Change anything. |
| `mf_readonly` | `SELECT` on business tables and on both views. | Read `auth_user` (passwords). INSERT, UPDATE or DELETE anything. |

Check them with `docker compose exec backend python manage.py db_roles --check`.
It shows two reads that work and seven that are denied (the last four: neither role can read `payment_intents` or `ai_reconcile_runs`).

## Trust ladder (a constant, not a table)

The levels are a constant in `backend/loans/trust.py` (`LEVELS`). The only thing the database stores for the ladder
is `installments.was_late`. A **clean loan** is a loan with status `closed` and no installment with `was_late = true`.
Level = the number of clean loans, at most 4. An installment with status `late` right now pauses the benefits
(limit and discount are 0). The limit is advice only: it never blocks a loan.

| Level | Name | Advisory limit (KZT) | Discount (points off the annual rate) |
|---|---|---|---|
| 0 | newcomer | 300 000 | 0 |
| 1 | reliable | 600 000 | 1 |
| 2 | trusted | 1 000 000 | 2 |
| 3 | premium | 2 000 000 | 3 |
| 4 | gold | 3 000 000 | 4 |

The discount is used when a loan is created: `rate = max(product rate - discount, min(product rate, 1))`.
`was_late` is set when an installment becomes late (nightly job or any payment), when money for it arrives after its due date
(paying on the due date is on time), and when a loan is closed early while the installment was overdue.

## 5 example queries

Run them with:

```bash
docker compose exec db psql -U microfinance -d microfinance
```

The results below come from the demo data (`seed_demo --reset`). The dates depend on the day you run it.

**1. Late installments**

```sql
SELECT l.loan_id, c.full_name, i.number, i.due_date,
       i.amount_due_kzt - i.paid_kzt AS still_to_pay,
       CURRENT_DATE - i.due_date     AS days_late
FROM installments i
JOIN loans l   ON l.loan_id = i.loan_id
JOIN clients c ON c.client_id = l.client_id
WHERE i.due_date < CURRENT_DATE AND i.paid_kzt < i.amount_due_kzt
ORDER BY days_late DESC;
```

Demo result: loan 102 (Marat Seitkali) has 3 late installments, loan 103 (Dana Omarova) has 1.

**2. Loan balance from the view**

```sql
SELECT loan_id, total_due, total_paid, balance, overdue_amount, days_past_due
FROM loan_balances
WHERE loan_id IN (101, 102, 103);
```

Demo result: loan 102 has balance 1 111 614.05 and 80 days past due.

**3. Loans per status**

```sql
SELECT status, COUNT(*) AS loans, SUM(amount_kzt) AS total_kzt
FROM loans
GROUP BY status
ORDER BY loans DESC;
```

Demo result: 3 disbursed, 1 applied, 1 approved, 1 rejected.

**4. PAR30** (share of the money owed that sits in loans more than 30 days late)

```sql
SELECT ROUND(100.0 * COALESCE(SUM(b.balance) FILTER (WHERE b.days_past_due > 30), 0)
             / NULLIF(SUM(b.balance), 0), 2) AS par30_percent
FROM loan_balances b
JOIN loans l ON l.loan_id = b.loan_id
WHERE l.status = 'disbursed';
```

Demo result: 64.22 (only loan 102 is more than 30 days late). The Reports page shows the same number.

**5. Payments of one loan**

```sql
SELECT payment_id, bank_ref, amount_kzt, paid_at
FROM payments
WHERE loan_id = 101
ORDER BY paid_at;
```

Demo result: 4 payments of 47 279.80 (KASPI-101-01 to KASPI-101-04).

## Try the locks

```sql
UPDATE loan_decisions SET decision = 'reject';
-- ERROR:  Decisions cannot be changed or deleted
```
