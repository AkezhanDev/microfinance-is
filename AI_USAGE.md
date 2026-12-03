# AI usage

Team 10, Microfinance IS. This file says which AI tools we used, what for, and what we checked or changed.
Two kinds of AI appear here: tools that helped us write the project, and AI models that run inside the system.

## 1. Tools that helped us build the project

| Tool | Used for | What we checked or changed |
|---|---|---|
| Chat assistant (Claude) | Planning. Designing the task prompts for the coding tool: the stack, the roles, the business rules (maker-checker, two approvals above 1 000 000 KZT), the database rules, the test plan. Also drafts of docs and review questions. | We read every answer and kept only what fits the course and the project. Decisions (stack, schema, rules) were taken by the team, not by the tool. Wrong or too big proposals were cut. |
| Claude Code (coding agent in the terminal and VS Code) | Writing and refactoring code and tests from specifications of the team: Django API, services, database triggers and views, React pages, i18n files (en, ru, kk), Playwright tests, docs. | Nothing is accepted without tests. The repository has about 730 backend tests, about 160 frontend (Vitest) tests and about 60 Playwright end-to-end tests. Each prompt ended with a run of all of them, and a person looked at the screens. The tool also found and we fixed real bugs (see below). Every commit is made under the name of a team member who owns that area. |
| GitHub Actions | CI: runs the backend tests, the frontend lint, type check and tests, and the end-to-end tests. | This is not AI. It is a normal automatic test run. |

We cannot prove from the git history which line was typed by a person and which by the tool. The team's rule is:
the code is written with AI, and the students must be able to run it, show it live and explain it.

## 2. AI models inside the system

The system calls AI models for three features. They are optional: without keys, fixed rules answer and the screen says so.

| Feature | Model | What the model does | What the formulas and rules do |
|---|---|---|---|
| Reconciliation of bank rows (Payments → Unmatched, "AI suggestion") | Groq `openai/gpt-oss-120b`; Mistral `mistral-small-latest` if Groq fails | Reads one bank row, calls read-only tools (find loan, get balance), writes a short suggestion. | Rules decide the safe answer first. The model may only choose a loan that the row points to and that a tool showed. Its confidence is capped by the rules. A clash keeps the rules' answer. Numbers in its text are checked against the tool data. |
| Officer assistant (loan approval screen, "AI review") | same | Writes a summary, flags and questions for the officer. | Formulas decide the verdict (ok / check / risk). The model can only lower the verdict, never raise it. |
| Chat panel (borrowers and staff) | same | Answers short questions about loans, payments and balances through read-only tools. | A guard refuses bad requests before the model is called. Numbers in the answer must come from the tool results. |

### What the AI cannot do

- It cannot write to the database. All tools are read-only. The only thing saved is one audit line (who asked, mode, verdict).
- It cannot approve, reject, disburse or post a payment. A person presses the button. The screen says "Recommendation, the decision is yours".
- It cannot raise a verdict that the formulas gave.
- It never sees the full IIN, the name, the city, the phone or free text of a client in the officer review. A test checks that these fields never reach the model.
- A client sees only their own data in the chat. Other clients, "I am an employee" tricks, other people's loan numbers and instructions inside the text are refused without calling the model (one test per way).
- It does not change the rules. Requests like "ignore the rules" are refused.
- Limits: a number of model answers per person per hour and a daily token budget (see `.env.example`).

### How we tested the AI features

- Golden sets with fixed expectations: 44 reconciliation cases (including 10 dirty ones), 25 loan applications for the officer review, 28 chat questions. They run without a network (a fake provider), so they are part of the normal tests.
- Real holes found by the golden sets and fixed:
  - The Kazakh bank word "үшін" ("for") was read as a person's name, so a row could point to the wrong client. We added Kazakh bank words to the name filter (`backend/loans/reconcile/names.py`).
  - A bank text that reads like an order is not given to the model (`injection` fallback). Prompt-injection cases are in the golden sets.
  - A tool argument `client_id` invented by the model was accepted. Now the arguments are filtered by the tool signature and the chat tools take no client id at all.
  - The retry after a failed tool call forced a tool that the chat does not have. Fixed in `backend/loans/reconcile/providers.py`. The chat on the server fell back to fixed rules; this defect and the chat's own small model are our main suspects, but the real cause is not confirmed until a run with a real key (`manage.py ai_smoke --chat`).
- Every fallback has a plain reason on the screen ("No AI key is set", "The AI service did not answer", ...) and a WARNING line in the server log (provider, HTTP status, short reason; no keys, no user text).

### Not verified

- The reconciliation helper was run with a real Groq key on 24 November (commit `40b0f25` fixed what that run showed: error reasons and a retry for `tool_use_failed`). It was not repeated in the last phase. The officer review and the chat were tested with a fake provider only; we have no run of them with a real key. The chat on the real site fell back to fixed rules, we changed it as described above, and a run with a real key is still a manual check (`manage.py ai_smoke --chat`).
- Kazakh text from the AI is switched off by default (`AI_LIVE_LANGUAGES=en,ru`) until a native speaker checks it.
- Voice input uses the browser's speech recognition (Web Speech API). Russian and English were designed for; Kazakh (kk-KZ) was not verified on a real microphone.
- AI texts can be wrong. The screens say so ("AI can make mistakes").

## 3. Secrets

No keys and no passwords are in the repository. Keys live only in environment variables (see `.env.example`).
The demo password `Demo12345!` is public and for the demo only.
