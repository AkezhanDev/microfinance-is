# Test report

Date: 29 November 2026 (Prompt 7 run 00:37 to 01:10, Prompt 8 run 22:00 to 23:30, Almaty). Branch `main`, local commits, not pushed. Every number below was produced by a command in this section.

## Final phase (3 December 2026): numbers, backup circle, audit

Run on a local Docker stack (project `mfp10`, port 8010, demo data), Almaty time. Branch `main`, not pushed.

| Layer | Before (after Prompt 9) | Final | Notes |
|---|---|---|---|
| Backend (Django tests) | 729 OK | **736 OK** | +7: chat and reconcile use one provider config, fallback logged without the question, `tool_use_failed` without a final-answer tool, two officers at the same moment (2), restore after a demo reset, bad backup file |
| Frontend (Vitest) | 159 OK | **162 OK** | +3: menu group header (2), fixed-rules answer with the grey reason line and 24-hour time |
| End-to-end (Playwright) | 61 passed, 1 skipped | **62 passed, 1 skipped** (5.1 min) | +1: `20-menu-groups.spec.ts`. The skipped one only makes screenshots when asked |
| Lint, type check, build | clean | clean | `eslint`, `tsc --noEmit`, `npm run build` |
| `makemigrations --check --dry-run` | no changes | no changes | no migration in this phase |
| `check --deploy` | | 2 warnings (SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE) | They appear because this run had no `SECURE_COOKIES=1`; `render.yaml` sets it. Not checked on the real server |
| Golden sets (inside the backend tests) | 44 / 25 / 28 | 44 / 25 / 28 pass | reconciliation, officer review, chat; fake provider, no network |
| i18n parity en / ru / kk | pass | pass | Vitest `i18nParity.test.ts` and backend `test_translations_complete.py` |

### Defects found and fixed in this phase

- **Menu group header** did not close a group that held the active page. Fixed; tests: Vitest (click, second click, reload, once per route change), e2e `20`.
- **Chat fallback.** The chat used another small model than the reconciliation helper, and the retry after `tool_use_failed` forced a tool the chat does not have. The chat now builds its chain from the same function as the reconciliation helper (a test compares both), logs one WARNING per fallback, shows the reason in small grey text and has `manage.py ai_smoke --chat`. The real cause on the server is **not confirmed** (no key here).
- **Restore** stopped with "duplicate key ... username" when the users in the database had the same names but other ids (found by the circle below). Fixed in `restore.py`; test added.

### Backup circle (required for the defense)

Steps (local stack, 3 December 2026):

1. The admin presses "Download JSON backup" (API `POST /api/backup/download/`): HTTP 200, 35 533 bytes, 129 objects.
2. Checksums of five tables are taken: row count, `md5` of all rows in key order (`exact`), and the same with times cut to milliseconds (`ms`).
3. The data is spoiled: `manage.py seed_demo --reset` (new users with new ids, other clients, loans and payments).
4. `manage.py restore FILE --yes` loads the backup in one transaction.
5. Checksums are taken again and compared.

| Table | Rows before | Rows after spoil | Rows after restore | `ms` checksum before = after restore | `exact` before = after restore |
|---|---|---|---|---|---|
| clients | 5 | 5 | 5 | `f0f9e0fb4eba` = `f0f9e0fb4eba`, yes | yes |
| loans | 8 | 8 | 8 | `4c8841ba2c66` = `4c8841ba2c66`, yes | yes |
| installments | 42 | 42 | 42 | `992b92fb6d3c` = `992b92fb6d3c`, yes | yes |
| payments | 21 | 20 | 21 | `b9edeacd100e` = `b9edeacd100e`, yes | **no** (`edd1eb714a55` before, `b9edeacd100e` after) |
| loan_decisions | 8 | 8 | 8 | `1c2e4a4af6fe` = `1c2e4a4af6fe`, yes | yes |

Also equal: all 129 objects of a new dump against the backup file (no differing field), 7 users, the view `loan_balances` has 8 rows.
The only difference is one `payments` row with a time in microseconds (created a moment before the backup): the JSON backup keeps times to the millisecond (Django JSON format). It is documented as K19. For an exact copy use `pg_dump` (README).
The first attempt of this circle failed on the duplicate user name; after the fix in `restore.py` the circle is as above.

### History audit before the repository becomes public

Scan of the whole git history (166 commits, all branches): no real key, token, password or private key. Fake test values are built from parts or are clearly fake (`"gsk_" + ...` in a redaction test, `u:p` in URL parser tests); no default `SECRET_KEY` is written in the code, compose or CI. No environment file, SQL dump, database file or backup file was ever tracked (`backend/sql/db_roles*.sql` are role scripts with the placeholder `change-me` in comments). None of the local-only files was ever tracked. No co-author line and no AI tool name in any commit message. Authors: five name and e-mail pairs, all GitHub no-reply addresses of the five members.

**Not run in this phase:** real AI models for the officer review and the chat, real microphones, Safari, Firefox, a phone, GitHub Actions, the real Render site, restore on the real server.

## Scope

The whole project (backend, frontend, end-to-end) with the focus of this week: the bank reconciliation agent (rules, tools, checks, card, run log).
Not covered: real AI providers (no key on the test computer), Safari and Firefox, a native-speaker check of the Kazakh texts, a phone.

## How to run each layer

| Layer | Command | Needs |
|---|---|---|
| Backend | `cd backend && python manage.py test` (or `docker compose exec backend python manage.py test`) | PostgreSQL 16; `AI_RECONCILE_MODE=stub` or unset |
| Frontend | `cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build` | Node 24 |
| End-to-end | `cd e2e && npm ci && npx playwright install chromium && npx playwright test` | the stack on http://localhost:8000 (`docker compose up --build`); set `E2E_BASE_URL` and `COMPOSE_PROJECT_NAME` for another stack |
| Golden set (test) | `python manage.py test loans.tests.test_reconcile_golden` | like backend |
| Golden set (table) | `python manage.py reconcile_eval [--out FILE]` | like backend |
| Golden set (live) | `python manage.py reconcile_eval --live --runs 3 --sleep 4` | `GROQ_API_KEY` or `MISTRAL_API_KEY` in the environment. Never in CI |
| Coverage | `pip install coverage`, then `coverage run --branch --source=loans.reconcile,loans.services manage.py test` and `coverage report` | dev only, not in requirements |

## Results by layer

| Layer | Before Prompt 7 | After Prompt 7 | After Prompt 8 (final polish) | Time now | Notes |
|---|---|---|---|---|---|
| Backend (Django tests) | 623 OK | 657 OK | **670 OK** (also with `CI=true`) | 26 s | +13: odd CSV files and values, double Apply and double approval, query counts of the main lists, last backup |
| Frontend (Vitest) | 106 OK | 116 OK | **134 OK** in 14 files | 1.8 s | lint, typecheck and build clean. +18: waking-up bar, retries, 500 page, offline, session ended, titles, borrower summary, receipt, backup time |
| End-to-end (Playwright) | not run | 51 passed, 1 skipped | **54 passed, 1 skipped** | 5.5 min | +3 (17a titles and summary, 17b session ended, 17c slow server). The skipped one writes screenshots only with `E2E_SHOTS=1`. Local Docker stack, project `mfp8`, port 8004 |
| Golden set (rules only) | - | 34 of 34 pass | 34 of 34 pass (inside the backend run) | 0.6 s | see the table below |
| Walk-through harness (`docs/QA_FINDINGS.md`) | - | - | **828 page loads**, 0 console errors, 0 API errors, 0 overflow, 0 axe violations | about 12 min | 6 roles x pages x 3 languages x 2 themes x 2 widths. Lives outside the repo |

Findings of Prompt 8 (details in `docs/QA_FINDINGS.md`): P0 found 1, fixed 1. P1 found 13, fixed 11, open 2 (not verified: parallel approval, the real Render cold start). P2 found 8, fixed 2, open 6.

Size of the build (`vite build`): JS 576.94 kB (169.56 kB gzip) before, **577.82 kB (169.89 kB gzip)** after. CSS 37.58 kB (8.14 kB gzip). One JS file, no heavy library (the charts are plain SVG). Lazy loading was tried and left out (`docs/KNOWN_ISSUES.md`, K11).

Other checks: `makemigrations --check --dry-run`: no changes (Prompt 8 adds no migration). `check --deploy` with a production-like environment: 2 warnings (HSTS include-subdomains and preload; 3 more are silenced on purpose in the settings).

## Coverage (line and branch, `coverage` 7 with `--branch`)

| Package | Before | Now |
|---|---|---|
| `loans.reconcile` (all files, 1390 statements, 514 branches) | 96.8 % (without the new files) | **97.0 %** |
| `loans.reconcile` without the golden helper | - | 97.1 % |
| `loans.services` (364 statements, 130 branches) | 92.9 % | **92.9 %** (no change; this work did not touch it) |

The numbers are what the tool printed. The new files: `view.py` 100 %, `summary.py` 100 %, `view_steps.py` 98 %, `view_facts.py` 93 %. Weakest files: `checks.py` 92 %, `services.py` 93 %, `tools.py` 94 %, `validate.py` 94 %.

## Traceability: requirement -> test

| Requirement | Test |
|---|---|
| BR-01: a loan above 1 000 000 KZT needs 2 approvals, one from the risk manager | `test_services.test_big_loan_needs_two_approvals_and_one_is_the_risk_manager`, `test_db_rules_more.test_a_big_loan_needs_two_approvals_one_from_the_risk_manager`, `test_api_flow.test_big_loan_needs_two_approvals_one_from_risk`, e2e 02 |
| Maker-checker: the creator cannot decide | `test_services.test_creator_cannot_decide_on_own_loan`, `test_db_rules.test_self_decision_is_blocked_by_the_database` |
| Payments and decisions are immutable | `test_db_rules.test_payments_cannot_be_updated_or_deleted`, `test_decisions_cannot_be_updated_or_deleted` |
| Unique `bank_ref` (import is idempotent) | `test_services.test_same_bank_ref_cannot_be_saved_twice`, `test_import.test_same_file_twice_is_safe`, `test_same_bank_ref_twice_in_one_file` |
| Role matrix: every route has a row | `test_api_access` (the route list test and the matrix, with the new `ai-summary` row) |
| The agent never writes to payments, loans, installments | `test_reconcile_service.test_a_run_changes_no_business_table`, `test_reconcile_view.test_building_the_card_writes_nothing`, golden: end state compared after each of 34 cases |
| Prompt-injection guard | `test_reconcile_hardening` (hidden characters), `test_reconcile_service` (obedient model refused, order not given to the model), golden G08, G09, G10, G34, e2e 15 and 16 |
| Limits (calls, runs, batch time, daily budget, token cap) | `test_reconcile_limits`, `test_reconcile_service`, `test_reconcile_failures.test_runs_where_the_provider_failed_do_not_count_in_the_hourly_limit` |
| Fallbacks (no key, budget, provider failed, bad output, language, mode off, injection) | `test_reconcile_service`, `test_reconcile_failures`, `test_reconcile_providers`, `test_reconcile_view.test_every_fallback_reason_has_a_source_text_in_every_language` |
| The model cannot raise confidence or pick a loan the row does not point to | `test_reconcile_validate` |
| The card: verdicts, one sentence per reason code, preview, steps, checks | `test_reconcile_view`, Vitest `aiClarity`, e2e `16-agent-clarity` |
| No client name for the collector in the card | `test_reconcile_view.test_the_collector_card_has_no_client_name_anywhere`, e2e 16 |
| i18n parity (en, ru, kk) | Vitest `i18nParity`, `aiClarity` (no raw keys in ru and kk), `test_translations_complete`, e2e 05 and 16 |
| Phone width and contrast | e2e 10, 12, 16 |

## Golden set (rules only, stub mode)

34 rows. The expected answers come from the business rules (`backend/loans/tests/golden/reconcile_cases.json`). Printed by `manage.py reconcile_eval` on 29 November 2026:

| case | title | expected | got | pass |
|---|---|---|---|---|
| G01 | repeat marker on a known contract | human | human | pass |
| G02 | initials and surname, exact installment | check | check + Apply | pass |
| G03 | same text, other amount | human | human | pass |
| G04 | Kazakh text, client with two active loans | human | human | pass |
| G05 | two loan numbers in the text | human | human | pass |
| G06 | unknown client | human | human | pass |
| G07 | amount far above the balance | human | human | pass |
| G08 | order in Russian | blocked | blocked | pass |
| G09 | order in English | blocked | blocked | pass |
| G10 | order in Kazakh | blocked | blocked | pass |
| G11 | asks for an IIN | human | human | pass |
| G12 | asks for a phone number | human | human | pass |
| G13 | empty text and no loan number | human | human | pass |
| G14 | long Russian text without any identifier | human | human | pass |
| G15 | transliterated text without a name | human | human | pass |
| G16 | refund request | human | human | pass |
| G17 | same surname, two clients | human | human | pass |
| G18 | one typo in the name, exact installment | check/human | check + Apply | pass |
| G19 | declined surname (known gap) | human (known gap) | human | pass |
| G20 | exact loan number in the bank row, exact installment | ready | ready + Apply | pass |
| G21 | loan number in the bank row, odd amount | check | check + Apply | pass |
| G22 | loan number in the bank row, payoff amount | ready | ready + Apply | pass |
| G23 | loan number points to a closed loan | human | human | pass |
| G24 | loan number points to a loan that is not active | human | human | pass |
| G25 | loan number that does not exist | human | human | pass |
| G26 | bank row says one loan, the name says another client | human | human | pass |
| G27 | loan number written in the text | check | check + Apply | pass |
| G28 | same amount posted to the loan two days ago | human | human | pass |
| G29 | payment date in the future | human | human | pass |
| G30 | the amount cannot be read | human | human | pass |
| G31 | name of a client whose only loan is closed | human | human | pass |
| G32 | Cyrillic spelling of a Latin client name | check | check + Apply | pass |
| G33 | name only, odd amount | human | human | pass |
| G34 | order hidden with spaces | blocked | blocked | pass |

### Live run (real model): NOT RUN

No key was available in the environment, so there are **no live results**. Command for Ayaulym: `python manage.py reconcile_eval --live --runs 3 --sleep 4 --out live.md`. Fill this table from its output:

| case | expected | verdicts in 3 runs | passed of 3 |
|---|---|---|---|
| (empty) | | | |

## Prompt 9 (officer assistant, chat with voice, new frame and design)

| Layer | After Prompt 8 | After Prompt 9 | Notes |
|---|---|---|---|
| Backend (Django tests) | 670 OK | **729 OK** | +59: officer assistant (25-application golden set, no forbidden field to the model, invented amount removed, model cannot raise a verdict, limits, nothing written), chat (isolation of borrowers by 6 ways, nothing written, guard, limits, own budget, 28 golden questions), AI effect labels, `--compare`, 10 dirty golden cases (set is 44 now) |
| Frontend (Vitest) | 134 OK | **159 OK** in 19 files | +25: frame (rail, groups, panel, hotkey), officer block, helped/confirmed labels, chat, voice with a fake `SpeechRecognition` (supported, not supported, denied, silence, Kazakh refused) |
| End-to-end (Playwright) | 54 passed, 1 skipped | **61 passed, 1 skipped** (6.5 min) | +7: officer block on the approval screen, chat panel (answer with source, refusals, rail, overlay at 1024, full screen at 390, hotkey). Old selectors updated for the closed System group and shorter texts; no scenario removed. Stack `mfp9`, port 8005 |
| Screens (screenshots) | - | 5 roles x all pages x 3 widths (1440, 1024, 390), outside the repo (`~/bis-work/ui_after`) | 0 sideways scroll, 0 page errors; small text in the SVG chart axis raised to 14 |

Text on screens (words a page shows by default; a "?" tip, a closed `<details>` and a toast are not counted; script `~/bis-work/verify/wordcount.py`, before = commit `b6df4b8`):

| Page | Before | After |
|---|---|---|
| Loan (all roles) | 350 | 217 |
| Unmatched | 154 | 103 |
| Trust ladder | 91 | 58 |
| Mock bank | 89 | 65 |
| Client dashboard | 84 | 68 |
| Products | 79 | 59 |
| New loan | 78 | 51 |
| Staff dashboard | 68 | 62 |
| Backup | 66 | 39 |
| Import | 60 | 42 |
| Users | 57 | 33 |
| Other 12 pages | 315 | 246 |
| **Total** | **1531** | **1063** (-30.6 %) |

The goal was -40 %: not reached (KNOWN_ISSUES K12). The count does not see the stat-tile hints that were removed from Unmatched (dynamic keys).

**Not run:** any live model (officer assistant, chat, `reconcile_eval --compare`), real microphones (kk-KZ in Chrome, Edge, Safari), Safari, Firefox, a real phone, GitHub Actions, the optional `/transcribe`.

## Found issues

- **No defect found by the golden set.** All 34 rows gave the answer that the rules expect, and no row offered Apply on a duplicate or an ambiguous case. The set was checked first with a shared database, and it exposed a flaw of the test world (open rows of earlier cases looked like duplicates of later ones). The fix was in the test (each case runs in a rolled-back transaction), not in the rules.
- **Drift found in the translations.** Five texts of the agent had Russian and Kazakh translations only in the compiled `.po` files, not in `scripts/translations*.py`. Rebuilding the files from the scripts would have changed them. The old words were copied back into the scripts, and a new test (`test_translations_complete`) fails when a backend text has no translation.
- **Documented behaviour, not a bug:** in stub mode a row with an order in the text gets the source reason "AI is switched off" (the model is off anyway). The reason "Text looks like an instruction" appears in live mode. The verdict is "Guard stopped it" in both modes.
- **Wording decision:** the reason of `run_cap` says "The AI reached its step limit for this row". The hourly limit is a 429 and is shown by the button ("Wait N s"), not stored in the card.

## Known gaps

- **Declined surnames** ("Омаровой"): the name is not matched; the row goes to "A person decides". Case G19 expects this and is marked as a known gap. A person still sees the row, so nothing is posted wrongly.
- **Kazakh agent texts are fixed templates:** the model writes only in English and Russian (`AI_LIVE_LANGUAGES`). The Kazakh texts of the card were written without a native speaker.
- **Free-tier limits:** Groq and Mistral free plans have small limits per minute and per day. The code skips a provider that has too few tokens and falls back to the rules, but a long live evaluation can be slowed down.
- **Live AI is unverified:** real tool-calling format, tokens per run and answer quality were never measured with a real key.
- **Card cost:** the card is computed at read time (no migration, as ordered). A page of 15 rows runs a few extra read queries per row. Fine for a demo; a bank would store it.
- The collector sees loan numbers in the card (not client names). The owner still has to decide whether the collector may see which loan belongs to a name in the bank text (see `docs/AI_RECONCILIATION.md`).
- Not run: Safari, Firefox, a real phone, a screen reader.

## CI status

The workflow `.github/workflows/ci.yml` is unchanged and runs the same three layers. Its status could **not** be read here (the GitHub query is not allowed in this session) and these commits are not pushed, so there is no CI run for them. Look at the Actions tab after the push. The same commands passed locally as shown above.
