# Microfinance IS

Team 55 · INFT3107 "Basics of Information Systems" · KBTU

A web system for a microfinance company. It follows one loan from the application to the last
payment: score, approval, disbursement, payment plan, bank import, late payments,
restructuring, reports and backup.

*(Screenshot placeholder: images will be added to `docs/screens/`.)*
<!-- Screenshots will be added to docs/screens/ when the new interface is ready. -->

## Stack

- **Backend:** Django 5.2 (server-rendered pages today; REST API and React frontend are planned)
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

The first start takes a few minutes. It creates the database, the tables, the rules and the
demo data by itself. When you see `Starting development server`, open
**http://localhost:8000** and log in as `officer1` / `Demo12345!`.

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
| `admin`     | Admin                  | users and products (CRUD), backup, audit log             |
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
  loans/services.py      business logic: score, approval, disburse, payments, import, restructuring
  loans/views.py         pages (every page checks the role)
  loans/templates/       HTML pages
  loans/migrations/      0001 tables, 0002 triggers and views
  loans/tests/           88 automatic tests
  sql/                   database roles
  demo/                  CSV files for the bank import demo
  locale/, scripts/      RU and KK translations and their builder
  backups/               backup files (not in git)
  Dockerfile, docker/    container image and start script
frontend/                React app (empty for now)
docs/                    DATABASE.md, erd.png, erd.dot
docker-compose.yml       database + backend
.github/workflows/       CI (tests on every push)
```

## Useful commands

Run them from the repo root while `docker compose up` is running.

```bash
docker compose exec backend python manage.py test loans             # 88 tests
docker compose exec backend python manage.py seed_demo --reset      # put demo data back to the start
docker compose exec backend python manage.py db_roles               # create and check database roles
docker compose exec backend python manage.py db_roles --check       # only check the roles
docker compose exec backend python manage.py mark_late              # nightly job: mark late installments
docker compose exec backend python manage.py backup                 # JSON (+ SQL) into backend/backups/
docker compose exec backend python manage.py restore backups/FILE.json
docker compose down -v                                              # stop and delete everything
```

Bank import file (CSV). Examples are in `backend/demo/`:

```
bank_ref,loan_id,amount_kzt,paid_at
KASPI-0101,101,90000,2026-10-01
HALYK-0102,102,45 000 tg,2026-10-02
```

Without Docker: you need Python 3.11+ and PostgreSQL 16 with an empty database `microfinance`
(user and password `microfinance`). Then, inside `backend/`:
`pip install -r requirements.txt`, `cp .env.example .env`, `python manage.py migrate`,
`python manage.py seed_demo`, `python manage.py runserver`.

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

- Demo only: password `Demo12345!`, `DEBUG=1`. For a real server set `DEBUG=0`, a real
  `SECRET_KEY`, HTTPS and serve static files with a web server.
- The Kazakh translation was made by AI. A native speaker should read it once.
- No real bank connection: payments come from a CSV file.
- No e-mail or SMS notices.
- The score is a simple rule set, not a machine-learning model. Every lost point has a reason.
- Collector / Operations also does the bank import and the unmatched list (one role for both jobs).
- The React frontend and the REST API are not built yet.
