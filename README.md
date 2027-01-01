# Placement-Portal

Pune University Placement Portal: a website where graduates of Savitribai Phule Pune
University find and apply for jobs posted by approved employers.

| Folder | What it is |
| --- | --- |
| `api` | The API, in Python with FastAPI. It owns accounts, sessions and all data. |
| `website` | The website, in Next.js. It shows pages and passes requests to the API. |
| `docs` | The [database design](docs/database.md). |

## Set up your computer

Install [Python 3.13](https://www.python.org/downloads/) and
[Node.js 24](https://nodejs.org/) (24.15 or later). The commands below are for Windows
PowerShell, including the terminal in PyCharm. On macOS or Linux, write
`.venv/bin/python` in place of `.venv\Scripts\python`.

From the folder that holds this file:

```powershell
cd api
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
cd ..\website
npm install
npx playwright install chromium
```

In PyCharm, choose `api\.venv` as the project's Python interpreter and mark `api` as a
Sources Root.

## Start the portal

Use two terminals.

```powershell
cd api
.venv\Scripts\python -m uvicorn app.main:create_app --factory --reload
```

```powershell
cd website
npm run dev
```

Open <http://localhost:3000>. Use `localhost`, in Chrome, Edge or Firefox: the sign-in
cookie is only sent over a secure connection, and those browsers make an exception for
`localhost`.

No settings are needed to begin. Data goes into `api/data/portal.db`, and emails are
written to `api/outbox` as text files instead of being sent. **To confirm an account
you registered, open the newest file there and follow the link in it.**

## Create an admin

Nobody can register as an admin on the website. Someone who can reach the database runs:

```powershell
cd api
.venv\Scripts\python -m app.create_admin someone@example.com
```

## Run the tests

| Tests | Command | Folder | Copy from |
| --- | --- | --- | --- |
| API (unittest) | `.venv\Scripts\python -m unittest` | `api` | `tests/test_health.py` |
| Website pieces (Vitest) | `npm test` | `website` | `src/components/form.test.tsx` |
| Whole journeys (Playwright) | `npm run e2e` | `website` | `e2e/example.spec.ts` |

They also run on every push. Every test uses a throwaway database: in test mode the API
refuses to start with a TursoDB address.

## Settings

Settings are environment variables. Each folder has an `.env.example` that explains them;
copy it to `api/.env` or `website/.env.local` to change something. Git ignores both
copies. Never commit keys or passwords: this repository is public.

**TursoDB.** Set `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`, then bring the database up to
date with `.venv\Scripts\python -m app.migrate`. Without them, the API uses a local SQLite
file, which understands the same SQL.

**Email.** Set `EMAIL_BACKEND=smtp` and the `SMTP_` settings from any provider that offers
SMTP, such as Amazon SES or Resend.

**Production.** Set `APP_ENV=production`. The API then refuses to start without TursoDB, real
email and an `https://` website address. Run `app.migrate` before starting a new version.

## Change the database

Add the next numbered file to `api/app/migrations`, such as `0002_profiles.sql`. Do not
edit a file that has already been applied. Migrations run by themselves when the API starts,
except in production.
