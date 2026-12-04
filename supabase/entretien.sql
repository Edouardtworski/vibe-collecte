-- STRILLO · entretien automatique de la base (4/12/2026, après le cas HANDBALL). À exécuter après index_presse.sql. Rejouable.
-- 1. Ménage automatique plus fréquent : par défaut, Postgres attend que 20 % d'une table soit périmé avant de la nettoyer
--    (~63 000 lignes pour presse) ; la presse et les mots sont réécrits à chaque passage, donc on nettoie bien plus tôt.
alter table public.presse  set (autovacuum_vacuum_scale_factor = 0.02, autovacuum_analyze_scale_factor = 0.02);
alter table public.titres  set (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.05);
alter table public.cours   set (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.05);
alter table public.courbes set (autovacuum_vacuum_scale_factor = 0.05, autovacuum_analyze_scale_factor = 0.05);

-- 2. Une ligne « base » par jour dans la table sante (taille, grosses tables, ménage, vitesse) : écrite par sante.py
alter table public.sante drop constraint if exists sante_source_check;
alter table public.sante add constraint sante_source_check check (source in ('gdelt', 'rss', 'alerte', 'base'));

-- état de la base (serveur seulement) : taille totale et 8 plus grosses tables (taille, lignes périmées, dernier ménage)
create or replace function public.etat_base() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'taille', pg_database_size(current_database()),
    'tables', (select json_agg(x) from (
      select relname as nom, pg_total_relation_size(relid) as taille, n_live_tup as lignes, n_dead_tup as perimees,
             greatest(last_autovacuum, last_vacuum) as menage
      from pg_stat_user_tables where schemaname = 'public'
      order by pg_total_relation_size(relid) desc limit 8) x))
$$;
revoke all on function public.etat_base() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.etat_base() to service_role;
  end if;
end $$;

-- 3. Écran Admin : la dernière ligne « base » en plus (remplace la version de sante.sql)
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

select 'entretien-ok' as jeton, (etat_base()->>'taille')::bigint / 1048576 as mo;
