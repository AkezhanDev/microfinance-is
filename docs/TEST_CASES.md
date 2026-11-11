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

## Result of the last run

Backend: 162 automated tests, all passed (11 Nov 2026).
Frontend: typecheck, lint, 9 unit tests and build passed.
The 20 scenarios above should also be clicked through once by hand on the running system before the weekly check.
