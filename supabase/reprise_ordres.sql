-- Reprise ponctuelle des ordres passés pendant le trou de presse (29/11 15:00 UTC → 30/11 11:40 UTC).
-- Ces ordres ont été passés à des prix faussés (presse manquante). Décision d'Eddy (30/11) :
-- les recalculer au prix corrigé, pour tous les joueurs.
--   · prix corrigé = dernier point de la courbe corrigée à la fin de l'heure précédant l'ordre ;
--   · achat : les points investis ne changent pas, le nombre de parts est recalculé ;
--   · revente : la part de position revendue reste la même (ex. 100 %), le montant touché est
--     recalculé (prix corrigé si la revente est dans la période, prix d'origine sinon) ;
--     la différence est ajoutée ou retirée du solde du joueur ;
--   · positions mises à jour en conséquence.
-- NE PAS REJOUER (non idempotent). Étape 1 : aperçu (false). Étape 2 : application (true).
create or replace function public._reprise_ordres(appliquer boolean)
returns table (id bigint, joueur text, titre text, sens text, prix_avant numeric, prix_apres numeric,
               parts_avant numeric, parts_apres numeric, montant_avant numeric, montant_apres numeric)
language plpgsql security definer set search_path = public as $$
declare
  o record; cle text := ''; pos_av numeric; pos_ap numeric; pc numeric; q numeric; m numeric;
  dans boolean;
begin
  for o in
    select x.*, j.pseudo from ordres x join joueurs j on j.id = x.joueur
    where (x.joueur, x.titre) in (select y.joueur, y.titre from ordres y
                                  where y.cree_le >= '2026-11-29 15:00+00' and y.cree_le < '2026-11-30 11:40+00')
    order by x.joueur, x.titre, x.cree_le
  loop
    if cle <> o.joueur::text || '#' || o.titre then
      if cle <> '' and appliquer then
        update positions set quantite = greatest(0, pos_ap)
          where positions.joueur = split_part(cle, '#', 1)::uuid and positions.titre = split_part(cle, '#', 2);
      end if;
      cle := o.joueur::text || '#' || o.titre; pos_av := 0; pos_ap := 0;
    end if;
    dans := o.cree_le >= '2026-11-29 15:00+00' and o.cree_le < '2026-11-30 11:40+00';
    pc := case when dans then coalesce(prix_a(o.titre, date_trunc('hour', o.cree_le) - interval '1 second'), o.prix)
               else o.prix end;
    if o.sens = 'investir' then
      q := case when dans then o.montant / pc else o.quantite end;
      m := o.montant;
      pos_av := pos_av + o.quantite; pos_ap := pos_ap + q;
    else
      q := case when pos_av > 0 then o.quantite / pos_av * pos_ap else o.quantite end;
      m := round(q * pc, 2);
      pos_av := pos_av - o.quantite; pos_ap := pos_ap - q;
      if appliquer and m <> o.montant then
        update joueurs set solde = solde + (m - o.montant) where joueurs.id = o.joueur;
      end if;
    end if;
    if appliquer then
      update ordres set prix = round(pc, 1), quantite = q, montant = m where ordres.id = o.id;
    end if;
    id := o.id; joueur := o.pseudo; titre := o.titre; sens := o.sens;
    prix_avant := o.prix; prix_apres := round(pc, 1); parts_avant := round(o.quantite, 4); parts_apres := round(q, 4);
    montant_avant := o.montant; montant_apres := m;
    return next;
  end loop;
  if cle <> '' and appliquer then
    update positions set quantite = greatest(0, pos_ap)
      where positions.joueur = split_part(cle, '#', 1)::uuid and positions.titre = split_part(cle, '#', 2);
  end if;
end $$;
revoke all on function public._reprise_ordres(boolean) from public, anon, authenticated;

-- Étape 1 : select * from public._reprise_ordres(false);
-- Étape 2 : select * from public._reprise_ordres(true); drop function public._reprise_ordres(boolean);
