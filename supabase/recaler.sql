-- Recalage ponctuel des achats après le recalcul des cours du 1/12/2026 (France seulement, sites douteux retirés,
-- articles RSS ajoutés au passé). Décision d'Eddy (1/12, 22 h 45) : « recaler les achats », comme reprise_ordres.sql.
-- Les courbes ont été recalculées avec les nouvelles règles, pas les achats : les points d'achat ne tombaient plus
-- sur la courbe (ex. SARKOZY acheté 3 684, courbe recalculée 6 217 au même moment).
--   · seulement les positions encore détenues ;
--   · achat passé avant `avant` dont le prix s'écarte de plus de 10 % du cours recalculé de son heure
--     (au-delà de l'effet joueurs, borné à ±10 %) : prix = cours recalculé, points investis inchangés,
--     nombre de parts recalculé ;
--   · revente partielle : même part de la position revendue, montant touché inchangé (solde inchangé) ;
--   · positions mises à jour en conséquence.
-- À passer APRÈS la fin du recalcul complet (plus aucun mot `a_recalculer`).
-- NE PAS REJOUER (non idempotent). Étape 1 : aperçu (false). Étape 2 : application (true), puis suppression.
create or replace function public._recaler_achats(appliquer boolean, avant timestamptz)
returns table (id bigint, joueur text, titre text, sens text, le timestamptz, prix_avant numeric, prix_apres numeric,
               parts_avant numeric, parts_apres numeric, montant numeric)
language plpgsql security definer set search_path = public as $$
declare
  o record; cle text := ''; pos_av numeric; pos_ap numeric; pc numeric; q numeric; px numeric;
begin
  for o in
    select x.*, j.pseudo from ordres x join joueurs j on j.id = x.joueur
    where (x.joueur, x.titre) in (select p.joueur, p.titre from positions p where p.quantite > 0)
    order by x.joueur, x.titre, x.cree_le
  loop
    if cle <> o.joueur::text || '#' || o.titre then
      if cle <> '' and appliquer then
        update positions set quantite = greatest(0, pos_ap)
          where positions.joueur = split_part(cle, '#', 1)::uuid and positions.titre = split_part(cle, '#', 2);
      end if;
      cle := o.joueur::text || '#' || o.titre; pos_av := 0; pos_ap := 0;
    end if;
    px := o.prix;
    if o.sens = 'investir' then
      pc := prix_a(o.titre, o.cree_le);
      if o.cree_le < avant and pc is not null and pc > 0 and abs(o.prix / pc - 1) > 0.10 then
        px := round(pc, 1); q := o.montant / px;
      else
        q := o.quantite;
      end if;
      pos_av := pos_av + o.quantite; pos_ap := pos_ap + q;
    else
      q := case when pos_av > 0 then o.quantite / pos_av * pos_ap else o.quantite end;
      pos_av := pos_av - o.quantite; pos_ap := pos_ap - q;
    end if;
    if appliquer and (px <> o.prix or q <> o.quantite) then
      update ordres set prix = px, quantite = q where ordres.id = o.id;
    end if;
    id := o.id; joueur := o.pseudo; titre := o.titre; sens := o.sens; le := o.cree_le;
    prix_avant := o.prix; prix_apres := px; parts_avant := round(o.quantite, 4); parts_apres := round(q, 4);
    montant := o.montant;
    return next;
  end loop;
  if cle <> '' and appliquer then
    update positions set quantite = greatest(0, pos_ap)
      where positions.joueur = split_part(cle, '#', 1)::uuid and positions.titre = split_part(cle, '#', 2);
  end if;
end $$;
revoke all on function public._recaler_achats(boolean, timestamptz) from public, anon, authenticated;

-- Étape 1 : select * from public._recaler_achats(false, '2026-12-02 00:00+00') where prix_avant <> prix_apres;
-- Étape 2 : select count(*) from public._recaler_achats(true, '2026-12-02 00:00+00');
--           drop function public._recaler_achats(boolean, timestamptz);
