-- STRILLO · taille de la base pour l'alerte de santé (1/12/2026). Après masse.sql. Rejouable.
-- Offre gratuite Supabase : 500 Mo. scripts/sante.py alerte l'administrateur au-delà de 400 Mo (décision d'Eddy du 1/12).
create or replace function public.taille_base() returns bigint
language sql stable security definer set search_path = public as $$
  select pg_database_size(current_database())
$$;
revoke all on function public.taille_base() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.taille_base() to service_role;
  end if;
end $$;
select 'taille-ok' as jeton, pg_size_pretty(public.taille_base()) as taille;
