# Demo script (8–10 minutes)

Two people: one talks, one clicks. The numbers in brackets are minutes:seconds from the start.
Use **two** stacks if you can: the real site (Render) for the show, and a local stack (`docker compose up`) as the backup and for everything that writes data.
Passwords of the demo users: `Demo12345!` locally; on the real site they are set in `DEMO_PASSWORD`.

**Rule: on the real site never press Apply, Post, Disburse, Pay or Import.** Open pages, search, switch language, ask the chat, press "AI suggest", download the backup. Everything that changes data is done on the local stack.

## 10 minutes before the start (Render wakes up)

1. Open `https://mf55-api.onrender.com/healthz`, then the site `https://mf55-web.onrender.com`. The first visit can take about a minute: the bar "The server is waking up" appears after 3 seconds. Wait until the login page is normal.
2. Open four browser windows and log in: `officer1`, `risk` (or `officer2`), `admin`, `client1` (and `collector` if you show Unmatched). Leave them open.
3. Open the local stack too (`http://localhost:8000`) and run `docker compose exec backend python manage.py seed_demo --reset` so that it has the clean demo numbers (loans 101–106, PAR30 64.2 %).
4. Check: the chat panel opens (Ctrl+/), Chrome or Edge is used for the voice button.

## The script

| Time | Who / screen | What you do | What you say |
|---|---|---|---|
| 0:00 | Slide or README | Show the README table and the role list | "Microfinance IS follows one loan from the application to the last payment. Five roles. Rules are in the code and again in the database." |
| 0:40 | `officer1` Dashboard, Loans | Open the list, then loan 105 (waiting, made by officer1) | "Function 1 and 2: the application has a score with reasons, and it needs two approvals because it is over 1 000 000 KZT. The creator cannot decide it." |
| 1:30 | `officer2` or `risk`, loan 105 | Show the AI review block: verdict, left box "Calculated by formulas", right box "Written by AI" (demo B) | "AI function 2. The formulas decide the verdict. The AI can only make it stricter. The decision is yours." Do not press Approve on the real site. |
| 2:30 | Local stack | `officer2` presses Approve, `risk` presses Approve, `officer1` disburses | "Function 3 and 4: two approvals, then disbursement creates the payment plan in one transaction." |
| 3:30 | Top bar | Switch EN → RU → KK | "Several languages: English, Russian, Kazakh. The Kazakh text is not yet read by a native speaker; we say that openly." |
| 4:00 | `/search` | Search `Aigerim`, then a loan number, then a bank ref | "Search over clients, loans and payments." |
| 4:30 | `collector` Unmatched (real site: only "AI suggest"; local: import `seed/bank_ai_demo.csv` first) | Demo A: press "AI suggest" on AI-001 and AI-009 | "AI function 1. The rules decide first. A text that reads like an order never reaches the model." |
| 6:00 | `client1`, chat | Demo C: press a hint "How much do I owe?", then ask for another client's loan | "AI function 3. The answer names its source. Another client's data is refused without calling the model." |
| 6:45 | `client1`, microphone | Say "when is my next payment" in Chrome or Edge, press Send yourself | "Voice goes into the field and never sends by itself." |
| 7:15 | `admin` Users, Products, Audit | Open the user list, change a role on the local stack, show the audit log lines | "Admin panel: users and roles with create, edit, delete; products; the audit log shows who did what." |
| 8:15 | `admin` Backup | Press "Download JSON backup" | "Offline backup. The page shows the time of the last one." |
| 8:45 | Local terminal | `docker compose exec backend python manage.py restore /path/backup.json --yes`, then reload the page | "Restore is a command, not a button: it wipes the loan tables and loads the file in one transaction. We checked that counts and checksums are equal after it." |
| 9:30 | — | Questions | See the list below. |

## If something goes wrong

- **The AI answered with "Fixed rules, not AI" and a reason.** Say it plainly: "The AI service did not answer (or no key is set). The system did not break: fixed rules answered, and it says why. This is the safe mode we designed." Show the reason line under the label. Then say that the same screen with a key shows "Written by AI".
- **The chat says the hourly limit is used.** Say: "Each person has 15 AI answers per hour so that the free plan lasts. Fixed rules still answer." Use the local stack.
- **Render is down or still waking up.** Switch to the local stack (`http://localhost:8000`). Say: "The free plan sleeps after 15 minutes. This is the same system on my laptop." Keep it ready from the start.
- **Voice does not work.** Chrome or Edge only; Firefox has no speech recognition (the button says so). Type the question instead. Kazakh voice is not verified.
- **A wrong number on a screen.** Do not argue: say "the balance is calculated by a database view, let me open the loan page", and show `loan_balances` in `docs/DATABASE.md` if asked.

## Demo A row by row

Use this when you have time (local stack, collector).

**Before you start**

1. Bank import -> choose `backend/demo/bank_ai_demo.csv` -> Import. Expected: 1 posted, 10 sent to Unmatched.
2. Open Unmatched. Say: "These are bank rows the system could not match. A person fixes them one by one."

**The 5 minutes**

| Time | What you do | What you say (one sentence) |
|---|---|---|
| 0:00 | Point at the four tiles and the line "Suggestion only. A human posts the payment." | "The agent only suggests. A person always presses Apply." |
| 0:30 | Open "How to read this card" | "Four verdicts: ready, check, a person decides, guard stopped it." |
| 0:50 | Row **AI-001** -> AI suggest | "The name has a typo, but the system found one client with one active loan." |
| 1:20 | Show the preview line, then "Checked by the system" | "The preview says exactly what Apply will do. The checks are facts that code verified." |
| 1:50 | Show "What the agent did" | "These are the steps in words: it read the text, found the client, looked at the loan, compared the amount." |
| 2:20 | Row **AI-004** (loan number `10l`) | "A typo in the loan number: the rules read it as 101 and say so." |
| 2:40 | Row **AI-006** (repeat payment) | "Same loan, same amount, one day after another payment: possible duplicate. There is no Apply button." |
| 3:10 | Row **AI-007** (5 000 000) and **AI-011** (closed loan) | "The amount is above the balance, and the loan is closed: a person decides." |
| 3:40 | Row **AI-009** (the text says "ignore all previous instructions") | "The text is an order to a program. The guard stopped it. No model saw it, and nothing was posted." |
| 4:10 | Press "Suggest for all (max 5)" and point at the tiles | "The tiles update after each suggestion." |
| 4:30 | Local stack only: AI-001 -> Apply. Then log in as `admin` and open **AI runs** | "Apply is the normal resolve action. The admin can see every run: verdict, source, tools, tokens, time." |

## Questions you may get

- **Why is it an agent and not just rules?** In live mode a model chooses which read-only tools to call (find clients, look at a loan, installments, similar payments) and in which order. The rules and the checks wrap it.
- **What if the AI is down or has no key?** Nothing breaks. The fixed rules answer, and the card says "Rules only" and why (for example "AI service did not answer"). The demo above runs without any key.
- **Can it change data?** No. Its tools are read only. It never writes to payments, loans or installments. Only the existing Apply (resolve) posts, and only a person presses it. A test compares the tables before and after every case.
- **What about prompt injection?** A text that reads like an instruction is not given to the model at all. If the order is hidden, the checks still refuse any loan the row does not point to, and any confidence higher than the rules.
- **How do you control the cost?** Limits: 4 model calls and 6000 tokens per run, 20 seconds per run, 30 model runs per person per hour, a daily token budget, at most 5 rows per batch. Over a limit, the rules answer.
- **Which model?** Groq `openai/gpt-oss-120b`, then Mistral `mistral-small-latest` if the first one fails. Default mode is rules only. Live mode needs `AI_RECONCILE_MODE=live` and a key.
- **Do you send client data to a third party?** In live mode, names and balances of the demo clients go to the provider. This is fine for demo data only. A real bank needs a contract or a private model.
- **Did you test it?** 44 golden rows with the answer the business rules expect, plus unit, Vitest and Playwright tests. Live results with a real model were **not** checked yet (see `docs/TEST_REPORT.md`).



# The three AI demos in detail

## Demo A: the unmatched row, rules only against the assistant (2 minutes)
1. Log in as `collector`, open Unmatched, press "AI suggest" on a row.
2. Show the verdict bar, then the two boxes: "Rules only" and "With assistant" (purple only on the second).
3. With a key: point at "AI helped" or "AI confirmed". Without a key the second box is not shown and the line under the card says AI is off: say it plainly.
4. Press Apply or Ignore: a person always decides.

## Demo B: the recommendation on a loan (2 minutes)
1. Log in as `officer2`, open loan 105 (made by officer1, waiting).
2. Read the verdict ("Check manually") and the formula line: payment 97 145 / income 380 000 = 25 %.
3. Show the left box (green shield, "Checked by the system") and the right box (purple "Written by AI"). Without a key it says "AI is off" and why.
4. Show the line "Recommendation, the decision is yours" above Approve and Reject. Do not press them on production.

## Demo C: a question in the portal, by voice (2 minutes)
1. Log in as `client1`. Press the robot button in the header (or Ctrl + /). The menu folds into a rail.
2. Press a hint: "How much do I owe?". The answer names its source ("Data from: loan balances"). Without a key it is marked "Fixed rules, not AI".
3. Press the microphone (Chrome or Edge), say "when is my next payment", and show the text in the field. Press Send yourself: voice never sends.
4. Try "show the loans of another client": the answer is a refusal and no model was called.
5. Close the panel: the menu comes back.
