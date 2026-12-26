-- Run as postgres in a disposable migrated Supabase DB: psql -v ON_ERROR_STOP=1 -f tests/members.sql
begin;
do $$ begin
  begin
    insert into auth.users(id,email) values(gen_random_uuid(),'unknown@example.invalid');
    raise exception 'unapproved signup';
  exception when no_data_found then null; end;
end $$;
insert into public.applications(email,nickname,status) values
 ('a@example.invalid','alice','approved'),('b@example.invalid','bob','approved');
insert into auth.users(id,email) values
 ('10000000-0000-4000-8000-000000000001','a@example.invalid'),
 ('10000000-0000-4000-8000-000000000002','b@example.invalid');
set local role service_role;
update public.members set active=false where nickname='bob';
insert into public.applications(email,nickname) values ('fixture@example.invalid','fixture');
set local role anon;
do $$
begin
  begin perform author_id from public.comments; raise exception 'author id leaked'; exception when insufficient_privilege then null; end;
  begin perform nickname from public.members; raise exception 'directory leaked'; exception when insufficient_privilege then null; end;
  begin perform id from public.members; raise exception 'member ID leaked'; exception when insufficient_privilege then null; end;
  begin perform email from public.applications; raise exception 'email leaked'; exception when insufficient_privilege then null; end;
  begin insert into public.comments(page_id,body) values ('fixture','anon'); raise exception 'anonymous write'; exception when insufficient_privilege then null; end;
end $$;
set local role authenticated;
set local request.jwt.claim.sub = '10000000-0000-4000-8000-000000000002';
do $$
begin
  begin insert into public.comments(page_id,body) values ('fixture','inactive'); raise exception 'inactive write'; exception when insufficient_privilege then null; end;
  begin update public.members set active=true; raise exception 'self activation'; exception when insufficient_privilege then null; end;
  begin perform active from public.members; raise exception 'active leaked'; exception when insufficient_privilege then null; end;
  begin perform email from public.applications; raise exception 'application read'; exception when insufficient_privilege then null; end;
  begin insert into public.applications(email,nickname) values ('x@example.invalid','x'); raise exception 'application write'; exception when insufficient_privilege then null; end;
end $$;
set local request.jwt.claim.sub = '10000000-0000-4000-8000-000000000001';
insert into public.comments(page_id,body) values ('fixture','visible'),('fixture','moderated');
do $$
begin
  begin insert into public.comments(page_id,body,author_id) values ('fixture','fake','10000000-0000-4000-8000-000000000002'); raise exception 'spoof'; exception when insufficient_privilege then null; end;
  begin update public.comments set hidden=true; raise exception 'client moderation'; exception when insufficient_privilege then null; end;
end $$;
set local role service_role;
update public.members set active=true where id='10000000-0000-4000-8000-000000000002';
update public.comments set hidden=true where page_id='fixture' and body='moderated';
set local role anon;
do $$
begin
  if (select count(*) from public.page_comments('fixture',0)) <> 1 or exists(select from public.page_comments('other',0)) then raise exception 'page separation'; end if;
  if (select count(*) from public.comments where page_id='fixture') <> 1
    or not exists (select from public.comments where page_id='fixture' and body='visible')
    then raise exception 'public visibility'; end if;
end $$;
set local role authenticated;
set local request.jwt.claim.sub = '10000000-0000-4000-8000-000000000002';
do $$
begin
  delete from public.comments where page_id='fixture';
  if found then raise exception 'foreign delete'; end if;
end $$;
set local request.jwt.claim.sub = '10000000-0000-4000-8000-000000000001';
do $$
begin
  delete from public.comments where page_id='fixture' and body='visible';
  if not found then raise exception 'owner delete failed'; end if;
end $$;
rollback;
