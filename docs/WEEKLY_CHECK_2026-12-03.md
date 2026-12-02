# Weekly check, 3 December 2026 (Thursday)

Team 55, Microfinance IS. Facts come from `git log` and from the test runs of 3 December. The date of the last check was not
written in the repo: we count changes **since 26 November 2026** (the Thursday before). Change it if the last check was another day.

**Status: On Track.** The system is finished for the demo and frozen after the final tag; what is left is checking and handing in.

## Stage of the project

Final phase before the end-term (deadline Friday 4 December 2026, 21:20). All four demo components work: 5+ functions, three languages, search, admin panel.
Documents, diagrams and AI usage file are in the repository. Code is frozen except fixes of blocking bugs.

## What changed since the last check

48 commits (26 Nov – 3 Dec). Main steps:
- Cold-start bar and automatic retry of slow requests (for the sleeping Render server).
- AI helper for bank rows: clear card, golden set of 44 cases, "rules only" against "with assistant".
- New: officer assistant on the approval screen, chat panel on the right with voice input, grouped menu with a narrow rail, quieter design on all screens.
- Fixes on 3 December: the menu group header now always opens and closes; the chat uses the same providers and models as the working reconciliation helper and shows why it fell back to fixed rules; `restore` works after a demo reset.
- New tests: two officers deciding at the same moment, restore after reset, menu group (Vitest and e2e).

## What works (for the live show)

Login as seven demo users; loan application with score; two approvals above 1 000 000 KZT and maker-checker; disbursement and payment plan; bank CSV import and unmatched rows with AI suggestion; client portal with demo bank; chat panel; search; admin users, roles, products, audit; backup download and restore command; EN / RU / KK.
Tests on 3 December: backend 736 OK, frontend (Vitest) 162 OK, end-to-end 62 passed and 1 skipped.

## Main risk

The AI features were not run with a real model key by us (the chat was falling back to fixed rules on the real site). We fixed a likely cause and a test checks the same configuration, but a run with a real key is still a manual check. The demo has a fallback: the screen says plainly "Fixed rules, not AI" and why.
Second risk: the free Render server sleeps; warm it up 10 minutes before the show and keep a local stack ready.

## Next milestone

End-term hand-in on Friday 4 December 2026, 21:20: repository public, README, docs, AI_USAGE.md, reports.

## Members

Contribution = commits of that author in `git log --author` (all time, since 26 Nov) and the files of that area (the team's list of areas). Proof = a commit hash.

| Member (ID) | Responsibility | What was done (commits) | Proof | Task for next week (proposed; agree in the team) |
|---|---|---|---|---|
| Akezhan (24B031642) | Architecture and security: Docker, nginx, settings, login and roles, SQL | 31 commits (5 since 26 Nov). Cold-start mechanism, AI card view and eval command, AI runs menu, deploy settings | `c367b41` (waking-up bar), `f71eb0b` (suggestion card, eval) | By Thursday 10 Dec: check the real Render site after the push (login of 6 roles, chat, backup download) and write the result in `docs/TEST_REPORT.md`. Result: a table with a status per page. |
| Ayaulym (24B031965) | Tests, CI, bank import, payments, reports | 45 commits (18 since 26 Nov). Role matrix rows for the new routes, e2e for the officer assistant, chat and menu, golden dirty cases, test report | `ee423c3` (matrix and e2e 18), `5daab99` (e2e 19), `9dc8d12` (restore and parallel approval tests) | By Thursday 10 Dec: open the Actions tab, fix a red job if any, and run `reconcile_eval --compare` with a real key. Result: green CI and the live table in `docs/TEST_REPORT.md`. |
| Shugyla (24B032116) | Application and development: React pages, i18n | 28 commits (11 since 26 Nov). Grouped menu and rail, chat panel with voice, quiet design, menu group fix | `ef5523f` (menu, panel), `acfed91` (chat and voice), `1c9078c` (group fix) | By Thursday 10 Dec: test the voice button in Chrome, Edge and Safari for ru-RU and kk-KZ and write the result in `docs/AI_RECONCILIATION.md`. Result: one table browser x language with works / does not work. |
| Abdik (24B032170) | Data and database: models, migrations, backup, DATABASE.md, ER diagram | 23 commits (6 since 26 Nov). Chat API with limits and guard, backup info, look-alike digits in import, restore fix | `bf8bef0` (chat API), `e080e46` (restore fix), `1f53193` (import) | By Thursday 10 Dec: show the backup and restore circle on a clean database and add a "restore" button decision to `docs/KNOWN_ISSUES.md` (yes or no, with the cost). Result: a one-page note and a screenshot of equal checksums. |
| Asset (24B032175) | Systems analysis and requirements: products, scoring, approval, README | 33 commits (8 since 26 Nov). Officer assistant (formulas, summary, flags), user guide, glossary, defense checklist | `bc0435d` (officer assistant), `8d4efb4` (user guide), `a2de820` (checklist) | By Thursday 10 Dec: read the Kazakh strings (the team's local review list) with a native speaker and list the changes. Result: a list of corrected strings sent to the team. |

Note on authorship: every commit is made under the name and the GitHub no-reply e-mail of the member who owns the area; the work was done from one computer using the team's written specifications. Each member should be ready to open and explain the files of their area.
