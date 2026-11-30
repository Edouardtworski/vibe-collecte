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

-- file de validation : avec plus de 100 mots en attente, le calcul des statistiques dépassait le délai de l'API.
-- On renvoie les 15 plus anciens (le total est dans chaque ligne) ; l'écran Admin recharge après chaque décision.
drop function if exists public.mots_en_attente();
create or replace function public.mots_en_attente(n int default 15) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.cree_le), '[]'::json) from (
    select t.titre, t.motif, t.cree_le, j.pseudo as par, analyser_mot(t.titre) as stats,
           (select count(*) from titres where statut = 'attente') as total,
           (select json_agg(p.titre) from (select p.titre from presse p
              where p.titre is not null and p.texte like any (array(select '%' || e || '%' from unnest(t.expressions) e))
              order by p.lot desc limit 5) p) as exemples
    from (select * from titres where statut = 'attente' order by cree_le, titre limit n) t
    left join joueurs j on j.id = t.cree_par) x);
end $$;
revoke all on function public.mots_en_attente(int) from public, anon;
grant execute on function public.mots_en_attente(int) to authenticated;
