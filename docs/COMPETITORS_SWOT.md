# Competitors and SWOT

The facts about competitors come from public pages (checked 3 December 2026). Vendor pages are marketing, so they show what the vendor claims.
Where we have no data, it says TODO.

## Competitors

| Competitor | They do well | Weak points (for a small school team like ours) | How we are different |
|---|---|---|---|
| **Mambu** (cloud lending platform; [mambu.com/lending](https://mambu.com/lending), [cloud banking platform](https://www.mambu.com/cloud-banking-platform)) | Cloud, API-first, configurable products and workflows, origination, servicing, arrears and collections, restructuring; works for consumer and SME lending, runs on AWS, Google Cloud or Azure (vendor claims). | A commercial platform for banks and lenders that build their own product on top: needs integration work and a licence. Price: TODO: check (not found in the pages we read). | A ready small system for one product line, easy to run with one command (`docker compose up`), with rules in the database and a demo in three languages. Much smaller: no multi-country, no partner ecosystem. |
| **KMF** (largest microfinance organization in Kazakhstan; [kmf.kz](https://ftp.kmf.kz/en/about/o-kompanii), [annual report 2022](https://kmf.kz/upload/iblock/093/u8i8kqqrw364o3by50oocuk4bf5bi7ii/KMF_AR_2022_EN.pdf)) | A real lender: 18 branches and 117 sales points (IFC, 2023), online access and a mobile app (annual report), a large share of rural borrowers. | It is a lender, not software we can use. Its internal system is not public. Loan terms and rates: TODO: check on kmf.kz. | We build the system a lender like this needs behind the counter: scoring with reasons, two approvals, bank import, late list. We have no real customers and no licence. |
| **Mifos X / Apache Fineract** (open source; [mifos.org](https://mifos.org/mifos-x/), [features](https://payments.mifos.org/features/)) | Free (Apache 2.0 for Fineract, Mozilla Public License 2.0 for Mifos X), customer, loan and account management, loan origination, web and mobile clients. | Big and general; it takes time to set up and learn. Kazakh interface: TODO: check. | Smaller and simpler: a team can read and explain all of the code. Built-in AI helper with strict limits. Kazakh interface from the start. |

## SWOT

| | Helpful | Harmful |
|---|---|---|
| **Inside** | **Strengths.** One loan end to end. Important rules in two places (code and database triggers, CHECK, UNIQUE). Role matrix tested on every route. Three languages. AI that only reads and cannot decide. About 730 backend, 160 frontend and 60 end-to-end tests. Runs with one command. | **Weaknesses.** The AI features were not checked with a live key on all three paths (see `AI_USAGE.md`). A client's own text is not in the application (no new field, no migrations in this phase). Kazakh text was written with AI and is not read by a native speaker. The voice input in Kazakh is not verified. Restore of a backup is a command, not a button. Some screens use more words than we wanted (`docs/KNOWN_ISSUES.md`). |
| **Outside** | **Opportunities.** Many small lenders still work in spreadsheets. Real bank statements could replace the CSV file. A native speaker can finish the Kazakh text. More AI checks with real keys. | **Threats.** Free AI limits can run out, so the chat may fall back to fixed rules. Render free sleeps after 15 minutes, so the first visit takes about a minute. Neon free has data and hour limits. A real lender would need a licence, data protection and an audit that we did not do. |
