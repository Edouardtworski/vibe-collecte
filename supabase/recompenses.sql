-- STRILLO · récompenses des ligues (6/12/2026, décision d'Eddy après maquette https://claude.ai/artifact/Knebq8X3iB5AzLaih5Zwhm).
-- Rejouable. À appliquer après ligues3.sql (redéfinit jouer_carte).
--   · trophée à vie pour le 1er (médaille pour le 2e et le 3e) d'une ligue « qui compte » : au moins 4 joueurs classés
--     (≥ 1 ordre) et au moins 48 h entre le départ et la fin (un week-end) ;
--   · le champion gagne 1 bonus de plus, à jouer une fois dans une ligue de son choix (6 au lieu de 5) ;
--   · emblèmes dorés réservés aux champions : 👑 dès 1 victoire, 🦅 à 2, 💎 à 3, 🐉 à 5.
-- Rien ne touche au classement général, aux strilli ni aux cours.

create table if not exists public.ligue_trophees (
  joueur uuid not null references public.joueurs(id) on delete cascade,
  ligue  bigint not null references public.ligues(id) on delete cascade,
  saison text not null,                      -- 'm<manche>' (comme ligue_resultats)
  nom    text not null,
  emo    text,
  rang   integer not null,
  nb     integer not null,
  pct    numeric not null,
  compte boolean not null,                   -- ≥ 4 classés et ≥ 48 h
  le     timestamptz not null default now(),
  primary key (ligue, saison, joueur)
);
alter table public.ligue_trophees enable row level security;

create table if not exists public.bonus_champion (
  id      bigint generated always as identity primary key,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  gagne_ligue bigint, gagne_saison text,
  gagne_le timestamptz not null default now(),
  ligue   bigint references public.ligues(id) on delete set null,   -- ligue où il a été joué
  utilise_le timestamptz,
  unique (gagne_ligue, gagne_saison, joueur)
);
alter table public.bonus_champion enable row level security;

-- chaque résultat de ligue écrit à la clôture (cloturer_ligues_finies) → trophée figé avec le nom et la durée du moment
create or replace function public._trophee_ligue() returns trigger
language plpgsql security definer set search_path = public as $$
declare l record; ok boolean;
begin
  select * into l from ligues where id = new.ligue;
  ok := new.nb >= 4 and l.fin - l.debut >= interval '48 hours';
  insert into ligue_trophees (joueur, ligue, saison, nom, emo, rang, nb, pct, compte, le)
    values (new.joueur, new.ligue, new.saison, l.nom, l.emo, new.rang, new.nb, new.pct, ok, coalesce(l.fin, now()))
    on conflict do nothing;
  if ok and new.rang = 1 then
    insert into bonus_champion (joueur, gagne_ligue, gagne_saison) values (new.joueur, new.ligue, new.saison) on conflict do nothing;
  end if;
  return new;
end $$;
drop trigger if exists trophee_ligue on public.ligue_resultats;
create trigger trophee_ligue after insert on public.ligue_resultats for each row execute function public._trophee_ligue();

-- ligues déjà terminées (une fois)
insert into ligue_trophees (joueur, ligue, saison, nom, emo, rang, nb, pct, compte, le)
  select r.joueur, r.ligue, r.saison, l.nom, l.emo, r.rang, r.nb, r.pct, r.nb >= 4 and l.fin - l.debut >= interval '48 hours', l.fin
  from ligue_resultats r join ligues l on l.id = r.ligue
  on conflict do nothing;
insert into bonus_champion (joueur, gagne_ligue, gagne_saison)
  select joueur, ligue, saison from ligue_trophees where rang = 1 and compte on conflict do nothing;

create or replace function public._victoires(j uuid) returns integer
language sql stable security definer set search_path = public as $$
  select count(*)::int from ligue_trophees where joueur = j and rang = 1 and compte
$$;
revoke all on function public._victoires(uuid) from public, anon, authenticated;

create or replace function public._seuil_embleme(e text) returns integer
language sql immutable as $$
  select case e when '👑' then 1 when '🦅' then 2 when '💎' then 3 when '🐉' then 5 else 0 end
$$;

-- emblème doré : seulement si l'organisateur a assez de victoires
create or replace function public._verifier_embleme() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if (tg_op = 'INSERT' or new.emo is distinct from old.emo) and _seuil_embleme(new.emo) > 0
     and _victoires(new.organisateur) < _seuil_embleme(new.emo) then
    raise exception 'Emblème réservé aux champions : % victoire(s) de ligue nécessaire(s).', _seuil_embleme(new.emo);
  end if;
  return new;
end $$;
drop trigger if exists verifier_embleme on public.ligues;
create trigger verifier_embleme before insert or update of emo on public.ligues for each row execute function public._verifier_embleme();

-- page : mes récompenses (victoires, bonus de champion encore à jouer, ligues où un bonus de champion a été joué)
create or replace function public.mes_recompenses() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'victoires', _victoires(auth.uid()),
    'bonus', (select count(*) from bonus_champion where joueur = auth.uid() and utilise_le is null),
    'joues', (select coalesce(json_agg(json_build_object('ligue', ligue, 'le', utilise_le)), '[]'::json)
              from bonus_champion where joueur = auth.uid() and utilise_le is not null and ligue is not null))
$$;
grant execute on function public.mes_recompenses() to authenticated;

-- trophées de ligue d'un joueur (podiums des ligues qui comptent), pour Mon compte et la fiche joueur
create or replace function public.trophees_ligue(j uuid default null) returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('nom', nom, 'emo', emo, 'rang', rang, 'nb', nb, 'pct', pct, 'le', le) order by le desc), '[]'::json)
  from ligue_trophees where joueur = coalesce(j, auth.uid()) and compte and rang <= 3
$$;
grant execute on function public.trophees_ligue(uuid) to authenticated;

-- jouer_carte (copie de ligues3.sql) : 5 bonus par ligue, + 1 si le joueur y a joué (ou y joue) son bonus de champion
create or replace function public.jouer_carte(lid bigint, p_carte text, p_cible uuid default null, t text default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; moi_ text; cible_ text; q numeric; bouc bigint; bloque boolean := false; txt text; fin_ timestamptz;
        joues integer; extra integer; champ bigint;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  perform _ligue_ouverte(lid);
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

select 'recomp-ok' as jeton, (select count(*) from ligue_trophees) as trophees, (select count(*) from bonus_champion) as bonus;
