-- STRILLO · modération des chats de ligue (11/12/2026, décision d'Eddy « les 4 ») — à rejouer après ligues.sql et chat.sql
--  1. l'organisateur supprime n'importe quel message de sa ligue, chacun supprime les siens (l'admin aussi) ;
--  2. chaque membre peut signaler un message : masqué à 3 signalements (2 dans une ligue de 4 joueurs ou moins) ;
--  3. l'admin ne voit que les messages signalés des ligues (rétablir / supprimer) ;
--  4. l'admin gère la liste des mots bannis (gros_mots), appliquée aux prochains messages.
alter table public.ligue_messages add column if not exists masque boolean not null default false;
create table if not exists public.ligue_signalements (
  message bigint not null references public.ligue_messages(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  cree_le timestamptz not null default now(),
  primary key (message, joueur)
);
alter table public.ligue_signalements enable row level security;
revoke all on public.ligue_signalements from anon, authenticated;

create or replace function public.supprimer_message_ligue(m bigint) returns void
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); g ligue_messages;
begin
  select * into g from ligue_messages where id = m;
  if g.id is null then return; end if;
  if g.joueur is null and not est_admin() then raise exception 'Ce message du jeu ne se supprime pas.'; end if;
  if not (g.joueur = uid or est_admin() or exists (select 1 from ligues l where l.id = g.ligue and l.organisateur = uid)) then
    raise exception 'Seuls l''auteur et l''organisateur de la ligue peuvent supprimer ce message.';
  end if;
  delete from ligue_messages where id = m;
end $$;

create or replace function public.signaler_message_ligue(m bigint) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); g ligue_messages; n integer; seuil integer;
begin
  select * into g from ligue_messages where id = m;
  if g.id is null then raise exception 'Message introuvable.'; end if;
  perform _membre(g.ligue);
  if g.joueur is null then raise exception 'Ce message vient du jeu.'; end if;
  if g.joueur = uid then raise exception 'C''est ton message : tu peux le supprimer.'; end if;
  insert into ligue_signalements (message, joueur) values (m, uid) on conflict do nothing;
  select count(*) into n from ligue_signalements where message = m;
  seuil := case when (select count(*) from ligue_membres where ligue = g.ligue) <= 4 then 2 else 3 end;
  if n >= seuil then update ligue_messages set masque = true where id = m; end if;
  return json_build_object('signalements', n, 'masque', n >= seuil);
end $$;

-- le chat d'une ligue : + id, masque (texte caché), sup (je peux supprimer), sig (je l'ai signalé)
create or replace function public.messages_ligue(lid bigint) returns json
language plpgsql security definer set search_path = public as $$
declare r json; dernier bigint; uid uuid := auth.uid(); orga boolean;
begin
  perform _membre(lid);
  select organisateur = uid into orga from ligues where id = lid;
  select coalesce(json_agg(json_build_object('id', x.id, 'pseudo', x.pseudo, 'avatar', x.avatar, 'moi', x.joueur = uid,
                                            'texte', case when x.masque then '' else x.texte end, 'le', x.cree_le, 'masque', x.masque,
                                            'sup', x.joueur is not null and (x.joueur = uid or coalesce(orga, false)),
                                            'sig', exists (select 1 from ligue_signalements s where s.message = x.id and s.joueur = uid)) order by x.id), '[]'::json), max(x.id)
    into r, dernier
    from (select g.*, j.pseudo, j.avatar from ligue_messages g left join joueurs j on j.id = g.joueur
          where g.ligue = lid order by g.id desc limit 80) x;
  if dernier is not null then update ligue_membres set lu = greatest(lu, dernier) where ligue = lid and joueur = uid; end if;
  return r;
end $$;

-- admin : seulement les messages signalés ou masqués des ligues
create or replace function public.admin_moderation_ligues() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(json_build_object('id', g.id, 'ligue', l.nom, 'pseudo', j.pseudo, 'texte', g.texte, 'le', g.cree_le,
            'masque', g.masque, 'signalements', (select count(*) from ligue_signalements s where s.message = g.id))
            order by g.cree_le desc), '[]'::json)
          from ligue_messages g join ligues l on l.id = g.ligue left join joueurs j on j.id = g.joueur
          where g.masque or exists (select 1 from ligue_signalements s where s.message = g.id));
end $$;

create or replace function public.admin_retablir_message_ligue(m bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  update ligue_messages set masque = false where id = m;
  delete from ligue_signalements where message = m;
end $$;

-- admin : mots bannis des chats et des noms de ligue (masqués par filtrer() dans les prochains messages)
create or replace function public.admin_gros_mots() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(mot order by mot), '[]'::json) from gros_mots);
end $$;

create or replace function public.admin_gros_mot(p_mot text, p_retirer boolean default false) returns json
language plpgsql security definer set search_path = public as $$
declare x text := lower(btrim(regexp_replace(coalesce(p_mot, ''), '\s+', ' ', 'g')));
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  if p_retirer then delete from gros_mots where mot = x; return admin_gros_mots(); end if;
  if char_length(x) < 2 or char_length(x) > 40 then raise exception 'Entre 2 et 40 caractères.'; end if;
  if x !~ '^[[:alpha:][:digit:] ''’-]+$' then raise exception 'Seulement des lettres, des chiffres, des espaces, des tirets et des apostrophes.'; end if;
  insert into gros_mots (mot) values (x) on conflict do nothing;
  return admin_gros_mots();
end $$;

revoke all on function public.supprimer_message_ligue(bigint), public.signaler_message_ligue(bigint), public.messages_ligue(bigint),
  public.admin_moderation_ligues(), public.admin_retablir_message_ligue(bigint), public.admin_gros_mots(), public.admin_gros_mot(text, boolean) from public, anon;
grant execute on function public.supprimer_message_ligue(bigint), public.signaler_message_ligue(bigint), public.messages_ligue(bigint),
  public.admin_moderation_ligues(), public.admin_retablir_message_ligue(bigint), public.admin_gros_mots(), public.admin_gros_mot(text, boolean) to authenticated;
