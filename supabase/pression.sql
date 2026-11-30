-- Effet joueurs : un aller-retour d'un même joueur est neutre.
-- À rejouer après correctifs.sql.
--
-- Avant : chaque ordre des 24 dernières heures pesait selon son âge (1 → 0 en 24 h). Un joueur qui
-- achetait hier soir et revendait ce midi laissait une trace négative (l'achat avait déjà perdu
-- du poids, pas la vente).
-- Maintenant, pour chaque joueur, une vente annule d'abord ses propres achats encore dans la fenêtre
-- (les plus récents d'abord) : l'achat annulé et la part de vente correspondante ne comptent plus.
-- Seule la part de vente au-delà (revente d'une position plus ancienne) pèse, selon son âge.
-- Plafond inchangé : ±2000 par joueur.
create or replace function public.pression(t text, sans uuid default null) returns numeric
language plpgsql stable security definer set search_path = public as $$
declare
  o record;
  j uuid := null;
  achats numeric[] := '{}';      -- montants d'achat encore actifs du joueur courant
  poids numeric[] := '{}';       -- leur poids (âge)
  reste numeric; pris numeric; i int;
  f numeric := 0;                -- flux du joueur courant
  total numeric := 0;
  w numeric;
begin
  for o in
    select joueur, sens, montant, greatest(0, 1 - extract(epoch from now() - cree_le) / 86400) as w
    from ordres
    where titre = t and cree_le > now() - interval '24 hours' and joueur is distinct from sans
    order by joueur, cree_le
  loop
    if j is distinct from o.joueur then
      if j is not null then
        for i in 1 .. coalesce(array_length(achats, 1), 0) loop f := f + achats[i] * poids[i]; end loop;
        total := total + greatest(-2000, least(2000, f));
      end if;
      j := o.joueur; achats := '{}'; poids := '{}'; f := 0;
    end if;
    if o.sens = 'investir' then
      achats := achats || o.montant; poids := poids || o.w;
    else
      reste := o.montant;
      i := coalesce(array_length(achats, 1), 0);
      while reste > 0 and i >= 1 loop               -- annule les achats les plus récents d'abord
        pris := least(reste, achats[i]);
        achats[i] := achats[i] - pris; reste := reste - pris;
        i := i - 1;
      end loop;
      f := f - reste * o.w;                          -- vente d'une position plus ancienne
    end if;
  end loop;
  if j is not null then
    for i in 1 .. coalesce(array_length(achats, 1), 0) loop f := f + achats[i] * poids[i]; end loop;
    total := total + greatest(-2000, least(2000, f));
  end if;
  return total;
end $$;

revoke all on function public.pression(text, uuid) from public;
grant execute on function public.pression(text, uuid) to anon, authenticated;
