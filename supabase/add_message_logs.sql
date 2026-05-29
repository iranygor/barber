-- Migração: adiciona tabela message_logs ao Supabase do painel Barbeiro
-- Execute no SQL Editor do Supabase (https://app.supabase.com → SQL Editor)
--
-- Permite que o agente Python registre mensagens enviadas diretamente no Supabase,
-- tornando o histórico visível no painel Barbeiro.

create type message_type_enum as enum (
  'reminder_24h',
  'reminder_1h',
  'confirmation',
  'cancellation',
  'promotional',
  'birthday',
  'manual'
);

create type message_status_enum as enum (
  'pending',
  'sent',
  'failed'
);

create table if not exists public.message_logs (
  id          uuid primary key default gen_random_uuid(),
  barber_id   uuid references public.barbers(id) on delete cascade,
  client_id   uuid references public.clients(id) on delete set null,
  appointment_id uuid references public.appointments(id) on delete set null,
  message_type  message_type_enum not null,
  phone       text not null,
  content     text not null,
  status      message_status_enum not null default 'pending',
  error_message text,
  sent_at     timestamptz,
  created_at  timestamptz not null default now()
);

-- Índices para consultas comuns no painel
create index on public.message_logs (barber_id, created_at desc);
create index on public.message_logs (client_id);
create index on public.message_logs (appointment_id);

-- Row Level Security: cada barbeiro vê apenas seus próprios logs
alter table public.message_logs enable row level security;

create policy "Barbeiro vê seus logs"
  on public.message_logs
  for select
  using (
    barber_id in (
      select id from public.barbers where user_id = auth.uid()
    )
  );

-- O agente Python usa a service_role key, que ignora RLS (acesso total).
-- Não é necessário criar policy de insert/update para a service_role.
