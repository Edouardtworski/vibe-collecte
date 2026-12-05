-- STRILLO · Admin → « Ligues » (5/12, demande d'Eddy) : chiffres et liste des ligues. Rejouable.
-- Jamais le texte des chats de ligue (privés entre amis) : seulement le nombre de messages.
create or replace function public.admin_ligues() returns json
language plpgsql stable security definer set search_path = public as $$
declare r json;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select json_build_object(
    'total',      (select count(*) from ligues),
    'en_cours',   (select count(*) from ligues where not terminee and (debut is null or debut <= now())),
    'a_venir',    (select count(*) from ligues where not terminee and debut > now()),
    'terminees',  (select count(*) from ligues where terminee),
    'joueurs',    (select count(distinct joueur) from ligue_membres),
    'ordres_7j',  (select count(*) from ligue_ordres where cree_le > now() - interval '7 days'),
    'bonus_7j',   (select count(*) from ligue_cartes where debut > now() - interval '7 days'),
    'messages_7j',(select count(*) from ligue_messages where joueur is not null and cree_le > now() - interval '7 days'),
    'par_duree',  (select coalesce(json_object_agg(d, n), '{}') from (select coalesce(duree, 'mois') d, count(*) n from ligues group by 1) x),
    'bonus',      (select coalesce(json_object_agg(carte, n), '{}') from (select carte, count(*) n from ligue_cartes group by 1) x),
    'liste', (select coalesce(json_agg(x order by x.terminee, x.actif desc nulls last, x.cree_le desc), '[]') from (
       select l.id, l.nom, l.emo, l.theme, l.duree, l.debut, l.fin, l.terminee, l.manche, l.cree_le,
              (select pseudo from joueurs where id = l.organisateur) as orga,
              (select count(*) from ligue_membres m where m.ligue = l.id) as membres,
              (select count(distinct o.joueur) from ligue_ordres o where o.ligue = l.id) as actifs_ligue,
              (select count(*) from ligue_ordres o where o.ligue = l.id) as ordres,
              (select count(*) from ligue_cartes c where c.ligue = l.id) as bonus,
              (select count(*) from ligue_messages g where g.ligue = l.id and g.joueur is not null) as messages,
              greatest((select max(cree_le) from ligue_ordres o where o.ligue = l.id),
                       (select max(cree_le) from ligue_messages g where g.ligue = l.id and g.joueur is not null)) as actif
         from ligues l limit 200) x)
  ) into r;
  return r;
end $$;
revoke all on function public.admin_ligues() from public, anon;
grant execute on function public.admin_ligues() to authenticated;

select 'admin-ligues-ok' as jeton;
