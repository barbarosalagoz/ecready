# ECReady

Bank feed → Electoral Commission categories → quarterly donation report, for UK party treasurers.

- `backend/`: FastAPI. Auth (Supabase JWT), TrueLayer bank connection, categoriser, return builder and PDF.
- `frontend/`: Next.js 16 + Tailwind. Landing page, magic-link login, dashboard.
- `supabase/migrations/001_initial.sql`: schema plus row-level security.

## Run it locally in demo mode (no accounts needed)

Demo mode uses a fixed test user and a fictional bank feed, so you can click through the whole flow today.

```bash
cd backend
python -m venv .venv && .venv/Scripts/activate   # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
DEMO_AUTH=true uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000, click **Start your free trial**, then **Continue in demo mode**.

Tests: `cd backend && pytest`

> Windows note: keep the project at a short path (e.g. `C:\code\ecready`). Python fails to import
> files whose full path is over 260 characters unless Windows long paths are enabled.

## Going live

1. **Supabase**: create a project (EU region), run `supabase/migrations/001_initial.sql` in the SQL editor,
   enable Email (magic link) auth, and add `https://<your-domain>/api/auth/callback` to the redirect URLs.
2. **TrueLayer**: create a console app, add `https://<api-domain>/banks/callback` as a redirect URI, and
   test against the sandbox "Mock" bank before switching `TRUELAYER_SANDBOX=false`.
3. **Backend on Railway**: deploy `backend/` (Dockerfile included). Set the variables from
   `backend/.env.example`, with `DEMO_AUTH=false` and a long random `APP_SECRET`.
4. **Frontend on Vercel**: deploy `frontend/` with the variables from `frontend/.env.local.example`.

## Where this differs from the setup guide, and why

| Guide | Built | Why |
|---|---|---|
| `alter table … enable row level security` before the tables exist | RLS enabled after creation, with per-party policies | `if exists` on missing tables does nothing, so RLS would never have been on |
| `EC_API_KEY`, one-click filing | PDF summary plus "mark as filed"; no EC key | The EC has no public filing API. Returns go through PEF Online. |
| Global `external_id unique` | Unique per party | Two parties' banks can reuse transaction ids |
| Bank tokens in `parties.bank_connection_id` | `bank_connections` table, tokens encrypted, no RLS read policy | Refresh tokens to a party bank account should never reach a browser |
| Alembic | One SQL migration; SQLite auto-create for local | Supabase owns the schema (auth.users FK). Add Alembic when the schema starts changing. |

## Compliance rules encoded (checked against EC guidance on 1 Nov 2026)

In `backend/app/services/ec_filing.py`:

- Donations of £500 or less are ignored for permissibility and aggregation.
- Central party: report when one source's donations exceed £11,180 in a calendar year, then each further £2,230.
- Accounting units: £2,230 for both.
- Quarterly reports are due 30 days after quarter end. A nil report is needed when nothing is reportable,
  until four nil reports in a row make the party exempt.
- Accounting units don't file separately: the central party treasurer reports for them.
- Unexplained money in is categorised as a donation by default, so it gets checked rather than missed.

The pilot does not yet cover donor addresses or status (individual, company, etc.), loans (which aggregate with
donations), returned impermissible donations (always reportable), the Q4 end-of-year sweep for parties with
accounting units, the annual statement of accounts, campaign spending returns, or weekly reports during a UK
general election.
