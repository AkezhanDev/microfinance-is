# Defense checklist (final defense)

The final defense is in the Week 15 lecture: **10 minutes per team for everything** (slides, demo, questions).
The presentation is in English. On 20 December (online) we only upload the slides and the video.
Last update: 6 December 2026, after the checks on the real site.

## The 10 minutes

| Time | Slide | Who | What |
|---|---|---|---|
| 0:00 | Title | Akezhan | The team and the project (10 s) |
| 0:10 | Topic | Akezhan | The problem and the six steps of a loan (20 s) |
| 0:30 | Aim | Asset | One measurable sentence (20 s) |
| 0:50 | Objectives | Asset | Five objectives, each with a test (25 s) |
| 1:15 | Competitive analysis | Shugyla | Three real alternatives, six criteria (25 s) |
| 1:40 | SWOT | Shugyla | Four quadrants and the decision (25 s) |
| 2:05 | Use-case diagram | Abdik | 5 actors, 15 use cases (25 s) |
| 2:30 | ER diagram | Abdik | 8 tables with PK and FK (25 s) |
| 2:55 | AI agents | Akezhan | Three AI agents: they read, check and suggest; a person decides (25 s) |
| 3:20 | Live demo | Ayaulym, then Akezhan clicks | Transition (10 s), then 3 minutes, see `docs/DEMO_SCRIPT.md` |
| 6:30 | Questions | Everybody (AI questions: Akezhan) | Two random questions for each student, about 20 seconds per answer |

The exact words for every slide are in the speaker notes of the slides (SAY: the words, IF ASKED: the facts for questions).
Rehearse with a timer. If the slides take more than 3:40, cut the IF ASKED facts from the speech, not the demo.

## The rubric (40 points) and where we cover it

| Rubric item | Points | Where | Who |
|---|---|---|---|
| Topic | 1 | Slide 1 | Akezhan |
| Aim: one clear, specific, measurable sentence | 2 | Slide 2, `docs/AIM_AND_OBJECTIVES.md` | Asset |
| Objectives: 3–5 steps you can check | 2 | Slide 3: five objectives, each with the test that proves it | Asset |
| Competitive analysis: 2–3 real competitors, clear criteria | 3 | Slide 4: Mambu, Mifos X, KMF × six criteria, with sources; `docs/COMPETITORS_SWOT.md` | Shugyla |
| SWOT: all four quadrants and a decision | 2 | Slide 5 | Shugyla |
| Use-case diagram: 3+ actors, 5+ use cases | 2.5 | Slide 6: 5 actors, 12 use cases; full version `docs/diagrams/use-case.md` | Abdik |
| ER diagram: 5+ entities with PK and FK | 2.5 | Slide 7: 8 tables in crow’s-foot notation; full version `docs/erd.png`, `docs/diagrams/er.md` | Abdik |
| More than 5 working functions | 6 | Demo steps 1–3 and 6: score, AI review, maker-checker, two approvals, disbursement with a payment plan, chat | Akezhan, Ayaulym |
| Several languages (EN + KK/RU) | 3 | Demo step 5: EN → RU → KK | Akezhan, Ayaulym |
| Search over 2–3 data types | 3 | Demo step 4: clients, loans and payments in one search | Akezhan, Ayaulym |
| Admin panel with CRUD and roles | 3 | Demo step 6: create, edit, delete a user; the audit log | Akezhan, Ayaulym |
| Individual questions | 10 | Two random questions for each student, about any part | Everybody |
| Backup video, 2–3 minutes (mandatory) | — | Script in `docs/DEMO_SCRIPT.md`, recorded after a data reset | Ayaulym records, Akezhan clicks |

## Checked, with evidence

**VERIFIED** means we ran it and saw the result. **NOT VERIFIED** means we could not run it.

| What | Status and evidence |
|---|---|
| Functions of the loan cycle | VERIFIED: backend 808, Vitest 177, e2e 62 passed (1 skipped: screenshots only) on the final code; client1, officer1, risk, collector and admin checked on the real site on 6 December 2026 (officer2 has the same screens as officer1) |
| Three languages | VERIFIED: parity tests (`i18nParity.test.ts`, `test_translations_complete.py`); the Kazakh text was read and approved by a native speaker on 6 December 2026 |
| Search | VERIFIED: e2e `07`; on the real site the search by a name finds clients, loans and payments |
| Admin panel | VERIFIED: e2e `06`, `test_api_admin.py`, role matrix `test_api_access.py`; users and products checked on the real site |
| Business rules in the database | VERIFIED: `test_db_rules.py`, `test_db_rules_more.py`, `test_audit_round.py` break each rule in SQL; nine triggers listed in `docs/DATABASE.md` |
| Officer assistant (AI) | VERIFIED live on the real site on 6 December 2026: loan 105, “Written by AI”, flags and questions; golden set of 25 applications |
| Chat assistant (AI) | VERIFIED live on the real site on 6 December 2026: 17 questions (client and staff, EN/RU/KK, other people’s data, injection), every number equal to the pages; golden set of 28 questions |
| Unmatched rows with AI suggestion | VERIFIED: 44 golden rows (`reconcile_eval`), a live Groq run on 24 November 2026; the card opened on the real site on 6 December 2026 |
| GitHub Actions | VERIFIED: runs #20 and #21 green on 6 December 2026 |
| Offline backup | VERIFIED locally: download, change, `restore`, counts and checksums equal (3 December 2026, `docs/TEST_REPORT.md`). Restore on the real server: NOT VERIFIED (Render has no shell) |
| “The server is waking up” bar | VERIFIED locally with a paused API container (e2e `17-polish.spec.ts`). On the real site: NOT VERIFIED |
| Voice input | NOT VERIFIED on a real microphone; Kazakh voice not checked |
| Safari, Firefox, phone, screen reader | NOT VERIFIED beyond Chromium at 1440, 1024 and 390 px |

## Before the defense

- [ ] Push the last commits to GitHub and check that the Actions run is green.
- [ ] Render, service `mf55-api`: `DEMO_PASSWORD` has the demo password; `AI_CHAT_DAILY_TOKEN_BUDGET` is not set (the code default is 200 000 tokens a day).
- [ ] Two full rehearsals with a timer, each followed by a data reset.
- [ ] Record the backup video after a reset, then reset again.
- [ ] The morning of the defense: reset the data, open loan 105 once, check “Written by AI” (see `docs/DEMO_SCRIPT.md`).
- [ ] Export the slides as PDF. Keep the PDF and the video on the laptop and on a USB stick.
- [ ] 20 December: upload the slides and the video.
