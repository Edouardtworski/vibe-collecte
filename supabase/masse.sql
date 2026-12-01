-- STRILLO · liste Admin « Mots ajoutés automatiquement » sans les ajouts en masse (1/12/2026). Après six.sql. Rejouable.
-- Décision d'Eddy du 1/12 : la liste ne montre que les mots repérés chaque heure par le jeu (7 jours),
-- pas les listes ajoutées d'un coup (mots.yml : top du mois, top de l'année le 30/11).
alter table public.titres add column if not exists en_masse boolean not null default false;
update public.titres set en_masse = true
  where auto and not en_masse and cree_le >= '2026-11-30 19:00+00' and cree_le < '2026-11-30 22:00+00';

create or replace function public.admin_auto() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.cree_le desc), '[]'::json) from (
    select t.titre, t.statut, t.sensible, t.cat, t.cree_le, c.prix, c.mentions24h,
           (select count(*) from positions p where p.titre = t.titre and p.quantite > 0) as detenteurs
    from titres t left join cotes c on c.titre = t.titre
    where t.auto and not t.en_masse and t.statut <> 'refuse' and t.cree_le > now() - interval '7 days') x);
end $$;

select 'masse-ok' as jeton, count(*) filter (where en_masse) as en_masse,
       count(*) filter (where auto and not en_masse and cree_le > now() - interval '7 days') as dans_la_liste from public.titres;
