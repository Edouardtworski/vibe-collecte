-- 11/12 (question d'Eddy : « pourquoi on ne voit pas les infos pour Google Actualités et Bing ? ») : l'écran Santé
-- reçoit aussi les voies de lecture des journaux qui bloquent les machines (Google Actualités, secours Bing, Bluesky).
-- Remplace admin_sante d'entretien.sql (à rejouer après lui).
create or replace function public.admin_sante() returns json
language plpgsql stable security definer set search_path = public as $$
declare r json;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  with heures as (select generate_series(date_trunc('hour', now()) - interval '23 hours', date_trunc('hour', now()), interval '1 hour') as h)
  select json_build_object(
    'maintenant', now(),
    'gdelt_dernier_lot', (select max(lot) from presse_lots),
    'gdelt_lots_24h', (select count(*) from presse_lots where lot > now() - interval '24 hours' and volume > 0),
    'gdelt_dernier_passage', (select max(le) from sante where source = 'gdelt'),
    'rss_dernier_releve', (select max(le) from sante where source = 'rss'),
    'rss_flux_en_panne', (select donnees->'pannes' from sante where source = 'rss' order by le desc limit 1),
    'rss_recoupement', (select donnees->'recoupement' from sante where source = 'rss' and donnees ? 'recoupement' order by le desc limit 1),
    'rss_voies', (select json_build_object('le', le, 'google', donnees->'google', 'bing', donnees->'secours', 'bluesky_ko', donnees->'bluesky_ko')
                  from sante where source = 'rss' order by le desc limit 1),
    'base', (select json_build_object('le', le, 'd', donnees) from sante where source = 'base' order by le desc limit 1),
    'par_heure', (select json_agg(json_build_object(
        'h', heures.h,
        'gdelt', (select coalesce(sum(volume), 0) from presse_lots l where l.lot >= heures.h and l.lot < heures.h + interval '1 hour'),
        'lots', (select count(*) from presse_lots l where l.lot >= heures.h and l.lot < heures.h + interval '1 hour' and l.volume > 0),
        'rss', (select coalesce(sum((s.donnees->>'nouveaux')::int), 0) from sante s where s.source = 'rss' and s.le >= heures.h and s.le < heures.h + interval '1 hour')
      ) order by heures.h) from heures),
    'alertes', (select coalesce(json_agg(json_build_object('le', le, 'texte', donnees->>'texte', 'niveau', donnees->>'niveau') order by le desc), '[]'::json)
                from (select * from sante where source = 'alerte' and le > now() - interval '3 days' order by le desc limit 20) a)
  ) into r;
  return r;
end $$;

select 'voies-ok' as jeton;
