-- STRILLO · FLASH plus rare et en retard (1/12/2026, décision d'Eddy : « ça donne beaucoup d'indications aux joueurs »).
-- À exécuter après revue.sql. Rejouable.
-- scripts/flash.py, à chaque passage de collecte :
--   · repère le mot non sensible qui monte le plus : ≥ +25 % en 1 h et ≥ 10 mentions sur 24 h (une fois par mot en 6 h) ;
--   · le publie 30 min plus tard, un seul FLASH par heure au plus (repéré il y a 30 à 90 min, sinon trop vieux).
-- La page montre le FLASH publié depuis moins d'une heure.
create table if not exists public.flashs (
  id         bigint generated always as identity primary key,
  titre      text not null,
  var1h      numeric not null,
  detecte_le timestamptz not null default now(),
  publie_le  timestamptz
);
create index if not exists flashs_publie on public.flashs (publie_le desc);
alter table public.flashs enable row level security;
drop policy if exists flashs_lecture on public.flashs;
create policy flashs_lecture on public.flashs for select using (publie_le is not null);
grant select on public.flashs to anon, authenticated;

select 'flash-ok' as jeton, count(*) from public.flashs;
