-- GeoKiosk : testeurs choisis par Eddy (7/12, « débloquer GeoKiosk pour Maxou et moi uniquement »).
-- Les joueurs sont ajoutés à la main dans l'éditeur SQL (jamais dans ce fichier du dépôt public).
-- Rejouable ; remplace geo_acces de geokiosk.sql (à rejouer après lui).
create table if not exists public.geo_testeurs (
  joueur  uuid primary key,
  ajoute  timestamptz not null default now()
);
alter table public.geo_testeurs enable row level security;   -- aucune règle : lisible par le serveur seulement

create or replace function public.geo_acces() returns boolean
language sql stable security definer set search_path = public as $$
  select est_admin()
      or exists (select 1 from geo_testeurs where joueur = auth.uid())
      or exists (select 1 from geo_duels where auth.uid() in (j1, j2))
$$;
