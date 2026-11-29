# Microfinance IS

Team 55 · INFT3107 "Basics of Information Systems" · KBTU

A web system for a microfinance company. It follows one loan from the application to the last
payment: score, approval, disbursement, payment plan, bank import, late payments,
restructuring, early loan closing, reports and backup.

## Screenshots

| | English | Русский | Қазақша |
|---|---|---|---|
| Dashboard | ![](docs/screens/dashboard-en.png) | ![](docs/screens/dashboard-ru.png) | ![](docs/screens/dashboard-kk.png) |
| Loan | ![](docs/screens/loan-en.png) | ![](docs/screens/loan-ru.png) | ![](docs/screens/loan-kk.png) |
| Unmatched | ![](docs/screens/unmatched-en.png) | ![](docs/screens/unmatched-ru.png) | ![](docs/screens/unmatched-kk.png) |
| Reports | ![](docs/screens/reports-en.png) | ![](docs/screens/reports-ru.png) | ![](docs/screens/reports-kk.png) |

New in the AI week: an AI suggestion for an unmatched row (left), the client page with the two charts (middle), and the card a client sees while an approved loan waits for disbursement (right).

| AI suggestion | Charts | Waiting for disbursement |
|---|---|---|
| ![](docs/screens/unmatched-ai-en.png) | ![](docs/screens/client-loan-charts-en.png) | ![](docs/screens/client-loan-waiting-en.png) |

## Architecture

```
browser (React)  ->  nginx  ->  Django REST API (gunicorn)  ->  PostgreSQL
                      |             |                              |
                 React files    services.py                   triggers, CHECK,
                 /api, /admin   (business rules)              UNIQUE, views
```

Three containers: `frontend` (nginx + the React build), `backend` (Django + gunicorn), `db` (PostgreSQL 16).
Only nginx is open to your computer (port 8000). More: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Stack

- **Frontend:** React + TypeScript (Vite), React Router, TanStack Query, Tailwind CSS, react-i18next
- **Backend:** Django 5.2 + Django REST Framework, Swagger at `/api/docs/`, gunicorn + WhiteNoise
- **Database:** PostgreSQL 16 (rules, triggers and views live inside the database)
- **Languages:** English, Russian, Kazakh (switch in the top bar)
- **Run:** Docker Compose
- **Code:** written with AI tools. The team shows it, runs it and explains it.

The first version (Django pages only) is saved as the git tag `v1-django-templates`.

## Quick start

You need Docker Desktop (or Docker Engine with Compose). In the repo folder:

```bash
docker compose up --build
```

The first start takes a few minutes. It builds the React app, creates the database, the tables, the
rules and the demo data by itself. Then open **http://localhost:8000** and log in as
`officer1` / `Demo12345!`. API documentation: http://localhost:8000/api/docs/

Port 8000 busy? Use another one: `WEB_PORT=8001 docker compose up --build`
(Windows PowerShell: `$env:WEB_PORT=8001; docker compose up --build`).

### Demo logins

All passwords are `Demo12345!` (demo only, never use it for real).

| Login       | Role                   | What this role does                                      |
|-------------|------------------------|----------------------------------------------------------|
| `officer1`  | Loan officer           | creates clients and loan applications, disburses loans   |
| `officer2`  | Loan officer           | second officer: approves loans made by officer1          |
| `risk`      | Risk manager           | approves big loans and restructuring, sees reports       |
| `collector` | Collector / Operations | bank import, unmatched payments, late-clients list       |
| `admin`     | Admin                  | users, products and clients (CRUD), backup, audit log    |
| `client1`   | Client                 | Aigerim: sees only her own loans, pays and closes them in the demo bank |
| `client2`   | Client                 | Madina: two closed loans without delay = trust level 2   |

## Team

| Name | ID | Area |
|---|---|---|
| Amanzhol Akezhan | 24B031642 | Architecture & Security |
| Abdirakhman Asset | 24B032175 | Systems Analysis & Requirements |
| Nurzhan Abdik | 24B032170 | Data & Database |
| Nassipkali Ayaulym | 24B031965 | Testing, Analytics & Integration |
| Shirinbek Shugyla | 24B032116 | Application & Development |

## Client portal and demo bank

A client (`client1`, `client2`) sees a dashboard with one card per loan. A whole card is a link to the loan page.
The card shows the status, the amount, the balance, a progress bar (how much is paid), the next payment and,
if needed, a red "Overdue" notice with the amount.

On the loan page of an active loan the client can:

- **Pay the next payment.** The amount is what is overdue plus the next installment.
- **Close the loan early.** The page shows the payoff quote (due now, future principal, fee, interest saved, total).

Both buttons open the **Demo bank** screen (marked DEMO). The client presses **Confirm payment**, then sees the result
and a link back to the loan. **No real money moves.** The demo bank only plays the bank for the demo.
In real life the bank file (or a callback from the bank) with the same `bank_ref` would be posted by the bank import.
Technical points:

- A request is saved in the table `payment_intents` (valid 30 minutes, code `MB-` + 12 characters).
- Confirm checks the amount again. If it changed, or the request is too old, nothing is paid and the page says why.
- The payment is a normal row in `payments` with `bank_ref` = the code. The code is unique, so a double click or a second confirm cannot pay twice.
- The officer keeps the old way to close a loan early: type the real bank reference by hand.
- Switch the demo bank off with `MOCK_BANK_ENABLED=0`. The endpoints then answer 404 and the buttons are hidden.

The rules for early repayment are in `docs/REQUIREMENTS_EARLY_REPAYMENT.md`.

## Trust ladder

The idea of Team 55: a client who closes loans **without being late** climbs a ladder and gets a bigger advisory limit
and a lower rate. In one sentence: *every loan that was closed with no late installment lifts you one level (up to 4).*

| Level | Name | Advisory limit | Rate discount |
|---|---|---|---|
| 0 | Newcomer | 300 000 KZT | 0 points |
| 1 | Reliable | 600 000 KZT | 1 point |
| 2 | Trusted | 1 000 000 KZT | 2 points |
| 3 | Premium | 2 000 000 KZT | 3 points |
| 4 | Gold | 3 000 000 KZT | 4 points |

- The limit is **advice**. The New loan page shows it and a warning when the amount is higher. It never blocks a loan.
- The discount is taken off the product rate when the loan is created (never below 1%). The score note says so.
- An overdue payment right now **pauses** the benefits until it is paid. The level stays visible.
- The client has the page **Trust ladder**: the steps, why this level, and a what-if control ("if I close 2 more loans on time").
  Staff see the same card on the client page.
- The database remembers late installments in `installments.was_late`. A trigger never lets it go back to false.

## Passwords and account

The policy: at least 10 characters, not a common password, not only digits, not like the login,
and at least one letter and one digit. It is used when a user changes the own password and when an admin creates or edits a user.
The page **My account** (click the name in the top bar, or the round button with the initials on a phone) has a change-password form
with a live checklist. The server makes the final check. A wrong current password counts like a wrong login
(after 5 the account is blocked for 5 minutes). The demo users are made without the policy; if `DEMO_PASSWORD` is weaker, the seed only prints a warning.

## Themes

Light, Dark and System (the default, it follows the device live). Choose it in the top bar or on My account.
The choice is saved in the browser (`mf_theme`). Django admin and Swagger keep their own look.

## AI suggestions for unmatched bank rows

Bank rows that cannot be posted go to **Unmatched**. The collector (and the admin) can press **AI suggest** on a row,
or **Suggest for all (max 5)**. The helper reads the optional bank text (the CSV column `description`), looks at clients,
loans and installments with read-only tools, and **suggests** a loan. A person presses **Apply**
(the normal "resolve") or **Ignore**. The helper never posts money.

Each suggestion is one card. It shows a verdict (**Ready to post**, **Check before posting**, **A person decides**, **Guard stopped it**),
one sentence, a preview of what Apply will do, the facts that code checked, and the steps the agent took in words.
The admin page **AI runs** lists every run.

- Default mode is **rules only**: fixed texts in English, Russian and Kazakh, made by plain code. No keys, no network.
- Mode `live` lets a model (Groq, then Mistral) help. Set `AI_RECONCILE_MODE=live` and the keys in the Render panel.
- The rules decide first. The model can lower the confidence, never raise it, and can only pick a loan the row points to.
- A hidden order in the bank text ("ignore all previous instructions ...") is never given to the model and never posts anything.
- Try it: import `backend/demo/bank_ai_demo.csv` (11 rows) as the collector, then open Unmatched.
- Check it: `docker compose exec backend python manage.py reconcile_eval` runs 34 test rows and prints expected / got / pass.

Everything is explained in `docs/AI_RECONCILIATION.md` (flow, rules, tools, checks, limits, the table of demo rows, how to read the card).
The test results are in `docs/TEST_REPORT.md`. The 5-minute demo is in `docs/DEMO_SCRIPT.md`.
In live mode, client names and balances of the demo data go to the provider. This is for demo data only.

## Project structure

```
backend/                 Django project
  config/                settings, urls
  loans/models.py        12 tables + 1 view model
  loans/services.py      business logic: score, approval, disburse, payments, import, restructuring, early closing
  loans/trust.py         trust ladder (levels, limit, discount)
  loans/mock_bank.py     demo bank: payment requests, confirm, cancel
  loans/reconcile/       AI suggestions for unmatched bank rows: rules, tools, agent, checks, providers
  loans/api/             REST API: one file per area, role checks, error shape
  loans/migrations/      0001 tables, 0002 triggers and views, 0003-0007 products, was_late, payment_intents, AI runs
  loans/tests/           service, database and API tests (with the role matrix)
  sql/, demo/, locale/   database roles, CSV demo files, RU and KK texts
  Dockerfile, docker/    image (gunicorn) and start script
  render-build.sh        build step for Render (see "Deploy on Render and Neon")
frontend/                React app
  src/api/               fetch client and typed hooks
  src/auth/, src/i18n/   login state, EN / RU / KK texts
  src/components/        Button, Input, Table, Badge, Card, Toast, Modal ...
  src/pages/             one file per page
  nginx.conf, Dockerfile build the app and serve it
e2e/                     Playwright tests (TypeScript)
docs/                    DATABASE.md, ARCHITECTURE.md, erd.png, REQUIREMENTS_EARLY_REPAYMENT.md, AI_RECONCILIATION.md, TEST_CASES.md, screens/
docker-compose.yml       db + backend + frontend
render.yaml              Render Blueprint: API service + React static site (free hosting)
.github/workflows/       CI: backend tests, frontend checks, end-to-end
```

## Useful commands

Run them from the repo root while `docker compose up` is running.

```bash
docker compose exec backend python manage.py test                   # backend tests
docker compose exec backend python manage.py seed_demo --reset      # put demo data back to the start
docker compose exec backend python manage.py db_roles               # create and check database roles
docker compose exec backend python manage.py db_roles --check       # only check the roles
docker compose exec backend python manage.py mark_late              # nightly job: mark late installments
docker compose exec -e GROQ_API_KEY backend python manage.py ai_smoke   # one real AI run on a demo row (the key comes from your shell and is not stored)
docker compose exec backend python manage.py backup                 # JSON (+ SQL) into backend/backups/
docker compose exec backend python manage.py restore backups/FILE.json
docker compose down -v                                              # stop and delete everything
```

### Tests

```bash
docker compose exec backend python manage.py test     # 670 backend tests (services, database rules, API, roles, languages, deploy settings, trust ladder, demo bank, passwords, loan states, AI suggestions)
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build   # 134 frontend tests
cd e2e && npm ci && npx playwright install chromium && npx playwright test   # 55 end-to-end tests (18 files: roles, loans, import, early repayment, themes, mobile width, account, approval to payment, AI suggestions and the agent card, charts, slow server and session ended)
```

The e2e tests need the site running on http://localhost:8000. They reset the demo data first.
The golden set of the AI agent runs inside the backend tests (`python manage.py reconcile_eval` prints its table).

### Guides and reports
- `docs/USER_GUIDE.md`: the main tasks of each role, with screenshots.
- `docs/UI_GLOSSARY.md`: one word for one thing in English, Russian and Kazakh.
- `docs/QA_FINDINGS.md`: what the walk-through of every role and page found, before and after.
- `docs/TEST_REPORT.md`, `docs/KNOWN_ISSUES.md`, `docs/DEFENSE_CHECKLIST.md`.

### Develop the frontend

Start the site with `docker compose up`, then in `frontend/` run `npm install` and `npm run dev`.
Vite runs on http://localhost:5173 and sends `/api` and `/admin` to the running site on port 8000
(change it with `BACKEND_URL`).

### Bank import file (CSV)

Examples are in `backend/demo/`. The column `description` (the text of the bank) is optional. A file has at most 500 rows
and 2 MB. A bad row never stops the file: it goes to the Unmatched list. An amount like `45,000` means 45 000.

```
bank_ref,loan_id,amount_kzt,paid_at,description
KASPI-0101,101,90000,2026-10-01,Aigerim Bekova monthly payment
HALYK-0102,102,45 000 tg,2026-10-02,
```

## Deploy on Render and Neon (free)

This puts the site on the internet for 60 days (until the final defense). It is free and needs no credit card.
It does not change `docker compose up`, which works as before.

```
browser -> Render static site (React) -- rewrites /api /admin /static --> Render web service (Django) -> Neon (PostgreSQL)
```

The browser talks to one address only (the static site), so there is no CORS. The files are `render.yaml`
(the Blueprint) and `backend/render-build.sh` (the build step).

### Steps

1. **Neon.** Create a project in the region Frankfurt. Open "Connect", switch "Connection pooling" **off** and
   copy the connection string. It is the DIRECT string: the host has no `-pooler` in it, and the end is
   `?sslmode=require`. Do not use Render Postgres (it is deleted after 30 days).
2. **Render.** Click New, then Blueprint. Choose this GitHub repository. Render reads `render.yaml` and makes two
   services: `mf55-api` and `mf55-web`.
3. **Fill the values** that Render asks for (`mf55-api`). With the default names they are:

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | the Neon string from step 1 |
   | `ALLOWED_HOSTS` | `mf55-api.onrender.com,mf55-web.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://mf55-web.onrender.com` |
   | `KEEPALIVE_URL` | `https://mf55-api.onrender.com/healthz` |
   | `DEMO_PASSWORD` | a password you choose for the demo users (not the one in this README) |

   If Render adds a suffix to a service name (for example `mf55-api-x1y2.onrender.com`), use the real host names
   here, and also change the three rewrite destinations in `render.yaml` (top of the file explains it).
4. **First start.** The API build takes a few minutes: it installs packages, collects static files, builds the
   tables, the database roles and the demo data. Then open `https://mf55-web.onrender.com` and log in as
   `officer1` with your `DEMO_PASSWORD`. The demo password hint is hidden on this site.
5. **Logs.** Render dashboard, choose a service, open "Logs". The build steps are in the deploy log. At run time
   you see the gunicorn access lines, the keep-alive pings (`loans.keepalive`) and every blocked login
   (`loans.security`, with the IP and the `X-Forwarded-For` header, never the username).

Changing `DEMO_PASSWORD` later does not change users that already exist. Change a password on the Users page
(admin role) or in `/admin/`.

### Environment values

| Name | Service | Meaning |
|---|---|---|
| `PYTHON_VERSION` | api | Python version (set in `render.yaml`) |
| `DEBUG` | api | `0` on a public server |
| `SECRET_KEY` | api | made by Render (`generateValue`) |
| `SECURE_COOKIES` | api | `1`: cookies only over HTTPS |
| `BEHIND_HTTPS_PROXY` | api | `1`: trust `X-Forwarded-Proto` from the Render proxy |
| `TRUSTED_PROXY_HOPS` | api | how many proxies we trust to find the client IP (start with `1`) |
| `MOCK_BANK_ENABLED` | api | `1`: clients can pay in the demo bank, `0`: off (the API answers 404). Default `1` |
| `DATABASE_URL` | api | Neon DIRECT string (keep it secret) |
| `ALLOWED_HOSTS` | api | the API host and the static-site host |
| `CSRF_TRUSTED_ORIGINS` | api | `https://` and the static-site host |
| `KEEPALIVE_URL` | api | the public `/healthz` address of the API |
| `KEEPALIVE_INTERVAL` | api | seconds between pings, default `600` (optional) |
| `DEMO_PASSWORD` | api | password of the demo users |
| `LOGIN_IP_LIMIT` | api | wrong logins per IP in 5 minutes, default `20`, `0` = off (optional) |
| `SECURE_HSTS_SECONDS` | api | HSTS, default `0` = off (optional) |
| `AI_RECONCILE_MODE` | api | `stub` (default): templates only. `live`: a model may help with unmatched rows |
| `GROQ_API_KEY`, `MISTRAL_API_KEY` | api | keys for `live` mode. Type them in the Render panel, never in git |
| `AI_LIVE_LANGUAGES`, `AI_DAILY_TOKEN_BUDGET` | api | languages where the model may write (default `en,ru`), tokens per day (default `150000`) |
| `AI_MODEL_GROQ`, `AI_MODEL_MISTRAL`, `AI_RUN_TOKEN_CAP`, `AI_MAX_STEPS`, `AI_TIMEOUT_SECONDS`, `AI_BATCH_SECONDS`, `AI_MAX_OUTPUT_TOKENS` | api | model names, limits of one run (optional, see `docs/AI_RECONCILIATION.md`) |
| `NODE_VERSION` | web | Node version for the React build |
| `VITE_HIDE_DEMO_HINT` | web | `1`: hide the demo password on the login page |

If the `loans.security` log shows the same internal address for every person, `TRUSTED_PROXY_HOPS` is too low:
raise it by one. If a person can get around the IP limit by changing the header, it is too high.

### Keep it awake

A free Render web service sleeps after 15 minutes without traffic. The first visit then takes about one minute.
The page shows a bar "The server is waking up. This can take up to a minute." after 3 seconds and loads by itself when the server answers.
So the API asks its own `/healthz` address every 10 minutes (`KEEPALIVE_URL`). `/healthz` does not use the
database, so Neon can sleep too. As a second safety, use a free monitor (for example UptimeRobot) that opens
`https://mf55-api.onrender.com/healthz` every 5 minutes. Open the site once before the defense to check it.

### Limits

- Render free web service: 512 MB RAM (we use 2 gunicorn workers) and 750 free hours per month for the whole
  account. One service that never sleeps needs about 745 hours, so run only one free web service. The static
  site is free. Render can restart a free service at any time and its files are not kept.
- Neon free: 1 GB of data and 100 compute-hours per month. Neon stops the database after 5 minutes without
  queries; the first query after that is a little slower. Check both limits on the provider pages, they change.
- The server file system is wiped on every deploy. Nothing important is stored there: the bank import file is
  read in memory, and the login counters are in the database.

### Backup and restore (offline, from your laptop)

The Backup page (admin) downloads a JSON copy, and works on Render. For a full copy use `pg_dump` (version 16
or newer) on your laptop:

```bash
pg_dump "$DATABASE_URL" -Fc -f mf.dump                                  # backup
pg_restore --no-owner --no-privileges -d "$NEW_EMPTY_DATABASE_URL" mf.dump   # restore into an EMPTY database
```

To use the restored database, put its string into `DATABASE_URL` and deploy again (the build makes the database
roles). `manage.py restore` is a server command, and the free plan has no shell.

## Rules that live in the database

These cannot be broken even by a program with a bug (see `backend/loans/migrations/0002_database_rules.py`
and `docs/DATABASE.md`):

1. A decision can never be changed or deleted (trigger).
2. An officer cannot decide on a loan they created (trigger).
3. A payment can never be changed or deleted (trigger).
4. The balance is **calculated** by the view `loan_balances`, not stored.
5. The collector list is the view `collector_late_list`: name, phone, late amount only.
6. The same bank reference is saved only once (`UNIQUE bank_ref`), so a double import is safe.
7. Restructuring needs two different people (`CHECK decided_by <> requested_by`).

## Known limits

- Demo only: password `Demo12345!`, demo `SECRET_KEY`. For a real server set your own `SECRET_KEY`,
  use HTTPS and set `SECURE_COOKIES=1`.
- The Kazakh translation was made by AI. A native speaker should read it once.
- No real bank connection: payments come from a CSV file.
- No e-mail or SMS notices.
- Login protection: after 5 wrong passwords in a row the login is blocked for 5 minutes. The count is kept
  per username. The price: a person who knows a username can block it for 5 minutes. A second rule counts
  wrong passwords per IP address (20 in 5 minutes, any usernames). The counters are a table in the database
  (`django_cache`), so all workers see them and they survive a restart.
- The score is a simple rule set, not a machine-learning model. Every lost point has a reason.
- Collector / Operations also does the bank import and the unmatched list (one role for both jobs).
- Restore of a backup is a server command, not a button.
