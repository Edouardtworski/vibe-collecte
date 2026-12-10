-- STRILLO · échanges entre l'équipe (admin) et chaque joueur (10/12, demande d'Eddy : « pouvoir répondre au joueur, comme un
-- petit chat entre l'admin et le joueur, pour chaque joueur »). Rejouable, à rejouer après compte.sql, admin.sql et retrait.sql.
-- La table `remarques` devient le fil de chaque joueur : un message du joueur (formulaire de Mon compte) ou une réponse de l'admin.
alter table public.remarques add column if not exists de_admin   boolean not null default false;
alter table public.remarques add column if not exists lu_le      timestamptz;      -- lu par le destinataire
alter table public.remarques add column if not exists signale_le timestamptz;      -- message du joueur signalé aux admins
-- les remarques d'avant ont déjà été lues dans l'ancienne liste de l'Admin : ni « non lues », ni notification
update public.remarques set lu_le = coalesce(lu_le, cree_le), signale_le = coalesce(signale_le, cree_le)
 where not de_admin and cree_le < '2026-12-10 22:30:00+01';   -- date fixe : rejouer le fichier ne touche pas aux nouveaux messages
create index if not exists remarques_joueur on public.remarques (joueur, cree_le);

-- le joueur lit son fil (les réponses de l'équipe passent en « lues »)
create or replace function public.ma_conversation() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if auth.uid() is null then return '[]'::json; end if;
  select coalesce(json_agg(json_build_object('texte', texte, 'le', cree_le, 'admin', de_admin) order by cree_le), '[]'::json) into r
    from (select * from remarques where joueur = auth.uid() order by cree_le desc limit 100) x;
  update remarques set lu_le = now() where joueur = auth.uid() and de_admin and lu_le is null;
  return r;
end $$;

-- réponses de l'équipe pas encore lues (pastille sur Mon compte)
create or replace function public.mes_reponses_non_lues() returns integer
language sql stable security definer set search_path = public as $$
  select count(*)::int from remarques where joueur = auth.uid() and de_admin and lu_le is null
$$;

-- admin : une ligne par joueur qui a écrit ou reçu un message, les fils avec des messages non lus d'abord
create or replace function public.admin_conversations() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(c order by c.non_lus > 0 desc, c.le desc), '[]'::json) from (
    select r.joueur as id, coalesce(j.pseudo, max(r.pseudo) filter (where not r.de_admin), 'compte supprimé') as pseudo, j.avatar,
           (array_agg(r.texte order by r.cree_le desc))[1] as dernier,
           (array_agg(r.de_admin order by r.cree_le desc))[1] as dernier_admin,
           max(r.cree_le) as le,
           count(*) filter (where not r.de_admin and r.lu_le is null) as non_lus,
           count(*) as nb
    from remarques r left join joueurs j on j.id = r.joueur
    where r.joueur is not null
    group by r.joueur, j.pseudo, j.avatar
    order by max(r.cree_le) desc limit 100) c);
end $$;

-- admin : le fil d'un joueur (ses messages passent en « lus »)
create or replace function public.admin_conversation(j uuid) returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select coalesce(json_agg(json_build_object('texte', texte, 'le', cree_le, 'admin', de_admin, 'lu', lu_le) order by cree_le), '[]'::json)
    into r from remarques where joueur = j;
  update remarques set lu_le = now() where joueur = j and not de_admin and lu_le is null;
  return r;
end $$;

-- admin : répondre ; le joueur reçoit une notification (envoyée par alertes.py) et un bandeau à sa prochaine ouverture
create or replace function public.admin_repondre(j uuid, t text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  if length(trim(coalesce(t, ''))) < 2 then raise exception 'Message trop court'; end if;
  if not exists (select 1 from joueurs where id = j) then raise exception 'Ce joueur n''existe plus'; end if;
  insert into remarques (joueur, pseudo, texte, de_admin) values (j, 'STRILLO', left(trim(t), 2000), true);
  insert into notifications (joueur, titre, texte, type) values (j, 'STRILLO', left(trim(t), 300), 'support');
end $$;

-- serveur : messages de joueurs pas encore signalés aux admins (alertes.py)
create or replace function public.messages_a_signaler() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  select coalesce(json_agg(json_build_object('pseudo', coalesce(j.pseudo, r.pseudo), 'texte', r.texte) order by r.cree_le), '[]'::json)
    into r from remarques r left join joueurs j on j.id = r.joueur where not r.de_admin and r.signale_le is null;
  update remarques set signale_le = now() where not de_admin and signale_le is null;
  return r;
end $$;

-- le bandeau du jeu montre aussi les réponses de l'équipe (remplace la version de retrait.sql)
create or replace function public.mes_annonces() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if auth.uid() is null then return '[]'::json; end if;
  select coalesce(json_agg(json_build_object('titre', titre, 'texte', texte, 'type', type) order by cree_le), '[]'::json) into r
    from notifications where joueur = auth.uid()
     and type in ('valide', 'sante', 'retire', 'retire_envoye', 'support', 'support_envoye') and not vu;
  update notifications set vu = true where joueur = auth.uid()
     and type in ('valide', 'sante', 'retire', 'retire_envoye', 'support', 'support_envoye') and not vu;
  return r;
end $$;

revoke all on function public.ma_conversation(), public.mes_reponses_non_lues(), public.admin_conversations(),
  public.admin_conversation(uuid), public.admin_repondre(uuid, text), public.messages_a_signaler() from public, anon;
grant execute on function public.ma_conversation(), public.mes_reponses_non_lues(), public.admin_conversations(),
  public.admin_conversation(uuid), public.admin_repondre(uuid, text) to authenticated;
revoke all on function public.messages_a_signaler() from authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.messages_a_signaler() to service_role;
  end if;
end $$;

select 'support-ok' as jeton, (select count(*) from public.remarques) as messages;
