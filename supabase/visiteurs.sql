-- Notifications à l'admin (7/12, demande d'Eddy) : un visiteur sans compte ouvre la présentation, puis un nouveau joueur s'inscrit.
-- Le téléphone du visiteur reçoit un identifiant au hasard (aucune donnée personnelle), gardé dans le téléphone.
-- Rejouable.
create table if not exists public.visiteurs (
  id         text primary key,
  vu_le      timestamptz not null default now(),
  ecran      smallint not null default 1,         -- écran le plus loin atteint dans la présentation (1 à 5)
  inscrit    uuid,
  inscrit_le timestamptz,
  signale    boolean not null default false
);
alter table public.visiteurs enable row level security;
revoke all on public.visiteurs from anon, authenticated;
alter table public.joueurs add column if not exists signale_le timestamptz;
update public.joueurs set signale_le = coalesce(signale_le, now()) where signale_le is null and cree_le < now();

-- page, sans compte : présentation ouverte (et écran atteint)
create or replace function public.noter_visiteur(p_id text, p_ecran integer default 1) returns void
language plpgsql security definer set search_path = public as $$
begin
  if p_id is null or length(p_id) not between 10 and 40 then return; end if;
  if (select count(*) from visiteurs where vu_le > now() - interval '1 hour') > 200 then return; end if;   -- garde-fou
  insert into visiteurs (id, ecran) values (p_id, greatest(1, least(coalesce(p_ecran, 1), 9)))
  on conflict (id) do update set ecran = greatest(visiteurs.ecran, excluded.ecran);
end $$;

-- page, juste après l'inscription : relie le visiteur au nouveau compte
create or replace function public.noter_inscription(p_id text) returns void
language sql security definer set search_path = public as $$
  update visiteurs set inscrit = auth.uid(), inscrit_le = now()
   where id = p_id and inscrit is null and auth.uid() is not null
$$;

-- serveur (alertes.py) : ce qu'il faut signaler aux admins, puis marqué comme signalé
create or replace function public.arrivees_a_signaler() returns json
language plpgsql security definer set search_path = public as $$
declare v json; j json;
begin
  -- visiteurs : 5 min après l'ouverture (le temps de lire), sauf s'ils se sont déjà inscrits
  select coalesce(json_agg(json_build_object('vu_le', vu_le, 'ecran', ecran) order by vu_le), '[]') into v
    from visiteurs where not signale and inscrit is null and vu_le < now() - interval '5 minutes';
  update visiteurs set signale = true where not signale and (inscrit is not null or vu_le < now() - interval '5 minutes');
  select coalesce(json_agg(json_build_object('pseudo', x.pseudo, 'cree_le', x.cree_le,
           'vu_le', (select min(vu_le) from visiteurs where inscrit = x.id)) order by x.cree_le), '[]') into j
    from joueurs x where x.signale_le is null;
  update joueurs set signale_le = now() where signale_le is null;
  return json_build_object('visites', v, 'inscrits', j,
    'admins', (select coalesce(json_agg(id), '[]') from joueurs where admin));
end $$;

revoke all on function public.noter_visiteur(text, integer), public.noter_inscription(text), public.arrivees_a_signaler() from public, anon, authenticated;
grant execute on function public.noter_visiteur(text, integer) to anon, authenticated;
grant execute on function public.noter_inscription(text) to authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.arrivees_a_signaler() to service_role;
  end if;
end $$;
