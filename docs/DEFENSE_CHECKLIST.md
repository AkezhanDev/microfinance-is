# Defense checklist

Filled only from what was checked in the code and in the tests of this repo. "Not verified" means we did not check it here.
"Who shows it" follows the areas in the team table (README) and the teacher's table for this week. Confirm the names in the team.

| Requirement | Where it is shown | Who shows it | How to verify |
|---|---|---|---|
| 6 or more functions | Loan application with scoring (`/loans/new`), approval with maker-checker and 2 approvals above 1 000 000 KZT (`/loans/<id>`), disbursement with a payment plan, bank import (`/payments/import`), unmatched rows (`/payments/unmatched`), restructuring and early repayment (loan page), late clients (`/collections`), reports (`/reports`), client portal with trust ladder (`/trust`) | Asset: loans and approval. Ayaulym: import, payments, reports. Shugyla: screens | Menu of each role after login. Routes in `backend/loans/api/urls.py`. Tests: `test_services.py`, `test_api_flow.py`, `test_import.py`, e2e `02`, `03`, `04`, `09`, `14` |
| 2 or more interface languages | English, Russian, Kazakh: language buttons in the top bar. Screens use `frontend/src/i18n/{en,ru,kk}.json`, server texts use gettext (`backend/locale/`) | Shugyla | Click `ru` and `kk`. Tests: Vitest `i18nParity.test.ts` (same keys), `test_translations_complete.py` (no backend text left in English), e2e `05`, `16-agent-clarity`. Kazakh was not read by a native speaker (not verified) |
| Search over 2 or 3 entity types | `/search` finds clients, loans and payments in one box (staff roles only) | Shugyla | Open `/search?q=Aigerim`. Code: `SearchView` in `backend/loans/api/report_views.py`. Test: e2e `07` |
| Admin with CRUD and roles | Admin menu: Users (create, edit, delete), Products (create, edit, delete), Audit log, Backup. Five roles: loan officer, risk manager, collector, admin, client | Akezhan: roles and access. Asset: products | Log in as `admin`. Code: `UserListView`, `UserDetailView`, `ProductListView`, `ProductDetailView` in `admin_views.py`. Tests: `test_api_admin.py`, role matrix `test_api_access.py`, e2e `06` |
| Offline backup | Backup page: "Download JSON backup". Command `manage.py backup` writes JSON (and SQL if `pg_dump` exists). `manage.py restore FILE.json` restores | Abdik | `docker compose exec backend python manage.py backup`, then `restore`. Tests: `test_backup_command.py`, `test_backup_errors.py`, e2e `06`. On Render the backup folder may be read-only: use the download button (stated in the command) |
| The AI agent | Unmatched page: card with verdict, preview, checks, steps, source; tiles; admin page "AI runs" | Ayaulym: demo and report. Abdik: improvements | `docs/DEMO_SCRIPT.md`, `docs/AI_RECONCILIATION.md`. Run `python manage.py reconcile_eval` (34 rows, rules only). Tests: `test_reconcile_*.py`, Vitest `aiClarity.test.tsx`, e2e `15`, `16-agent-clarity` |
| Live AI with a real model | Same page, with `AI_RECONCILE_MODE=live` and a key | Ayaulym | **Not verified.** No key on the build computer. Run `python manage.py reconcile_eval --live --runs 3` and fill the table in `docs/TEST_REPORT.md` |
| GitHub Actions | `.github/workflows/ci.yml` | Ayaulym | **Not verified.** Look at the Actions tab by hand (see `docs/TEST_REPORT.md`) |

## Evidence of the last full run (29.11.2026, local Docker stack, demo data)

| Line | Evidence | Verified? |
|---|---|---|
| 6+ functions | e2e 54 passed (files 01 to 17): application, approval with 2 approvals, disbursement, import, unmatched, restructuring, early payoff, late clients, reports, portal | Yes, local stack |
| 2+ languages | Walk-through of 6 roles x every page x en, ru, kk: 828 page loads, 0 raw keys, `html lang` follows the language. Vitest `i18nParity` | Yes. Kazakh not read by a native speaker |
| Search over 2-3 entities | e2e 07 (client, loan, payment) | Yes |
| Admin CRUD and roles | e2e 06, role matrix test, forms script (odd values: 0 server errors) | Yes |
| Offline backup | e2e 06; the page now shows the time of the last backup (checked live: "No backup downloaded yet" then "Last backup: ... by admin") | Yes. Restore on a real server was not repeated |
| The agent | golden set 34 of 34, e2e 15 and 16, `docs/DEMO_SCRIPT.md` | Yes (rules only) |
| Sleeping server | Paused API container: bar after 3.1 s, the page loaded by itself, no raw error. e2e 17c | Local only. **Not verified on the real Render instance** |
| Live AI | - | **Not verified** (no key) |
| GitHub Actions | - | **Not verified** (look at the Actions tab after the push) |
| Phone, Safari, Firefox, screen reader | Chromium at 390 px only | **Not verified** |
| Production site | - | **Not verified** until the push. First pages to open: see the report of Prompt 8 |
