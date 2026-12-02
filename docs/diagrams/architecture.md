# Architecture diagram

```mermaid
flowchart LR
    browser["Browser<br/>React + TypeScript (Vite build)"]
    subgraph render [Render free plan]
        web["mf55-web<br/>static site, rewrites /api /admin /static"]
        api["mf55-api<br/>Django REST + gunicorn<br/>WhiteNoise for static files"]
    end
    db[("PostgreSQL 16 on Neon<br/>triggers, CHECK, UNIQUE, views")]
    groq["Groq<br/>openai/gpt-oss-120b"]
    mistral["Mistral<br/>mistral-small-latest (fallback)"]
    csv[/"Bank CSV file<br/>uploaded by the collector"/]

    browser -->|HTTPS| web
    web -->|"/api/*"| api
    api -->|SQL| db
    csv -->|"POST /api/payments/import/"| api
    api -->|"AI helper: reconciliation, officer review, chat"| groq
    api -.->|"only if Groq fails"| mistral
```

Local run (`docker compose up --build`): nginx (frontend container) replaces the Render static site,
and `db` is a PostgreSQL 16 container instead of Neon. See `docs/ARCHITECTURE.md`.

The AI providers get only data that is allowed by the code (no IIN, no name, no phone). If a provider fails,
fixed rules answer and the screen says so.
