-- 5/12 (demande d'Eddy) : classement du mois avec le nombre de mots détenus en ce moment par chaque joueur
-- (comme dans les ligues ; caché pour un portefeuille masqué, sauf pour soi ; vide pour une saison clôturée).
-- Remplace la version de saisons.sql (une colonne de plus : il faut supprimer puis recréer la fonction).
drop function if exists public.classement_saison(text);
create function public.classement_saison(s text default null)
returns table (jid uuid, pseudo text, avatar text, valeur numeric, depart numeric, pct numeric, rang integer, nb integer, marque text, nb_mots integer)
language plpgsql stable security definer set search_path = public as $$
declare sid text := coalesce(s, saison_courante());
begin
  if exists (select 1 from saisons where id = sid and cloturee) then
    return query select r.joueur, j.pseudo, j.avatar, r.valeur, r.depart, r.pct, r.rang, r.nb, d.palier, null::integer
      from resultats r join joueurs j on j.id = r.joueur left join distinctions() d on d.jid = r.joueur
      where r.saison = sid order by r.rang;
  else
    return query select c.jid, c.pseudo, c.avatar, c.valeur, c.depart, c.pct, c.rang, c.nb, d.palier,
        case when j.masque and c.jid <> auth.uid() then null::integer
             else (select count(*)::integer from positions p where p.joueur = c.jid and p.quantite > 0) end
      from _calcul_saison(sid) c join joueurs j on j.id = c.jid left join distinctions() d on d.jid = c.jid order by c.rang;
  end if;
end $$;
grant execute on function public.classement_saison(text) to authenticated;
