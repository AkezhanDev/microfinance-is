# ER diagram

Source of truth: `backend/loans/models.py` (tables as in `db_table`). `loan_balances` is a database view, not a table.
`auth_user` is the Django login table. Cardinality: `||--o{` means one to many.

```mermaid
erDiagram
    auth_user ||--o| clients : "login of a client"
    auth_user ||--o| employees : "login of an employee"
    clients ||--o{ loans : "has"
    employees ||--o{ loans : "creates (officer)"
    loan_products ||--o{ loans : "type of"
    loans ||--o{ loan_decisions : "gets"
    employees ||--o{ loan_decisions : "makes"
    loans ||--o{ installments : "payment plan"
    loans ||--o{ payments : "receives"
    loans ||--o{ payment_intents : "demo bank request"
    loans ||--o{ loan_changes : "restructuring"
    loans ||--|| loan_balances : "view"
    payments |o--o| payment_intents : "paid by"
    payments |o--o| unmatched_payments : "resolved into"
    unmatched_payments ||--o{ ai_reconcile_runs : "AI suggestion runs"
    auth_user ||--o{ audit_log : "does"

    clients {
        int client_id PK
        string iin UK
        string full_name
        string phone
        string city
        decimal monthly_income_kzt
        int user_id FK
    }
    employees {
        int employee_id PK
        int user_id FK
        string full_name
        string role
    }
    loan_products {
        int product_id PK
        string name UK
        decimal rate_percent
        decimal min_amount_kzt
        decimal max_amount_kzt
        int min_term_months
        int max_term_months
        bool is_active
    }
    loans {
        int loan_id PK
        int client_id FK
        int officer_id FK
        int product_id FK
        decimal amount_kzt
        int term_months
        decimal rate_percent
        string status
        date disbursed_at
        int score
    }
    loan_decisions {
        int decision_id PK
        int loan_id FK
        int employee_id FK
        string decision
        string comment
        datetime decided_at
    }
    installments {
        int installment_id PK
        int loan_id FK
        int number
        date due_date
        decimal principal_kzt
        decimal interest_kzt
        decimal amount_due_kzt
        decimal paid_kzt
        string status
    }
    payments {
        int payment_id PK
        int loan_id FK
        decimal amount_kzt
        date paid_at
        string bank_ref UK
        int posted_by_id FK
    }
    unmatched_payments {
        int unmatched_id PK
        string bank_ref UK
        string reason
        string status
        int resolved_by_id FK
        int resolved_payment_id FK
    }
    payment_intents {
        int intent_id PK
        int loan_id FK
        string kind
        decimal amount_kzt
        string code UK
        string status
        int payment_id FK
    }
    loan_changes {
        int change_id PK
        int loan_id FK
        int requested_by_id FK
        int decided_by_id FK
        string status
        int old_term_months
        decimal remaining_kzt
    }
    audit_log {
        int log_id PK
        int user_id FK
        string action
        string object_type
        string object_id
        datetime created_at
    }
    ai_reconcile_runs {
        int run_id PK
        int unmatched_id FK
        int created_by_id FK
        string mode
        string provider
        string model
        string action
        string confidence
    }
    loan_balances {
        int loan_id PK
        decimal total_due
        decimal total_paid
        decimal balance
        decimal overdue_amount
        int days_past_due
    }
```

Notes
- `loan_decisions` and `payments` are locked by triggers: no UPDATE, no DELETE.
- `loan_balances` is a view: the balance is never stored.
- `ai_reconcile_runs.loan_id` is a plain number on purpose (no link to `loans`).
- The picture of the first version of the diagram is `docs/erd.png`.
