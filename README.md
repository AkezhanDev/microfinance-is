# Microfinance IS

Team 55 · INFT3107 "Basics of Information Systems" · KBTU

A web system for a microfinance company. It follows one loan from the application to the
last payment: score, approval, disbursement, payment plan, bank import, late payments,
restructuring, reports and backup.

- **Backend:** Django 5.2 (server-rendered pages, no JavaScript framework)
- **Database:** PostgreSQL 16 (rules, triggers and views live inside the database)
- **Languages:** English, Russian, Kazakh (switch in the top bar)
- **Code:** written with AI tools. The team shows it, runs it and explains it.

## Quick start

### Way 1: Docker (one command, recommended)

You need Docker Desktop (or Docker Engine + Compose). In the project folder:

```bash
docker compose up --build
```

The first start takes a few minutes (it downloads images). It creates the database, the tables,
the rules and the demo data by itself. When you see `Starting development server`, open
**http://localhost:8000** and log in as `officer1` / `Demo12345!`.

```bash
docker compose exec web python manage.py seed_demo --reset   # put demo data back to the start
docker compose exec web python manage.py db_roles            # create and check database roles
docker compose exec web python manage.py test loans          # run the 88 tests
docker compose down -v                                       # stop and delete everything
```

Port 8000 is busy? `WEB_PORT=8001 docker compose up --build` (Windows PowerShell:
`$env:WEB_PORT=8001; docker compose up --build`).

### Way 2: without Docker

You need Python 3.11+ and PostgreSQL 16 with an empty database `microfinance`
(user `microfinance`, password `microfinance`).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # Windows: copy .env.example .env
python manage.py migrate             # tables, triggers, views
python manage.py seed_demo           # demo data
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in.

### Demo logins

All passwords are `Demo12345!` (demo only, never use it for real).

| Login       | Role                  | What this role does                                      |
|-------------|-----------------------|----------------------------------------------------------|
| `officer1`  | Loan officer          | creates clients and loan applications, disburses loans   |
| `officer2`  | Loan officer          | second officer: approves loans made by officer1          |
| `risk`      | Risk manager          | approves big loans, restructuring, sees reports          |
| `collector` | Collector / Operations| bank import, unmatched payments, late-clients list       |
| `admin`     | Admin                 | users and products (CRUD), backup, audit log             |
| `client1`   | Client                | sees only her own loans                                  |

## What the system does

| # | Function | Where |
|---|----------|-------|
| 1 | Clients: add, view, search (edit and delete: Django admin) | Clients |
| 2 | Loan application with explainable score | Loans → New |
| 3 | Approval: maker-checker + 2 approvers for loans over 1 000 000 KZT | Loan page |
| 4 | Disbursement creates the payment plan (annuity) in one transaction | Loan page |
| 5 | Bank import (CSV): same file twice is safe, bad rows go to "Unmatched" | Bank import |
| 6 | Late payments (days past due), list for the collector, CSV export | Late clients |
| 7 | Restructuring: the loan keeps its number, two people decide | Loan page |
| 8 | Reports: PAR30, loans by status and officer | Reports |
| 9 | Search over clients, loans and payments | Search |
| 10 | Admin: users, roles, products (full CRUD) | Users & CRUD |
| 11 | Offline backup (JSON + SQL) and restore | Backup, `manage.py backup` |
| 12 | Audit log: who did what and when | Audit log |

## Rules that live in the database

These cannot be broken even by a program with a bug (see `loans/migrations/0002_database_rules.py`):

1. A decision can never be changed or deleted (trigger).
2. An officer cannot decide on a loan they created (trigger).
3. A payment can never be changed or deleted (trigger).
4. The balance is **calculated** by the view `loan_balances`, not stored.
5. The collector list is the view `collector_late_list`: name, phone, late amount only.
6. The same bank reference is saved only once (`UNIQUE bank_ref`), so a double import is safe.
7. Restructuring needs two different people (`CHECK decided_by <> requested_by`).

Database roles for people who connect to the database directly (`sql/db_roles.sql`):
`python manage.py db_roles` creates them and checks the result (collector may read the late list
but not the clients table; the read-only role cannot write). It needs a database superuser
(in Docker this is already true). `python manage.py db_roles --check` only checks.

## Useful commands

```bash
python manage.py seed_demo --reset   # wipe demo data and create it again
python manage.py seed_demo --if-empty # add demo data only if the database is empty
python manage.py mark_late           # nightly job: mark late installments
python manage.py backup              # JSON (+ SQL if pg_dump exists) into backups/
python manage.py restore backups/FILE.json
python manage.py test loans          # 88 automatic tests
python scripts/build_translations.py # rebuild RU/KK files after editing scripts/translations.py
```

Bank import file (CSV):

```
bank_ref,loan_id,amount_kzt,paid_at
KASPI-0101,101,90000,2026-10-01
HALYK-0102,102,45 000 tg,2026-10-02
```

## Project map

```
config/            settings, urls
loans/models.py    10 tables + 1 view
loans/services.py  business logic: score, approval, disburse, payments, import, restructuring
loans/views.py     pages (every page checks the role)
loans/templates/   HTML
loans/migrations/  0001 tables, 0002 triggers and views
loans/tests/       automatic tests
sql/               database roles
Dockerfile, docker-compose.yml, docker/   one-command start
docs/erd.png       database diagram
locale/            RU and KK translations
scripts/           translation builder
```

## Known limits (honest list)

- Demo only: password `Demo12345!`, `DEBUG=1`. For a real server set `DEBUG=0`, a real
  `SECRET_KEY`, HTTPS and serve static files with a web server.
- The Kazakh translation was made by AI. A native speaker should read it once.
- No real bank connection: payments come from a CSV file.
- No e-mail or SMS notices.
- The score is a simple rule set, not a machine-learning model. Every lost point has a reason.
- Collector / Operations also does the bank import and the unmatched list (one role for both jobs).
