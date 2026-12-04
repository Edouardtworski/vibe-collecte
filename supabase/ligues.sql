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
--   Étape 2 (plus tard) : cartes bonus/malus, récap du lundi, notifications.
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
  if char_length(n) < 2 or char_length(n) > 30 then raise exception 'Le nom doit faire entre 2 et 30 caractères.'; end if;
  if p_theme is not null and p_theme not in ('politique', 'monde', 'société', 'entreprises', 'tech', 'sport', 'culture') then
    raise exception 'Thème inconnu.';
  end if;
  if p_theme is not null then p_porte := 'ligue'; end if;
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

-- valeur et % de gain du mois de chaque membre d'une ligue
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
      select m.joueur, c.valeur, c.depart, c.pct, c.jid is not null
      from ligue_membres m left join _calcul_saison(sa) c on c.jid = m.joueur
      where m.ligue = lid;
  else
    return query
      select m.joueur, v.val, 10000::numeric, round(v.val / 10000 - 1, 4),
             exists (select 1 from ligue_ordres o where o.ligue = lid and o.joueur = m.joueur and o.cree_le >= d0)
      from ligue_membres m,
           lateral (select round(m.solde + coalesce((select sum(p.quantite * prix(p.titre, m.joueur)) from ligue_positions p
                                                    where p.ligue = lid and p.joueur = m.joueur and p.quantite > 0), 0)) as val) v
      where m.ligue = lid;
  end if;
end $$;
revoke all on function public._scores_ligue(bigint, text) from public, anon, authenticated;

-- mots d'un membre tels qu'ils étaient il y a 24 h, avec leur % de gain au cours d'aujourd'hui (jamais les montants)
create or replace function public._mots_differes(lid bigint, j uuid) returns json
language sql stable security definer set search_path = public as $$
  with l as (select porte from ligues where id = lid),
  o as (
    select titre, sens, quantite, montant from ordres, l
     where l.porte = 'commun' and joueur = j and cree_le < now() - interval '24 hours'
       and cree_le >= coalesce((select max(debut) from saisons where mode = 'remise' and debut <= now()), '-infinity')
    union all
    select titre, sens, quantite, montant from ligue_ordres, l
     where l.porte = 'ligue' and ligue = lid and joueur = j and cree_le < now() - interval '24 hours'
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
revoke all on function public._mots_differes(bigint, uuid) from public, anon, authenticated;

create or replace function public.mes_ligues() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte, 'code', l.code,
    'orga', l.organisateur = auth.uid(),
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
                   'mots', case when j.id = uid then null else _mots_differes(lid, j.id) end)
                   order by sc.classe desc, sc.pct desc nulls last, j.pseudo), '[]'::json)
                 from _scores_ligue(lid) sc join joueurs j on j.id = sc.jid
                 left join (select x.jid, rank() over (order by x.pct desc) as rang from _scores_ligue(lid) x where x.classe) z on z.jid = sc.jid),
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
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.cloturer_ligues(text) from public, anon, authenticated;

revoke all on function public._debut_mois(), public._membre(bigint), public._code_ligue() from public, anon, authenticated;
grant execute on function public.creer_ligue(text, text, text, text), public.apercu_ligue(text), public.rejoindre_ligue(text, boolean),
  public.quitter_ligue(bigint), public.regler_ligue(bigint, text, boolean, uuid), public.mes_ligues(), public.ligue_detail(bigint),
  public.ligue_palmares(bigint), public.investir_ligue(bigint, text, numeric), public.retirer_ligue(bigint, text, numeric),
  public.recopier_ligue(bigint), public.envoyer_ligue(bigint, text), public.messages_ligue(bigint) to authenticated;
