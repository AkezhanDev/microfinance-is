-- Demo for the defense: shows what each database role can and cannot do.
-- Run:  psql -U postgres -d microfinance -f sql/db_roles_check.sql

\echo '--- mf_collector reads the late list (allowed) ---'
SET ROLE mf_collector;
SELECT * FROM collector_late_list LIMIT 3;

\echo '--- mf_collector reads clients (must fail) ---'
SELECT * FROM clients LIMIT 1;
RESET ROLE;

\echo '--- mf_readonly reads loans (allowed) ---'
SET ROLE mf_readonly;
SELECT loan_id, status, amount_kzt FROM loans LIMIT 3;

\echo '--- mf_readonly reads password table (must fail) ---'
SELECT * FROM auth_user LIMIT 1;

\echo '--- mf_readonly tries to change a loan (must fail) ---'
UPDATE loans SET amount_kzt = 1;
RESET ROLE;
