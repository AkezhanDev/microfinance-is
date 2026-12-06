# Competitors and SWOT

The facts about competitors come from their public pages (read on 3 December 2026). Vendor pages are marketing,
so they show what the vendor claims. "Not public" means we did not find it in those sources.

## Competitors

Three real alternatives a small lender in Kazakhstan has: a commercial cloud platform, a free open-source system,
and the in-house system of the biggest local lender.

| Criterion | **Mambu** (cloud lending platform) | **Mifos X / Apache Fineract** (open source) | **KMF** in-house system (largest microfinance organization in Kazakhstan) | **Microfinance IS** (our system) |
|---|---|---|---|---|
| What it is | Commercial SaaS for banks and lenders, API-first | Free core banking and loan software | A lender's own internal system | A ready system for one loan product line |
| Cost to start | Licence; price not public | Free (Apache 2.0 / MPL 2.0), hosting and setup are on you | Not for sale | Free plans (Render + Neon); runs with `docker compose up` |
| Time to set up | Integration project | Large and general: setup and learning take time | - | Minutes: one command, demo data included |
| Loan flow | Origination, servicing, arrears, restructuring | Clients, loans, accounts, origination | Branches, online access, mobile app | Application, score, two approvals, disbursement, payments, early close, restructuring, late list |
| Rules inside the database | Not public | Not public | Not public | Yes: triggers, CHECK, UNIQUE, balance as a view |
| Kazakh interface | Not public | Not public | Not public | Yes: EN / RU / KK, checked by a native speaker |
| AI helper | Not public | Not public | Not public | Yes, read-only: bank rows, loan review, chat; a person decides |

Sources: [mambu.com/lending](https://mambu.com/lending), [Mambu cloud banking platform](https://www.mambu.com/cloud-banking-platform),
[mifos.org/mifos-x](https://mifos.org/mifos-x/), [Mifos features](https://payments.mifos.org/features/),
[kmf.kz about](https://ftp.kmf.kz/en/about/o-kompanii), [KMF annual report 2022](https://kmf.kz/upload/iblock/093/u8i8kqqrw364o3by50oocuk4bf5bi7ii/KMF_AR_2022_EN.pdf).

## SWOT

| | Helpful | Harmful |
|---|---|---|
| **Inside** | **Strengths.** One loan end to end. Business rules in two places (code and database). Every route tested for every role. Three languages. AI that only reads and cannot decide. 808 backend, 177 frontend and 62 end-to-end tests. Runs with one command. | **Weaknesses.** A small product line only (no multi-branch, no accounting). The free AI plan answers about 4 chat questions a minute. Restore of a backup is a server command, not a button. Voice input in Kazakh not checked on a real phone. |
| **Outside** | **Opportunities.** Many small lenders in Kazakhstan still work in spreadsheets. Real bank statements could replace the CSV file. A paid AI plan removes the limits for a few dollars a month. | **Threats.** Free hosting sleeps after 15 minutes (the first visit takes about a minute). Big platforms (Mambu, Mifos X) are much richer in features. A real lender needs a licence, personal-data protection and an audit. |

## Decision

**Go on as a simple, safe system for small lenders that now work in spreadsheets.** Use the strengths (one command to run,
rules the database itself protects, Kazakh interface) against the spreadsheet habit, and do not compete with Mambu or Mifos X on features.
Next steps from the weaknesses and threats: import real bank statements, move to a paid AI plan and hosting that does not sleep,
and prepare for a licence and a personal-data audit before any real customer.
