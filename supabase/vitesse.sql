-- STRILLO · cotes plus rapides avec ~2 000 mots (30/11/2026). À exécuter après decouverte.sql. Rejouable.
-- Le bonus joueurs (pression) n'est calculé que pour les mots qui ont reçu un ordre dans les 24 dernières heures ;
-- pour les autres il vaut 0 et le prix est la base (résultat identique à prix(titre), en bien plus rapide).
create or replace view public.cotes as
  with recents as (select distinct titre from public.ordres where cree_le > now() - interval '24 hours'),
       b as (select r.titre, bonus_joueurs(pression(r.titre)) as bj from recents r)
  select c.titre, c.cat, c.base, round(c.base * (1 + coalesce(b.bj, 0)), 1) as prix, c.var24h, c.mentions24h, c.maj, c.var1h,
         round(coalesce(b.bj, 0), 4) as joueurs, t.sensible
  from public.cours c join public.titres t on t.titre = c.titre left join b on b.titre = c.titre
  where t.statut = 'actif';
grant select on public.cotes to anon, authenticated;

-- analyse d'un mot (admission) : recherche par l'index trigramme, expression par expression.
-- L'ancienne version (« like any » + tri par date) parcourait toute la presse pour un mot rare : ~10 s au lieu de 0,2 s.
create or replace function public.analyser_mot(t text) returns json
language sql stable security definer set search_path = public, extensions as $$
  with pats as (select '%' || e || '%' as p from titres, unnest(expressions) e where titre = t),
  m as materialized (select distinct x.id, x.lot, x.texte, x.source
                     from pats cross join lateral (select id, lot, texte, source from presse where texte like pats.p offset 0) x),
  a as (select texte, source from m order by lot desc limit 400)
  select json_build_object(
    'articles', (select count(*) from a),
    'drame', round(coalesce((select count(*) filter (where exists (select 1 from mots_drame d where a.texte like '%' || d.mot || '%'))::numeric
                             / nullif(count(*), 0) from a), 0), 3),
    'sources', (select count(distinct source) from a where source is not null))
$$;

-- file de validation : avec plus de 100 mots en attente, le calcul des statistiques dépassait le délai de l'API.
-- (exemples : titres encore disponibles, ceux de plus de 7 jours n'ont plus de titre.)
-- On renvoie les 15 plus anciens (le total est dans chaque ligne) ; l'écran Admin recharge après chaque décision.
drop function if exists public.mots_en_attente();
create or replace function public.mots_en_attente(n int default 15) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.cree_le), '[]'::json) from (
    select t.titre, t.motif, t.cree_le, j.pseudo as par, analyser_mot(t.titre) as stats,
           (select count(*) from titres where statut = 'attente') as total,
           (select json_agg(z.titre) from (select distinct on (x.id) x.titre, x.lot
              from unnest(t.expressions) e cross join lateral
                (select id, titre, lot from presse where texte like '%' || e || '%' and titre is not null offset 0) x
              order by x.id desc limit 5) z) as exemples
    from (select * from titres where statut = 'attente' order by cree_le, titre limit n) t
    left join joueurs j on j.id = t.cree_par) x);
end $$;
revoke all on function public.mots_en_attente(int) from public, anon;
grant execute on function public.mots_en_attente(int) to authenticated;

-- ménage de la presse : avec ~2 000 mots, compacter les courbes et reclasser les catégories à chaque passage
-- dépassait le délai (passages des 30/11 22 h 45 et 23 h UTC sans ligne de santé). Séparé :
--   nettoyer_presse() : à chaque passage, effacements légers (par paquets de 5 000 lignes) ;
--   menage_heure()    : une fois par heure (passage de :00), courbes et catégories.
create or replace function public.nettoyer_presse() returns void
language sql security definer set search_path = public as $$
  delete from presse where id in (select id from presse where lot < now() - interval '31 days' limit 5000);
  delete from presse_lots where lot < now() - interval '31 days';
  update presse set titre = null, url = null where id in
    (select id from presse where lot < now() - interval '7 days' and titre is not null limit 5000);
$$;
create or replace function public.menage_heure() returns void
language sql security definer set search_path = public as $$
  select compacter_courbes();
  select classer_autres();
$$;
revoke all on function public.menage_heure() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.nettoyer_presse(), public.menage_heure() to service_role;
  end if;
end $$;
