# seed/ — demo data

Copies of the demo files. The originals stay in `backend/demo/` (the code and the tests read them from there).

## Bank files for the import (Payments → Import)

| File | What it shows |
|---|---|
| `bank_good.csv` | A clean file: every row finds its loan and is posted. |
| `bank_problems.csv` | Wrong amounts, unknown loans, duplicates: these rows go to "Unmatched". |
| `bank_ai_demo.csv` | 11 rows with only a free text (names, Latin and Cyrillic, Kazakh words). They land in "Unmatched" and show the AI suggestion. |

Columns: `bank_ref` (unique), `loan_id`, `amount_kzt`, `paid_at`, and in the AI file also `description`.
The import is safe to repeat: a `bank_ref` that exists is skipped.

## Demo database

The demo database is made by `python manage.py seed_demo` (`backend/loans/management/commands/seed_demo.py`).
With Docker it runs by itself on the first start. Add `--reset` to wipe the loan tables and start again (demo only!).

Numbers of the demo (they must not change): loans 101–106, PAR30 = 64.2 %.

## Demo accounts

The password of all of them is `Demo12345!`. It is public and for the demo only.
On a real server set `DEMO_PASSWORD` before the first start.

| Login | Role |
|---|---|
| `officer1` | Loan officer (creates clients and loans, disburses) |
| `officer2` | Loan officer (second approver) |
| `risk` | Risk manager (big loans, restructuring, reports) |
| `collector` | Collector (bank import, unmatched, late list) |
| `admin` | Admin (users, products, backup, audit) |
| `client1` | Client (sees only her own loans) |
| `client2` | Client (trust level 2) |
