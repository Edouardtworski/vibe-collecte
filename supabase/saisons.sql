-- Saisons mensuelles (décisions d'Eddy du 2/12/2026). Rejouable.
--   · une saison = un mois calendaire (heure de Paris), tous les joueurs, inscription automatique ;
--   · saison 0 = décembre 2026 : classement sur le % de gain depuis le 1er décembre, portefeuilles gardés (mode « gain ») ;
--   · à partir du 1er janvier 2027 : tout le monde repart à 10 000 pts le 1er (mode « remise ») ; les positions et les reventes
--     automatiques sont soldées à la clôture, les points de série gagnés dans le mois comptent ;
--   · classé = au moins 1 ordre pendant la saison ;
--   · paliers : 1er « or », 2e « argent », 3e « bronze », 4e-10e « top10 », 11e-50e « top50 » ; trophées gardés à vie,
--     avantages (couleur du pseudo, cadre photo) pendant tout le mois suivant.
-- Clôture par scripts/saisons.py (au premier passage de collecte après minuit le 1er), avec la clé serveur.

create table if not exists public.saisons (
  id       text primary key,                 -- 'AAAA-MM'
  numero   integer not null,
  debut    timestamptz not null,
  fin      timestamptz not null,
  mode     text not null default 'remise' check (mode in ('gain', 'remise')),
  cloturee boolean not null default false,
  palmares jsonb
);
alter table public.saisons enable row level security;
drop policy if exists "saisons lisibles" on public.saisons;
create policy "saisons lisibles" on public.saisons for select to anon, authenticated using (true);

create table if not exists public.resultats (
  saison  text not null references public.saisons(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  rang    integer not null,
  nb      integer not null,                  -- nombre de joueurs classés
  pct     numeric not null,
  valeur  numeric not null,
  depart  numeric not null,
  palier  text,                              -- or, argent, bronze, top10, top50
  mot     text,                              -- meilleure position à la clôture
  mot_pct numeric,
  primary key (saison, joueur)
);
alter table public.resultats enable row level security;
drop policy if exists "resultats lisibles" on public.resultats;
create policy "resultats lisibles" on public.resultats for select to authenticated using (true);

insert into public.saisons (id, numero, debut, fin, mode) values
  ('2026-12', 0, '2026-12-01 00:00:00 Europe/Paris', '2027-01-01 00:00:00 Europe/Paris', 'gain'),
  ('2027-01', 1, '2027-01-01 00:00:00 Europe/Paris', '2027-02-01 00:00:00 Europe/Paris', 'remise')
on conflict (id) do nothing;

-- saison en cours (la plus récente commencée et non clôturée)
create or replace function public.saison_courante() returns text
language sql stable security definer set search_path = public as $$
  select id from saisons where debut <= now() and not cloturee order by debut desc limit 1
$$;

-- palier d'un rang
create or replace function public.palier(r integer) returns text
language sql immutable as $$
  select case when r = 1 then 'or' when r = 2 then 'argent' when r = 3 then 'bronze'
              when r <= 10 then 'top10' when r <= 50 then 'top50' end
$$;

-- distinction en cours d'un joueur : palier gagné à la dernière saison clôturée (avantages valables le mois suivant)
create or replace function public.distinctions() returns table (jid uuid, palier text, saison text)
language sql stable security definer set search_path = public as $$
  select r.joueur, r.palier, r.saison from resultats r
  where r.palier is not null
    and r.saison = (select id from saisons where cloturee order by debut desc limit 1)
$$;
grant execute on function public.distinctions() to authenticated;

-- calcul en direct du classement d'une saison ouverte
create or replace function public._calcul_saison(s text)
returns table (jid uuid, pseudo text, avatar text, valeur numeric, depart numeric, pct numeric, rang integer, nb integer)
language sql stable security definer set search_path = public as $$
  with sa as (select * from saisons where id = s),
  v as (
    select j.id, j.pseudo, j.avatar, j.cree_le,
           round(j.solde + coalesce((select sum(p.quantite * prix(p.titre, j.id)) from positions p
                                     where p.joueur = j.id and p.quantite > 0), 0)) as valeur
    from joueurs j, sa
    where exists (select 1 from ordres o where o.joueur = j.id and o.cree_le >= sa.debut and o.cree_le < sa.fin)
  ),
  d as (
    select v.*, case when sa.mode = 'remise' or v.cree_le >= sa.debut then 10000
                     else coalesce((select x.total from valeurs x where x.joueur = v.id and x.h >= sa.debut order by x.h limit 1),
                                   10000) end as depart
    from v, sa
  )
  select id, pseudo, avatar, valeur, depart, round(valeur / nullif(depart, 0) - 1, 4) as pct,
         (rank() over (order by valeur / nullif(depart, 0) desc))::int, (count(*) over ())::int
  from d
$$;
revoke all on function public._calcul_saison(text) from public, anon, authenticated;

-- classement d'une saison (en cours : calculé en direct ; clôturée : résultats figés), avec les distinctions en cours
create or replace function public.classement_saison(s text default null)
returns table (jid uuid, pseudo text, avatar text, valeur numeric, depart numeric, pct numeric, rang integer, nb integer, marque text)
language plpgsql stable security definer set search_path = public as $$
declare sid text := coalesce(s, saison_courante());
begin
  if exists (select 1 from saisons where id = sid and cloturee) then
    return query select r.joueur, j.pseudo, j.avatar, r.valeur, r.depart, r.pct, r.rang, r.nb, d.palier
      from resultats r join joueurs j on j.id = r.joueur left join distinctions() d on d.jid = r.joueur
      where r.saison = sid order by r.rang;
  else
    return query select c.jid, c.pseudo, c.avatar, c.valeur, c.depart, c.pct, c.rang, c.nb, d.palier
      from _calcul_saison(sid) c left join distinctions() d on d.jid = c.jid order by c.rang;
  end if;
end $$;
grant execute on function public.classement_saison(text) to authenticated;

-- trophées d'un joueur (à vie) et ses résultats de saison
create or replace function public.trophees(j uuid default null) returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('saison', r.saison, 'numero', s.numero, 'rang', r.rang, 'nb', r.nb,
                                             'pct', r.pct, 'palier', r.palier) order by s.debut desc), '[]'::json)
  from resultats r join saisons s on s.id = r.saison
  where r.joueur = coalesce(j, auth.uid())
$$;
grant execute on function public.trophees(uuid) to authenticated;

-- clôture d'une saison (serveur seulement) : résultats figés, paliers, palmarès, puis remise à 10 000 si la suivante le prévoit
create or replace function public.cloturer_saison(s text) returns json
language plpgsql security definer set search_path = public as $$
declare sa saisons; nx saisons; d date;
begin
  select * into sa from saisons where id = s;
  if sa.id is null or sa.cloturee then return json_build_object('deja', true); end if;
  if now() < sa.fin then raise exception 'Saison % pas encore finie', s; end if;

  insert into resultats (saison, joueur, rang, nb, pct, valeur, depart, palier)
  select s, c.jid, c.rang, c.nb, c.pct, c.valeur, c.depart, palier(c.rang) from _calcul_saison(s) c
  on conflict (saison, joueur) do nothing;

  -- meilleure position de chacun à la clôture
  update resultats r set mot = m.titre, mot_pct = m.p
  from (select distinct on (p.joueur) p.joueur, p.titre,
               round(p.quantite * prix(p.titre, p.joueur) / nullif(p.investi, 0) - 1, 4) as p
        from positions p where p.quantite > 0 and p.investi > 0
        order by p.joueur, p.quantite * prix(p.titre, p.joueur) / nullif(p.investi, 0) desc) m
  where r.saison = s and r.joueur = m.joueur;

  update saisons set cloturee = true, palmares = (
    select json_build_object('nb', max(r.nb), 'podium', coalesce(json_agg(json_build_object(
             'pseudo', j.pseudo, 'rang', r.rang, 'pct', r.pct, 'mot', r.mot) order by r.rang) filter (where r.rang <= 3), '[]'::json))
    from resultats r join joueurs j on j.id = r.joueur where r.saison = s)
  where id = s;

  -- saison suivante (créée au besoin), puis remise à 10 000 si elle est en mode « remise »
  select * into nx from saisons where debut = sa.fin;
  if nx.id is null then
    d := (sa.fin at time zone 'Europe/Paris')::date;
    insert into saisons (id, numero, debut, fin, mode)
    values (to_char(d, 'YYYY-MM'), sa.numero + 1, sa.fin, ((d + interval '1 month')::timestamp at time zone 'Europe/Paris'), 'remise')
    returning * into nx;
  end if;
  if nx.mode = 'remise' then
    -- « where true » obligatoire (31/12) : l'API de Supabase (extension safeupdate) refuse un delete / update sans condition
    delete from ordres_auto where true;
    delete from positions where true;
    update joueurs set solde = 10000 where true;
  end if;
  -- toujours une saison d'avance
  d := (nx.fin at time zone 'Europe/Paris')::date;
  insert into saisons (id, numero, debut, fin, mode)
  values (to_char(d, 'YYYY-MM'), nx.numero + 1, nx.fin, ((d + interval '1 month')::timestamp at time zone 'Europe/Paris'), 'remise')
  on conflict (id) do nothing;
  return json_build_object('saison', s, 'classes', (select count(*) from resultats where saison = s), 'remise', nx.mode = 'remise');
end $$;
revoke all on function public.cloturer_saison(text) from public, anon, authenticated;
