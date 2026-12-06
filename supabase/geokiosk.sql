-- GeoKiosk en duel (6/12/2026, décisions d'Eddy) : 1 contre 1 façon GeoGuessr, en direct ou en différé,
-- contre un ami (lien), un membre de ses ligues ou un joueur au hasard ; période au choix (jour, semaine, mois, année).
-- Points : 5 000 par titre au plus = round(5000 × e^(−distance / 1 500 km)), 5 000 sous 25 km. Duel : 6 000 points de vie chacun ;
-- à chaque manche, le plus loin perd l'écart de points × multiplicateur (×1 aux manches 1 à 3, puis +0,5 par manche).
-- Direct : 12 manches au plus, jusqu'à 0 point de vie ; 60 s par titre, 15 s pour l'autre dès que le premier a répondu.
-- Différé : 5 manches, chacun joue quand il veut ; même calcul des points de vie une fois les deux réponses connues.
-- Les bonnes réponses ne quittent jamais le serveur avant qu'on ait répondu (geo_lieux n'est lisible que par le serveur).
-- Accès pendant l'essai : l'admin, puis tout joueur déjà entré dans un duel (lien reçu). Rien ne touche aux strilli ni aux cours.

create table if not exists public.geo_lieux (
  id        bigint generated always as identity primary key,
  jour      date not null,
  lieu      text not null,
  pays      text,
  continent text,
  cc        text,
  lat       double precision not null,
  lon       double precision not null,
  pop       integer,
  titre     text not null,
  masque    text not null,
  source    text,
  url       text,
  sites     integer,
  unique (jour, lieu, titre)
);
create index if not exists geo_lieux_jour on public.geo_lieux (jour);
alter table public.geo_lieux enable row level security;

create table if not exists public.geo_duels (
  id       uuid primary key default gen_random_uuid(),
  code     text not null unique,
  mode     text not null check (mode in ('direct', 'differe')),
  periode  text not null check (periode in ('jour', 'semaine', 'mois', 'annee')),
  hasard   boolean not null default false,
  j1       uuid not null references public.joueurs(id) on delete cascade,
  j2       uuid references public.joueurs(id) on delete cascade,
  manches  bigint[] not null,
  statut   text not null default 'attente' check (statut in ('attente', 'en_cours', 'fini', 'annule')),
  pv1      integer not null default 6000,
  pv2      integer not null default 6000,
  resolues integer not null default 0,
  gagnant  uuid,
  cree_le  timestamptz not null default now(),
  maj      timestamptz not null default now(),
  fini_le  timestamptz
);
create index if not exists geo_duels_j1 on public.geo_duels (j1);
create index if not exists geo_duels_j2 on public.geo_duels (j2);
alter table public.geo_duels enable row level security;

create table if not exists public.geo_reponses (
  duel       uuid not null references public.geo_duels(id) on delete cascade,
  manche     integer not null,
  joueur     uuid not null references public.joueurs(id) on delete cascade,
  vu_le      timestamptz,
  repondu_le timestamptz,
  lat        double precision,
  lon        double precision,
  dist       integer,
  pts        integer,
  primary key (duel, manche, joueur)
);
alter table public.geo_reponses enable row level security;

-- notifications : type 'geo' (défi reçu, duel terminé), envoyé par alertes.py

create or replace function public._geo_km(a1 double precision, o1 double precision, a2 double precision, o2 double precision) returns integer
language sql immutable as $$
  select round(12742 * asin(sqrt(power(sin(radians(a2 - a1) / 2), 2) + cos(radians(a1)) * cos(radians(a2)) * power(sin(radians(o2 - o1) / 2), 2))))::int
$$;
create or replace function public._geo_pts(d integer) returns integer
language sql immutable as $$
  select case when d is null then 0 when d < 25 then 5000 else round(5000 * exp(-d / 1500.0))::int end
$$;
create or replace function public._geo_mult(k integer) returns numeric
language sql immutable as $$ select case when k <= 3 then 1 else 1 + 0.5 * (k - 3) end $$;

create or replace function public.geo_acces() returns boolean
language sql stable security definer set search_path = public as $$
  select est_admin() or exists (select 1 from geo_duels where auth.uid() in (j1, j2))
$$;

create or replace function public._geo_tirer(p text, n integer) returns bigint[]
language plpgsql security definer set search_path = public as $$
declare ids bigint[]; depuis date := (now() at time zone 'Europe/Paris')::date
  - case p when 'jour' then 1 when 'semaine' then 7 when 'mois' then 31 else 366 end;
begin
  select array_agg(id) into ids from (
    select id from (select distinct on (lieu) id from geo_lieux where jour >= depuis order by lieu, random()) x
    order by random() limit n) y;
  if coalesce(array_length(ids, 1), 0) < n then
    raise exception 'Pas encore assez de lieux pour cette période : choisis-en une plus longue.';
  end if;
  return ids;
end $$;

create or replace function public._geo_nouveau(p_mode text, p_periode text, p_adv uuid, p_hasard boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare d uuid; c text; moi_ text;
begin
  if p_mode not in ('direct', 'differe') or p_periode not in ('jour', 'semaine', 'mois', 'annee') then raise exception 'Choix invalide'; end if;
  loop
    c := (select string_agg(substr('ABCDEFGHJKMNPQRSTUVWXYZ23456789', 1 + floor(random() * 31)::int, 1), '') from generate_series(1, 6));
    exit when not exists (select 1 from geo_duels where code = c);
  end loop;
  insert into geo_duels (code, mode, periode, hasard, j1, j2, manches, statut)
    values (c, p_mode, p_periode, p_hasard, auth.uid(), p_adv, _geo_tirer(p_periode, case p_mode when 'direct' then 12 else 5 end),
            case when p_adv is not null and p_mode = 'differe' then 'en_cours' else 'attente' end)
    returning id into d;
  if p_adv is not null then
    select pseudo into moi_ from joueurs where id = auth.uid();
    insert into notifications (joueur, titre, texte, type) values (p_adv, moi_,
      '🌍 ' || moi_ || ' te défie à GeoKiosk (' || case p_mode when 'direct' then 'en direct' else 'en différé' end
      || '). Ouvre le jeu pour relever le défi.', 'geo');
  end if;
  return d;
end $$;

-- créer un duel (lien ou membre d'une ligue)
create or replace function public.geo_creer(p_mode text, p_periode text, p_adv uuid default null) returns json
language plpgsql security definer set search_path = public as $$
declare d uuid;
begin
  if not geo_acces() then raise exception 'GeoKiosk est en essai'; end if;
  if p_adv = auth.uid() then raise exception 'Choisis un adversaire'; end if;
  d := _geo_nouveau(p_mode, p_periode, p_adv, false);
  return json_build_object('id', d, 'code', (select code from geo_duels where id = d));
end $$;

-- adversaire au hasard : un duel ouvert d'un autre joueur, sinon un nouveau duel ouvert
create or replace function public.geo_hasard(p_mode text, p_periode text default 'semaine') returns json
language plpgsql security definer set search_path = public as $$
declare d uuid;
begin
  if not geo_acces() then raise exception 'GeoKiosk est en essai'; end if;
  select id into d from geo_duels
   where statut = 'attente' and hasard and j2 is null and j1 <> auth.uid() and mode = p_mode
     and case p_mode when 'direct' then maj > now() - interval '45 seconds' else cree_le > now() - interval '7 days' end
   order by cree_le limit 1 for update skip locked;
  if d is not null then
    update geo_duels set j2 = auth.uid(), statut = 'en_cours', maj = now() where id = d;
    return json_build_object('id', d, 'trouve', true);
  end if;
  select id into d from geo_duels where statut = 'attente' and hasard and j1 = auth.uid() and mode = p_mode
   and case p_mode when 'direct' then true else cree_le > now() - interval '7 days' end limit 1;
  if d is null then d := _geo_nouveau(p_mode, p_periode, null, true); end if;
  update geo_duels set maj = now() where id = d;
  return json_build_object('id', d, 'trouve', false);
end $$;

create or replace function public.geo_rejoindre(p_code text) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels;
begin
  if auth.uid() is null then raise exception 'Connecte-toi d''abord'; end if;
  select * into g from geo_duels where code = upper(trim(p_code)) for update;
  if g.id is null then raise exception 'Ce défi n''existe pas'; end if;
  if auth.uid() in (g.j1, coalesce(g.j2, g.j1)) then return json_build_object('id', g.id); end if;
  if g.j2 is not null or g.statut not in ('attente') then raise exception 'Ce défi a déjà un adversaire'; end if;
  update geo_duels set j2 = auth.uid(), statut = 'en_cours', maj = now() where id = g.id;
  return json_build_object('id', g.id);
end $$;

create or replace function public.geo_annuler(p_duel uuid) returns void
language sql security definer set search_path = public as $$
  update geo_duels set statut = 'annule' where id = p_duel and j1 = auth.uid() and statut = 'attente'
$$;

-- membres de mes ligues (pour les défier)
create or replace function public.geo_amis() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x order by x.pseudo), '[]') from (
    select distinct j.id, j.pseudo, j.avatar from ligue_membres a join ligue_membres b on b.ligue = a.ligue
      join joueurs j on j.id = b.joueur where a.joueur = auth.uid() and b.joueur <> auth.uid()) x
$$;


-- 🤖 Robot (6/12 au soir, demande d'Eddy « simule un duel au hasard ») : si personne ne relève un défi « au hasard » en 8 s,
-- le robot devient l'adversaire. Il répond avec une erreur tirée au hasard (souvent entre 200 et 1 500 km) ; en direct,
-- entre 8 et 43 s après l'ouverture du titre (réponse datée dans le futur, comptée seulement une fois l'heure passée).
alter table public.geo_duels drop constraint if exists geo_duels_j2_fkey;
alter table public.geo_reponses drop constraint if exists geo_reponses_joueur_fkey;
create or replace function public._geo_robot() returns uuid language sql immutable as $$ select '00000000-0000-0000-0000-0000000000b0'::uuid $$;
create or replace function public._fait(t timestamptz) returns boolean language sql stable as $$ select coalesce(t <= now(), false) $$;
create or replace function public._geo_robot_joue(p_duel uuid, p_k integer, p_lieu bigint, p_mode text, p_vu timestamptz) returns void
language plpgsql security definer set search_path = public as $$
declare l geo_lieux; r double precision := random(); d double precision; b double precision := random() * 2 * pi(); la double precision; lo double precision; km int;
begin
  select * into l from geo_lieux where id = p_lieu;
  d := case when r < .25 then 20 + random() * 200 when r < .7 then 200 + random() * 1300 when r < .92 then 1500 + random() * 2500 else 4000 + random() * 5000 end;
  la := greatest(-85, least(85, l.lat + d / 111 * cos(b)));
  lo := l.lon + d / (111 * greatest(cos(radians(l.lat)), .2)) * sin(b);
  lo := ((lo + 540)::numeric % 360)::double precision - 180;
  km := _geo_km(la, lo, l.lat, l.lon);
  insert into geo_reponses (duel, manche, joueur, vu_le, repondu_le, lat, lon, dist, pts)
    values (p_duel, p_k, _geo_robot(), p_vu, p_vu + case when p_mode = 'direct' then (8 + random() * 35) * interval '1 second' else interval '0' end,
            la, lo, km, _geo_pts(km))
    on conflict do nothing;
end $$;

-- règle les manches dont les deux réponses sont connues (ou dont le temps est écoulé)
create or replace function public._geo_resoudre(p_duel uuid) returns void
language plpgsql security definer set search_path = public as $$
declare g geo_duels; n int; k int; r1 geo_reponses; r2 geo_reponses; f1 boolean; f2 boolean; base timestamptz;
  dl1 timestamptz; dl2 timestamptz; deg int; p1 int; p2 int; gag uuid; perdant uuid; t text;
begin
  select * into g from geo_duels where id = p_duel for update;
  if g.statut = 'attente' and g.hasard and g.j2 is null and g.cree_le < now() - interval '8 seconds' then   -- personne : le robot joue
    update geo_duels set j2 = _geo_robot(), statut = 'en_cours', maj = now() where id = g.id;
    g.j2 := _geo_robot(); g.statut := 'en_cours';
  end if;
  if g.statut in ('fini', 'annule') or g.j2 is null then return; end if;
  n := array_length(g.manches, 1);
  loop
    k := g.resolues + 1;
    exit when k > n;
    if g.j2 = _geo_robot() then
      perform _geo_robot_joue(g.id, k, g.manches[k], g.mode, vu_le) from geo_reponses
        where duel = g.id and manche = k and joueur = g.j1 and vu_le is not null;
    end if;
    select * into r1 from geo_reponses where duel = g.id and manche = k and joueur = g.j1;
    select * into r2 from geo_reponses where duel = g.id and manche = k and joueur = g.j2;
    if g.mode = 'direct' then
      base := least(r1.vu_le, r2.vu_le);
      exit when base is null;
      dl1 := least(coalesce(r1.vu_le, base) + interval '60 seconds', r2.repondu_le + interval '15 seconds') + interval '5 seconds';
      dl2 := least(coalesce(r2.vu_le, base) + interval '60 seconds', r1.repondu_le + interval '15 seconds') + interval '5 seconds';
    else
      dl1 := r1.vu_le + interval '65 seconds'; dl2 := r2.vu_le + interval '65 seconds';
    end if;
    f1 := _fait(r1.repondu_le) or coalesce(now() > dl1, false);   -- coalesce : manche jamais ouverte = pas finie
    f2 := _fait(r2.repondu_le) or coalesce(now() > dl2, false);
    exit when not (f1 and f2);
    insert into geo_reponses (duel, manche, joueur, vu_le, repondu_le, pts) values (g.id, k, g.j1, now(), now(), 0), (g.id, k, g.j2, now(), now(), 0)
      on conflict (duel, manche, joueur) do update set repondu_le = least(coalesce(geo_reponses.repondu_le, now()), now()), pts = coalesce(geo_reponses.pts, 0);
    select coalesce(pts, 0) into p1 from geo_reponses where duel = g.id and manche = k and joueur = g.j1;
    select coalesce(pts, 0) into p2 from geo_reponses where duel = g.id and manche = k and joueur = g.j2;
    deg := round(abs(p1 - p2) * _geo_mult(k));
    if p1 > p2 then g.pv2 := greatest(0, g.pv2 - deg); elsif p2 > p1 then g.pv1 := greatest(0, g.pv1 - deg); end if;
    g.resolues := k;
    if g.pv1 = 0 or g.pv2 = 0 or k = n then
      g.statut := 'fini'; g.fini_le := now();
      g.gagnant := case when g.pv1 > g.pv2 then g.j1 when g.pv2 > g.pv1 then g.j2 end;
      exit;
    end if;
  end loop;
  update geo_duels set pv1 = g.pv1, pv2 = g.pv2, resolues = g.resolues, statut = case when g.statut = 'fini' then 'fini' else 'en_cours' end,
    gagnant = g.gagnant, fini_le = g.fini_le, maj = now() where id = g.id;
  if g.statut = 'fini' and g.mode = 'differe' then         -- prévenir l'autre joueur (celui qui n'est pas en train de jouer)
    for gag, perdant in select x, y from (values (g.j1, g.j2), (g.j2, g.j1)) v(x, y) where x <> auth.uid() and x <> _geo_robot() loop
      t := case when g.gagnant is null then 'égalité' when g.gagnant = gag then 'tu as gagné 🏆' else 'tu as perdu' end;
      insert into notifications (joueur, titre, texte, type)
        values (gag, coalesce((select pseudo from joueurs where id = perdant), '🤖 Robot'), '🌍 Duel GeoKiosk terminé contre ' || coalesce((select pseudo from joueurs where id = perdant), '🤖 Robot') || ' : ' || t || '.', 'geo');
    end loop;
  end if;
end $$;

-- ouvre (ou reprend) la manche à jouer : renvoie le titre masqué et le temps qui reste, ou null s'il faut attendre
create or replace function public.geo_manche(p_duel uuid) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels; k int; r geo_reponses; o geo_reponses; l geo_lieux; reste numeric; n int;
begin
  select * into g from geo_duels where id = p_duel;
  if g.id is null or auth.uid() not in (g.j1, coalesce(g.j2, g.j1)) then raise exception 'Duel introuvable'; end if;
  perform _geo_resoudre(p_duel);
  select * into g from geo_duels where id = p_duel;
  if g.statut in ('fini', 'annule') then return null; end if;
  n := array_length(g.manches, 1);
  if g.mode = 'direct' then
    if g.j2 is null then return null; end if;
    k := g.resolues + 1;
  else
    update geo_reponses set repondu_le = now(), pts = 0          -- manche abandonnée en route
      where duel = g.id and joueur = auth.uid() and repondu_le is null and vu_le < now() - interval '65 seconds';
    select count(*) + 1 into k from geo_reponses where duel = g.id and joueur = auth.uid() and repondu_le is not null;
  end if;
  if k > n then return null; end if;
  insert into geo_reponses (duel, manche, joueur, vu_le) values (g.id, k, auth.uid(), now()) on conflict do nothing;
  select * into r from geo_reponses where duel = g.id and manche = k and joueur = auth.uid();
  if r.repondu_le is not null then return null; end if;          -- déjà répondu : attendre l'adversaire
  select * into o from geo_reponses where duel = g.id and manche = k and joueur <> auth.uid();
  reste := 60 - extract(epoch from now() - r.vu_le);
  if g.mode = 'direct' and _fait(o.repondu_le) then reste := least(reste, 15 - extract(epoch from now() - o.repondu_le)); end if;
  select * into l from geo_lieux where id = g.manches[k];
  return json_build_object('k', k, 'n', n, 'masque', l.masque, 'reste', greatest(0, floor(reste)), 'mult', _geo_mult(k));
end $$;

create or replace function public.geo_repondre(p_duel uuid, p_k integer, p_lat double precision, p_lon double precision) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels; r geo_reponses; o geo_reponses; l geo_lieux; lim timestamptz; d int;
begin
  select * into g from geo_duels where id = p_duel;
  if g.id is null or auth.uid() not in (g.j1, coalesce(g.j2, g.j1)) then raise exception 'Duel introuvable'; end if;
  select * into r from geo_reponses where duel = p_duel and manche = p_k and joueur = auth.uid() for update;
  if r.vu_le is null then raise exception 'Manche pas ouverte'; end if;
  if r.repondu_le is null then
    select * into o from geo_reponses where duel = p_duel and manche = p_k and joueur <> auth.uid();
    lim := r.vu_le + interval '65 seconds';
    if g.mode = 'direct' and _fait(o.repondu_le) then lim := least(lim, o.repondu_le + interval '20 seconds'); end if;
    select * into l from geo_lieux where id = g.manches[p_k];
    if p_lat is null or now() > lim then
      update geo_reponses set repondu_le = now(), pts = 0 where duel = p_duel and manche = p_k and joueur = auth.uid();
    else
      d := _geo_km(p_lat, p_lon, l.lat, l.lon);
      update geo_reponses set repondu_le = now(), lat = p_lat, lon = p_lon, dist = d, pts = _geo_pts(d)
        where duel = p_duel and manche = p_k and joueur = auth.uid();
    end if;
  end if;
  return geo_etat(p_duel);
end $$;

-- état complet du duel vu par moi (manches révélées seulement si j'y ai répondu)
create or replace function public.geo_etat(p_duel uuid) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels; moi uuid := auth.uid(); adv uuid; res json; cour json; k int; r geo_reponses; o geo_reponses; reste numeric;
begin
  select * into g from geo_duels where id = p_duel;
  if g.id is null or moi not in (g.j1, coalesce(g.j2, g.j1)) then raise exception 'Duel introuvable'; end if;
  perform _geo_resoudre(p_duel);
  if g.statut = 'attente' and g.j1 = moi then update geo_duels set maj = now() where id = p_duel; end if;
  select * into g from geo_duels where id = p_duel;
  adv := case when moi = g.j1 then g.j2 else g.j1 end;
  select coalesce(json_agg(json_build_object(
      'k', m.k, 'lieu', l.lieu, 'pays', l.pays, 'lat', l.lat, 'lon', l.lon, 'titre', l.titre, 'source', l.source, 'url', l.url,
      'masque', l.masque, 'sites', l.sites, 'pop', l.pop,
      'moi', json_build_object('lat', a.lat, 'lon', a.lon, 'dist', a.dist, 'pts', coalesce(a.pts, 0)),
      'adv', case when _fait(b.repondu_le) and (g.mode = 'differe' or m.k <= g.resolues) then
               json_build_object('lat', b.lat, 'lon', b.lon, 'dist', b.dist, 'pts', coalesce(b.pts, 0)) end,
      'mult', _geo_mult(m.k), 'regle', m.k <= g.resolues) order by m.k), '[]') into res
    from (select u.id, u.k::int as k from unnest(g.manches) with ordinality u(id, k)) m
    join geo_lieux l on l.id = m.id
    join geo_reponses a on a.duel = g.id and a.manche = m.k and a.joueur = moi and a.repondu_le is not null
    left join geo_reponses b on b.duel = g.id and b.manche = m.k and b.joueur = adv;
  k := case when g.mode = 'direct' then g.resolues + 1 else null end;
  if k is not null and g.statut = 'en_cours' then
    select * into r from geo_reponses where duel = g.id and manche = k and joueur = moi;
    select * into o from geo_reponses where duel = g.id and manche = k and joueur = adv;
    reste := case when r.vu_le is not null then 60 - extract(epoch from now() - r.vu_le) end;
    if _fait(o.repondu_le) and reste is not null then reste := least(reste, 15 - extract(epoch from now() - o.repondu_le)); end if;
    cour := json_build_object('k', k, 'ouverte', r.vu_le is not null, 'repondu', r.repondu_le is not null,
      'adv_repondu', _fait(o.repondu_le), 'reste', greatest(0, floor(coalesce(reste, 60))));
  end if;
  return json_build_object('id', g.id, 'code', g.code, 'mode', g.mode, 'periode', g.periode, 'statut', g.statut, 'hasard', g.hasard,
    'n', array_length(g.manches, 1), 'resolues', g.resolues,
    'joues', (select count(*) from geo_reponses where duel = g.id and joueur = moi and repondu_le is not null),
    'adv_joues', (select count(*) from geo_reponses where duel = g.id and joueur = adv and _fait(repondu_le)),
    'pv', json_build_array(case when moi = g.j1 then g.pv1 else g.pv2 end, case when moi = g.j1 then g.pv2 else g.pv1 end),
    'moi', (select json_build_object('pseudo', pseudo, 'avatar', avatar) from joueurs where id = moi),
    'adv', coalesce((select json_build_object('pseudo', pseudo, 'avatar', avatar) from joueurs where id = adv),
             case when adv = _geo_robot() then json_build_object('pseudo', '🤖 Robot', 'avatar', null) end),
    'robot', adv = _geo_robot(),
    'gagnant', case when g.statut <> 'fini' then null when g.gagnant is null then 'egal' when g.gagnant = moi then 'moi' else 'adv' end,
    'manches', res, 'courante', cour);
end $$;

create or replace function public.geo_mes_duels() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x order by x.ordre desc), '[]') from (
    select g.id, g.code, g.mode, g.periode, g.statut, g.hasard, g.cree_le, greatest(g.maj, g.cree_le) as ordre,
      coalesce((select pseudo from joueurs where id = case when g.j1 = auth.uid() then g.j2 else g.j1 end), case when g.j2 = _geo_robot() then '🤖 Robot' end) as adv,
      case when g.j1 = auth.uid() then g.pv1 else g.pv2 end as pv_moi, case when g.j1 = auth.uid() then g.pv2 else g.pv1 end as pv_adv,
      case when g.statut <> 'fini' then null when g.gagnant is null then 'egal' when g.gagnant = auth.uid() then 'moi' else 'adv' end as gagnant,
      array_length(g.manches, 1) - (select count(*) from geo_reponses where duel = g.id and joueur = auth.uid() and repondu_le is not null) as a_jouer
    from geo_duels g where auth.uid() in (g.j1, g.j2) and g.statut <> 'annule' and g.cree_le > now() - interval '30 days'
    limit 30) x
$$;

-- nombre de lieux disponibles par période (pour griser une période vide)
create or replace function public.geo_reserve() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'jour', (select count(distinct lieu) from geo_lieux where jour >= (now() at time zone 'Europe/Paris')::date - 1),
    'semaine', (select count(distinct lieu) from geo_lieux where jour >= (now() at time zone 'Europe/Paris')::date - 7),
    'mois', (select count(distinct lieu) from geo_lieux where jour >= (now() at time zone 'Europe/Paris')::date - 31),
    'annee', (select count(distinct lieu) from geo_lieux where jour >= (now() at time zone 'Europe/Paris')::date - 366))
$$;

revoke all on function public._geo_robot_joue(uuid, integer, bigint, text, timestamptz), public._geo_tirer(text, integer), public._geo_nouveau(text, text, uuid, boolean), public._geo_resoudre(uuid) from public, anon, authenticated;
revoke all on function public.geo_acces(), public.geo_creer(text, text, uuid), public.geo_hasard(text, text), public.geo_rejoindre(text),
  public.geo_annuler(uuid), public.geo_amis(), public.geo_manche(uuid), public.geo_repondre(uuid, integer, double precision, double precision),
  public.geo_etat(uuid), public.geo_mes_duels(), public.geo_reserve() from public, anon;
grant execute on function public.geo_acces(), public.geo_creer(text, text, uuid), public.geo_hasard(text, text), public.geo_rejoindre(text),
  public.geo_annuler(uuid), public.geo_amis(), public.geo_manche(uuid), public.geo_repondre(uuid, integer, double precision, double precision),
  public.geo_etat(uuid), public.geo_mes_duels(), public.geo_reserve() to authenticated;
