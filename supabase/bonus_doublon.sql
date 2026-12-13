-- STRILLO · bonus de ligue : jamais deux fois le même en même temps (13/12/2026, cas Negan : 2 appuis sur « Espion »
-- à la même minute, 2 bonus dépensés pour le même effet). À rejouer après recompenses.sql. Rejouable.
--   1. jouer_carte : les appels d'un même joueur dans une ligue passent l'un après l'autre, et le même bonus
--      (même type, même ami, même mot) est refusé tant que le premier est en cours.
--   2. Reprise : les doublons déjà dépensés (même bonus rejoué moins de 60 s après) sont rendus, leur message retiré.

create or replace function public.jouer_carte(lid bigint, p_carte text, p_cible uuid default null, t text default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; moi_ text; cible_ text; q numeric; bouc bigint; bloque boolean := false; txt text; fin_ timestamptz;
        joues integer; extra integer; champ bigint;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  perform _ligue_ouverte(lid);
  perform pg_advisory_xact_lock(hashtext('carte-' || lid::text || '-' || uid::text));   -- deux appuis en même temps : l'un après l'autre
  if p_carte not in ('double', 'brouillard', 'bouclier', 'espion', 'gel') then raise exception 'Bonus inconnu.'; end if;
  joues := (select count(*) from ligue_cartes where ligue = lid and joueur = uid and debut >= l.debut);
  extra := (select count(*) from bonus_champion where joueur = uid and ligue = lid and utilise_le >= l.debut);
  if joues >= 5 + extra then
    select id into champ from bonus_champion where joueur = uid and utilise_le is null order by gagne_le limit 1 for update;
    if champ is null then raise exception 'Tu as déjà joué tes % bonus dans cette ligue.', 5 + extra; end if;
  end if;
  moi_ := (select pseudo from joueurs where id = uid);
  if p_carte in ('espion', 'gel') then
    if p_cible is null or p_cible = uid or not exists (select 1 from ligue_membres where ligue = lid and joueur = p_cible) then raise exception 'Choisis un ami de la ligue.'; end if;
    cible_ := (select pseudo from joueurs where id = p_cible);
    select id into bouc from ligue_cartes where ligue = lid and joueur = p_cible and carte = 'bouclier' and fin is null order by debut limit 1;
    if bouc is not null then update ligue_cartes set fin = now() where id = bouc; bloque := true; end if;
  end if;
  if p_carte = 'gel' and (t is null or not exists (select 1 from titres where titre = t and statut = 'actif')) then raise exception 'Choisis un mot à geler.'; end if;
  if p_carte = 'double' then
    q := case when l.porte = 'ligue' then (select quantite from ligue_positions where ligue = lid and joueur = uid and titre = t)
              else (select quantite from positions where joueur = uid and titre = t) end;
    if coalesce(q, 0) <= 0 then raise exception 'Choisis un mot que tu détiens.'; end if;
  end if;
  if p_carte <> 'bouclier' and exists (select 1 from ligue_cartes where ligue = lid and joueur = uid and carte = p_carte and fin > now()
                                      and cible is not distinct from p_cible and titre is not distinct from t) then
    raise exception 'Ce bonus est déjà en cours : attends qu''il se termine pour le rejouer.';
  end if;
  if p_carte = 'bouclier' and exists (select 1 from ligue_cartes where ligue = lid and joueur = uid and carte = 'bouclier' and fin is null) then
    raise exception 'Ton bouclier est déjà prêt.';
  end if;
  if champ is not null then update bonus_champion set ligue = lid, utilise_le = now() where id = champ; end if;
  fin_ := case p_carte when 'brouillard' then now() + interval '7 days' when 'bouclier' then null else now() + interval '24 hours' end;
  insert into ligue_cartes (ligue, joueur, carte, cible, titre, q, px0, fin, bloquee)
    values (lid, uid, p_carte, p_cible, t, q, case when p_carte = 'double' then prix(t, uid) end, fin_, bloque);
  txt := case p_carte
    when 'double' then '⚡ ' || moi_ || ' a doublé ' || replace(t, '$', '') || ' pour 24 h'
    when 'brouillard' then '🌫️ ' || moi_ || ' a caché son portefeuille pour 7 jours'
    when 'espion' then '🕵️ ' || moi_ || ' espionne ' || cible_ || ' pendant 24 h'
    when 'gel' then '🧊 ' || moi_ || ' a gelé ' || replace(t, '$', '') || ' pour ' || cible_ || ' pendant 24 h'
    else null end;
  if bloque then txt := '🛡️ Le bouclier de ' || cible_ || ' a arrêté le bonus de ' || moi_ || ' !'; end if;
  if txt is not null and champ is not null then txt := txt || ' (bonus de champion 👑)'; end if;
  if txt is not null then insert into ligue_messages (ligue, texte) values (lid, txt); end if;
  if p_carte in ('espion', 'gel') then
    insert into notifications (joueur, titre, texte, type) values (p_cible, l.nom,
      case when bloque then '🛡️ Ton bouclier a arrêté ' || case p_carte when 'gel' then 'le Gel' else 'l''Espion' end || ' de ' || moi_ || '.'
           when p_carte = 'gel' then '🧊 ' || moi_ || ' t''a gelé ' || replace(t, '$', '') || ' pendant 24 h dans ' || l.nom || '. Riposte ?'
           else '🕵️ ' || moi_ || ' voit ton portefeuille en direct pendant 24 h dans ' || l.nom || '.' end, 'lg_carte');
  end if;
  return json_build_object('bloquee', bloque, 'champion', champ is not null);
end $$;

-- 2. doublons déjà joués : on garde le premier, on rend les suivants
delete from public.ligue_cartes c using public.ligue_cartes p
 where p.ligue = c.ligue and p.joueur = c.joueur and p.carte = c.carte and p.carte <> 'bouclier'
   and p.cible is not distinct from c.cible and p.titre is not distinct from c.titre
   and p.id < c.id and c.debut - p.debut < interval '60 seconds';
delete from public.ligue_messages m using public.ligue_messages p
 where p.ligue = m.ligue and m.joueur is null and p.joueur is null and p.texte = m.texte
   and p.id < m.id and m.cree_le - p.cree_le < interval '60 seconds'
   and (m.texte like '🕵️%' or m.texte like '🧊%' or m.texte like '⚡%' or m.texte like '🌫️%');

select 'doublon-ok' as jeton, (select count(*) from public.ligue_cartes) as bonus_joues;
