-- ECReady initial schema. Run in the Supabase SQL editor (or `supabase db push`).
--
-- The FastAPI backend connects as the postgres role, which bypasses RLS, and scopes every
-- query to the caller's party itself. RLS is the backstop for anything that talks to the
-- database with the anon/authenticated keys (e.g. the browser), so it is enabled on every
-- table AFTER the table exists, and bank tokens are readable by nobody but the backend.

create table parties (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  ec_ref text unique,
  is_accounting_unit boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table party_users (
  id uuid primary key references auth.users (id) on delete cascade,
  party_id uuid not null references parties (id) on delete cascade,
  role text not null default 'treasurer',
  full_name text,
  email text,
  created_at timestamptz not null default now()
);
create index party_users_party_id_idx on party_users (party_id);

create table bank_connections (
  id uuid primary key default gen_random_uuid(),
  party_id uuid not null unique references parties (id) on delete cascade,
  provider text not null default 'truelayer',
  access_token text not null,   -- encrypted by the backend
  refresh_token text,           -- encrypted by the backend
  expires_at timestamptz not null,
  last_synced_at timestamptz,
  created_at timestamptz not null default now()
);

create table transactions (
  id uuid primary key default gen_random_uuid(),
  party_id uuid not null references parties (id) on delete cascade,
  external_id text not null,
  amount numeric(12, 2) not null,        -- positive = in, negative = out
  currency text not null default 'GBP',
  description text,
  counterparty text,
  date date not null,
  ec_category text,
  category_source text check (category_source in ('rule', 'manual')),
  is_categorised boolean not null default false,
  created_at timestamptz not null default now(),
  unique (party_id, external_id)
);
create index transactions_party_date_idx on transactions (party_id, date);

create table ec_returns (
  id uuid primary key default gen_random_uuid(),
  party_id uuid not null references parties (id) on delete cascade,
  return_type text not null default 'quarterly_donations',
  period_start date not null,
  period_end date not null,
  status text not null default 'draft' check (status in ('draft', 'filed')),
  total_donations numeric(12, 2),
  total_expenditure numeric(12, 2),
  filed_at timestamptz,
  ec_submission_ref text,
  created_at timestamptz not null default now(),
  check (period_end >= period_start)
);
create index ec_returns_party_idx on ec_returns (party_id);

create or replace function set_updated_at() returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end $$;

create trigger parties_updated_at before update on parties
  for each row execute function set_updated_at();

-- Row Level Security ---------------------------------------------------------

alter table parties enable row level security;
alter table party_users enable row level security;
alter table bank_connections enable row level security;
alter table transactions enable row level security;
alter table ec_returns enable row level security;

-- The party the signed-in user belongs to. security definer avoids recursive RLS on party_users.
create or replace function my_party_id() returns uuid
  language sql stable security definer set search_path = public as $$
  select party_id from party_users where id = auth.uid()
$$;

create policy "read own party" on parties
  for select to authenticated using (id = my_party_id());

create policy "read own membership" on party_users
  for select to authenticated using (id = auth.uid());

create policy "read own transactions" on transactions
  for select to authenticated using (party_id = my_party_id());

create policy "read own returns" on ec_returns
  for select to authenticated using (party_id = my_party_id());

-- bank_connections: RLS on with no policies, so only the backend (postgres role) can read it.
-- All writes go through the backend, so there are no insert/update/delete policies.
