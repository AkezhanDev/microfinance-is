-- Database roles for Microfinance IS (problem from Task 9: "who can see what, inside the database").
--
-- How to run (one time, as the database owner or a superuser):
--     psql -U postgres -d microfinance -f sql/db_roles.sql
--
-- Idea: the Django app has its own login. These two roles are for people who connect to the
-- database directly (for example with a BI tool or a report script):
--   mf_collector : can read ONLY the view collector_late_list (name, phone, late amount, days late)
--   mf_readonly  : can read business tables, but NOT the table with passwords (auth_user)
-- A view runs with the rights of its owner, so mf_collector needs no access to the real tables.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mf_collector') THEN
        CREATE ROLE mf_collector NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mf_readonly') THEN
        CREATE ROLE mf_readonly NOLOGIN;
    END IF;
END
$$;

-- Start clean, so running the script again always gives the same result.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM mf_collector, mf_readonly;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM mf_collector, mf_readonly;
GRANT USAGE ON SCHEMA public TO mf_collector, mf_readonly;

-- Collector: one view only.
GRANT SELECT ON collector_late_list TO mf_collector;

-- Read-only analyst: business data, no passwords, no write rights.
GRANT SELECT ON
    clients, employees, loan_products, loans, loan_decisions, installments, payments,
    unmatched_payments, loan_changes, audit_log, loan_balances, collector_late_list
TO mf_readonly;

-- The table payment_intents (demo bank requests) is in no GRANT on purpose: neither role can read it.
-- The same is true for ai_reconcile_runs (the log of AI suggestions for unmatched bank rows).
-- A later GRANT ON ALL TABLES would open them, so keep this list explicit.

-- Example logins (remove the comments and set a real password):
--   CREATE ROLE anna_collector LOGIN PASSWORD 'change-me' IN ROLE mf_collector;
--   CREATE ROLE bi_reader     LOGIN PASSWORD 'change-me' IN ROLE mf_readonly;
