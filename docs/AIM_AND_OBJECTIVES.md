# Aim and objectives

## Aim

Build a web system for a small microfinance company that follows **one loan from the application to the last payment**,
with the important rules kept in two places (code and database), and with AI that helps but never decides.

## Objectives

Each objective can be checked. "Where" tells you which test or screen proves it.

| # | Objective | How to check | Where |
|---|---|---|---|
| 1 | One loan goes through all steps: application, score, approval, disbursement, payment plan, payments, closing. | Run the e2e flow: officer1 creates a loan, officer2 approves, the officer disburses, the client pays in the demo bank and closes it. | e2e `14-approval-to-payment.spec.ts`, `09-early-repayment.spec.ts`; backend `test_services.py`, `test_api_flow.py`. Screen: Loans, loan page. |
| 2 | Business rules cannot be broken, even by a bug in the code: maker-checker (the creator cannot decide), two approvals above 1 000 000 KZT with one from the risk manager, decisions and payments cannot be changed or deleted, a bank reference is unique. | Try to break each rule in the API and directly in the database. The tests must show a refusal. | backend `test_db_rules.py`, `test_db_rules_more.py`, `test_services.py`, `test_parallel_decisions.py`. Docs: `docs/DATABASE.md`. |
| 3 | Each role sees only what it needs; a client sees only their own loans. | Run the role matrix: every route, every role, expected allowed or refused. A new route fails the test until it has a row. | backend `test_api_access.py` (MATRIX); e2e `07-client-search.spec.ts`; `docs/USER_GUIDE.md`. |
| 4 | The interface works in English, Russian and Kazakh, and the language files have the same keys. | Switch the language in the top bar on every page; run the parity test. | Frontend `i18nParity.test.ts`; backend `test_translations_complete.py`; e2e `05-language-unmatched.spec.ts`. |
| 5 | The AI helps with bank rows, loan review and questions, but only reads data, cannot raise a verdict, does not see the IIN, name or phone, and says clearly when it is off. | Run the golden sets; read the "Fixed rules, not AI" label and the reason when no key is set. | backend `test_reconcile_golden.py` (44 cases), `test_review_golden.py` (25 applications), `test_assistant_golden.py` (28 questions); `docs/AI_RECONCILIATION.md`; `AI_USAGE.md`. |
| 6 | Data can be saved and restored: a backup of the data, and a restore that gives the same numbers. | Download a backup in Admin, wipe the data, restore, compare row counts and checksums. | `docs/TEST_REPORT.md` (backup circle); `docs/DEMO_SCRIPT.md`; backend `test_backup_command.py`. Screen: Backup (admin). |

## Out of scope

No real bank connection (payments come from a CSV file), no e-mail or SMS, no machine-learning score.
