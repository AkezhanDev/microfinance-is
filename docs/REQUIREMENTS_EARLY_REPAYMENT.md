# Requirements: early repayment

Simple English. One feature: a client pays off a loan before the end of the term.

## 1. Purpose

A client may want to finish a loan earlier. The system must tell the exact amount to pay, close the loan
in one safe step, and keep a clear record. The client does not pay interest for months that did not happen yet.

## 2. Actors

| Actor | What they do |
|---|---|
| Client | Sees the payoff quote of the own loan. Can start the payment in the **demo bank**. |
| Loan officer | Closes a loan early when the client paid at the real bank. Types the bank reference. |
| Demo bank | A screen of this system that plays the bank. No real money moves. |
| Bank (real life) | Would send the payment. In real life the bank file or a callback with the same `bank_ref` is posted by the import. |
| Other roles | Risk manager, collector and admin cannot close a loan early. |

## 3. Definitions

| Word | Meaning |
|---|---|
| Active loan | A loan with status `disbursed`. It has a payment plan. |
| Installment | One monthly payment of the plan: principal + interest. |
| Due now | Installments with a due date **on or before** the payment date that are not fully paid. |
| Future installment | An installment with a due date **after** the payment date. |
| Future principal | The unpaid principal of the future installments. |
| Fee | `early_repayment_fee_percent` of the product, taken from the future principal. |
| Payoff total | Due now + future principal + fee. |
| Saved interest | The interest of the future installments. The client does not pay it. |
| Bank reference | The bank's own number of the payment. Unique in the table `payments`. |
| Demo bank request | A row in `payment_intents`: loan, kind, amount, code `MB-XXXXXXXXXXXX`, valid for 30 minutes. |

## 4. Functional requirements

| Id | Requirement |
|---|---|
| ER-01 | For an active loan the system shows a quote: due now, future principal, fee, saved interest and total. |
| ER-02 | Installments due on or before the payment date count in full (principal and interest). Later ones count only with their unpaid principal. |
| ER-03 | The fee is the product fee percent of the future principal, rounded to cents (half up). A product with 0% has no fee. |
| ER-04 | The loan officer closes the loan with the bank reference. The amount must be exactly the payoff total, otherwise nothing is saved. |
| ER-05 | The bank reference is required and unique. It must not exist in `payments` (also not from a bank import). |
| ER-06 | The loan cannot be closed early when it is not active (not yet disbursed, already closed) or when it has a pending restructuring request. |
| ER-07 | Closing is one transaction: one payment is saved, all installments become paid, the interest of future installments is removed, the status becomes `closed`, the balance is 0, one audit row `loan.close_early` is written. |
| ER-08 | Only the loan officer may use the officer endpoint. Every other role gets 403. |
| ER-09 | A client sees the quote only for the own loan. A client can ask for a payment request only for the own loan. |
| ER-10 | When the client confirms in the demo bank, the payment is created with `bank_ref` = the code of the request. Confirming twice creates one payment and gives the same result. |
| ER-11 | Before the confirm the system calculates the amount again. If it changed, or the request is older than 30 minutes, the request becomes `expired`, nothing is paid and the reason is shown. |
| ER-12 | An installment that was already overdue when the loan is closed early is marked `was_late` (it counts for the trust ladder). Future installments are not marked. |
| ER-13 | The audit log has `loan.close_early` (text "via demo bank" for the client path) and `payment.mock_bank`. Payments are never edited or deleted (database trigger). |
| ER-14 | The demo bank can be switched off with `MOCK_BANK_ENABLED=0`. Then its endpoints answer 404 and the buttons are hidden. |

## 5. Business rules and the formula

For a payment date `D`:

```
due_now           = sum of (amount_due - paid)               for installments with due_date <= D
future_principal  = sum of (principal - paid, at least 0)    for installments with due_date  > D
fee               = round_half_up(future_principal * fee_percent / 100, 2)
payoff_total      = due_now + future_principal + fee
saved_interest    = sum of the interest that is still unpaid in installments with due_date > D
                    (an installment that was paid in advance has no saved interest left)
```

Money is `Decimal`, never float. Restructured installments are not counted.

### Fee by product

Express 0%, Standard 1%, Business 2% (the admin can change the percent on the Products page).

### Worked example 1 (seed loan 101, payoff date 24 November 2026)

Loan 101: 500 000 KZT, product Standard (24% per year, early repayment fee 1%), 12 months,
disbursed on 21 July 2026, monthly payment 47 279.80 KZT. Four installments are paid on time
(21 August to 21 November). Installment 5 is due on 21 December 2026.
The numbers below were produced by `services.payoff_quote(loan, date(2026, 11, 24))` and checked by hand.

| Item | Calculation | KZT |
|---|---|---|
| Due now | installments 1 to 4 are paid, nothing else is due on 24 November | 0.00 |
| Future principal | principal of installments 5 to 12 | 346 347.28 |
| Fee | 1% of 346 347.28 = 3 463.4728, rounded | 3 463.47 |
| **Payoff total** | 0.00 + 346 347.28 + 3 463.47 | **349 810.75** |
| Saved interest | interest of installments 5 to 12 | 31 891.10 |

Without early repayment the client would pay 8 x 47 279.80 (the last one is 47 279.78) = 378 238.38 KZT.
With early repayment the client pays 349 810.75 KZT and saves 28 427.63 KZT (31 891.10 interest minus the 3 463.47 fee).

### Worked example 2 (the same loan, payoff date 25 December 2026, installment 5 not paid)

| Item | Calculation | KZT |
|---|---|---|
| Due now | installment 5 (due 21 December): principal and interest, unpaid | 47 279.80 |
| Future principal | principal of installments 6 to 12 | 305 994.43 |
| Fee | 1% of 305 994.43 = 3 059.9443, rounded | 3 059.94 |
| **Payoff total** | 47 279.80 + 305 994.43 + 3 059.94 | **356 334.17** |
| Saved interest | interest of installments 6 to 12 | 24 964.15 |

The demo data is created relative to the day it is seeded, so on another day the dates and numbers are different.
The formula is the same.

### How the formula is shown to the client

Next to the payoff quote the client page shows one sentence: "You pay what is already due, plus the unpaid principal,
plus a small fee on that principal. Interest of future months is not charged."
Below it a panel "How is it calculated" opens on click or with the keyboard and has three lines:
due now, future principal, fee and total. The texts are in English, Russian and Kazakh (`portal.how.*` in the language files).
The logic did not change: the screen only explains what the server calculates.

## 6. The two flows

**Officer flow (real bank reference).**
1. The client pays the payoff total at the real bank. The bank gives a reference.
2. The loan officer opens the loan, checks the quote, types the bank reference and presses **Close the loan**.
3. The system checks ER-04 to ER-06 and does ER-07 in one transaction.

**Client flow (demo bank).**
1. The client opens the own loan and presses **Close the loan in the demo bank**. A request is saved (ER-10).
   If a valid request for the same loan and kind already exists, it is shown again.
2. The screen **Demo bank** (marked DEMO) shows the loan, the amount and the code.
3. The client presses **Confirm payment**. The system checks ER-11, creates the payment and closes the loan
   with the same core as the officer flow. The client sees the result and a link back to the loan.
4. **Cancel payment** closes the request without any payment.

## 7. Out of scope

- Partial early repayment (paying part of the future principal and keeping the loan).
- Real money, card payments, a real bank callback.
- Changing the fee after the loan was created.
- E-mail or SMS messages.

## 8. Acceptance criteria

1. The quote on the loan page is the same number the system accepts (officer) or confirms (client).
2. A wrong amount, a missing or used bank reference, a closed loan or a pending restructuring never changes any data.
3. After a successful close: status Closed, balance 0, one new payment, future interest gone, one audit row.
4. Two clicks on Confirm, or two calls with the same code, create exactly one payment.
5. A request whose amount changed or that is older than 30 minutes pays nothing and says why.
6. Only the owner client can see or confirm a request. Only the loan officer can use the officer endpoint.
7. With `MOCK_BANK_ENABLED=0` the demo bank answers 404 and no button is shown.
8. All texts exist in English, Russian and Kazakh.

## 9. Requirement -> test

Automated tests are in `backend/loans/tests/test_early_repayment.py` (ids ER-T01 to ER-T10).
The scenarios are described in `docs/TEST_CASES.md`. The browser test is `e2e/tests/09-early-repayment.spec.ts`.

| Requirement | Test ids |
|---|---|
| ER-01 | ER-T01 |
| ER-02 | ER-T02 |
| ER-03 | ER-T03 |
| ER-04 | ER-T04 |
| ER-05 | ER-T05 |
| ER-06 | ER-T06 |
| ER-07 | ER-T07 |
| ER-08 | ER-T08 |
| ER-09 | ER-T09 |
| ER-10 | ER-T09, ER-T10, e2e 09 |
| ER-11 | ER-T10 |
| ER-12 | `test_trust.WasLateTests` (also ER-T07 for the status) |
| ER-13 | ER-T07, ER-T10 |
| ER-14 | ER-T10 |
