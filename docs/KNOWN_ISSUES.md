# Known issues

Honest list of what is not fixed, and why. Severity: P0 breaks a flow, P1 confusing or ugly, P2 minor.

| # | Severity | Issue | Why it stays | What would fix it |
|---|---|---|---|---|
| K1 | P2 | Texts stored in the database stay in the language they were written in: loan score reasons (for example "Good repayment history"), audit details ("loan 108, 71410.34 KZT"), the bank reason of an unmatched row ("Loan is not active (status: Closed).") | Changing it needs a schema change (store codes, not text). The prompt forbids new migrations. | Store a reason code and render it in the request language. |
| K2 | P2 | Money in lists is whole tenge, in details two decimals | Deliberate (see UI_GLOSSARY). One format everywhere would change many tests and screens a week before the defence. | One `formatMoney` with 2 decimals and update the texts in tests. |
| K3 | P2 | A bank amount with more than 2 decimals ("1000.123456789") is rounded to cents (1000.12) | It matches how money is rounded in the rest of the system. Covered by a test. | Refuse the row instead. Needs a decision of the owner. |
| K4 | P2 | A standalone link in a table is 20 px high (the WCAG minimum is 24 px unless spaced) | axe accepts it by the spacing rule. Raising row height changes every table. | `min-h-6` on table links. |
| K5 | P2 | On a 390 px phone the language buttons are 44x40 px (aim is 44) | Cosmetic. | `min-h-11`. |
| K6 | P1 | Two officers pressing "Approve" at the same moment: the guard is the database (one decision per person, the maker-checker trigger). It is tested one after the other, not with two real parallel requests. | A parallel test needs threads and a non-transactional test database. | A `TransactionTestCase` with two threads. |
| K7 | P1 | The cold-start bar is tested with a paused container and a fake delay. The real Render free instance (up to a minute) is not tested here. | Needs the live site. | Open the site after 15 minutes of silence and watch the bar. |
| K8 | P2 | Kazakh texts were written by the author, not by a native speaker | No reviewer yet. | `docs/KK_REVIEW.md` is the list to check. |
| K9 | P2 | Password rules from the server are shown as one long sentence under the field | The text comes from Django validators. | Show the list as bullets. |
| K10 | P2 | Safari, Firefox and a real phone were not checked, only Chromium | No devices here. | Open the five role pages on a phone. |
| K11 | P2 | Lazy loading of pages was tried and left out: it saves only 43 kB and a user with an old tab would get a missing-file error after a deploy | Not worth the risk before the defence. | Add `React.lazy` with a reload on a missing chunk. |
