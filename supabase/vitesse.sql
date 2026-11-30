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
