-- Visites du site et d'où elles viennent (13/12, demande d'Eddy : « voir le nombre de clics qui viennent d'Insta mais aussi du reste »).
-- Une ligne par arrivée sur le site (une fois par session du navigateur), avec la source : insta, x, whatsapp, facebook, google, direct…
-- Aucune donnée personnelle : l'identifiant du téléphone est celui, tiré au hasard, de visiteurs.sql (strillo-visiteur).
-- Rejouable. À appliquer après visiteurs.sql.
create table if not exists public.visites (
  id        bigserial primary key,
  le        timestamptz not null default now(),
  visiteur  text,
  source    text not null default 'direct',
  page      text not null default 'jeu',      -- jeu (jouer.html), cote (page d'accueil strillo.fr), geo (geokiosk.html)
  connecte  boolean not null default false
);
create index if not exists visites_le on public.visites (le);
create index if not exists visites_visiteur on public.visites (visiteur, le);
alter table public.visites enable row level security;
revoke all on public.visites from anon, authenticated;

-- page (avec ou sans compte) : une arrivée
create or replace function public.noter_visite(p_id text, p_source text default 'direct', p_page text default 'jeu', p_connecte boolean default false)
returns void language plpgsql security definer set search_path = public as $$
declare s text := lower(coalesce(p_source, 'direct'));
begin
  if p_id is not null and length(p_id) not between 10 and 40 then return; end if;
  if s !~ '^[a-z0-9_-]{1,20}$' then s := 'autre'; end if;
  if (select count(*) from visites where le > now() - interval '1 hour') > 3000 then return; end if;   -- garde-fou
  insert into visites (visiteur, source, page, connecte)
  values (p_id, s, case when p_page in ('jeu', 'cote', 'geo') then p_page else 'jeu' end, coalesce(p_connecte, false));
end $$;

-- admin : visites des N derniers jours, par jour et par source, et inscriptions selon la source de la 1re visite
create or replace function public.admin_visites(p_jours integer default 7) returns json
language plpgsql security definer set search_path = public as $$
declare d timestamptz := date_trunc('day', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' - make_interval(days => greatest(1, least(coalesce(p_jours, 7), 90)) - 1);
begin
  if not coalesce((select admin from joueurs where id = auth.uid()), false) then raise exception 'Réservé à l''admin'; end if;
  return json_build_object(
    'depuis', d,
    'total', (select json_build_object('clics', count(*), 'uniques', count(distinct visiteur),
                'nouveaux', (select count(*) from (select visiteur from visites where visiteur is not null group by visiteur having min(le) >= d) n))
              from visites where le >= d),
    'jours', (select coalesce(json_agg(x order by x.j), '[]') from (
                select (le at time zone 'Europe/Paris')::date as j, count(*) as clics, count(distinct visiteur) as uniques,
                       count(*) filter (where source = 'insta') as insta
                  from visites where le >= d group by 1) x),
    'sources', (select coalesce(json_agg(x order by x.clics desc), '[]') from (
                select source as s, count(*) as clics, count(distinct visiteur) as uniques,
                       count(distinct visiteur) filter (where not connecte) as sans_compte
                  from visites where le >= d group by 1) x),
    'inscrits', (select coalesce(json_agg(x order by x.n desc), '[]') from (
                select coalesce((select source from visites w where w.visiteur = vi.id order by w.le limit 1), 'inconnue') as s, count(*) as n
                  from visiteurs vi where vi.inscrit is not null and vi.inscrit_le >= d group by 1) x),
    'pages', (select coalesce(json_agg(x order by x.clics desc), '[]') from (
                select page as p, count(*) as clics from visites where le >= d group by 1) x)
  );
end $$;

revoke all on function public.noter_visite(text, text, text, boolean), public.admin_visites(integer) from public, anon, authenticated;
grant execute on function public.noter_visite(text, text, text, boolean) to anon, authenticated;
grant execute on function public.admin_visites(integer) to authenticated;
