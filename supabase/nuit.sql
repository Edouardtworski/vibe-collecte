-- STRILLO · ménage de nuit (5/12, demande d'Eddy : décaler entre 2 h et 3 h, heure de Paris, ce qui n'a pas besoin du jour). Rejouable.
--   · menage_heure (chaque heure) : seulement le classement des mots dans leur rubrique (utile au jeu tout de suite) ;
--   · menage_nuit (appelé par presse.py entre 1 h et 2 h UTC) : tassement des courbes de plus d'un mois (un point par jour).
create or replace function public.menage_heure() returns void
language sql security definer set search_path = public as $$
  select classer_autres();
$$;
create or replace function public.menage_nuit() returns integer
language sql security definer set search_path = public as $$
  select compacter_courbes();
$$;
revoke all on function public.menage_heure(), public.menage_nuit() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.menage_heure(), public.menage_nuit() to service_role;
  end if;
end $$;

select 'nuit-ok' as jeton;
