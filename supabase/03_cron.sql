-- Магазин Rise. Файл 3 из 3: напоминания и отправка уведомлений по расписанию.
-- Замените АДРЕС_ПРОЕКТА на адрес вашего проекта Supabase. Пример: https://abcd1234.supabase.co
create extension if not exists pg_cron;
create extension if not exists pg_net;
select cron.schedule('rise-reminders', '*/5 * * * *', $$
  select rise.reminders();
  select net.http_post(url := 'АДРЕС_ПРОЕКТА/functions/v1/rise', headers := '{"Content-Type":"application/json"}'::jsonb, body := '{"action":"flush"}'::jsonb);
$$);
