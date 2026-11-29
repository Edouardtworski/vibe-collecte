-- STRILLO · fiche joueur (visible depuis le classement) + option « portefeuille masqué ».
-- À coller une fois dans SQL Editor › Run.

alter table public.joueurs add column if not exists masque boolean not null default false;

create or replace view public.classement as
  select j.pseudo,
         round(j.solde + coalesce(sum(p.quantite * prix(p.titre, j.id)), 0)) as total,
         j.cree_le, j.avatar, j.id as jid
  from public.joueurs j left join public.positions p on p.joueur = j.id and p.quantite > 0
  group by j.id;
grant select on public.classement to authenticated;

-- réglage : masquer son portefeuille (option premium, offerte pendant la bêta)
create or replace function public.maj_masque(m boolean) returns void
language sql security definer set search_path = public as $$
  update joueurs set masque = coalesce(m, false) where id = auth.uid()
$$;
revoke all on function public.maj_masque(boolean) from public, anon;
grant execute on function public.maj_masque(boolean) to authenticated;

-- fiche d'un joueur : ses 3 plus grosses positions d'il y a 24 h (en % de ses positions), ses 3 meilleurs coups
create or replace function public.fiche_joueur(j uuid) returns json
language plpgsql stable security definer set search_path = public as $$
declare jo joueurs%rowtype; tot numeric; pos json; coups json; nb_ordres integer;
begin
  select * into jo from joueurs where id = j;
  if not found then raise exception 'Joueur introuvable'; end if;
  select round(jo.solde + coalesce(sum(p.quantite * prix(p.titre, jo.id)), 0)) into tot
    from positions p where p.joueur = jo.id and p.quantite > 0;
  select count(*) into nb_ordres from ordres where joueur = jo.id;
  if jo.masque and j <> auth.uid() then
    return json_build_object('pseudo', jo.pseudo, 'avatar', jo.avatar, 'cree_le', jo.cree_le, 'total', tot,
                             'masque', true, 'ordres', nb_ordres);
  end if;
  -- positions telles qu'elles étaient il y a 24 h (décalage anti-copie), valorisées au cours actuel
  with q as (
    select o.titre, sum(case when o.sens = 'investir' then o.quantite else -o.quantite end) as quantite
    from ordres o where o.joueur = jo.id and o.cree_le < now() - interval '24 hours'
    group by o.titre having sum(case when o.sens = 'investir' then o.quantite else -o.quantite end) > 1e-9
  ), v as (select titre, quantite * prix(titre) as valeur from q)
  select coalesce(json_agg(x order by x.part desc), '[]'::json) into pos from (
    select titre, round(100 * valeur / nullif(sum(valeur) over (), 0)) as part from v order by valeur desc limit 3
  ) x;
  -- meilleurs coups : chaque vente comparée au prix moyen des achats qui la précèdent
  select coalesce(json_agg(c order by c.perf desc), '[]'::json) into coups from (
    select r.titre, round(a.prix_moyen, 1) as achat, round(r.prix, 1) as vente, round(r.prix / a.prix_moyen - 1, 4) as perf, r.cree_le
    from ordres r
    cross join lateral (
      select sum(i.montant) / nullif(sum(i.quantite), 0) as prix_moyen from ordres i
      where i.joueur = r.joueur and i.titre = r.titre and i.sens = 'investir' and i.cree_le <= r.cree_le
    ) a
    where r.joueur = jo.id and r.sens = 'retirer' and a.prix_moyen is not null
    order by r.prix / a.prix_moyen desc limit 3
  ) c;
  return json_build_object('pseudo', jo.pseudo, 'avatar', jo.avatar, 'cree_le', jo.cree_le, 'total', tot,
                           'masque', jo.masque, 'ordres', nb_ordres, 'positions', pos, 'coups', coups);
end $$;
revoke all on function public.fiche_joueur(uuid) from public, anon;
grant execute on function public.fiche_joueur(uuid) to authenticated;

select 'ok' as joueurs;
