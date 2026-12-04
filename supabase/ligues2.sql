-- STRILLO · ligues entre amis : portefeuille de ligue présenté comme le portefeuille général (4/12 au soir, remarque d'Eddy :
-- « les portefeuilles ne se ressemblent pas »). Rejouable. À appliquer après ligues.sql.

-- Mes ordres dans une ligue (nombre d'achats, détail des achats, points sur la courbe du mot), mois en cours.
create or replace function public.ligue_mes_ordres(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform _membre(lid);
  return (select coalesce(json_agg(json_build_object('titre', o.titre, 'sens', o.sens, 'prix', o.prix, 'montant', o.montant, 'cree_le', o.cree_le)
                                   order by o.cree_le), '[]'::json)
          from ligue_ordres o where o.ligue = lid and o.joueur = auth.uid() and o.cree_le >= _debut_mois());
end $$;

-- Courbe de la valeur de mon portefeuille de ligue : reconstituée depuis mes ordres et les courbes des mots.
-- Elle part du plus récent de : début du mois, arrivée dans la ligue, dernière copie du portefeuille général
-- (une copie remplace le portefeuille sans ordre de revente : avant elle, on ne sait pas reconstituer).
-- Un point par heure sur 7 jours, toutes les 3 h au-delà. Prix sans l'effet joueurs (le dernier point est la vraie valeur, ajoutée par la page).
create or replace function public.ma_courbe_ligue(lid bigint, jours int default 30) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); m record; d0 timestamptz; pas interval;
begin
  perform _membre(lid);
  select * into m from ligue_membres where ligue = lid and joueur = uid;
  d0 := greatest(_debut_mois(), m.rejoint_le, coalesce(m.copie_le, '-infinity'), now() - make_interval(days => least(greatest(jours, 1), 31)));
  pas := case when now() - d0 <= interval '7 days' then interval '1 hour' else interval '3 hours' end;
  return (select coalesce(json_agg(json_build_array(extract(epoch from g.h)::bigint, v.total) order by g.h), '[]'::json)
    from generate_series(date_trunc('hour', d0) + interval '1 hour', date_trunc('hour', now()) - interval '1 hour', pas) g(h)
    cross join lateral (select round(m.solde
        + coalesce((select sum(case o.sens when 'investir' then o.montant else -o.montant end)
                    from ligue_ordres o where o.ligue = lid and o.joueur = uid and o.cree_le > g.h), 0)
        + coalesce((select sum(q.q * coalesce(prix_a(q.titre, g.h), 0)) from (
                      select o.titre, sum(case o.sens when 'investir' then o.quantite else -o.quantite end) as q
                      from ligue_ordres o where o.ligue = lid and o.joueur = uid and o.cree_le <= g.h
                        and o.cree_le >= coalesce(m.copie_le, '-infinity') - interval '1 minute'
                      group by o.titre) q where q.q > 0), 0)) as total) v);
end $$;

revoke all on function public.ligue_mes_ordres(bigint), public.ma_courbe_ligue(bigint, int) from public, anon;
grant execute on function public.ligue_mes_ordres(bigint), public.ma_courbe_ligue(bigint, int) to authenticated;

-- Fil des coups des amis sous le classement de la ligue (4/12 au soir, décision d'Eddy : « le direct va en dessous des
-- classements, ligue par ligue », avec 24 h de retard). Sans montants. Brouillard actif = coups cachés ; Espion actif sur
-- un ami = ses coups en direct, même sous Brouillard. Mes propres coups ne sont pas dans le fil (je les vois dans mon portefeuille). 7 jours, 40 lignes.
create or replace function public.ligue_fil(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid();
begin
  perform _membre(lid);
  return (select coalesce(json_agg(json_build_object('pseudo', x.pseudo, 'avatar', x.avatar, 't', x.titre, 'sens', x.sens, 'le', x.cree_le, 'direct', x.direct)
                                   order by x.cree_le desc), '[]'::json)
    from (select j.pseudo, j.avatar, o.titre, o.sens, o.cree_le, e.direct
          from ligue_ordres o join joueurs j on j.id = o.joueur
          cross join lateral (select exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.carte = 'espion'
                                               and c.cible = o.joueur and not c.bloquee and now() < c.fin) as direct) e
          where o.ligue = lid and o.joueur <> uid and o.cree_le >= greatest(_debut_mois(), now() - interval '7 days')
            and (e.direct or o.cree_le <= now() - interval '24 hours')
            and (e.direct or not exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = o.joueur and c.carte = 'brouillard' and now() < c.fin))
          order by o.cree_le desc limit 40) x);
end $$;
revoke all on function public.ligue_fil(bigint) from public, anon;
grant execute on function public.ligue_fil(bigint) to authenticated;
