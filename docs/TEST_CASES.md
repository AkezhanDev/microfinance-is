# System test cases (Ayaulym, Testing, Analytics & Integration)

20 system test cases. Each one is a short scenario on the running system (steps, expected result)
and is also checked automatically by the test named in the last column.

Run all automated tests: `docker compose exec backend python manage.py test`
Demo users: `officer1`, `officer2`, `risk`, `collector`, `admin`, `client1` (password `Demo12345!`).

| # | Scenario | Steps | Expected result | Automated test |
|---|---|---|---|---|
| 1 | Login works | Log in as `officer1` with the right password | Menu of a loan officer opens | `test_api_flow.LoginTests.test_login_me_logout` |
| 2 | Login is blocked after 5 wrong passwords | Enter a wrong password 5 times | 5th try shows "blocked for 5 minutes"; the right password is also refused until the time ends | `test_login_limit` (9 tests) |
| 3 | User without a role cannot log in | Log in with a user that has no employee/client role | Login is refused | `test_api_flow.LoginTests.test_user_without_a_role_cannot_log_in` |
| 4 | Every role sees its own menu | Log in as each role | Each role sees only its own pages | `test_api_flow.LoginTests.test_menu_of_every_role` |
| 5 | Role access matrix | Open every page with every role | Forbidden pages return 403, nobody gets extra rights | `test_api_access.test_role_matrix` |
| 6 | Client sees only own loans | Log in as `client1`, open another client's loan | 403; score and decisions are hidden | `test_api_access.test_client_sees_only_own_loans`, `test_client_does_not_see_score_or_decisions` |
| 7 | Loan amount is checked against the product | Create a loan above the product maximum | Rule error, loan is not created | `test_services.test_amount_outside_product_limits` |
| 8 | Product has extra details | Open Products, create a product with description and early repayment fee | Both fields are saved and shown; fee outside 0-100 is refused | `test_product_details` (6 tests) |
| 9 | Creator cannot approve own loan | `officer1` creates a loan and tries to approve it | Not allowed | `test_services.test_creator_cannot_decide_on_own_loan` |
| 10 | Big loan needs two approvals | Loan over 1 000 000 KZT: officer2 approves, then risk | Approved only after both, one of them is the risk manager | `test_services.test_big_loan_needs_two_approvals_and_one_is_the_risk_manager` |
| 11 | Disburse creates the payment plan | Disburse an approved loan | Annuity schedule is created, sum of principal = loan amount | `test_services.test_disburse_creates_the_payment_plan`, `test_schedule_adds_up_to_the_loan_amount` |
| 12 | Payments cannot be edited or deleted | Try to change or delete a payment (also in Django admin) | Database refuses | `test_db_rules.test_payments_cannot_be_updated_or_deleted` |
| 13 | Payment goes to the oldest installment | Post a payment on a loan with two due installments | The oldest installment is paid first | `test_services.test_payment_goes_to_the_oldest_installment_first` |
| 14 | Bank import is idempotent | Import the same CSV twice | Second run saves nothing new, shows duplicates | `test_import.test_same_file_twice_is_safe` |
| 15 | Bad import rows go to Unmatched | Import rows with unknown loan, bad amount, future date | Rows land in the Unmatched list; a person posts or dismisses them | `test_import.test_bad_rows_go_to_unmatched`, `test_resolve_unmatched_posts_money_to_the_chosen_loan` |
| 16 | Late loans are marked | Loan with an overdue installment | Status late, days past due and balance are correct | `test_services.test_late_status_and_balance_view` |
| 17 | Restructuring needs two people | Officer asks, risk manager decides | Loan keeps its number, new plan appears; the same person cannot do both | `test_services.test_approved_change_keeps_loan_id_and_total_debt`, `test_db_rules.test_restructure_needs_two_different_people` |
| 18 | Early closing of a loan | Open an active loan as `officer1`, enter the bank reference, press "Close the loan" | Exact payoff amount is posted, future interest is dropped, loan status = Closed | `test_early_close` (14 tests) |
| 19 | Early closing is refused when wrong | Wrong amount, repeated bank reference, other role, pending restructuring | Rule error or 403, loan stays active | `test_early_close.test_wrong_amount_is_refused`, `test_only_the_loan_officer_can_do_it`, `test_bank_reference_is_required_and_unique`, `test_pending_restructuring_blocks_it` |
| 20 | Language switch EN / RU / KK | Change language, trigger an error | Error text follows the chosen language | `test_api_more.test_error_text_follows_accept_language`, `test_forbidden_text_in_three_languages` |

## Early repayment tests (ER-T01 ... ER-T10)

Requirements: `docs/REQUIREMENTS_EARLY_REPAYMENT.md`. File: `backend/loans/tests/test_early_repayment.py`.
Browser test: `e2e/tests/09-early-repayment.spec.ts` (client1 pays the next payment, then closes loan 101 in the demo bank; officer1 sees it closed).

| Id | Scenario | Steps | Expected result | Automated test |
|---|---|---|---|---|
| ER-T01 | Quote on a fresh loan | Disburse a loan today (product fee 1%) and ask for the payoff quote | Due now 0; future principal = loan amount; fee = 1% of it; saved interest = all interest of the plan | `test_er_t01_quote_on_a_fresh_loan` |
| ER-T02 | Quote with overdue installments | Loan disbursed 70 days ago: two installments are due | Due now = both installments in full (with interest); future installments count only principal | `test_er_t02_quote_with_overdue_installments` |
| ER-T03 | Fee by product | Quote for a 0% product, a 1.5% product (333 333 KZT) and a 2% product | 0.00; 5 000.00 (4 999.995 rounds half up); 6 000.00 | `test_er_t03_fee_by_product` |
| ER-T04 | Wrong amount is refused | Officer sends the payoff total minus 1 KZT | Rule error 400; no payment, no audit row, installments and status unchanged | `test_er_t04_wrong_amount_is_refused_and_nothing_is_saved` |
| ER-T05 | Bank reference is required and unique | Empty reference, spaces only, a reference that came from the bank import, then a fresh one | 400, 400, "already used", then 200 | `test_er_t05_bank_ref_is_required_and_unique` |
| ER-T06 | Loan cannot be closed | Loan not disbursed; already closed loan; loan with a pending restructuring | Rule error 400 each time | `test_er_t06_refused_when_the_loan_cannot_be_closed` |
| ER-T07 | Success in one transaction | Officer closes a loan with the exact total | One payment, all installments paid, future interest removed, status closed, balance 0, one audit row | `test_er_t07_success_in_one_transaction` |
| ER-T08 | Role matrix of the officer endpoint | Risk manager, admin, collector and a client call it; then the officer | 403 for the first four (nothing saved); 200 for the officer | `test_er_t08_only_the_loan_officer_may_use_the_officer_endpoint` |
| ER-T09 | Client pays the next payment | Client asks for a request for the own loan and for another client's loan; confirms twice | Other loan: 403. Own loan: one payment with `bank_ref` = code, second confirm gives the same result | `test_er_t09_client_pays_the_next_payment_once` |
| ER-T10 | Client closes the loan in the demo bank | Client asks for an early close request and confirms; second case: the quote changes before the confirm; third case: demo bank switched off | Loan closed, audit text "via demo bank". Changed quote: request expired, nothing paid. Switched off: 404, buttons hidden | `test_er_t10_client_closes_the_loan_early_through_the_demo_bank`, `test_er_t10_changed_quote_expires_the_request_and_nothing_is_paid`, `test_er_t10_demo_bank_switched_off_answers_404` |

More tests for the same area: `test_mock_bank.py` (23 tests: expiry, cancel, owner only, locks in the database), `test_trust.py` (24 tests: levels, pause, `was_late`, rate discount, API),
`test_passwords.py` (password policy and change-password), `test_audit_labels.py`, `test_product_translations.py`, `test_seed_portal.py`.

## Weekly review scenarios (RV-01 ... RV-03) and the audit label check

File: `backend/loans/tests/test_review_scenarios.py`. The label test is `test_audit_labels.py`.

| Id | Scenario | Steps | Expected result | Automated test |
|---|---|---|---|---|
| RV-01 | The same CSV twice | The collector imports a file, then the same file again | The second run adds 0 payments and shows 1 duplicate | `test_rv01_the_same_csv_twice_adds_no_payment` |
| RV-02 | Paying a late installment keeps the memory | An installment is overdue (status late), then it is paid | Status is paid, `was_late` stays true | `test_rv02_paying_an_overdue_installment_keeps_was_late` |
| RV-03 | Reports are closed for some roles | Call `GET /api/reports/` as `officer1` and as a client | 403 for both; 200 for the risk manager and the admin | `test_rv03_reports_are_closed_for_officer_and_client` |
| RV-04 | Every audit action has a label | Add an `audit(...)` call with a new code, or remove a key from a language file | The test fails with `add audit.action.<code> to <lang>.json`; a code built at run time fails with "write the action code as a plain string" | `test_audit_labels` (3 tests) |

The label test needs `frontend/src/i18n`. The compose file mounts it into the backend container (read-only).
Without the folder the test is skipped, except when the variable `CI` is set: then a missing folder is a failure.

## Loan states for the client and the officer (LS-01 ... LS-08, bug B1)

An approved loan is not paid out yet, so it has no payment plan and no Pay buttons. This is by design (money is never paid out automatically).
The pages now say it. Files: `backend/loans/tests/test_loan_states.py`, `frontend/src/test/loanStates.test.tsx`, `e2e/tests/14-approval-to-payment.spec.ts`.

| Id | Scenario | Steps | Expected result | Automated test |
|---|---|---|---|---|
| LS-01 | Under review | Client opens a loan that is applied (a loan over 1 000 000 needs 2 approvals) | `review_progress` = have 0 / need 2, then 1 / 2 after one approval; no score, no decisions, no names | `test_applied_client_sees_only_the_approval_numbers`, Vitest "applied" |
| LS-02 | Approved, waiting | Approve a loan, open it as the client and as staff | Client: `awaiting_disbursement`, no plan, no payment flags, text "Waiting for disbursement". Officer and admin: `can_disburse`; risk manager: no | `test_approved_waits_for_disbursement_and_has_no_payment_buttons`, Vitest "approved" |
| LS-03 | Big loan | Loan over 1 000 000: officer approves, then the risk manager | Waiting for disbursement only after the risk manager | `test_big_loan_is_approved_only_after_the_risk_manager` |
| LS-04 | Rejected | Reject a loan | "Not approved", no actions | `test_rejected_has_no_actions`, Vitest "rejected" |
| LS-05 | Disbursed | Disburse the approved loan | Client gets Pay and Close early; `can_disburse` is false | `test_disbursed_gives_the_client_the_payment_buttons` |
| LS-06 | Closed | Open a closed loan as the client | No actions; summary with the total paid | `test_closed_loan_has_no_actions`, Vitest "closed" |
| LS-07 | Dashboard | Client dashboard cards; officer and admin dashboards | One state line per card; officer and admin see the approved loans and the count; risk, collector, client do not | `test_client_dashboard_cards_carry_the_same_facts`, `test_staff_dashboard_lists_approved_loans_waiting_for_disbursement`, Vitest "dashboard card state line" |
| LS-08 | Whole path in the browser | officer1 creates, officer2 approves, client waits, officer disburses, client pays in the demo bank | Every step shows the right card; one payment appears in the plan | `14-approval-to-payment.spec.ts` |
| LS-09 | Payoff explanation | Client opens a disbursed loan | One sentence and a panel with three lines next to the payoff quote, in en, ru, kk | Vitest "payoff explanation", e2e 14 |
| LS-10 | Language files match | en, ru, kk have the same keys, none is empty | Test fails and names the missing keys | `i18nParity.test.ts` |

## Result of the last run

Backend: 162 automated tests, all passed (11 Nov 2026).
Frontend: typecheck, lint, 9 unit tests and build passed.
The 20 scenarios above should also be clicked through once by hand on the running system before the weekly check.
