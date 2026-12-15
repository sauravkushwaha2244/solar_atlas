create table public.solar_assessments (id uuid primary key default gen_random_uuid(), owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade, title text not null check(length(title) between 1 and 160), scenario jsonb not null, created_at timestamptz not null default now());
create index solar_assessments_owner on public.solar_assessments(owner_id);
alter table public.solar_assessments enable row level security;
revoke all on public.solar_assessments from public, anon, authenticated;
grant select, insert on public.solar_assessments to authenticated;
create policy read_own on public.solar_assessments for select to authenticated using ((select auth.uid())=owner_id);
create policy save_own on public.solar_assessments for insert to authenticated with check ((select auth.uid())=owner_id);
