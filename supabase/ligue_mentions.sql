-- STRILLO · chat de ligue : mentions « @pseudo » et notification des nouveaux messages (11/12/2026, demande de Negan,
-- décision d'Eddy « C » : les deux). À rejouer après ligues.sql (remplace envoyer_ligue).
--  · « @pseudo » d'un membre dans un message → notification 'lg_mention' à ce membre (envoyée par alertes.py au passage suivant) ;
--  · les autres membres → notification 'lg_chat', une par ligue toutes les 30 min au plus (ligue_membres.chat_notif),
--    jamais à un membre qui a écrit lui-même dans la ligue depuis moins de 5 min (il est dans la conversation).
alter table public.ligue_membres add column if not exists chat_notif timestamptz;

create or replace function public.envoyer_ligue(lid bigint, t text) returns bigint
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); x text := btrim(coalesce(t, '')); nid bigint; moi_ text; nom_ text; court text;
begin
  perform _membre(lid);
  if x = '' then raise exception 'Message vide.'; end if;
  if char_length(x) > 500 then raise exception 'Trop long : 500 caractères maximum.'; end if;
  if exists (select 1 from ligue_messages where joueur = uid and cree_le > now() - interval '3 seconds') then
    raise exception 'Doucement : un message toutes les 3 secondes.';
  end if;
  x := filtrer(x);
  insert into ligue_messages (ligue, joueur, texte) values (lid, uid, x) returning id into nid;
  update ligue_membres set lu = nid where ligue = lid and joueur = uid;
  select pseudo into moi_ from joueurs where id = uid;
  select nom into nom_ from ligues where id = lid;
  court := moi_ || ' : ' || case when char_length(x) > 140 then left(x, 140) || '…' else x end;
  -- mentions : « @pseudo » (sans tenir compte des majuscules)
  insert into notifications (joueur, titre, texte, type)
    select m.joueur, nom_, court, 'lg_mention'
    from ligue_membres m join joueurs j on j.id = m.joueur
    where m.ligue = lid and m.joueur <> uid and position(lower('@' || j.pseudo) in lower(x)) > 0;
  -- les autres membres : une notification par ligue toutes les 30 min au plus
  with cibles as (
    update ligue_membres m set chat_notif = now()
    from joueurs j
    where j.id = m.joueur and m.ligue = lid and m.joueur <> uid
      and position(lower('@' || j.pseudo) in lower(x)) = 0
      and (m.chat_notif is null or m.chat_notif < now() - interval '30 minutes')
      and not exists (select 1 from ligue_messages g where g.ligue = lid and g.joueur = m.joueur and g.cree_le > now() - interval '5 minutes')
    returning m.joueur)
  insert into notifications (joueur, titre, texte, type) select joueur, nom_, court, 'lg_chat' from cibles;
  return nid;
end $$;
