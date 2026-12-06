# UI glossary

One word for one thing, in every page and in every language. If you add a text, use these words.
Source of the texts: `frontend/src/i18n/{en,ru,kk}.json` (screens) and `backend/locale/` (messages from the server).

| Idea | English | Русский | Қазақша | Rule |
|---|---|---|---|---|
| A loan | Loan | Кредит | Несие | Never "credit" or "borrowing". |
| A person who owes money | Client (staff screens), "I" and "my" (borrower screens) | Клиент | Клиент | Not "customer" and not "borrower" in the UI. |
| A request for a loan | Application (status: Applied) | Заявка | Өтінім | Becomes a loan after approval. |
| One scheduled part of the plan | Installment (staff). The borrower sees "payment": "Next payment", "Payment 3" | Взнос (staff). Для клиента: «платёж» | Төлем | "Payment" for the borrower means the next installment. A `payments` row is money that arrived. |
| Money that arrived | Payment | Платёж | Төлем | Immutable. A row of the `payments` table. |
| Not paid by the due date | Overdue | Просрочен / просрочено | Мерзімі өткен | One word in all badges, cards and charts. Always icon + text, never colour alone. The collector screen keeps its name "Late clients". |
| Money still to pay on a loan | Balance | Остаток | Қалдық | Read from the database view, never stored. |
| The loan amount before interest | Principal | Основной долг | Негізгі борыш | |
| Paying everything before the end | Early payoff (button: "Close the loan early") | Досрочное погашение | Мерзімінен бұрын өтеу | The screen shows a **quote**: it is not a payment. |
| Parts of the early payoff | Already due + Principal of future installments + Fee = To pay now | Уже к оплате + Основной долг будущих взносов + Комиссия = К оплате сейчас | | Same order everywhere. |
| Giving the money to the client | Disburse | Выдать | Беру | Only after approval. Creates the payment plan. |
| A bank row we could not match | Unmatched payment (menu: Unmatched) | Нераспознанный платёж | Танылмаған төлем | The person decides: Apply or Ignore. |
| The AI helper | AI suggestion | Подсказка ИИ | ЖИ ұсынысы | It only suggests. A person presses Apply. |
| Second person checks | Approval. "Needs 2 approvals" (BR-01) | Одобрение | Мақұлдау | The creator of a loan cannot decide on it. |
| The demo bank | Demo bank (badge DEMO) | Демо-банк | Демо-банк | "No real money moves." |
| Currency | `1 234.50 KZT` (number, space, code) | `1 234.50 KZT` | `1 234.50 KZT` | The code `KZT` is the same in all languages. |

## Numbers and dates
- Thousands are separated by a space: `1 111 614`.
- Lists and cards show whole tenge (`formatMoney`, rounded). Details, receipts, quotes and forms show two decimals (`formatMoney2`). This is a decision: a list must be easy to scan, a receipt must be exact.
- Dates are `dd.mm.yyyy`, time `hh:mm` (Almaty). No ISO text on screen.
- "Due in N days" / "Overdue by N days" comes from one component (`DueNote`).

## Statuses (one badge, `StatusBadge`)
Applied, Approved, Rejected, Disbursed, Closed, Pending, Paid, Overdue, Restructured, Open, Resolved, Dismissed.
Overdue, Rejected, Paid, Closed and Resolved carry an icon next to the text. A raw value is never shown (the code is only in a tooltip of the audit log).

## Tone
- Short sentences, plain words, no codes. Say what will happen before an irreversible button.
- An error says what happened and what to do next. The server text is translated (gettext); the browser adds a Try again button.

## Frame and design rules (Prompt 9)
- Menu on the left in groups: Work, Payments, Analytics, System (closed at the start; products, users, audit, backup and AI runs for the admin). A group shows only what the role has. The menu folds into a 64 px rail by hand or when the assistant panel is open on a wide screen; the choice is saved.
- Assistant panel on the right, about 380 px, opened with the robot button or Ctrl + /. Below 1280 px it slides over the page, on a phone it fills the screen. Esc closes it.
- Four font sizes (14, 16, 20, 28). One main button per screen: the others are secondary or ghost. Cards and tables have a border and one light shadow (the `--shadow-card` token).
- Colour: one brand colour for actions. Green, amber and red only for statuses and verdicts. Purple and the sparkle icon only for text a model wrote; the green shield only for what the code checked.
- A title and at most one short line. Longer help is behind a "?" (`InfoTip`). Tables show at most 6 columns; the rest are in the "Columns" menu (kept per table).
- Empty state: a title, one line, at most one action. Loading: grey bars. Errors: a plain sentence and a retry button. A sleeping server and no network have a bar at the top.
| Answer written by a model | Written by AI | Написано ИИ | ЖИ жазды | Purple label, only for AI. |
| Answer written by fixed rules | Fixed rules, not AI | Фиксированные правила, не ИИ | Тіркелген ережелер, ЖИ емес | Grey label. A small grey line under it says why the AI did not answer. |
| The assistant panel | Assistant (chat) | Помощник (чат) | Көмекші (чат) | Right side, Ctrl + /. Reads data, never changes it. |
