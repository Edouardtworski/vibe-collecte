-- STRILLO · santé de la collecte (30/11/2026). À exécuter après familles.sql. Rejouable.
-- Chaque passage de collecte (GDELT) et chaque relevé de la veille RSS laisse une ligne dans « sante ».
-- L'écran Admin les lit (admin_sante) ; scripts/sante.py vérifie et prévient l'administrateur si ça cale.

create table if not exists public.sante (
  id      bigint generated always as identity primary key,
  source  text not null check (source in ('gdelt', 'rss', 'alerte')),
  le      timestamptz not null default now(),
  donnees jsonb not null default '{}'::jsonb
);
create index if not exists sante_source_le on public.sante (source, le desc);
alter table public.sante enable row level security;
revoke all on public.sante from anon, authenticated;

-- ménage : 14 jours
create or replace function public.nettoyer_sante() returns void
language sql security definer set search_path = public as $$
  delete from sante where le < now() - interval '14 days'
$$;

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
grant execute on function public.admin_sante() to authenticated;
revoke all on function public.admin_sante() from anon;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant all on public.sante to service_role;
    grant execute on function public.nettoyer_sante() to service_role;
  end if;
end $$;

-- les alertes de santé s'affichent aussi en bandeau dans le jeu (administrateur), comme les mots validés
create or replace function public.mes_annonces() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if auth.uid() is null then return '[]'::json; end if;
  select coalesce(json_agg(json_build_object('titre', titre, 'texte', texte, 'type', type) order by cree_le), '[]'::json) into r
    from notifications where joueur = auth.uid() and type in ('valide', 'sante') and not vu;
  update notifications set vu = true where joueur = auth.uid() and type in ('valide', 'sante') and not vu;
  return r;
end $$;
