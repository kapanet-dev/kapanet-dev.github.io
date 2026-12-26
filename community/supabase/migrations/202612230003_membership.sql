-- SPDX-License-Identifier: AGPL-3.0-only
begin;
alter table public.applications drop constraint applications_status_check,
  add constraint applications_status_check check(status in ('pending','approved','rejected','blocked'));
drop index public.one_application;
create unique index one_application on public.applications(lower(email))
  where status in ('pending','approved','blocked');

-- Bind once. Fail migration on unmatched legacy accounts instead of guessing ownership.
alter table public.members add column application_id uuid unique references public.applications(id);
update public.members m set application_id=a.id
  from auth.users u join public.applications a on lower(a.email)=lower(u.email) and a.status='approved'
  where m.id=u.id;
alter table public.members alter column application_id set not null;

create or replace function member_hub_private.enroll() returns trigger
language plpgsql security definer set search_path='' as $$
declare chosen public.applications%rowtype;
begin
  select * into strict chosen from public.applications
    where lower(email)=lower(new.email) and status='approved' for update;
  insert into public.members(id,nickname,active,application_id)
    values(new.id,chosen.nickname,true,chosen.id);
  return new;
end $$;

create table member_hub_private.blocks (
  application_id uuid primary key references public.applications(id),
  previous_status text not null,
  was_active boolean,
  previous_ban timestamptz
);
revoke all on member_hub_private.blocks from public,anon,authenticated,service_role;

-- An ordinary Table Editor approval must never lift a block.
create function member_hub_private.guard_block() returns trigger
language plpgsql security definer set search_path='' as $$
begin
  if (new.status='blocked') is distinct from
     (exists(select from member_hub_private.blocks where application_id=new.id)) then
    raise exception 'use manage_membership to change a block' using errcode='23514';
  end if;
  return new;
end $$;
revoke all on function member_hub_private.guard_block() from public,anon,authenticated,service_role;
create trigger guard_block before insert or update on public.applications
  for each row execute function member_hub_private.guard_block();

create function member_hub_private.manage_membership(application_id uuid, action text)
returns void language plpgsql security invoker set search_path='' as $$
declare
  app public.applications%rowtype;
  account uuid;
  saved member_hub_private.blocks%rowtype;
begin
  select * into strict app from public.applications where id=$1 for update;
  select id into account from public.members where members.application_id=app.id for update;
  if action='block' and app.status<>'blocked' then
    insert into member_hub_private.blocks values(app.id,app.status,
      (select active from public.members where id=account),
      (select banned_until from auth.users where id=account for update));
    update public.applications set status='blocked' where id=app.id;
    update public.members set active=false where id=account;
    -- Finite timestamp compatible with Go Auth's time.Time.
    update auth.users set banned_until='9999-12-31 00:00:00+00' where id=account;
  elsif action='unblock' and app.status='blocked' then
    delete from member_hub_private.blocks where blocks.application_id=app.id returning * into strict saved;
    update public.applications set status=saved.previous_status where id=app.id;
    update auth.users set banned_until=saved.previous_ban where id=account;
    update public.members set active=saved.was_active where id=account;
  elsif action='cancel' then
    delete from member_hub_private.blocks where blocks.application_id=app.id;
    delete from auth.users where id=account;
    delete from public.applications where id=app.id;
  else
    raise exception 'invalid membership transition' using errcode='22023';
  end if;
end $$;
revoke all on function member_hub_private.manage_membership(uuid,text)
  from public,anon,authenticated,service_role;

create function public.withdraw_membership() returns void
language plpgsql security definer set search_path='' as $$
declare target uuid;
begin
  -- Lock the same application as block/enroll before checking ownership again.
  select a.id into target from public.applications a
    join public.members m on m.application_id=a.id
    where m.id=auth.uid() and a.status='approved' for update of a;
  if target is null or not exists (
    select from public.members where id=auth.uid() and application_id=target for update
  ) then
    raise exception 'withdrawal denied' using errcode='42501';
  end if;
  perform member_hub_private.manage_membership(target,'cancel');
end $$;
revoke all on function public.withdraw_membership() from public,anon,authenticated,service_role;
grant execute on function public.withdraw_membership() to authenticated;
commit;
