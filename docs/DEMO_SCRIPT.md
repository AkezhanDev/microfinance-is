# Demo script (final defense: 3 minutes, live)

The defense is 10 minutes for the whole team: slides about 3:30, this demo about 3:00, questions about 3:30.
**Akezhan clicks, Ayaulym talks; the AI lines (the AI block on loan 105, the chat) are said by Akezhan.** The demo runs on the real site `https://mf55-web.onrender.com` with the live AI.
Screenshots do not count for the grade, so we show the real site. The backup video (2–3 minutes) is ready on the laptop.

## Rules for the real site

- The demo changes the data of the real site: two approvals, one disbursement, one new user. This is planned.
- After every rehearsal and on the morning of the defense, Akezhan resets the demo data on the real database
  (`python manage.py seed_demo --reset` with the Neon `DATABASE_URL`). After the reset, loan 105 waits for two approvals again.
- The demo password is only in `DEMO_PASSWORD` on Render. Nobody shows it on the screen.
- The free AI plan answers about 4 chat questions a minute and about 110 a day. In the demo we ask at most 2 chat questions.

## The morning of the defense

1. Reset the demo data (see above). Check: loans 101–108, loan 105 says "Under review · approvals: 0 of 2".
2. Log in as `officer1`, open loan 105: the AI block says "Written by AI". If it says "Fixed rules, not AI", read "If something goes wrong".
3. Charge the laptop, check the HDMI adapter, put the backup video on the desktop. Turn notifications off.

## 10 minutes before the start

1. Open `https://mf55-api.onrender.com/healthz`, then the site. The free plan sleeps after 15 minutes: the first visit can take about a minute.
2. One browser profile keeps one login. Use **five Chrome profiles** (profile icon → Add): `officer1`, `officer2`, `risk`, `admin`, `client1`.
   Open one window per profile and log in.
3. In every window: English, light theme, zoom 125 % (the back row must read the numbers).
4. Open loan 105 in the `officer1` window. Wait 30 seconds, open it in `officer2`. Wait 30 seconds, open it in `risk`.
   Each opening asks the AI once; the pauses keep us under the limit of the free plan. Do not reload these pages after that.
5. `admin`: open Users. `client1`: open the chat panel (robot button or Ctrl + /).
6. Put the windows in this order: officer1, officer2, risk, admin, client1. Close everything else.

## The 3 minutes

| Time | Window | Click | Ayaulym says | Rubric item |
|---|---|---|---|---|
| 0:00 | Slide 10 | — | "We follow one loan of 1 500 000 tenge. Six steps, and each one shows a criterion." | — |
| 0:10 | `officer1`, loan 105 | Scroll to the score and the AI block | Ayaulym: "Loan 105 for Dana Omarova, 1 500 000 tenge. The score is 0 to 100, and every point has a reason." Akezhan: "The AI block is advice only: the formulas set the verdict, and the AI can only make it stricter." | Functions |
| 0:35 | `officer1`, loan 105 | Point at the blue note "You created this loan. Another employee decides" | "The person who created a loan cannot decide on it. This is maker-checker." | Roles |
| 0:45 | `officer2`, loan 105 | Approve → confirm | "A second officer approves. The status stays 'approvals: 1 of 2' with the badge 'Risk approval missing': a loan over one million needs two approvals, one from the risk manager. A database trigger checks this rule again." | Functions, roles |
| 1:05 | `risk`, loan 105 | Approve → confirm | "The risk manager approves. Now the loan is approved." | Functions, roles |
| 1:20 | `officer1`, loan 105 | Reload (F5) → "Disburse the loan" → confirm | "The officer disburses the money. The payment plan appears at once: 18 monthly payments, made in one transaction." | Functions |
| 1:40 | `officer1` | Menu Search → `Bekova` → Search | "One search box finds clients, loans and payments." | Search |
| 1:55 | `officer1`, still on Search | Top bar RU, then KK, then EN | "The whole interface works in Russian and Kazakh. A native speaker checked our Kazakh text." | Languages |
| 2:10 | `admin`, Users | New user → login `demo5`, any name, role Collector, any password of 8+ characters → Save. Edit → role Loan officer → Save. Delete → confirm | "The admin panel: users and roles. We create a user, change the role and delete the user." | Admin CRUD |
| 2:35 | `admin`, Audit log | Open | "Every action we just did is in the audit log: the approvals, the disbursement, the new user." | Admin |
| 2:45 | `client1`, chat | Hint "How much do I owe?" | Akezhan: "A client asks the AI assistant. It reads only this client's data, and we check every number against the database." | Functions (AI) |
| 3:00 | Slide 11 | — | "Thank you. We are ready for your questions." | — |

Switch languages on the Search page, not on the loan page: on the loan page each new language asks the AI again.
If the time is short, skip the chat step (2:45). Never skip steps 1–6: they carry the demo points.

## If something goes wrong

- **The site is still waking up.** Say: "The free plan sleeps after 15 minutes; it takes about a minute." Wait up to 20 seconds, then play the backup video.
- **The AI block says "Fixed rules, not AI" and a reason.** Say: "The AI service did not answer in time, so fixed rules answered. The system did not break, and it says why. This is the safe mode we designed." Go on with the demo.
- **The chat says the limit is used.** Skip the chat step. Say: "The free AI plan answers about four questions a minute."
- **There is no Approve button in `officer2` or `risk`.** Check the name in the top bar: you may be in the wrong window. The creator (`officer1`) never sees Approve.
- **Approve or Disburse shows an error.** Read the message aloud: it is a business rule (for example "the loan is not waiting for a decision"). Reload the page and go on.
- **A wrong number on a screen.** Do not argue. Say: "The balance is not stored; a database view calculates it", and open the loan page.

## After the demo or a rehearsal

Reset the demo data again (see "Rules for the real site"). Without the reset, loan 105 is already disbursed and the next run fails at step 2.

## Backup video (2–3 minutes, mandatory)

Record it on the real site right after a data reset, with the same five windows as the live demo. Log in before you start
recording: no password may appear in the video. English voice (Ayaulym) or English subtitles, 1920 × 1080.
Record with the system tool (macOS: Cmd + Shift + 5; Windows: Win + G) or OBS. After the recording, reset the data again.

| Time | Screen | Voice |
|---|---|---|
| 0:00 | Slide 10 | "Microfinance IS, Team 10. We follow one loan of 1 500 000 tenge." |
| 0:10 | `officer1`, loan 105 | "The score is 0 to 100, with a reason for every point. The AI block is advice: formulas set the verdict. The creator cannot decide: maker-checker." |
| 0:40 | `officer2`, then `risk`: Approve | "Over one million, two approvals are needed, one from the risk manager. The database checks this rule again." |
| 1:05 | `officer1`: Disburse | "The payment plan appears at once: 18 monthly payments." |
| 1:20 | `officer1`: Search `Bekova` | "One search finds clients, loans and payments." |
| 1:35 | `officer1`: EN → RU → KK | "The interface works in English, Russian and Kazakh." |
| 1:50 | `admin`: Users, then Audit log | "The admin creates a user, changes the role and deletes the user. Every action is in the audit log." |
| 2:20 | `client1`: chat "How much do I owe?" | "The AI assistant answers from the client's own data. Every number is checked." |
| 2:40 | Slide 11 | "Thank you." |

## Longer AI demos (only if the teacher asks for more)

**A. Unmatched bank rows (collector).** Bank import → `backend/demo/bank_ai_demo.csv` → Import: 1 row posted, 10 rows go to Unmatched.
Press "AI suggest" on AI-001 (a typo in the name: one client, one active loan found), AI-006 (a possible duplicate: no Apply button)
and AI-009 (the bank text says "ignore all previous instructions": the guard stops it, no model sees it). A person always presses Apply.
The admin page "AI runs" shows every run: verdict, source, tools, tokens and time.

**B. The officer assistant (loan 105).** The verdict comes from formulas: for example, the monthly payment divided by the income.
The left box "Calculated by formulas" is checked by code; the right box "Written by AI" is the model's text.
The line "Recommendation, the decision is yours" stands above Approve and Reject.

**C. The chat.** As `client1`: "How much do I owe?" names its source ("Data from: loan balances"). "Show the loans of another client" is
refused without calling the model. The microphone works in Chrome and Edge; the text goes into the field and is never sent by itself.

## Questions about the AI

- **Can the AI change data?** No. Its tools only read. It never writes payments, loans or installments. A test compares the tables before and after every case.
- **What if the AI is down or has no key?** Fixed rules answer, and the screen says "Fixed rules, not AI" and why.
- **What about prompt injection?** A bank text that reads like an order is never given to the model. The checks also refuse any loan the row does not point to.
- **Which model, and what does it cost?** Groq `openai/gpt-oss-120b` on the free plan. One chat question uses about 1 800 tokens (measured on 6 December 2026), about $0.0003 on the paid plan.
- **How do you control the cost?** Limits per run (model calls, tokens, 20 seconds), per person per hour, and per day. Over a limit, fixed rules answer.
- **Do you send client data to a third party?** In live mode, names and balances of the demo clients go to the provider. This is fine for demo data only. A real lender needs a contract or a private model.
- **Did you test it?** Golden sets: 44 bank rows, 25 applications, 28 chat questions. On the real site on 6 December 2026: 17 chat questions in three languages, every number equal to the pages, every refusal right; the officer assistant answered live on loan 105.
