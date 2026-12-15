-- Mots « endormis » (15/12/2026, décision d'Eddy après étude : la mise à jour recalcule les 5 033 mots tous les quarts
-- d'heure, alors que ~2 800 ne bougent plus). Un mot endormi n'est recalculé qu'au passage de l'heure pile ; le calcul
-- F6 rattrape ensuite tous les quarts d'heure manqués (même résultat, même courbe). Un mot n'est endormi que si TOUT est vrai :
--   · aucun article ne l'a cité depuis 24 h, et aucun nouvel article depuis son dernier calcul ;
--   · son cours est au plancher (il ne bouge plus que de l'usure du plancher, 1 % par jour) ;
--   · aucun joueur ne le détient (général ou ligue), ne le suit, n'a de revente auto ni d'achat programmé dessus ;
--   · aucun ordre dessus en 24 h (général ou ligue) ; mot créé il y a plus de 24 h.
-- titres_a_avancer() renvoie les mots à recalculer à ce passage (tous les autres) ; serveur seulement.
create or replace function public.titres_a_avancer() returns json
language plpgsql stable security definer set search_path = public, extensions as $$
declare
  limite timestamptz := now() - interval '24 hours';
  res json;
begin
  with cand as (
    select t.titre, t.dernier_lot, array(select '%' || e || '%' from unnest(t.expressions) e) as pats
    from titres t
    where t.statut <> 'refuse'
      and (t.dernier_mention is null or t.dernier_mention < limite)
      and t.cree_le < limite
      and t.dernier_lot is not null
      and t.prix is not null and t.plancher is not null and t.prix <= t.plancher + 0.05
      and not exists (select 1 from positions p where p.titre = t.titre and p.quantite > 0)
      and not exists (select 1 from ligue_positions p where p.titre = t.titre and p.quantite > 0)
      and not exists (select 1 from ordres_auto a where a.titre = t.titre)
      and not exists (select 1 from ligue_ordres_auto a where a.titre = t.titre)
      and not exists (select 1 from achats_prog a where a.titre = t.titre and a.statut = 'attente')
      and not exists (select 1 from ligue_achats_prog a where a.titre = t.titre and a.statut = 'attente')
      and not exists (select 1 from suivis s where s.titre = t.titre)
      and not exists (select 1 from ordres o where o.titre = t.titre and o.cree_le > limite)
      and not exists (select 1 from ligue_ordres o where o.titre = t.titre and o.cree_le > limite)
  ),
  recents as (   -- articles arrivés depuis le plus ancien calcul d'un candidat (quelques quarts d'heure)
    select p.lot, p.texte from presse p where p.lot > (select min(dernier_lot) from cand) offset 0
  ),
  dormants as (
    select c.titre from cand c
    where not exists (select 1 from recents r where r.lot > c.dernier_lot and r.texte like any (c.pats))
  )
  select json_build_object(
           'dormants', (select count(*) from dormants),
           'liste', coalesce((select json_agg(t.titre order by t.titre) from titres t
                              where t.statut <> 'refuse' and t.titre not in (select titre from dormants)), '[]'::json))
    into res;
  return res;
end $$;
revoke all on function public.titres_a_avancer() from public, anon, authenticated;
