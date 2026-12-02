# Use-case diagram

Actors are the five roles of the system (`backend/loans/models.py`, class `Role`). Use cases come from the real API routes
(`backend/loans/api/urls.py`); the role matrix test (`backend/loans/tests/test_api_access.py`) checks who may call what.

```mermaid
flowchart LR
    client([Client])
    officer([Loan officer])
    risk([Risk manager])
    collector([Collector])
    admin([Admin])
    bank([Bank file / demo bank])

    subgraph system [Microfinance IS]
        direction TB
        UC1(See my loans and balance)
        UC2(Pay or close a loan in the demo bank)
        UC3(Ask the chat assistant)
        UC4(Create client and loan application)
        UC5(Approve or reject a loan, two approvals above 1 000 000 KZT)
        UC6(Read the AI review of an application)
        UC7(Disburse a loan, payment plan is created)
        UC8(Request restructuring)
        UC9(Decide restructuring)
        UC10(Import bank file)
        UC11(Resolve unmatched payment, with AI suggestion)
        UC12(See late clients and export CSV)
        UC13(Search clients, loans, payments)
        UC14(See reports: PAR30, portfolio)
        UC15(Manage users, roles, products)
        UC16(Download backup, read audit log)
    end

    client --- UC1
    client --- UC2
    client --- UC3
    officer --- UC4
    officer --- UC5
    officer --- UC6
    officer --- UC7
    officer --- UC8
    officer --- UC13
    officer --- UC3
    risk --- UC5
    risk --- UC9
    risk --- UC14
    risk --- UC13
    collector --- UC10
    collector --- UC11
    collector --- UC12
    admin --- UC15
    admin --- UC16
    admin --- UC14
    admin --- UC7
    bank --- UC10
    bank --- UC2
```

Notes
- Maker-checker: the officer who created a loan cannot decide on it.
- The collector sees only the late list (a database view), no chat, no client details.
- The AI review and the chat only read data and write a short text. A person decides.
