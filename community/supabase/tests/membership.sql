-- Disposable migrated DB, postgres, ON_ERROR_STOP=1
begin;
insert into public.applications(id,email,nickname,status) values
 ('72000000-0000-4000-8000-000000000001','one@example.invalid','one','approved'),
 ('72000000-0000-4000-8000-000000000002','two@example.invalid','two','approved');
insert into auth.users(id,email) values
 ('72000000-0000-4000-8000-000000000011','one@example.invalid'),
 ('72000000-0000-4000-8000-000000000012','two@example.invalid');
insert into public.applications(email,nickname,status) values
 ('ONE@example.invalid','past','rejected'),('other@example.invalid','other','rejected');
set local request.jwt.claim.sub='72000000-0000-4000-8000-000000000011';
set local role anon;
do $$ begin
  begin perform public.withdraw_membership(); raise exception 'anon withdrawal';
  exception when insufficient_privilege then null; end;
  begin perform member_hub_private.manage_membership(null,'cancel'); raise exception 'anon admin';
  exception when insufficient_privilege then null; end;
end $$;
set local role authenticated;
insert into public.comments(page_id,body) values('72','before');
do $$ begin
  begin perform member_hub_private.manage_membership(null,'cancel'); raise exception 'client admin';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
select member_hub_private.manage_membership('72000000-0000-4000-8000-000000000001','block');
do $$ begin
  if not exists(select from auth.users u join public.members m using(id)
    where u.id=auth.uid() and not active and banned_until>now()) then raise exception 'ban missing'; end if;
  begin insert into public.applications(email,nickname) values('ONE@example.invalid','again');
    raise exception 'duplicate'; exception when unique_violation then null; end;
  begin update public.applications set status='approved' where email='one@example.invalid';
    raise exception 'direct approval'; exception when check_violation then null; end;
end $$;
set local role authenticated;
do $$ begin
  begin perform public.withdraw_membership(); raise exception 'block bypass';
  exception when insufficient_privilege then null; end;
  begin insert into public.comments(page_id,body) values('72','blocked'); raise exception 'blocked post';
  exception when insufficient_privilege then null; end;
  delete from public.comments where page_id='72';
  if found then raise exception 'blocked delete'; end if;
end $$;
reset role;
select member_hub_private.manage_membership('72000000-0000-4000-8000-000000000001','unblock');
do $$ begin
  if not exists(select from auth.users where id=auth.uid() and banned_until is null)
    then raise exception 'ban remains'; end if;
end $$;
set local role authenticated;
insert into public.comments(page_id,body) values('72','after');
select public.withdraw_membership();
reset role;
do $$ begin
  if exists(select from auth.users where id=auth.uid())
    or exists(select from public.members where id=auth.uid())
    or exists(select from public.comments where author_id=auth.uid())
    or exists(select from public.applications where lower(email)='one@example.invalid')
    or not exists(select from public.applications where email='other@example.invalid')
    or not exists(select from auth.users where email='two@example.invalid')
    then raise exception 'withdrawal scope'; end if;
end $$;
insert into public.applications(email,nickname) values('one@example.invalid','again');
do $$ begin
  begin insert into auth.users(id,email) values(gen_random_uuid(),'one@example.invalid');
    raise exception 'pending enrollment'; exception when no_data_found then null; end;
  perform member_hub_private.manage_membership((select id from public.applications where email='one@example.invalid'),'block');
  begin insert into auth.users(id,email) values(gen_random_uuid(),'one@example.invalid');
    raise exception 'blocked enrollment'; exception when no_data_found then null; end;
  perform member_hub_private.manage_membership((select id from public.applications where email='one@example.invalid'),'unblock');
  update public.applications set status='approved' where email='one@example.invalid' and status='pending';
  insert into auth.users(id,email) values(gen_random_uuid(),'one@example.invalid');
  perform member_hub_private.manage_membership('72000000-0000-4000-8000-000000000002','block');
  update auth.users set banned_until=now()+interval '7 days' where email='two@example.invalid';
  perform member_hub_private.manage_membership('72000000-0000-4000-8000-000000000002','unblock');
  if not exists(select from auth.users where email='two@example.invalid'
    and banned_until=now()+interval '7 days') then raise exception 'separate ban lost'; end if;
  perform member_hub_private.manage_membership('72000000-0000-4000-8000-000000000002','cancel');
  if exists(select from auth.users where email='two@example.invalid') then raise exception 'cancel failed'; end if;
  insert into public.applications(email,nickname) values('two@example.invalid','again');
end $$;
rollback;
