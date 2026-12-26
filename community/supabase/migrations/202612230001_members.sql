begin;
create table public.members (
  id uuid primary key references auth.users(id) on delete cascade,
  nickname text not null check (nickname ~ '[^[:space:]]'),
  active boolean not null default false
);

create table public.comments (
  id uuid primary key default gen_random_uuid(),
  page_id text not null check (page_id ~ '[^[:space:]]'),
  author_id uuid not null default auth.uid() references public.members(id) on delete cascade,
  body text not null check (body ~ '[^[:space:]]'),
  created_at timestamptz not null default now(),
  hidden boolean not null default false
);
create index comments_page_time on public.comments(page_id, created_at, id) where not hidden;
create index comments_author on public.comments(author_id);

create table public.applications (
  id uuid primary key default gen_random_uuid(),
  email text not null check (email ~ '[^[:space:]]'),
  nickname text not null check (nickname ~ '[^[:space:]]'),
  created_at timestamptz not null default now(),
  status text not null default 'pending' check (status in ('pending','approved','rejected'))
);

alter table public.members enable row level security;
alter table public.comments enable row level security;
alter table public.applications enable row level security;
revoke all on public.members, public.comments, public.applications from public, anon, authenticated, service_role;
grant select, insert, update, delete on public.members, public.applications to service_role;
grant select, update(hidden) on public.comments to service_role;

-- Keep this schema outside the Data API exposed schemas.
create schema member_hub_private;
revoke all on schema member_hub_private from public, anon, authenticated;
grant usage on schema member_hub_private to authenticated;
create function member_hub_private.is_active() returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (select from public.members where id = auth.uid() and active)
$$;
revoke all on function member_hub_private.is_active() from public, anon, authenticated;
grant execute on function member_hub_private.is_active() to authenticated;



grant select(id,page_id,body,created_at) on public.comments to anon, authenticated;
grant insert(page_id, body), delete on public.comments to authenticated;
create policy read_visible on public.comments for select to anon, authenticated using (not hidden);
create policy post_own on public.comments for insert to authenticated
  with check (author_id = (select auth.uid()) and not hidden and (select member_hub_private.is_active()));
create policy delete_own on public.comments for delete to authenticated
  using (author_id = (select auth.uid()) and not hidden and (select member_hub_private.is_active()));
-- No client policy for applications. Approval and membership activation are server operations.
commit;
