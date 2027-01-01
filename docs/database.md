# Database design

TursoDB, reached only by the API. Times are Unix seconds in UTC. Passwords, and the secrets
in sessions and emailed links, are stored only as hashes.

## Built in iteration 1

```mermaid
erDiagram
    users ||--o{ sessions : "signs in"
    users ||--o{ password_resets : "asks for"
    users {
        text id PK
        text email UK "lower case, confirmed"
        text password_hash
        text role "graduate, employer or admin"
        int created_at
    }
    pending_registrations {
        text id PK
        text email
        text password_hash
        text role "graduate or employer"
        text token_hash UK
        int created_at
        int expires_at
    }
    sessions {
        text token_hash PK
        text user_id FK
        int created_at
        int expires_at
    }
    password_resets {
        text token_hash PK
        text user_id FK
        int expires_at
    }
    attempts {
        text kind "sign_in, register or reset"
        text email
        int created_at
    }
```

A registration waits in `pending_registrations` until its emailed link is used, and only then
becomes a row in `users`. Each registration keeps its own password, so confirming an address
never activates a password that someone else chose for it.

`attempts` limits sign-ins to 5 failures per address in 15 minutes, and emails to 5 per
address in an hour.

## Draft for later iterations

Not built. Each table is settled at the start of the iteration that needs it.

```mermaid
erDiagram
    users ||--o| graduate_profiles : "iteration 2"
    users ||--o| employers : "iteration 3"
    employers ||--o{ jobs : "iteration 3"
    jobs ||--o{ applications : "iteration 4"
    graduate_profiles ||--o{ applications : "iteration 4"
    graduate_profiles {
        text user_id PK, FK
        text full_name
        text phone
        text college
        text degree
        int graduation_year
        text resume_key "where the file is stored"
        text verification "unchecked, verified or refused"
    }
    employers {
        text user_id PK, FK
        text company_name
        text website
        text approval "waiting, approved or refused"
    }
    jobs {
        text id PK
        text employer_id FK
        text title
        text description
        text location
        int closes_at
        text status "draft, open or closed"
    }
    applications {
        text id PK
        text job_id FK
        text graduate_id FK "one application per job"
        text status
        int created_at
    }
```
