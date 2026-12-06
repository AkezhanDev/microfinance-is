# Aim and objectives

## Aim

By the final defense in December 2026, deliver a web system that takes **one microfinance loan from the application to the last payment**
for 5 roles in 3 languages, with every business rule enforced in both the code and the database and proven by
1 047 automated tests (808 backend, 177 interface and 62 end-to-end tests, all passing on 6 December 2026).

## Objectives

Five steps to reach the aim. Each one can be checked: "Where" names the test or screen that proves it.

| # | Objective | How to check | Where |
|---|---|---|---|
| 1 | One loan goes through every step: application, score with reasons, approval, disbursement, payment plan, payments, closing (also early closing and restructuring). | Run the end-to-end flow: officer1 creates a loan, officer2 approves, the officer disburses, the client pays in the demo bank. | e2e `14-approval-to-payment.spec.ts`, `09-early-repayment.spec.ts`; backend `test_services.py`, `test_api_flow.py`. |
| 2 | The business rules hold even when the code is skipped: maker-checker, two approvals above 1 000 000 KZT with one from the risk manager, decisions and payments cannot change, a payment is not dated before the disbursement, a bank reference is saved once. | Break each rule through the API and directly in SQL; every try must be refused. | backend `test_db_rules.py`, `test_db_rules_more.py`, `test_audit_round.py`; `docs/DATABASE.md`. |
| 3 | Each of the 5 roles sees only its own screens and data; a client sees only their own loans. | The role matrix calls every route as every role and expects allow or refuse. | backend `test_api_access.py` (MATRIX); e2e `01-risk-collector.spec.ts`. |
| 4 | The whole interface works in English, Russian and Kazakh, with the same keys in every language. | Switch EN / RU / KK on every page; run the parity tests. | Vitest `i18nParity.test.ts`; backend `test_translations_complete.py`. |
| 5 | AI helps with bank rows, loan review and questions, but only reads data, never decides, and every number it says is checked against the data. | Run the golden sets (44 bank rows, 25 applications, 28 chat questions) and the live check on the real site. | backend `test_reconcile_golden.py`, `test_review_golden.py`, `test_assistant_golden.py`; `docs/AI_RECONCILIATION.md`. |

Data backup and restore is part of the admin functions (see `docs/TEST_REPORT.md`, backup circle).

## Out of scope

No real bank connection (payments come from a CSV file or the demo bank), no e-mail or SMS, no machine-learning score.
