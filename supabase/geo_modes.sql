-- GeoKiosk : toutes les parties en solo ou en 1 contre 1 (11/12, remarque d'Eddy : « le 1v1 n'est pas une catégorie à part.
-- Toutes les parties peuvent être en solo, ou en 1v1 (direct ou différé) et contre un robot, temporairement pour tester »).
-- Une période de duel peut aussi être un thème (theme-naissances, theme-noms, theme-patrimoine, theme-sport : manches chargées
-- dans geo_lieux par histoire.py charger) ou « ce jour-là » (cejour-MM-JJ : événements d'histoire datés de ce jour).
-- geo_robot(mode, période) : duel contre le 🤖 Robot tout de suite. Rejouable ; à rejouer après geo_histoire.sql et geo_gallica.sql.

alter table public.geo_duels drop constraint if exists geo_duels_periode_check;
alter table public.geo_duels add constraint geo_duels_periode_check
  check (periode in ('jour', 'semaine', 'mois', 'annee')
         or periode ~ '^(an-[0-9]{4}|avant-[0-9]{4}|[0-9]{4}-[0-9]{4}|theme-[a-z]+|cejour-[0-9]{2}-[0-9]{2})$');

create or replace function public._geo_cejour(l public.geo_lieux, p text) returns boolean
language sql immutable as $$
  select l.epoque is not null and l.epoque !~ '^(an-|theme-)' and length(l.date_txt) = 10 and substr(l.date_txt, 6) = substr(p, 8)
$$;

create or replace function public._geo_periode_ok(p text) returns boolean
language sql stable security definer set search_path = public as $$
  select p in ('jour', 'semaine', 'mois', 'annee') or p ~ '^cejour-[0-9]{2}-[0-9]{2}$' or exists (select 1 from geo_lieux where epoque = p)
$$;

create or replace function public._geo_tirer2(p text, n integer, a uuid, b uuid) returns bigint[]
language plpgsql security definer set search_path = public as $$
declare ids bigint[]; besoin int; recent boolean := p in ('jour', 'semaine', 'mois', 'annee'); cj boolean := p like 'cejour-%';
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
     where case when recent then gl.epoque is null and gl.jour >= depuis when cj then _geo_cejour(gl, p) else gl.epoque = p end
     order by gl.lieu, random()),
  pris as (
    select d.id, d.date_txt from dispo d left join vus v on v.lieu = d.lieu
     order by (v.lieu is not null), v.quand nulls first, random() limit n)
  select array_agg(id order by case when recent or p like 'theme-%' then null else date_txt end, random()) into ids from pris;
  -- « ce jour-là » : un jour n'a pas toujours 12 événements, 5 suffisent (le duel en direct s'arrête alors plus tôt)
  besoin := least(n, 5);
  if not cj then besoin := n; end if;
  if coalesce(array_length(ids, 1), 0) < besoin then
    raise exception 'Pas encore assez de lieux pour cette partie : choisis-en une autre.';
  end if;
  return ids;
end $$;

-- duel contre le robot, tout de suite (pour tester) : même duel qu'« au hasard », l'adversaire est fixé d'emblée
create or replace function public.geo_robot(p_mode text, p_periode text) returns json
language plpgsql security definer set search_path = public as $$
declare d uuid;
begin
  if not geo_acces() then raise exception 'GeoKiosk est en essai'; end if;
  d := _geo_nouveau(p_mode, p_periode, null, true);
  update geo_duels set j2 = _geo_robot(), statut = 'en_cours', maj = now() where id = d;
  return json_build_object('id', d);
end $$;

create or replace function public.geo_reserve() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'jour', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 1),
    'semaine', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 7),
    'mois', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 31),
    'annee', (select count(distinct lieu) from geo_lieux where epoque is null and jour >= (now() at time zone 'Europe/Paris')::date - 366),
    'cejour', (select count(distinct l.lieu) from geo_lieux l
                where _geo_cejour(l, 'cejour-' || to_char(now() at time zone 'Europe/Paris', 'MM-DD'))),
    'epoques', (select coalesce(json_object_agg(epoque, n), '{}') from
                 (select epoque, count(distinct lieu) as n from geo_lieux where epoque is not null group by epoque) x))
$$;

revoke all on function public._geo_cejour(public.geo_lieux, text), public._geo_periode_ok(text), public._geo_tirer2(text, integer, uuid, uuid) from public, anon, authenticated;
revoke all on function public.geo_robot(text, text), public.geo_reserve() from public, anon;
grant execute on function public.geo_robot(text, text), public.geo_reserve() to authenticated;

select 'modes-ok' as jeton;
