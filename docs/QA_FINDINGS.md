# QA findings: final phase (3 December 2026)

Severity: **P0** breaks a flow, **P1** wrong or blocks a required feature, **P2** minor. Role names: officer1, officer2, risk, collector, admin, client1.
The older section (Prompt 8, 29 November) is below.

## How it was checked

- Walk-through harness (outside the repo, Playwright and axe-core), local stack, demo data: 6 roles x every page of the role x 3 languages x 2 themes x 2 widths (1280 and 390 px) = **828 page loads**. Result: 0 console messages, 0 API answers 4xx or 5xx, 0 page problems (overflow, raw keys, controls without a name, dead links), 0 broken links. axe (WCAG A and AA): 2 violations in 345 loads (F4 below, fixed after the run).
- The 138 "untranslated" strings the harness lists are names, bank references and the sample CSV (data, not interface text), plus the one known stored text (K1).
- Full automated runs: backend 736 OK, Vitest 162 OK, e2e 62 passed and 1 skipped, lint, type check and build clean (`docs/TEST_REPORT.md`).
- Backup circle with checksums (`docs/TEST_REPORT.md`). Two officers at the same moment (`test_parallel_decisions.py`).
- Not checked: a real model for the officer review and the chat, real microphones, Safari, Firefox, a phone, a screen reader, the real Render site.

## Findings

| ID | Screen | Role | Steps | Expected | Got | Severity | Status |
|---|---|---|---|---|---|---|---|
| F1 | Left menu, group header | any (seen on the real site) | Open a page of the group WORK, click the header WORK | The group closes; the next click opens it; the choice is kept after a reload | Nothing happened: a group with the active page was forced open | P1 | Fixed (`Layout.tsx`, `shell.ts`); Vitest x2, e2e `20` |
| F2 | Chat panel | any (seen on the real site) | Ask any question | An AI answer (or a clear reason) | "The AI service did not answer" and fixed rules every time | P1 | Fixed in code (same providers and models as the working reconciliation helper, retry fixed, reason line, log WARNING, `ai_smoke --chat`). The real cause is **not confirmed** (no key here): K18 |
| F3 | Backup restore (server command) | admin | Download a backup, run `seed_demo --reset`, run `restore` | The backup comes back | Stopped with "duplicate key ... username": users with the same names and other ids | P1 | Fixed (`restore.py`); test `test_restore_works_when_the_users_have_other_ids` |
| F4 | Backup page and Import page, 390 px | admin | Tab through the page | The scrollable command box can be reached with the keyboard | axe: "Scrollable region must have keyboard access" | P2 | Fixed (`tabIndex=0` on the two boxes) |
| F5 | Chat panel, time under a message | any | Ask a question | Time in 24-hour form, for example 14:05 | The format followed the browser locale (could be 2:05 PM) | P2 | Fixed (fixed 24-hour format); Vitest |
| F6 | Two officers press Approve at the same moment | officer2, risk | Two parallel requests | One decision, the other person gets a plain message, nothing broken | Was only tested one after the other (K6) | P1 | Closed by test `test_parallel_decisions.py` (behaviour was already right) |

## Before and after

| Severity | Found | Fixed | Open (with reason) |
|---|---|---|---|
| P0 | 0 | 0 | 0 |
| P1 | 4 (F1, F2, F3, F6) | 4 (F2 only in code, not confirmed on the server) | F2: real cause unknown without a key (K18) |
| P2 | 2 (F4, F5) | 2 | 0 |

Open items that are not defects of the code are in `docs/KNOWN_ISSUES.md` (K7, K8, K10, K13, K14, K18, K20).

---

# QA findings (Prompt 8): before and after

Date: 29.11.2026. Before = commit `4afbd1f` (the state after the AI agent work). After = the commits of Prompt 8 on top of it.
Severity: **P0** breaks a flow, **P1** confusing or ugly, **P2** minor.

## How it was checked
- **Walk-through harness** (outside the repo, `~/bis-work/verify/walk.mjs`, Playwright + axe-core). Local Docker stack, demo data.
  6 roles x every page of the role x 3 languages x 2 themes x 2 viewports (1280 and 390 px) = **828 page loads** (before) and 828 (after).
  Per page: console errors and warnings, HTTP 4xx/5xx of the API, page-level horizontal overflow, raw i18n keys (`foo.bar`, `{{x}}`), controls without a name, dead links, `html lang`, page title, and untranslated long strings (same text in en and ru/kk).
  axe-core (WCAG 2.0/2.1/2.2 A and AA) on the English pages in both themes and both widths (345 page loads) and on the Russian light desktop page.
  All internal links found on the pages were opened once per role.
- **Extras script**: page title per route, touch targets (24 px and 44 px), charts with a text alternative (80 page loads).
- **Forms script**: nine odd values (empty, spaces, negative, zero, huge, many decimals, unicode, 400 characters, `<script>`) typed into the client, loan, product, user and search forms.
- **Cold start script**: the API container is paused while a page loads.
- **Code review** of `App.tsx`, `api/client.ts`, `main.tsx`, the pages and the i18n files for the quality bar of the prompt (states, errors, titles, motion, borrower clarity).
- Not checked: Safari, Firefox, a real phone, a screen reader (see `docs/KNOWN_ISSUES.md`).

## What the automated harness found (the same before and after)
| Check | Before | After |
|---|---|---|
| Console errors or warnings | 0 | 0 |
| API answers 4xx or 5xx while only reading pages | 0 | 0 |
| Page-level horizontal scroll (1280 and 390 px) | 0 | 0 |
| Raw i18n keys on screen | 0 | 0 |
| Controls without a name, dead links, broken internal links | 0 | 0 |
| `html lang` different from the chosen language | 0 | 0 |
| axe violations (WCAG A and AA, 345 page loads) | 0 | 0 |
| Distinct page titles over 80 page loads | **1** ("Microfinance IS" everywhere) | **17** |
| Untranslated long strings | 138 hits, all are names, bank references or text stored in the database (see K1) | same |
| Forms: odd values giving a 5xx or a stack trace | 0 | 0 |

The harness is clean because earlier audits already fixed what it can see. The findings below come from the cold-start test, the forms script and the code review.

## Findings
| ID | Role | Page | Problem | Sev | Status |
|---|---|---|---|---|---|
| QA-01 | all | every page | A sleeping API (Render free) gave a spinner for up to a minute and then a raw "cannot be reached" message. No explanation, no automatic retry. | P0 | **Fixed** `c367b41`: bar "The server is waking up" after 3 s (measured 3.1 s), GET retries itself, POST never repeats. e2e 17c, Vitest `polish.test.tsx` |
| QA-02 | all | every route | One browser title for all pages (extras: 1 distinct title) | P1 | **Fixed**: "Page name · Microfinance IS", follows the language. e2e 17a |
| QA-03 | all | any | A crash while drawing a page left a blank screen | P1 | **Fixed**: friendly 500 page with Try again. Vitest |
| QA-04 | all | any | No offline state | P1 | **Fixed**: "You are offline", pages retry when the network is back. Vitest |
| QA-05 | all | after the session ended | A short toast only; the login page did not say why | P1 | **Fixed**: "Your session expired. Log in again to continue." e2e 17b |
| QA-06 | all | styles | `prefers-reduced-motion` not respected | P1 | **Fixed** (index.css) |
| QA-07 | client | dashboard | No answer in one place to: how much do I owe, when is my next payment and how much, am I late | P1 | **Fixed**: three cards on top. e2e 17a, Vitest |
| QA-08 | client | demo bank | The success screen had no receipt; the failure screen had no next step | P1 | **Fixed**: receipt (bank reference, date, amount, new balance), "Next step" text. Vitest |
| QA-09 | client | loan page | The early payoff quote did not say "this is a quote, not a payment"; the pay card did not explain the demo bank step | P1 | **Fixed**. Vitest `uxClient` and `polish` |
| QA-10 | all | status badges, charts | English "Late" and "Overdue" for the same state; Kazakh "Кешіктірілді" and "Мерзімі өткен"; the overdue badge had no icon | P1 | **Fixed**: one word, icon for overdue, rejected, paid, closed, resolved. `docs/UI_GLOSSARY.md` |
| QA-11 | admin | backup | The page did not show when the last backup was made | P1 | **Fixed**: "Last backup: date, by whom" (one new field in the existing `/api/backup/` answer). Backend and Vitest tests |
| QA-12 | all | proxy errors | A 502, 503 or 504 page from the proxy (server starting) gave "Something went wrong" | P1 | **Fixed**: "The server is not ready yet" and GET retry. Vitest |
| QA-13 | collector | bank import | An amount written with look-alike digits (Arabic-Indic) was posted as money | P2 | **Fixed** `1f53193`. Backend test |
| QA-14 | all | 403 page | Only the number "403", no title | P2 | **Fixed**: "No access" title |
| QA-15 | all | database texts | Texts saved in the database (score reasons, audit details, unmatched reasons) stay in English in ru and kk | P2 | Open, K1 |
| QA-16 | all | lists vs details | Money: whole tenge in lists, two decimals in details | P2 | Open by decision, K2 |
| QA-17 | collector | bank import | "1000.123456789" is rounded to cents | P2 | Open by decision, K3 (test documents it) |
| QA-18 | all | tables | Standalone links are 20 px high | P2 | Open, K4 |
| QA-19 | all | phone | Language buttons 44x40 px | P2 | Open, K5 |
| QA-20 | admin | users | Password rules appear as one long sentence | P2 | Open, K9 |
| QA-21 | officer, risk | loan | Two officers deciding at the same instant: tested one after the other only | P1 | Open, K6 (the database trigger is the guard) |
| QA-22 | all | live site | The cold-start bar was not tested on the real Render instance | P1 | Open, K7: do it after the push |

## Counts
| | P0 | P1 | P2 |
|---|---|---|---|
| Found | 1 | 13 | 8 |
| Fixed | 1 | 11 | 2 |
| Open (see `docs/KNOWN_ISSUES.md`) | 0 | 2 (not yet verified, not defects found) | 6 |

Checks added: Vitest +18 (116 -> 134), backend +13 tests, e2e +3 (17a, 17b, 17c).
