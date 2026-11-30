-- STRILLO · back-office (30/11/2026). À exécuter après pression.sql. Rejouable.
--   1. Mot validé par l'admin → message aux joueurs qui l'avaient cherché (notification téléphone
--      + bandeau dans le jeu à la prochaine ouverture).
--   2. Remarques des joueurs, modération du chat, liste des joueurs : lisibles dans l'écran Admin.

-- ═════════════ 1. Annonce des mots validés ═════════════
alter table public.titres add column if not exists valide_le timestamptz;
alter table public.notifications add column if not exists type text;
alter table public.notifications add column if not exists vu boolean not null default false;

create or replace function public.valider_mot(t text, ok boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  if ok then
    update titres set statut = 'actif', valide_le = now() where titre = t;
  else
    update titres set statut = 'refuse' where titre = t;
    insert into liste_noire (expression)
      select e from titres, unnest(expressions) e where titre = t
      on conflict do nothing;
  end if;
end $$;

-- joueurs à prévenir : celui qui a fait entrer le mot + ceux qui l'ont cherché dans les 7 jours avant la validation
create or replace function public.mots_valides_a_annoncer() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x), '[]'::json) from (
    select distinct j.joueur, t.titre
    from titres t
    cross join lateral (
      select t.cree_par as joueur
      union
      select e.joueur from evenements e
      where e.type = 'recherche' and e.titre = t.titre and e.cree_le between t.valide_le - interval '7 days' and t.valide_le
    ) j
    where t.statut = 'actif' and t.valide_le > now() - interval '7 days' and j.joueur is not null
      and exists (select 1 from joueurs where id = j.joueur)
      and not exists (select 1 from notifications n where n.joueur = j.joueur and n.titre = t.titre and n.type = 'valide')
  ) x
$$;

-- bandeau dans le jeu : annonces pas encore vues par le joueur connecté (puis marquées vues)
create or replace function public.mes_annonces() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if auth.uid() is null then return '[]'::json; end if;
  select coalesce(json_agg(json_build_object('titre', titre, 'texte', texte) order by cree_le), '[]'::json) into r
    from notifications where joueur = auth.uid() and type = 'valide' and not vu;
  update notifications set vu = true where joueur = auth.uid() and type = 'valide' and not vu;
  return r;
end $$;

-- ═════════════ 2. Back-office ═════════════
create or replace function public.admin_remarques() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(json_build_object('pseudo', coalesce(j.pseudo, r.pseudo, 'compte supprimé'),
            'texte', r.texte, 'le', r.cree_le) order by r.cree_le desc), '[]'::json)
          from (select * from remarques order by cree_le desc limit 100) r left join joueurs j on j.id = r.joueur);
end $$;

create or replace function public.admin_moderation() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(json_build_object('id', m.id, 'pseudo', j.pseudo, 'texte', m.texte, 'le', m.cree_le,
            'masque', m.masque, 'signalements', (select count(*) from signalements s where s.message = m.id))
            order by m.cree_le desc), '[]'::json)
          from messages m join joueurs j on j.id = m.joueur
          where m.masque or exists (select 1 from signalements s where s.message = m.id));
end $$;

create or replace function public.admin_retablir_message(m bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  update messages set masque = false where id = m;
  delete from signalements where message = m;
end $$;

create or replace function public.admin_joueurs() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.total desc), '[]'::json) from (
    select j.pseudo, u.email, j.cree_le,
           (select max(jour) from presences p where p.joueur = j.id) as derniere_visite,
           (select count(*) from presences p where p.joueur = j.id) as jours_joues,
           (select count(*) from ordres o where o.joueur = j.id) as ordres,
           c.total, exists (select 1 from abonnements_push a where a.joueur = j.id) as notifications
    from joueurs j left join auth.users u on u.id = j.id left join classement c on c.jid = j.id
  ) x);
end $$;

revoke all on function public.mots_valides_a_annoncer() from public, anon, authenticated;
grant execute on function public.mes_annonces(), public.admin_remarques(), public.admin_moderation(),
  public.admin_retablir_message(bigint), public.admin_joueurs() to authenticated;
revoke all on function public.mes_annonces(), public.admin_remarques(), public.admin_moderation(),
  public.admin_retablir_message(bigint), public.admin_joueurs() from anon;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.mots_valides_a_annoncer() to service_role;
  end if;
end $$;

-- rattrapage : les mots validés aujourd'hui avant cette mise à jour (encore marqués d'un motif)
update public.titres set valide_le = now()
  where statut = 'actif' and motif is not null and valide_le is null;
