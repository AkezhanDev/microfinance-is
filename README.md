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
| `client1`   | Client                 | sees only her own loans                                  |

## Team

| Name | ID | Area |
|---|---|---|
| Amanzhol Akezhan | 24B031642 | Architecture & Security |
| Abdirakhman Asset | 24B032175 | Systems Analysis & Requirements |
| Nurzhan Abdik | 24B032170 | Data & Database |
| Nassipkali Ayaulym | 24B031965 | Testing, Analytics & Integration |
| Shirinbek Shugyla | 24B032116 | Application & Development |

## Project structure

```
backend/                 Django project
  config/                settings, urls
  loans/models.py        10 tables + 1 view model
  loans/services.py      business logic: score, approval, disburse, payments, import, restructuring, early closing
  loans/api/             REST API: one file per area, role checks, error shape
  loans/migrations/      0001 tables, 0002 triggers and views
  loans/tests/           service, database and API tests (with the role matrix)
  sql/, demo/, locale/   database roles, CSV demo files, RU and KK texts
  Dockerfile, docker/    image (gunicorn) and start script
frontend/                React app
  src/api/               fetch client and typed hooks
  src/auth/, src/i18n/   login state, EN / RU / KK texts
  src/components/        Button, Input, Table, Badge, Card, Toast, Modal ...
  src/pages/             one file per page
  nginx.conf, Dockerfile build the app and serve it
e2e/                     Playwright tests (TypeScript)
docs/                    DATABASE.md, ARCHITECTURE.md, erd.png, screens/
docker-compose.yml       db + backend + frontend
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
docker compose exec backend python manage.py backup                 # JSON (+ SQL) into backend/backups/
docker compose exec backend python manage.py restore backups/FILE.json
docker compose down -v                                              # stop and delete everything
```

### Tests

```bash
docker compose exec backend python manage.py test     # 133 backend tests (services, database rules, API, roles, languages)
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build   # 9 frontend tests
cd e2e && npm ci && npx playwright install chromium && npx playwright test   # 8 end-to-end scenarios
```

The e2e tests need the site running on http://localhost:8000. They reset the demo data first.

### Develop the frontend

Start the site with `docker compose up`, then in `frontend/` run `npm install` and `npm run dev`.
Vite runs on http://localhost:5173 and sends `/api` and `/admin` to the running site on port 8000
(change it with `BACKEND_URL`).

Bank import file (CSV). Examples are in `backend/demo/`:

```
bank_ref,loan_id,amount_kzt,paid_at
KASPI-0101,101,90000,2026-10-01
HALYK-0102,102,45 000 tg,2026-10-02
```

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
  per username. The price: a person who knows a username can block it for 5 minutes. The counters are
  files in the backend container, so they are cleared when the container is created again.
- The score is a simple rule set, not a machine-learning model. Every lost point has a reason.
- Collector / Operations also does the bank import and the unmatched list (one role for both jobs).
- Restore of a backup is a server command, not a button.
