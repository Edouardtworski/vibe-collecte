-- GeoKiosk : jamais les mêmes villes d'un duel à l'autre (7/12, question d'Eddy après deux duels avec Maxou).
-- Les titres d'un duel sont tirés d'abord parmi les villes qu'aucun des deux joueurs n'a déjà eues en duel ;
-- s'il n'en reste pas assez sur la période choisie, on complète avec les plus anciennes.
-- Quand l'adversaire arrive (lien ou hasard), le tirage est refait en tenant compte des deux joueurs
-- (rien n'a encore été joué à ce moment-là). Rejouable ; à rejouer après geokiosk.sql.

create or replace function public._geo_tirer2(p text, n integer, a uuid, b uuid) returns bigint[]
language plpgsql security definer set search_path = public as $$
declare ids bigint[]; depuis date := (now() at time zone 'Europe/Paris')::date
  - case p when 'jour' then 1 when 'semaine' then 7 when 'mois' then 31 else 366 end;
begin
  with vus as (            -- villes déjà jouées en duel par l'un des deux (et quand, pour finir par les plus anciennes)
    select l.lieu, max(g.cree_le) as quand
      from geo_duels g cross join lateral unnest(g.manches) m(id) join geo_lieux l on l.id = m.id
     where g.statut <> 'annule' and (g.j1 in (a, b) or g.j2 in (a, b))
     group by l.lieu),
  dispo as (
    select distinct on (gl.lieu) gl.id, gl.lieu from geo_lieux gl where gl.jour >= depuis order by gl.lieu, random())
  select array_agg(id) into ids from (
    select d.id from dispo d left join vus v on v.lieu = d.lieu
     order by (v.lieu is not null), v.quand nulls first, random() limit n) y;
  if coalesce(array_length(ids, 1), 0) < n then
    raise exception 'Pas encore assez de lieux pour cette période : choisis-en une plus longue.';
  end if;
  return ids;
end $$;

-- l'ancien tirage (création du duel) tient compte du créateur
create or replace function public._geo_tirer(p text, n integer) returns bigint[]
language sql security definer set search_path = public as $$
  select _geo_tirer2(p, n, auth.uid(), null)
$$;

-- nouveau tirage quand l'adversaire est connu, tant que personne n'a encore ouvert de titre
create or replace function public._geo_retirer(d uuid) returns void
language plpgsql security definer set search_path = public as $$
declare g geo_duels;
begin
  select * into g from geo_duels where id = d;
  if g.id is null or g.j2 is null or exists (select 1 from geo_reponses where duel = d) then return; end if;
  update geo_duels set manches = _geo_tirer2(g.periode, coalesce(array_length(g.manches, 1), 5), g.j1, g.j2) where id = d;
exception when others then null;   -- pas assez de lieux : on garde le premier tirage
end $$;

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
    perform _geo_retirer(d);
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
  perform _geo_retirer(g.id);
  return json_build_object('id', g.id);
end $$;

create or replace function public.geo_creer(p_mode text, p_periode text, p_adv uuid default null) returns json
language plpgsql security definer set search_path = public as $$
declare d uuid;
begin
  if not geo_acces() then raise exception 'GeoKiosk est en essai'; end if;
  if p_adv = auth.uid() then raise exception 'Choisis un adversaire'; end if;
  d := _geo_nouveau(p_mode, p_periode, p_adv, false);
  if p_adv is not null then perform _geo_retirer(d); end if;
  return json_build_object('id', d, 'code', (select code from geo_duels where id = d));
end $$;

revoke all on function public._geo_tirer2(text, integer, uuid, uuid), public._geo_retirer(uuid), public._geo_tirer(text, integer) from public, anon, authenticated;
