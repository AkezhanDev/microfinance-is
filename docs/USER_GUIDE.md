# User guide

Short guide for each role. Demo accounts (password `Demo12345!` on a local or demo server): `client1`, `officer1`, `officer2`, `risk`, `collector`, `admin`.
Buttons EN / RU / KK change the language. The three buttons next to them change the theme (light, dark, system). The screenshots are made from the demo data in English.

## Borrower (client)
![Borrower dashboard](img/guide-client-home.png)
1. After login the top of the page answers three questions: how much you owe now, your next payment and when, and whether you are late.
2. Open a loan card to see the payment schedule. Paid, due and overdue installments have a different label, not only a different colour.
3. **Pay the next payment**: press the button, check the amount in the demo bank, press Confirm. Nothing is paid before you confirm.
4. After a payment you get a receipt: bank reference, date and time, amount, and the new balance of the loan.
5. **Close the loan early**: the page shows a quote (already due + principal of future installments + fee). A quote is not a payment. To pay, go to the demo bank and confirm.
6. If a payment fails or expires, the page says "Nothing was paid" and what to do next: start again from the loan page.
7. "Trust ladder" shows your level and the advisory limit. "My account" changes your password.

![Borrower loan](img/guide-client-loan.png)

## Loan officer
![Officer loans](img/guide-officer-loans.png)
1. **Clients** lists clients. "New client" needs the 12-digit IIN, the phone and the income.
2. **New loan application**: choose the client and the product, enter the amount and the term. The score and its reasons are shown on the loan page.
3. A loan needs a second person: you cannot approve a loan that you created (maker-checker). Ask the other officer.
4. After approval, press **Disburse the loan**. This creates the payment plan. Until then the client cannot pay.
5. On a disbursed loan you can request a restructuring (new term). Another person approves it.
6. **Search** finds a client, a loan or a payment by name or number.

![New loan](img/guide-officer-new-loan.png)

## Risk manager
![Risk manager dashboard](img/guide-risk-home.png)
1. The dashboard lists loans that wait for a decision.
2. A loan **above 1 000 000 KZT** needs two approvals, and one of them must be yours. The loan page says so in words.
3. Open the loan, read the score and its reasons, write a comment and press Approve or Reject. The decision cannot be changed later.
4. **Reports** show active loans, overdue amount, PAR30, loans by status and by officer.

## Collector / Operations
![Late clients](img/guide-collector-late.png)
1. **Late clients**: name, phone, days late and the overdue amount. "Download CSV" gives the call list. You see no other client data.
2. **Bank import**: upload the bank file (CSV: `bank_ref,loan_id,amount_kzt,paid_at`). The result says how many rows were posted, how many were repeats, and how many need a manual check. Uploading the same file again is safe.
3. **Unmatched**: rows that could not be matched. Press **AI suggest** to get a card with a verdict, the checks and the steps. The AI only suggests.
4. Press **Apply** to post the payment to the suggested loan, or **Ignore**, or type a loan number and press Post. Apply posts money: do not press it on a production server just to try.

![Unmatched](img/guide-collector-unmatched.png)

## Admin
![Users](img/guide-admin-users.png)
1. **Users**: create, edit, lock and delete users. The role decides the menu.
2. **Products**: create, edit and delete loan products (rate, limits, terms, texts in three languages).
3. **Audit log**: who did what and when. The action names are translated; the raw code is in the tooltip.
4. **Backup**: press "Download JSON backup" for an offline copy. The page shows when the last backup was downloaded and by whom. Restore is a server command (shown on the page).
5. **AI runs**: every run of the AI helper, with the source (rules or model), tokens and time.

![Backup](img/guide-admin-backup.png)

## The chat panel (borrowers and staff)
1. Press the robot button in the top bar, or Ctrl + / . Press Esc or the close button to hide it.
2. Press a hint, or type a question. The answer names where the data came from ("Data from: loan balances").
3. A label shows who wrote the answer: "Written by AI" or "Fixed rules, not AI". A small grey line tells why the AI did not answer (no key, an hourly limit, the service did not answer).
4. A borrower sees only their own loans. The chat reads data and never changes it.
5. The microphone fills the text field (Chrome or Edge); you press Send yourself. Kazakh voice may not work in your browser.
6. The collector has no chat.

## If something looks wrong
- "The server is waking up": the free server sleeps after 15 minutes. Wait up to a minute, the page loads by itself.
- "Your session expired": log in again.
- "You are offline": the page tries again when the connection is back.
