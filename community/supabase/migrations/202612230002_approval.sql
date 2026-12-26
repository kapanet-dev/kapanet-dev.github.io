-- SPDX-License-Identifier: AGPL-3.0-only
begin;
create unique index one_application on public.applications(lower(email))
  where status in ('pending','approved');
alter table public.comments add constraint bounded_body check(char_length(body)<=1500);
alter table public.comments add constraint bounded_page check(char_length(page_id)<=64);

-- Dedicated Auth project. Approval alone does not create a session.
create function member_hub_private.enroll() returns trigger
language plpgsql security definer set search_path='' as $$
declare chosen text;
begin
  select nickname into strict chosen from public.applications
    where lower(email)=lower(new.email) and status='approved' for update;
  insert into public.members(id,nickname,active) values(new.id,chosen,true);
  return new;
end $$;
revoke all on function member_hub_private.enroll() from public,anon,authenticated;
create trigger enroll_approved after insert on auth.users
  for each row execute function member_hub_private.enroll();

-- No direct exposure of the member directory or author UUID in widget results.
create function public.page_comments(target text, skip_rows int default 0)
returns table(id uuid, nickname text, body text, created_at timestamptz, mine boolean)
language sql stable security definer set search_path='' as $$
  select c.id,m.nickname,c.body,c.created_at,coalesce(c.author_id=auth.uid(),false)
    from public.comments c join public.members m on m.id=c.author_id
    where c.page_id=target and not c.hidden
    order by c.created_at desc,c.id desc limit 20 offset greatest(skip_rows,0)
$$;
revoke all on function public.page_comments(text,int) from public;
grant execute on function public.page_comments(text,int) to anon,authenticated;
commit;
