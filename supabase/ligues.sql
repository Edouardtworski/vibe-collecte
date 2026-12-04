-- Ligues entre amis — étape 1 (4/12/2026, décisions d'Eddy du 2/12 et du 4/12, maquette v4). Rejouable.
--   · une ligue : nom, emblème, thème (null = toute l'actu, sinon une catégorie de titres.cat), portefeuille « commun » (le vrai
--     portefeuille du joueur) ou « ligue » (10 000 pts rien que pour la ligue, remis à 10 000 le 1er du mois) ;
--     une ligue à thème a toujours un portefeuille « ligue » et n'y accepte que des mots de sa catégorie ;
--   · code d'invitation (lien WhatsApp), 50 joueurs au plus, organisateur = créateur (renommer, changer le code, retirer un membre ;
--     s'il part, le plus ancien membre prend sa place) ;
--   · classement du mois : % de gain (portefeuille commun : comme la saison officielle ; portefeuille de ligue : valeur / 10 000) ;
--     classé = au moins 1 ordre dans le mois ; palmarès figé à la fin du mois (cloturer_ligues, appelé par saisons.py) ;
--   · ce que voient les amis : mots détenus et leur % de gain, état d'il y a 24 h, jamais les montants ;
--   · chat de ligue (mêmes filtres que le chat général).
--   · étape 2 (même jour) : 5 cartes par mois et par ligue (⚡ Double, 🌫️ Brouillard, 🛡️ Bouclier, 🕵️ Espion, 🧊 Gel), qui ne changent
--     que le score de la ligue ; récap de la semaine le lundi vers 8 h avec petits titres (recap_ligues, appelé par alertes.py) ;
--     notifications : carte jouée contre soi, ami qui rejoint, résultat du mois, récap (notifications.type lg_*) ;
--   · accès pendant l'essai : admin, testeurs choisis par Eddy (table ligues_testeurs, e-mails ajoutés à la main dans l'éditeur,
--     jamais dans ce fichier public), et tout membre d'une ligue (invité par lien).
-- Toutes les tables passent par des fonctions (aucun accès direct depuis la page).

create table if not exists public.ligues (
  id           bigint generated always as identity primary key,
  nom          text not null,
  emo          text not null default '🏆',
  theme        text,
  porte        text not null check (porte in ('commun', 'ligue')),
  code         text not null unique,
  organisateur uuid references public.joueurs(id) on delete set null,
  cree_le      timestamptz not null default now()
);
create table if not exists public.ligue_membres (
  ligue     bigint not null references public.ligues(id) on delete cascade,
  joueur    uuid not null references public.joueurs(id) on delete cascade,
  rejoint_le timestamptz not null default now(),
  solde     numeric not null default 0,              -- portefeuille de ligue seulement
  copie_le  timestamptz,                             -- dernière copie du portefeuille général
  lu        bigint not null default 0,               -- dernier message lu
  primary key (ligue, joueur)
);
create index if not exists ligue_membres_joueur on public.ligue_membres (joueur);
create table if not exists public.ligue_positions (
  ligue    bigint not null references public.ligues(id) on delete cascade,
  joueur   uuid not null references public.joueurs(id) on delete cascade,
  titre    text not null,
  quantite numeric not null default 0,
  investi  numeric not null default 0,
  primary key (ligue, joueur, titre)
);
create table if not exists public.ligue_ordres (
  id       bigint generated always as identity primary key,
  ligue    bigint not null references public.ligues(id) on delete cascade,
  joueur   uuid not null references public.joueurs(id) on delete cascade,
  titre    text not null,
  sens     text not null check (sens in ('investir', 'retirer')),
  quantite numeric not null,
  prix     numeric not null,
  montant  numeric not null,
  cree_le  timestamptz not null default now()
);
create index if not exists ligue_ordres_lj on public.ligue_ordres (ligue, joueur, cree_le);
create table if not exists public.ligue_messages (
  id      bigint generated always as identity primary key,
  ligue   bigint not null references public.ligues(id) on delete cascade,
  joueur  uuid references public.joueurs(id) on delete set null,     -- null = message du jeu (arrivée, départ…)
  texte   text not null,
  cree_le timestamptz not null default now()
);
create index if not exists ligue_messages_l on public.ligue_messages (ligue, id);
create table if not exists public.ligue_resultats (
  ligue  bigint not null references public.ligues(id) on delete cascade,
  saison text not null,
  joueur uuid not null references public.joueurs(id) on delete cascade,
  rang   integer not null,
  nb     integer not null,
  pct    numeric not null,
  primary key (ligue, saison, joueur)
);
create table if not exists public.ligue_cartes (
  id      bigint generated always as identity primary key,
  ligue   bigint not null references public.ligues(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  carte   text not null check (carte in ('double', 'brouillard', 'bouclier', 'espion', 'gel')),
  cible   uuid references public.joueurs(id) on delete cascade,
  titre   text,
  q       numeric,                                   -- Double : quantité détenue au moment de jouer
  px0     numeric,                                   -- Double : cours au moment de jouer
  debut   timestamptz not null default now(),
  fin     timestamptz,                               -- Bouclier : null tant qu'il n'a pas servi
  bloquee boolean not null default false             -- carte arrêtée par un Bouclier
);
create index if not exists ligue_cartes_l on public.ligue_cartes (ligue, debut);
create table if not exists public.ligue_recaps (
  ligue   bigint not null references public.ligues(id) on delete cascade,
  semaine date not null,
  donnees jsonb not null,
  primary key (ligue, semaine)
);
create table if not exists public.ligues_testeurs (email text primary key);
alter table public.ligue_cartes enable row level security;
alter table public.ligue_recaps enable row level security;
alter table public.ligues_testeurs enable row level security;
revoke all on public.ligue_cartes, public.ligue_recaps, public.ligues_testeurs from anon, authenticated;
alter table public.ligues enable row level security;
alter table public.ligue_membres enable row level security;
alter table public.ligue_positions enable row level security;
alter table public.ligue_ordres enable row level security;
alter table public.ligue_messages enable row level security;
alter table public.ligue_resultats enable row level security;
revoke all on public.ligues, public.ligue_membres, public.ligue_positions, public.ligue_ordres, public.ligue_messages,
              public.ligue_resultats from anon, authenticated;

-- début de la saison en cours (le mois)
create or replace function public._debut_mois() returns timestamptz
language sql stable security definer set search_path = public as $$
  select coalesce((select debut from saisons where id = saison_courante()), date_trunc('month', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris')
$$;

-- les ligues sont-elles ouvertes à ce joueur ? (essai : admin, testeurs, membres)
create or replace function public.ligues_acces() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select admin from joueurs where id = auth.uid()), false)
      or exists (select 1 from ligues_testeurs t join auth.users u on lower(u.email) = lower(t.email) where u.id = auth.uid())
      or exists (select 1 from ligue_membres where joueur = auth.uid())
$$;
grant execute on function public.ligues_acces() to authenticated;

create or replace function public._membre(lid bigint) returns void
language plpgsql stable security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer.'; end if;
  if not exists (select 1 from ligue_membres where ligue = lid and joueur = auth.uid()) then
    raise exception 'Tu ne fais pas partie de cette ligue.';
  end if;
end $$;

create or replace function public._code_ligue() returns text
language plpgsql volatile set search_path = public as $$
declare a text := 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; c text;
begin
  loop
    c := '';
    for i in 1..6 loop c := c || substr(a, 1 + floor(random() * length(a))::int, 1); end loop;
    exit when not exists (select 1 from ligues where code = c);
  end loop;
  return c;
end $$;

-- copie du portefeuille général dans un portefeuille de ligue, ramené à « total » pts (mêmes proportions, mots du thème seulement)
create or replace function public._copier_general(lid bigint, uid uuid, total numeric) returns void
language plpgsql security definer set search_path = public as $$
declare th text; v numeric; p record; m numeric; px numeric; dep numeric := 0;
begin
  select theme into th from ligues where id = lid;
  delete from ligue_positions where ligue = lid and joueur = uid;
  select sum(po.quantite * prix(po.titre, uid)) into v from positions po join titres t on t.titre = po.titre
    where po.joueur = uid and po.quantite > 0 and t.statut = 'actif' and (th is null or t.cat = th);
  if coalesce(v, 0) > 0 then
    for p in select po.titre, po.quantite * prix(po.titre, uid) as val from positions po join titres t on t.titre = po.titre
             where po.joueur = uid and po.quantite > 0 and t.statut = 'actif' and (th is null or t.cat = th) loop
      m := floor(p.val / v * total); px := prix(p.titre, uid);
      continue when m < 10 or px is null or px <= 0;
      insert into ligue_positions (ligue, joueur, titre, quantite, investi) values (lid, uid, p.titre, m / px, m);
      insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, p.titre, 'investir', m / px, px, m);
      dep := dep + m;
    end loop;
  end if;
  update ligue_membres set solde = total - dep, copie_le = now() where ligue = lid and joueur = uid;
end $$;
revoke all on function public._copier_general(bigint, uuid, numeric) from public, anon, authenticated;

create or replace function public.creer_ligue(p_nom text, p_emo text default '🏆', p_theme text default null, p_porte text default 'commun')
returns json language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n text := btrim(coalesce(p_nom, '')); lid bigint; c text;
begin
  if uid is null then raise exception 'Connecte-toi pour créer une ligue.'; end if;
  if not ligues_acces() then raise exception 'Les ligues arrivent bientôt.'; end if;
  if char_length(n) < 2 or char_length(n) > 30 then raise exception 'Le nom doit faire entre 2 et 30 caractères.'; end if;
  if p_theme is not null and p_theme not in ('politique', 'monde', 'société', 'entreprises', 'tech', 'sport', 'culture') then
    raise exception 'Thème inconnu.';
  end if;
  p_porte := 'ligue';                                  -- 4/12 au soir (décision d'Eddy) : toujours un portefeuille propre à la ligue
  if p_porte not in ('commun', 'ligue') then raise exception 'Portefeuille inconnu.'; end if;
  if (select count(*) from ligues where organisateur = uid) >= 10 then raise exception 'Tu organises déjà 10 ligues.'; end if;
  c := _code_ligue();
  insert into ligues (nom, emo, theme, porte, code, organisateur) values (filtrer(n), left(coalesce(nullif(p_emo, ''), '🏆'), 8), p_theme, p_porte, c, uid)
    returning id into lid;
  insert into ligue_membres (ligue, joueur, solde) values (lid, uid, case when p_porte = 'ligue' then 10000 else 0 end);
  insert into ligue_messages (ligue, texte) values (lid, '🏁 Ligue créée par ' || (select pseudo from joueurs where id = uid));
  return json_build_object('id', lid, 'code', c);
end $$;

-- ce que voit un joueur qui ouvre un lien d'invitation
create or replace function public.apercu_ligue(p_code text) returns json
language sql stable security definer set search_path = public as $$
  select json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte,
    'membres', (select count(*) from ligue_membres m where m.ligue = l.id),
    'organisateur', (select pseudo from joueurs where id = l.organisateur),
    'deja', exists (select 1 from ligue_membres m where m.ligue = l.id and m.joueur = auth.uid()))
  from ligues l where l.code = upper(replace(btrim(p_code), '-', ''))
$$;

create or replace function public.rejoindre_ligue(p_code text, p_copie boolean default false) returns bigint
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record;
begin
  if uid is null then raise exception 'Connecte-toi pour rejoindre une ligue.'; end if;
  select * into l from ligues where code = upper(replace(btrim(p_code), '-', ''));
  if l is null then raise exception 'Code inconnu : vérifie-le auprès de ton ami.'; end if;
  if exists (select 1 from ligue_membres where ligue = l.id and joueur = uid) then return l.id; end if;
  if (select count(*) from ligue_membres where ligue = l.id) >= 50 then raise exception 'Cette ligue est complète (50 joueurs).'; end if;
  insert into ligue_membres (ligue, joueur, solde) values (l.id, uid, case when l.porte = 'ligue' then 10000 else 0 end);
  if l.porte = 'ligue' and p_copie then perform _copier_general(l.id, uid, 10000); end if;
  insert into ligue_messages (ligue, texte) values (l.id, '👋 ' || (select pseudo from joueurs where id = uid) || ' a rejoint la ligue');
  insert into notifications (joueur, titre, texte, type)
    select m.joueur, l.nom, (select pseudo from joueurs where id = uid) || ' a rejoint ' || l.nom || '. La ligue compte maintenant '
           || (select count(*) from ligue_membres x where x.ligue = l.id) || ' joueurs.', 'lg_arrivee'
    from ligue_membres m where m.ligue = l.id and m.joueur <> uid;
  return l.id;
end $$;

create or replace function public.quitter_ligue(lid bigint) returns void
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); suivant uuid;
begin
  perform _membre(lid);
  delete from ligue_positions where ligue = lid and joueur = uid;
  delete from ligue_membres where ligue = lid and joueur = uid;
  if not exists (select 1 from ligue_membres where ligue = lid) then delete from ligues where id = lid; return; end if;
  insert into ligue_messages (ligue, texte) values (lid, '🚪 ' || (select pseudo from joueurs where id = uid) || ' a quitté la ligue');
  if (select organisateur from ligues where id = lid) = uid then
    select joueur into suivant from ligue_membres where ligue = lid order by rejoint_le limit 1;
    update ligues set organisateur = suivant where id = lid;
    insert into ligue_messages (ligue, texte) values (lid, '⭐ ' || (select pseudo from joueurs where id = suivant) || ' organise maintenant la ligue');
  end if;
end $$;

-- réglages de l'organisateur : renommer, nouveau code, retirer un membre
create or replace function public.regler_ligue(lid bigint, p_nom text default null, p_code boolean default false, p_retirer uuid default null)
returns json language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n text := btrim(coalesce(p_nom, ''));
begin
  if (select organisateur from ligues where id = lid) is distinct from uid then raise exception 'Seul l''organisateur peut faire ça.'; end if;
  if n <> '' then
    if char_length(n) < 2 or char_length(n) > 30 then raise exception 'Le nom doit faire entre 2 et 30 caractères.'; end if;
    update ligues set nom = filtrer(n) where id = lid;
  end if;
  if p_code then update ligues set code = _code_ligue() where id = lid; end if;
  if p_retirer is not null and p_retirer <> uid then
    delete from ligue_positions where ligue = lid and joueur = p_retirer;
    delete from ligue_membres where ligue = lid and joueur = p_retirer;
    insert into ligue_messages (ligue, texte) values (lid, '🚪 ' || (select pseudo from joueurs where id = p_retirer) || ' ne fait plus partie de la ligue');
  end if;
  return (select json_build_object('nom', nom, 'code', code) from ligues where id = lid);
end $$;

-- effet des cartes sur le score de ligue d'un joueur, en points (jamais sur ses vrais points)
--   ⚡ Double : la variation de son mot pendant 24 h compte une 2e fois ; 🧊 Gel (portefeuille habituel) : ses achats du mot gelé
--   pendant les 24 h ne comptent pas (leur gain ou leur perte est retiré du score de ligue)
create or replace function public._bonus_cartes(lid bigint, j uuid, sid text default null) returns numeric
language sql stable security definer set search_path = public as $$
  with sa as (select debut, fin from saisons where id = coalesce(sid, saison_courante()))
  select coalesce((select sum(c.q * (case when now() < c.fin then prix(c.titre, j) else coalesce(prix_a(c.titre, c.fin), prix(c.titre, j)) end - c.px0))
                   from ligue_cartes c, sa where c.ligue = lid and c.joueur = j and c.carte = 'double' and not c.bloquee
                     and c.debut >= sa.debut and c.debut < sa.fin), 0)
       - coalesce((select sum(o.quantite * (prix(o.titre, j) - o.prix))
                   from ligue_cartes c join ligues l on l.id = c.ligue and l.porte = 'commun'
                   join ordres o on o.joueur = j and o.titre = c.titre and o.sens = 'investir' and o.cree_le between c.debut and c.fin, sa
                   where c.ligue = lid and c.cible = j and c.carte = 'gel' and not c.bloquee and c.debut >= sa.debut and c.debut < sa.fin), 0)
$$;
revoke all on function public._bonus_cartes(bigint, uuid, text) from public, anon, authenticated;

-- valeur et % de gain du mois de chaque membre d'une ligue (cartes comprises)
drop function if exists public._scores_ligue(bigint);
create or replace function public._scores_ligue(lid bigint, sid text default null)
returns table (jid uuid, valeur numeric, depart numeric, pct numeric, classe boolean)
language plpgsql stable security definer set search_path = public as $$
declare l record; sa text := coalesce(sid, saison_courante()); d0 timestamptz;
begin
  d0 := coalesce((select debut from saisons where id = sa), _debut_mois());
  select * into l from ligues where id = lid;
  if l.porte = 'commun' then
    return query
      select m.joueur, round(c.valeur + b.x), c.depart, round((c.valeur + b.x) / nullif(c.depart, 0) - 1, 4), c.jid is not null
      from ligue_membres m left join _calcul_saison(sa) c on c.jid = m.joueur, lateral (select _bonus_cartes(lid, m.joueur, sa) as x) b
      where m.ligue = lid;
  else
    return query
      select m.joueur, v.val, 10000::numeric, round(v.val / 10000 - 1, 4),
             exists (select 1 from ligue_ordres o where o.ligue = lid and o.joueur = m.joueur and o.cree_le >= d0)
      from ligue_membres m,
           lateral (select round(m.solde + coalesce((select sum(p.quantite * prix(p.titre, m.joueur)) from ligue_positions p
                                                    where p.ligue = lid and p.joueur = m.joueur and p.quantite > 0), 0)
                                 + _bonus_cartes(lid, m.joueur, sa)) as val) v
      where m.ligue = lid;
  end if;
end $$;
revoke all on function public._scores_ligue(bigint, text) from public, anon, authenticated;

-- mots d'un membre tels qu'ils étaient il y a 24 h, avec leur % de gain au cours d'aujourd'hui (jamais les montants)
drop function if exists public._mots_differes(bigint, uuid);
create or replace function public._mots_differes(lid bigint, j uuid, retard interval default interval '24 hours') returns json
language sql stable security definer set search_path = public as $$
  with l as (select porte from ligues where id = lid),
  o as (
    select titre, sens, quantite, montant from ordres, l
     where l.porte = 'commun' and joueur = j and cree_le <= now() - retard
       and cree_le >= coalesce((select max(debut) from saisons where mode = 'remise' and debut <= now()), '-infinity')
    union all
    select titre, sens, quantite, montant from ligue_ordres, l
     where l.porte = 'ligue' and ligue = lid and joueur = j and cree_le <= now() - retard
       and cree_le >= _debut_mois()
  ),
  g as (
    select titre, sum(case when sens = 'investir' then quantite else -quantite end) as q,
           sum(case when sens = 'investir' then montant end) / nullif(sum(case when sens = 'investir' then quantite end), 0) as pm
    from o group by titre
  )
  select coalesce(json_agg(json_build_object('t', titre, 'pct', round(prix(titre, j) / pm - 1, 4)) order by q * prix(titre, j) desc), '[]'::json)
  from (select * from g where q > 0.0001 and pm > 0 order by q * prix(titre, j) desc limit 8) x
$$;
revoke all on function public._mots_differes(bigint, uuid, interval) from public, anon, authenticated;

-- « Aussi dans mes ligues » (4/12 au soir, décision d'Eddy) : le même ordre dans les ligues choisies, en proportion —
-- achat : la même part des points disponibles de la ligue que la part des points disponibles investie dans le portefeuille général ;
-- vente : la même part de la position. Une ligue où ce n'est pas possible (thème, gel, pas de position, < 10 pts) est sautée.
create or replace function public.aussi_ligues(t text, p_sens text, part numeric, lids bigint[]) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); lid bigint; res jsonb := '[]'::jsonb; m numeric; pos record; nomL text; r json;
begin
  if part is null or part <= 0 then return '[]'::json; end if;
  part := least(part, 1);
  foreach lid in array coalesce(lids, '{}') loop
    continue when not exists (select 1 from ligue_membres where ligue = lid and joueur = uid);
    nomL := (select nom from ligues where id = lid);
    begin
      if p_sens = 'investir' then
        m := floor(part * (select solde from ligue_membres where ligue = lid and joueur = uid));
        if m < 10 then res := res || jsonb_build_object('ligue', nomL, 'ok', false, 'msg', 'pas assez de points'); continue; end if;
        r := investir_ligue(lid, t, m);
      else
        select * into pos from ligue_positions where ligue = lid and joueur = uid and titre = t;
        if pos is null or pos.quantite <= 0 then res := res || jsonb_build_object('ligue', nomL, 'ok', false, 'msg', 'mot non détenu'); continue; end if;
        r := retirer_ligue(lid, t, case when part >= 0.995 then null else round(part * pos.quantite * prix(t, uid)) end);
      end if;
      res := res || jsonb_build_object('ligue', nomL, 'ok', true, 'montant', (r->>'montant')::numeric);
    exception when others then
      res := res || jsonb_build_object('ligue', nomL, 'ok', false, 'msg', sqlerrm);
    end;
  end loop;
  return res::json;
end $$;

-- « Aussi dans mes ligues », version du 4/12 à 19 h 45 (remarque d'Eddy : le pourcentage était trop compliqué) : le joueur coche
-- les ligues et choisit le nombre de points pour chacune. montants = {"<id ligue>": points}. Vente : points à revendre (>= valeur
-- de la position = tout). Une ligue où ce n'est pas possible est sautée, avec la raison.
create or replace function public.ordres_ligues(t text, p_sens text, montants jsonb) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); k text; lid bigint; m numeric; res jsonb := '[]'::jsonb; nomL text; r json; pos record;
begin
  for k in select jsonb_object_keys(coalesce(montants, '{}'::jsonb)) loop
    lid := k::bigint; m := round((montants->>k)::numeric);
    continue when not exists (select 1 from ligue_membres where ligue = lid and joueur = uid) or coalesce(m, 0) <= 0;
    nomL := (select nom from ligues where id = lid);
    begin
      if p_sens = 'investir' then
        r := investir_ligue(lid, t, m);
      else
        select * into pos from ligue_positions where ligue = lid and joueur = uid and titre = t;
        if pos is null or pos.quantite <= 0 then res := res || jsonb_build_object('ligue', nomL, 'ok', false, 'msg', 'mot non détenu'); continue; end if;
        r := retirer_ligue(lid, t, case when m >= pos.quantite * prix(t, uid) - 0.5 then null else m end);
      end if;
      res := res || jsonb_build_object('ligue', nomL, 'ok', true, 'montant', (r->>'montant')::numeric);
    exception when others then
      res := res || jsonb_build_object('ligue', nomL, 'ok', false, 'msg', sqlerrm);
    end;
  end loop;
  return res::json;
end $$;

create or replace function public.mes_ligues() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte, 'code', l.code,
    'orga', l.organisateur = auth.uid(), 'solde', m.solde,
    'mots', (select coalesce(json_agg(p.titre), '[]'::json) from ligue_positions p where p.ligue = l.id and p.joueur = auth.uid() and p.quantite > 0),
    'valeurs', (select coalesce(json_object_agg(p.titre, round(p.quantite * prix(p.titre, auth.uid()))), '{}'::json) from ligue_positions p
                where p.ligue = l.id and p.joueur = auth.uid() and p.quantite > 0),
    'membres', (select count(*) from ligue_membres x where x.ligue = l.id),
    'non_lus', (select count(*) from ligue_messages g where g.ligue = l.id and g.id > m.lu and g.joueur is distinct from auth.uid()),
    'rang', (select r from (select s.jid, rank() over (order by s.pct desc) r from _scores_ligue(l.id) s where s.classe) z where z.jid = auth.uid()))
    order by m.rejoint_le), '[]'::json)
  from ligue_membres m join ligues l on l.id = m.ligue where m.joueur = auth.uid()
$$;

-- tout ce qu'il faut pour l'écran d'une ligue
create or replace function public.ligue_detail(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); r json; s text := saison_courante();
begin
  perform _membre(lid);
  select json_build_object(
    'ligue', (select json_build_object('id', id, 'nom', nom, 'emo', emo, 'theme', theme, 'porte', porte, 'code', code,
                                       'orga', organisateur = uid, 'organisateur', organisateur) from ligues where id = lid),
    'saison', (select json_build_object('id', id, 'debut', debut, 'fin', fin) from saisons where id = s),
    'membres', (select coalesce(json_agg(json_build_object('jid', j.id, 'pseudo', j.pseudo, 'avatar', j.avatar,
                   'valeur', sc.valeur, 'pct', sc.pct, 'classe', sc.classe, 'rang', z.rang,
                   'champion', (select true from ligue_resultats r2 where r2.ligue = lid and r2.joueur = j.id and r2.rang = 1
                                  and r2.saison = (select max(saison) from ligue_resultats r3 where r3.ligue = lid)),
                   'effets', (select coalesce(json_agg(distinct c.carte), '[]'::json) from ligue_cartes c where c.ligue = lid and not c.bloquee
                                and now() < c.fin and ((c.joueur = j.id and c.carte in ('double', 'brouillard')) or (c.cible = j.id and c.carte = 'gel'))),
                   'titre', (select r2.donnees->'titres'->>(j.id::text) from ligue_recaps r2 where r2.ligue = lid order by r2.semaine desc limit 1),
                   'espion', exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                       and not c.bloquee and now() < c.fin),
                   'cache', j.id <> uid and exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = j.id and c.carte = 'brouillard' and now() < c.fin)
                            and not exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                              and not c.bloquee and now() < c.fin),
                   'mots', case when j.id = uid then null
                                when exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                               and not c.bloquee and now() < c.fin) then _mots_differes(lid, j.id, interval '0')
                                when exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = j.id and c.carte = 'brouillard' and now() < c.fin) then null
                                else _mots_differes(lid, j.id) end)
                   order by sc.classe desc, sc.pct desc nulls last, j.pseudo), '[]'::json)
                 from _scores_ligue(lid) sc join joueurs j on j.id = sc.jid
                 left join (select x.jid, rank() over (order by x.pct desc) as rang from _scores_ligue(lid) x where x.classe) z on z.jid = sc.jid),
    'recap', (select json_build_object('semaine', semaine, 'donnees', donnees) from ligue_recaps where ligue = lid order by semaine desc limit 1),
    'cartes', json_build_object(
       'reste', 5 - (select count(*) from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.debut >= _debut_mois()),
       'bouclier', exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.carte = 'bouclier' and c.fin is null),
       'gels', (select coalesce(json_agg(json_build_object('t', c.titre, 'fin', c.fin, 'par', (select pseudo from joueurs where id = c.joueur))), '[]'::json)
                from ligue_cartes c where c.ligue = lid and c.cible = uid and c.carte = 'gel' and not c.bloquee and now() < c.fin)),
    'moi', (select json_build_object('solde', m.solde, 'copie_le', m.copie_le,
              'positions', (select coalesce(json_agg(json_build_object('t', p.titre, 'q', p.quantite, 'investi', p.investi,
                              'valeur', round(p.quantite * prix(p.titre, uid))) order by p.quantite * prix(p.titre, uid) desc), '[]'::json)
                            from ligue_positions p where p.ligue = lid and p.joueur = uid and p.quantite > 0))
            from ligue_membres m where m.ligue = lid and m.joueur = uid)
  ) into r;
  return r;
end $$;

create or replace function public.ligue_palmares(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform _membre(lid);
  return (select coalesce(json_agg(json_build_object('saison', saison, 'podium', podium) order by saison desc), '[]'::json) from (
    select r.saison, json_agg(json_build_object('pseudo', j.pseudo, 'rang', r.rang, 'pct', r.pct, 'nb', r.nb) order by r.rang) as podium
    from ligue_resultats r join joueurs j on j.id = r.joueur where r.ligue = lid and r.rang <= 3 group by r.saison) x);
end $$;

-- ordres dans un portefeuille de ligue (aucun effet sur les cours ni sur le classement général)
create or replace function public.investir_ligue(lid bigint, t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; px numeric; s numeric; q numeric;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  if l.porte <> 'ligue' then raise exception 'Cette ligue utilise ton portefeuille habituel.'; end if;
  if not exists (select 1 from titres where titre = t and statut = 'actif') then raise exception 'Ce mot n''est pas disponible.'; end if;
  if l.theme is not null and (select cat from titres where titre = t) is distinct from l.theme then
    raise exception 'Ce mot ne fait pas partie du thème de la ligue.';
  end if;
  if exists (select 1 from ligue_cartes c where c.ligue = lid and c.cible = uid and c.carte = 'gel' and c.titre = t and not c.bloquee and now() < c.fin) then
    raise exception '🧊 Ce mot est gelé pour toi dans cette ligue jusqu''à %.', to_char((select max(fin) from ligue_cartes c where c.ligue = lid and c.cible = uid
      and c.carte = 'gel' and c.titre = t) at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI');
  end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  select solde into s from ligue_membres where ligue = lid and joueur = uid for update;
  if s < montant then raise exception 'Pas assez de points dans ton portefeuille de ligue.'; end if;
  px := prix(t, uid);
  if px is null or px <= 0 then raise exception 'Titre inconnu'; end if;
  q := montant / px;
  update ligue_membres set solde = solde - montant where ligue = lid and joueur = uid;
  insert into ligue_positions (ligue, joueur, titre, quantite, investi) values (lid, uid, t, q, montant)
    on conflict (ligue, joueur, titre) do update set quantite = ligue_positions.quantite + excluded.quantite,
                                                    investi = ligue_positions.investi + excluded.investi;
  insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, t, 'investir', q, px, montant);
  return json_build_object('prix', px, 'montant', montant);
end $$;

create or replace function public.retirer_ligue(lid bigint, t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); pos record; px numeric; valeur numeric; part numeric; q numeric; recu numeric;
begin
  perform _membre(lid);
  select * into pos from ligue_positions where ligue = lid and joueur = uid and titre = t for update;
  if pos is null or pos.quantite <= 0 then raise exception 'Tu ne détiens pas ce mot dans cette ligue.'; end if;
  px := prix(t, uid); valeur := pos.quantite * px;
  if montant is null or montant >= valeur - 0.5 then part := 1; else
    if montant < 10 then raise exception 'Minimum : 10 points'; end if;
    part := montant / valeur;
  end if;
  q := pos.quantite * part; recu := round(q * px);
  if part = 1 then delete from ligue_positions where ligue = lid and joueur = uid and titre = t;
  else update ligue_positions set quantite = quantite - q, investi = investi * (1 - part) where ligue = lid and joueur = uid and titre = t; end if;
  update ligue_membres set solde = solde + recu where ligue = lid and joueur = uid;
  insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, t, 'retirer', q, px, recu);
  return json_build_object('prix', px, 'montant', recu);
end $$;

-- « Recopier mon portefeuille général » : une fois par semaine, ramené à la valeur actuelle du portefeuille de ligue
create or replace function public.recopier_ligue(lid bigint) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); m record; v numeric; p record; px numeric;
begin
  perform _membre(lid);
  if (select porte from ligues where id = lid) <> 'ligue' then raise exception 'Cette ligue utilise ton portefeuille habituel.'; end if;
  select * into m from ligue_membres where ligue = lid and joueur = uid;
  if m.copie_le > now() - interval '7 days' then
    raise exception 'Une copie par semaine : prochaine possible le %.', to_char((m.copie_le + interval '7 days') at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI');
  end if;
  select valeur into v from _scores_ligue(lid) where jid = uid;
  for p in select titre, quantite from ligue_positions where ligue = lid and joueur = uid and quantite > 0 loop   -- tout est revendu…
    px := prix(p.titre, uid);
    insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, p.titre, 'retirer', p.quantite, px, round(p.quantite * px));
  end loop;
  perform _copier_general(lid, uid, v);                                                                         -- … puis recopié
  return json_build_object('valeur', v);
end $$;

-- chat de ligue
create or replace function public.envoyer_ligue(lid bigint, t text) returns bigint
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); x text := btrim(coalesce(t, '')); nid bigint;
begin
  perform _membre(lid);
  if x = '' then raise exception 'Message vide.'; end if;
  if char_length(x) > 500 then raise exception 'Trop long : 500 caractères maximum.'; end if;
  if exists (select 1 from ligue_messages where joueur = uid and cree_le > now() - interval '3 seconds') then
    raise exception 'Doucement : un message toutes les 3 secondes.';
  end if;
  insert into ligue_messages (ligue, joueur, texte) values (lid, uid, filtrer(x)) returning id into nid;
  update ligue_membres set lu = nid where ligue = lid and joueur = uid;
  return nid;
end $$;

create or replace function public.messages_ligue(lid bigint) returns json
language plpgsql security definer set search_path = public as $$
declare r json; dernier bigint;
begin
  perform _membre(lid);
  select coalesce(json_agg(json_build_object('id', x.id, 'pseudo', x.pseudo, 'avatar', x.avatar, 'moi', x.joueur = auth.uid(),
                                            'texte', x.texte, 'le', x.cree_le) order by x.id), '[]'::json), max(x.id)
    into r, dernier
    from (select g.*, j.pseudo, j.avatar from ligue_messages g left join joueurs j on j.id = g.joueur
          where g.ligue = lid order by g.id desc limit 80) x;
  if dernier is not null then update ligue_membres set lu = greatest(lu, dernier) where ligue = lid and joueur = auth.uid(); end if;
  return r;
end $$;

-- fin du mois (serveur, appelé par saisons.py AVANT cloturer_saison) : palmarès de chaque ligue, puis portefeuilles de ligue remis à 10 000
create or replace function public.cloturer_ligues(s text) returns integer
language plpgsql security definer set search_path = public as $$
declare l record; n integer := 0;
begin
  for l in select id, porte from ligues loop
    insert into ligue_resultats (ligue, saison, joueur, rang, nb, pct)
      select l.id, s, z.jid, z.rang, z.nb, z.pct from (
        select sc.jid, sc.pct, (rank() over (order by sc.pct desc))::int as rang, (count(*) over ())::int as nb
        from _scores_ligue(l.id, s) sc where sc.classe) z
      on conflict do nothing;
    if l.porte = 'ligue' then
      delete from ligue_positions where ligue = l.id;
      update ligue_membres set solde = 10000 where ligue = l.id;
    end if;
    insert into ligue_messages (ligue, texte)
      select l.id, '🏆 Fin du mois : ' || j.pseudo || ' est champion·ne de la ligue !' from ligue_resultats r join joueurs j on j.id = r.joueur
      where r.ligue = l.id and r.saison = s and r.rang = 1 limit 1;
    insert into notifications (joueur, titre, texte, type)
      select r.joueur, (select nom from ligues where id = l.id),
             case when r.rang = 1 then '👑 Champion·ne du mois dans ' || (select nom from ligues where id = l.id) || ' avec ' || replace(to_char(r.pct * 100, 'FMSG990D0'), '.', ',') || ' % !'
                  else 'Tu termines ' || r.rang || 'e sur ' || r.nb || ' dans ' || (select nom from ligues where id = l.id) || ' (' || replace(to_char(r.pct * 100, 'FMSG990D0'), '.', ',') || ' %).' end,
             'lg_mois'
      from ligue_resultats r where r.ligue = l.id and r.saison = s;
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.cloturer_ligues(text) from public, anon, authenticated;

-- jouer une carte (5 par mois et par ligue). Pour Double : t = un mot détenu (dans la ligue ou le portefeuille habituel) ;
-- Gel : cible + t ; Espion : cible ; Brouillard, Bouclier : rien. Bouclier : arrête le prochain Gel ou Espion joué contre soi.
create or replace function public.jouer_carte(lid bigint, p_carte text, p_cible uuid default null, t text default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; moi_ text; cible_ text; q numeric; bouc bigint; bloque boolean := false; txt text; fin_ timestamptz;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  if p_carte not in ('double', 'brouillard', 'bouclier', 'espion', 'gel') then raise exception 'Carte inconnue.'; end if;
  if (select count(*) from ligue_cartes where ligue = lid and joueur = uid and debut >= _debut_mois()) >= 5 then
    raise exception 'Tu as déjà joué tes 5 cartes ce mois-ci : elles reviennent le 1er.';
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
  fin_ := case p_carte when 'brouillard' then now() + interval '7 days' when 'bouclier' then null else now() + interval '24 hours' end;
  insert into ligue_cartes (ligue, joueur, carte, cible, titre, q, px0, fin, bloquee)
    values (lid, uid, p_carte, p_cible, t, q, case when p_carte = 'double' then prix(t, uid) end, fin_, bloque);
  txt := case p_carte
    when 'double' then '⚡ ' || moi_ || ' a doublé ' || replace(t, '$', '') || ' pour 24 h'
    when 'brouillard' then '🌫️ ' || moi_ || ' a caché son portefeuille pour 7 jours'
    when 'espion' then '🕵️ ' || moi_ || ' espionne ' || cible_ || ' pendant 24 h'
    when 'gel' then '🧊 ' || moi_ || ' a gelé ' || replace(t, '$', '') || ' pour ' || cible_ || ' pendant 24 h'
    else null end;
  if bloque then txt := '🛡️ Le bouclier de ' || cible_ || ' a arrêté la carte de ' || moi_ || ' !'; end if;
  if txt is not null then insert into ligue_messages (ligue, texte) values (lid, txt); end if;
  if p_carte in ('espion', 'gel') then
    insert into notifications (joueur, titre, texte, type) values (p_cible, l.nom,
      case when bloque then '🛡️ Ton bouclier a arrêté ' || case p_carte when 'gel' then 'le Gel' else 'l''Espion' end || ' de ' || moi_ || '.'
           when p_carte = 'gel' then '🧊 ' || moi_ || ' t''a gelé ' || replace(t, '$', '') || ' pendant 24 h dans ' || l.nom || '. Riposte ?'
           else '🕵️ ' || moi_ || ' voit ton portefeuille en direct pendant 24 h dans ' || l.nom || '.' end, 'lg_carte');
  end if;
  return json_build_object('bloquee', bloque);
end $$;

-- récap de la semaine (serveur, le lundi vers 8 h, par alertes.py) : en tête, coup et flop de la semaine, cartes jouées, petits titres
--   Le Flair = plus forte progression de la semaine ; Le Kamikaze = plus gros ordre de la semaine ; Le Prudent = plus petite variation
--   parmi ceux qui ont joué ; La Girouette = le plus d'ordres. Une seule fois par semaine (ligue_recaps).
create or replace function public.recap_ligues() returns integer
language plpgsql security definer set search_path = public as $$
declare l record; sem date := (date_trunc('week', now() at time zone 'Europe/Paris'))::date; d0 timestamptz := now() - interval '7 days';
        av jsonb; sc jsonb; ti jsonb; tete record; flair record; flop record; kami record; prud record; giro record; n integer := 0;
begin
  for l in select * from ligues where not exists (select 1 from ligue_recaps r where r.ligue = ligues.id and r.semaine = sem) loop
    if (select count(*) from ligue_membres where ligue = l.id) < 2 then continue; end if;
    av := coalesce((select donnees->'pct' from ligue_recaps where ligue = l.id order by semaine desc limit 1), '{}'::jsonb);
    sc := (select coalesce(jsonb_object_agg(jid::text, pct), '{}'::jsonb) from _scores_ligue(l.id) where classe);
    create temp table if not exists _r (jid uuid, pseudo text, pct numeric, evol numeric, nb int, gros numeric) on commit drop;
    truncate _r;
    insert into _r select s.jid, j.pseudo, s.pct, s.pct - coalesce((av->>(s.jid::text))::numeric, 0),
      (select count(*) from ordres o where l.porte = 'commun' and o.joueur = s.jid and o.cree_le >= d0)
        + (select count(*) from ligue_ordres o where l.porte = 'ligue' and o.ligue = l.id and o.joueur = s.jid and o.cree_le >= d0),
      greatest((select max(montant) from ordres o where l.porte = 'commun' and o.joueur = s.jid and o.cree_le >= d0 and o.sens = 'investir'),
               (select max(montant) from ligue_ordres o where l.porte = 'ligue' and o.ligue = l.id and o.joueur = s.jid and o.cree_le >= d0 and o.sens = 'investir'))
      from _scores_ligue(l.id) s join joueurs j on j.id = s.jid where s.classe;
    if not exists (select 1 from _r) then continue; end if;
    select * into tete from _r order by pct desc limit 1;
    select * into flair from _r order by evol desc limit 1;
    select * into flop from _r order by evol asc limit 1;
    select * into kami from _r where gros is not null order by gros desc limit 1;
    select * into prud from _r where nb > 0 order by abs(evol) asc limit 1;
    select * into giro from _r where nb > 0 order by nb desc limit 1;
    ti := jsonb_strip_nulls(jsonb_build_object());
    if flair.jid is not null and flair.evol > 0 then ti := ti || jsonb_build_object(flair.jid::text, 'Le Flair'); end if;
    if kami.jid is not null and not ti ? kami.jid::text then ti := ti || jsonb_build_object(kami.jid::text, 'Le Kamikaze'); end if;
    if prud.jid is not null and not ti ? prud.jid::text then ti := ti || jsonb_build_object(prud.jid::text, 'Le Prudent'); end if;
    if giro.jid is not null and giro.nb >= 3 and not ti ? giro.jid::text then ti := ti || jsonb_build_object(giro.jid::text, 'La Girouette'); end if;
    insert into ligue_recaps (ligue, semaine, donnees) values (l.id, sem, jsonb_build_object(
      'pct', sc, 'titres', ti,
      'tete', jsonb_build_object('pseudo', tete.pseudo, 'pct', tete.pct),
      'flair', case when flair.evol > 0 then jsonb_build_object('pseudo', flair.pseudo, 'evol', flair.evol) end,
      'flop', case when flop.evol < 0 then jsonb_build_object('pseudo', flop.pseudo, 'evol', flop.evol) end,
      'noms', (select jsonb_object_agg(jid::text, pseudo) from _r),
      'cartes', (select coalesce(jsonb_agg(jsonb_build_object('c', c.carte, 'par', (select pseudo from joueurs where id = c.joueur),
                   'sur', (select pseudo from joueurs where id = c.cible), 't', replace(c.titre, '$', ''))), '[]'::jsonb)
                 from ligue_cartes c where c.ligue = l.id and c.debut >= d0 and c.carte <> 'bouclier')));
    insert into ligue_messages (ligue, texte) values (l.id, '📋 Récap de la semaine : ' || tete.pseudo || ' mène'
      || coalesce(', coup de la semaine pour ' || case when flair.evol > 0 then flair.pseudo end, '') || '.');
    insert into notifications (joueur, titre, texte, type)
      select m.joueur, l.nom, '🏆 ' || l.nom || ' · ta semaine : ' || tete.pseudo || ' mène'
             || coalesce(', ' || case when flair.evol > 0 then flair.pseudo || ' a eu le meilleur flair' end, '')
             || coalesce('. Ton titre : ' || (ti->>(m.joueur::text)), '') || '.', 'lg_recap'
      from ligue_membres m where m.ligue = l.id;
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.recap_ligues() from public, anon, authenticated;

revoke all on function public._debut_mois(), public._membre(bigint), public._code_ligue() from public, anon, authenticated;
grant execute on function public.creer_ligue(text, text, text, text), public.apercu_ligue(text), public.rejoindre_ligue(text, boolean),
  public.quitter_ligue(bigint), public.regler_ligue(bigint, text, boolean, uuid), public.mes_ligues(), public.ligue_detail(bigint),
  public.ligue_palmares(bigint), public.investir_ligue(bigint, text, numeric), public.retirer_ligue(bigint, text, numeric),
  public.recopier_ligue(bigint), public.envoyer_ligue(bigint, text), public.messages_ligue(bigint), public.jouer_carte(bigint, text, uuid, text),
  public.aussi_ligues(text, text, numeric, bigint[]), public.ordres_ligues(text, text, jsonb) to authenticated;

-- 4/12 au soir : plus de ligue au portefeuille habituel (aucune n'existait encore ; rejouable sans effet)
update public.ligue_membres m set solde = 10000 from public.ligues l
  where l.id = m.ligue and l.porte = 'commun' and m.solde = 0 and not exists (select 1 from public.ligue_positions p where p.ligue = m.ligue and p.joueur = m.joueur);
update public.ligues set porte = 'ligue' where porte = 'commun';
