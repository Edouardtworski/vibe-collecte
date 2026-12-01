-- STRILLO · la revue de presse (1/12/2026, décision d'Eddy). À exécuter après suivis.sql. Rejouable.
-- Deux éditions par jour, comme un journal : « matin » (7 h, heure de Paris) et « soir » (18 h 30).
-- Fabriquées par scripts/revue.py pendant la collecte ; lues par la page (écran #e-revue).
-- Une ligne par édition : cle = 'AAAA-MM-JJ-matin' / 'AAAA-MM-JJ-soir', donnees = sujets + articles (jsonb).
-- Ne change RIEN au calcul des cours.

create table if not exists public.revues (
  cle     text primary key,
  cree_le timestamptz not null default now(),
  donnees jsonb not null
);
alter table public.revues enable row level security;
drop policy if exists revues_lecture on public.revues;
create policy revues_lecture on public.revues for select using (true);
grant select on public.revues to anon, authenticated;

select 'revue-ok' as jeton, count(*) as editions from public.revues;
