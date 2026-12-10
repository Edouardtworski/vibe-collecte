-- GeoKiosk : duels sur une année ou une époque (10/12, décision d'Eddy : « la partie historique en 1v1 aussi »).
-- Les manches du « Voyage dans le temps » (fichiers histoire/*.json) sont copiées dans geo_lieux avec leur époque
-- (scripts/histoire.py charger) : les bonnes réponses restent sur le serveur, comme pour les duels sur l'actu.
-- Une période de duel est soit jour / semaine / mois / annee (titres récents, epoque vide), soit l'identifiant d'une
-- époque : an-2021, 1914-1918, avant-1870… Rejouable ; à rejouer après geokiosk.sql et geo_nouveaux.sql.

alter table public.geo_lieux add column if not exists epoque text;   -- null = réserve de l'actu
alter table public.geo_lieux add column if not exists date_txt text; -- date de l'événement (AAAA-MM-JJ ou AAAA-MM)
alter table public.geo_lieux add column if not exists genre text;    -- presse / wiki
alter table public.geo_lieux add column if not exists lire text;     -- page de l'événement (Wikipédia)
alter table public.geo_lieux add column if not exists savoir text;   -- personne ou sujet (Wikipédia, « En savoir plus »)
alter table public.geo_lieux add column if not exists actuel text;   -- nom actuel d'un ancien nom de ville
create index if not exists geo_lieux_epoque on public.geo_lieux (epoque) where epoque is not null;

alter table public.geo_duels drop constraint if exists geo_duels_periode_check;
alter table public.geo_duels add constraint geo_duels_periode_check
  check (periode in ('jour', 'semaine', 'mois', 'annee') or periode ~ '^(an-[0-9]{4}|avant-[0-9]{4}|[0-9]{4}-[0-9]{4})$');

create or replace function public._geo_periode_ok(p text) returns boolean
language sql stable security definer set search_path = public as $$
  select p in ('jour', 'semaine', 'mois', 'annee') or exists (select 1 from geo_lieux where epoque = p)
$$;

create or replace function public._geo_tirer2(p text, n integer, a uuid, b uuid) returns bigint[]
language plpgsql security definer set search_path = public as $$
declare ids bigint[]; recent boolean := p in ('jour', 'semaine', 'mois', 'annee');
  depuis date := (now() at time zone 'Europe/Paris')::date
  - case p when 'jour' then 1 when 'semaine' then 7 when 'mois' then 31 else 366 end;
begin
  with vus as (
    select l.lieu, max(g.cree_le) as quand
      from geo_duels g cross join lateral unnest(g.manches) m(id) join geo_lieux l on l.id = m.id
     where g.statut <> 'annule' and (g.j1 in (a, b) or g.j2 in (a, b))
     group by l.lieu),
  dispo as (
    select distinct on (gl.lieu) gl.id, gl.lieu, gl.date_txt from geo_lieux gl
     where case when recent then gl.epoque is null and gl.jour >= depuis else gl.epoque = p end
     order by gl.lieu, random()),
  pris as (
    select d.id, d.date_txt from dispo d left join vus v on v.lieu = d.lieu
     order by (v.lieu is not null), v.quand nulls first, random() limit n)
  select array_agg(id order by case when recent then null else date_txt end, random()) into ids from pris;   -- époque : dans l'ordre des dates
  if coalesce(array_length(ids, 1), 0) < n then
    raise exception 'Pas encore assez de lieux pour cette période : choisis-en une autre.';
  end if;
  return ids;
end $$;

create or replace function public._geo_nouveau(p_mode text, p_periode text, p_adv uuid, p_hasard boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare d uuid; c text; moi_ text;
begin
  if p_mode not in ('direct', 'differe') or not _geo_periode_ok(p_periode) then raise exception 'Choix invalide'; end if;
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
      || case when p_periode in ('jour', 'semaine', 'mois', 'annee') then '' else ', voyage dans le temps' end
      || '). Ouvre le jeu pour relever le défi.', 'geo');
  end if;
  return d;
end $$;

-- au hasard : on ne rejoint qu'un défi de la même période (une époque ne se mélange pas avec l'actu)
create or replace function public.geo_hasard(p_mode text, p_periode text default 'semaine') returns json
language plpgsql security definer set search_path = public as $$
declare d uuid; recent boolean := p_periode in ('jour', 'semaine', 'mois', 'annee');
begin
  if not geo_acces() then raise exception 'GeoKiosk est en essai'; end if;
  select id into d from geo_duels
   where statut = 'attente' and hasard and j2 is null and j1 <> auth.uid() and mode = p_mode
     and case when recent then periode in ('jour', 'semaine', 'mois', 'annee') else periode = p_periode end
     and case p_mode when 'direct' then maj > now() - interval '45 seconds' else cree_le > now() - interval '7 days' end
   order by cree_le limit 1 for update skip locked;
  if d is not null then
    update geo_duels set j2 = auth.uid(), statut = 'en_cours', maj = now() where id = d;
    perform _geo_retirer(d);
    return json_build_object('id', d, 'trouve', true);
  end if;
  select id into d from geo_duels where statut = 'attente' and hasard and j1 = auth.uid() and mode = p_mode and periode = p_periode
   and case p_mode when 'direct' then true else cree_le > now() - interval '7 days' end limit 1;
  if d is null then d := _geo_nouveau(p_mode, p_periode, null, true); end if;
  update geo_duels set maj = now() where id = d;
  return json_build_object('id', d, 'trouve', false);
end $$;

-- la manche à jouer : en plus du titre masqué, la date de l'événement (époques)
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
    update geo_reponses set repondu_le = now(), pts = 0
      where duel = g.id and joueur = auth.uid() and repondu_le is null and vu_le < now() - interval '65 seconds';
    select count(*) + 1 into k from geo_reponses where duel = g.id and joueur = auth.uid() and repondu_le is not null;
  end if;
  if k > n then return null; end if;
  insert into geo_reponses (duel, manche, joueur, vu_le) values (g.id, k, auth.uid(), now()) on conflict do nothing;
  select * into r from geo_reponses where duel = g.id and manche = k and joueur = auth.uid();
  if r.repondu_le is not null then return null; end if;
  select * into o from geo_reponses where duel = g.id and manche = k and joueur <> auth.uid();
  reste := 60 - extract(epoch from now() - r.vu_le);
  if g.mode = 'direct' and _fait(o.repondu_le) then reste := least(reste, 15 - extract(epoch from now() - o.repondu_le)); end if;
  select * into l from geo_lieux where id = g.manches[k];
  return json_build_object('k', k, 'n', n, 'masque', l.masque, 'date', l.date_txt, 'reste', greatest(0, floor(reste)), 'mult', _geo_mult(k));
end $$;

-- état du duel : chaque manche révélée porte aussi sa date et ses liens « À lire »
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
      'date', l.date_txt, 'genre', l.genre, 'lire', l.lire, 'savoir', l.savoir, 'actuel', l.actuel,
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

-- lieux disponibles par période ; les époques à part (« epoques » : {an-2021: 812, 1914-1918: 30…})
create or replace function public.geo_reserve() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'jour', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 1),
    'semaine', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 7),
    'mois', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 31),
    'annee', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 366),
    'epoques', (select coalesce(json_object_agg(epoque, n), '{}') from
                 (select epoque, count(distinct lieu) as n from geo_lieux where epoque is not null group by epoque) x))
$$;

revoke all on function public._geo_periode_ok(text), public._geo_tirer2(text, integer, uuid, uuid), public._geo_nouveau(text, text, uuid, boolean) from public, anon, authenticated;
revoke all on function public.geo_hasard(text, text), public.geo_manche(uuid), public.geo_etat(uuid), public.geo_reserve() from public, anon;
grant execute on function public.geo_hasard(text, text), public.geo_manche(uuid), public.geo_etat(uuid), public.geo_reserve() to authenticated;
