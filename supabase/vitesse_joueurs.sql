-- STRILLO · vitesse mesurée chez les joueurs (5/12, demande d'Eddy : fluidité et rapidité). Rejouable.
-- La page note dans `evenements` : perf_ouv (ouverture : jeu affiché, depuis la photo gardée dans le téléphone ou après le
-- réseau), perf_maj (données fraîches chargées), perf_courbe (une courbe d'un an reçue) ; titre = 'ms|détail|réseau'.
-- Corrige aussi la liste des types permis : 'partage_reseau' (5/12) était refusé sans bruit.
alter table public.evenements drop constraint if exists evenements_type_check;
alter table public.evenements add constraint evenements_type_check
  check (type in ('ouverture', 'fiche', 'notif', 'partage', 'recherche', 'partage_reseau', 'perf_ouv', 'perf_maj', 'perf_courbe'));

create or replace function public.admin_perf() returns json
language plpgsql stable security definer set search_path = public as $$
declare r json;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  with m as (
    select type, split_part(titre, '|', 2) as detail, nullif(split_part(titre, '|', 3), '') as reseau,
           nullif(split_part(titre, '|', 1), '')::int as ms, cree_le, joueur
      from evenements
     where type in ('perf_ouv', 'perf_maj', 'perf_courbe') and cree_le > now() - interval '7 days'
       and split_part(titre, '|', 1) ~ '^[0-9]+$'
  ), g as (
    select case when type = 'perf_ouv' then 'perf_ouv_' || coalesce(nullif(detail, ''), 'reseau') else type end as k,
           count(*) as n, count(distinct joueur) as joueurs,
           percentile_cont(0.5) within group (order by ms) as med,
           percentile_cont(0.9) within group (order by ms) as p90,
           count(*) filter (where cree_le > now() - interval '24 hours') as n24,
           percentile_cont(0.5) within group (order by ms) filter (where cree_le > now() - interval '24 hours') as med24
      from m group by 1
  )
  select json_build_object(
    'mesures', coalesce((select json_agg(g order by k) from g), '[]'),
    'reseaux', coalesce((select json_object_agg(coalesce(reseau, '?'), n) from (select reseau, count(*) n from m group by 1) x), '{}')
  ) into r;
  return r;
end $$;
revoke all on function public.admin_perf() from public, anon;
grant execute on function public.admin_perf() to authenticated;

select 'vitesse-ok' as jeton;
