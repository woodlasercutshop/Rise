-- Бот контроля сайтов имеет свою базу. Он спрашивает магазин через эту функцию.
-- Функция только читает. Ответ получает только тот, кто знает ключ. Ключ лежит в home.kv этого магазина.
insert into home.kv values ('bot_key', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '')) on conflict do nothing;
create or replace function home.watch_rise(p_schema text) returns jsonb language plpgsql stable set search_path = '' as $$
declare staff jsonb; items jsonb;
begin
  execute format($q$ select coalesce(jsonb_agg(jsonb_build_object('phone', phone, 'role', role)), '[]') from %1$I.users where role in ('seller','developer') and not blocked $q$, p_schema) into staff;
  execute format($q$
    select coalesce(jsonb_agg(z.j order by z.at), '[]') from (
      select created_at at, jsonb_build_object('kind', case when kind = 'custom' then 'custom' else 'order' end, 'key', 'order:' || id, 'no', no::text, 'sum', total, 'at', created_at,
          'text', case when kind = 'custom' then left(coalesce(custom->>'what', ''), 200) else (select left(string_agg((e->>'ru') || ' × ' || (e->>'qty'), ', '), 300) from jsonb_array_elements(items) e) end) j
        from %1$I.orders where status = 'new' and created_at > now() - interval '7 days'
      union all select created_at, jsonb_build_object('kind', 'pay', 'key', 'pay:' || id, 'no', no::text, 'sum', total, 'at', created_at)
        from %1$I.orders where status = 'claimed' and created_at > now() - interval '30 days'
      union all select created_at, jsonb_build_object('kind', 'code', 'key', 'code:' || id, 'no', no::text, 'at', created_at)
        from %1$I.requests where status = 'new' and created_at > now() - interval '1 day'
      union all select r.otp_until, jsonb_build_object('kind', 'code_late', 'key', 'late:' || r.id, 'no', r.no::text, 'at', r.otp_until)
        from %1$I.requests r where r.status = 'approved' and r.otp_until < now() and r.otp_until > now() - interval '1 day'
          and not exists (select 1 from %1$I.requests n where n.phone = r.phone and n.no > r.no)
      union all select created_at, jsonb_build_object('kind', 'review', 'key', 'review:' || id, 'no', rating::text, 'at', created_at, 'text', left(text, 300))
        from %1$I.reviews where status = 'new' and rating <= 2 and created_at > now() - interval '7 days'
      union all select m.at, jsonb_build_object('kind', 'chat', 'key', 'chat:' || c.id || ':' || m.first, 'no', c.no::text, 'at', m.at, 'wait', c.wait, 'text', m.text)
        from %1$I.chats c cross join lateral (
          select min(x.id) first, min(x.created_at) at, right(string_agg(x.text, ' / ' order by x.id), 400) text from %1$I.messages x
          where x.chat_id = c.id and x.author = 'client' and x.created_at > now() - interval '3 days' and x.created_at > coalesce(c.staff_at, '-infinity')
            and x.id > coalesce((select max(s.id) from %1$I.messages s where s.chat_id = c.id and s.author = 'seller'), 0)) m
        where m.first is not null) z $q$, p_schema) into items;
  return jsonb_build_object('staff', staff, 'items', items);
end $$;
create or replace function public.bot_watch(p_key text) returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if p_key is null or p_key is distinct from (select value from home.kv where key = 'bot_key') then return null; end if;
  return home.watch_rise('rise');
end $$;
revoke execute on all functions in schema home from public;
revoke execute on function public.bot_watch(text) from public;
grant execute on function public.bot_watch(text) to anon;
