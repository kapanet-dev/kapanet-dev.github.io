-- SPDX-License-Identifier: AGPL-3.0-only
begin;
create or replace function member_hub_private.manage_membership(application_id uuid, action text)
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
    update auth.users set banned_until=case
      when banned_until='9999-12-31 00:00:00+00' then saved.previous_ban
      else greatest(banned_until,saved.previous_ban) end where id=account;
    update public.members set active=saved.was_active where id=account;
  elsif action='cancel' then
    delete from member_hub_private.blocks where blocks.application_id=app.id;
    delete from auth.users where id=account;
    if account is not null then
      delete from public.applications
        where status='rejected' and lower(email)=lower(app.email);
    end if;
    delete from public.applications where id=app.id;
  else
    raise exception 'invalid membership transition' using errcode='22023';
  end if;
end $$;
revoke all on function member_hub_private.manage_membership(uuid,text)
  from public,anon,authenticated,service_role;

commit;
