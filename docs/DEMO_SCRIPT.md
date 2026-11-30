# Demo script: the AI agent (5 minutes)

Who shows it: one person talks, one person clicks. Use a **local** stack with the demo data (`docker compose up`, then
`docker compose exec backend python manage.py seed_demo --reset`). Log in as `collector` (password `Demo12345!`).

**Rule: never press Apply or Post on production.** On the live site you may open pages and press "AI suggest", but you must not post any payment.
Apply and Post change real data. Do them only on your local stack.

## Before you start (1 minute, not part of the 5)

1. Bank import -> choose `backend/demo/bank_ai_demo.csv` -> Import. Expected: 1 posted, 10 sent to Unmatched.
2. Open Unmatched. Say: "These are bank rows the system could not match. A person fixes them one by one."

## The 5 minutes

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
- **Did you test it?** 34 golden rows with the answer the business rules expect, plus unit, Vitest and Playwright tests. Live results with a real model were **not** checked yet (see `docs/TEST_REPORT.md`).


# Three more demos (Prompt 9)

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
