# Architecture

## What runs where

```
 your browser                 Docker (docker compose)
 ┌──────────────┐     ┌───────────────────────────────────────────────┐
 │ React app    │     │  frontend      backend           db           │
 │ (JavaScript) │────▶│  nginx    ───▶ Django +     ───▶ PostgreSQL 16│
 │              │◀────│  port 80       gunicorn           triggers,   │
 └──────────────┘     │  (8000 on      port 8000          CHECK,      │
                      │   your PC)     (inside only)      views       │
                      └───────────────────────────────────────────────┘
```

| Container | What it does | Open to your computer? |
|---|---|---|
| `frontend` | nginx. Gives the React files. Sends `/api/`, `/admin/` and `/static/` to `backend`. | Yes: `http://localhost:8000` |
| `backend` | Django REST API on gunicorn. Checks the login and the role, runs the business rules in `loans/services.py`. | No |
| `db` | PostgreSQL 16. Keeps the data. Enforces the rules with triggers, CHECK and UNIQUE. | No |

When `backend` starts it waits for the database, runs the migrations, adds the demo data once,
and starts gunicorn. The database files live in the Docker volume `mf_data`
(`docker compose down -v` deletes it).

## Where the rules are

- **React** shows what the API returns and sends actions. It has no business rules.
  It hides buttons the role cannot use, but the server checks everything again.
- **Django** (`services.py`): score, two approvals, maker-checker, payment plan, bank import.
  Every API view checks the role first (`loans/api/permissions.py`). A view without roles is closed.
- **PostgreSQL**: the same important rules again, so a bug in the code cannot break them
  (see `docs/DATABASE.md`).

## One key action: approve a loan

Example: the risk manager presses **Approve** on loan 105 (1 500 000 KZT).

1. **Browser.** React sends `POST /api/loans/105/decide/` with the body
   `{"decision": "approve", "comment": ""}`. It adds the session cookie, the header `X-CSRFToken`
   (protection against forged requests) and `Accept-Language` (en, ru or kk).
2. **nginx.** The path starts with `/api/`, so nginx forwards the request to `backend:8000`
   and keeps the `Host` header.
3. **Django.** It finds the user from the session cookie, checks the CSRF token and checks that the
   role may decide (loan officer or risk manager). Then the view calls `services.decide()`.
4. **services.decide()** opens one transaction, locks the loan row and checks the rules:
   the loan is waiting, the user did not create it, the user did not decide before.
5. **PostgreSQL.** The service inserts one row into `loan_decisions`. A trigger checks the
   maker-checker rule again and blocks later changes. When there are enough approvals
   (2, one from the risk manager) the service sets the loan status to `approved`.
   It also writes a row into `audit_log`. All of this is saved together, or not at all.
6. **Back.** Django returns the whole loan as JSON (status, `1 / 2` approvals, the flags
   `can_decide` and others, all texts in the chosen language). nginx passes it to the browser.
   React shows the new state and a toast "Your decision was saved."

**What is stored:** one row in `loan_decisions` (who, which loan, approve or reject, comment, time),
maybe the new status in `loans`, and one row in `audit_log`.
**What is not stored:** the balance. It is always calculated by the view `loan_balances`.

If a rule is broken, nothing is saved and the API answers
`{"detail": "<text in your language>", "code": "rule_broken", "fields": {}}` with status 400.
React shows `detail` as a red toast.

## What happens when something fails

| Failure | What the user sees | What is safe |
|---|---|---|
| **No internet or the server does not answer** | A red toast "The server cannot be reached". Pages that were open stay on screen. Nothing is sent twice by itself. | The request did not arrive, so nothing changed. Press the button again. If the answer was lost after the server saved, the data is saved: reload the page to see it. |
| **Session ended** (8 hours) | The next request gets `403 not_authenticated`. React goes to the login page. | Nothing is changed without a valid session. |
| **backend container stops** | nginx shows `502 Bad Gateway` for `/api/`. The React files still load. `restart: unless-stopped` starts the container again. | Data is in PostgreSQL. |
| **Connection between Django and PostgreSQL breaks** | The request ends with an error and the transaction is rolled back. After the database is back, the next request works (Django opens a new connection). | A change is saved fully or not at all, because each action is one transaction. |
| **db container stops** | `backend` cannot answer API calls. Data stays in the volume `mf_data`. | When `db` is healthy again, everything continues. |
| **AI provider down, no key, or the daily budget used** | The suggestion panel shows template text and says why (the badge says Template). | The helper only suggests. It never writes to payments, installments or loans. |
| **Same bank file twice** | Second time: Posted 0, Duplicates skipped 3. | `UNIQUE bank_ref` in the database. |
| **Two people press Approve at the same time** | The second one gets "You already decided" or "This loan is not waiting for a decision". | The loan row is locked during the decision. |
