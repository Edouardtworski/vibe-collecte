-- STRILLO · mots suivis + courbe du portefeuille (1/12/2026). À exécuter après qualite.sql. Rejouable.
-- Décisions d'Eddy du 1/12 (maquette « 4 idées ») :
--   • mots suivis : une étoile sur la fiche d'un mot ; rubrique « Mots suivis » dans le Portefeuille ; alerte en option
--     quand un mot suivi bouge de ±10 % en 1 h ;
--   • courbe de la valeur totale du portefeuille (point horaire écrit à chaque passage de collecte).

create table if not exists public.suivis (
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  titre   text not null,
  alerte  boolean not null default false,
  cree_le timestamptz not null default now(),
  primary key (joueur, titre)
);
alter table public.suivis enable row level security;
drop policy if exists "mes suivis" on public.suivis;
create policy "mes suivis" on public.suivis for all to authenticated using (auth.uid() = joueur) with check (auth.uid() = joueur);

create or replace function public.suivre(t text, oui boolean, avec_alerte boolean default false) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour suivre un mot'; end if;
  if oui then
    if (select count(*) from suivis where joueur = auth.uid()) >= 100 then raise exception 'Maximum 100 mots suivis.'; end if;
    insert into suivis (joueur, titre, alerte) values (auth.uid(), t, coalesce(avec_alerte, false))
      on conflict (joueur, titre) do update set alerte = excluded.alerte;
  else
    delete from suivis where joueur = auth.uid() and titre = t;
  end if;
end $$;
revoke all on function public.suivre(text, boolean, boolean) from public, anon;
grant execute on function public.suivre(text, boolean, boolean) to authenticated;

-- alertes des mots suivis (ceux qu'on détient sont déjà prévenus par alertes_a_envoyer)
create or replace function public.alertes_suivis() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x), '[]'::json) from (
    select s.joueur, c.titre, c.var1h
    from suivis s join cours c on c.titre = s.titre join titres t on t.titre = c.titre
    where s.alerte and abs(c.var1h) >= 0.10 and coalesce(c.mentions24h, 0) >= 3 and t.statut = 'actif' and not t.sensible
      and not exists (select 1 from positions p where p.joueur = s.joueur and p.titre = s.titre and p.quantite > 0)
      and exists (select 1 from abonnements_push a where a.joueur = s.joueur)
      and not exists (select 1 from notifications n where n.joueur = s.joueur and n.titre = c.titre
                      and n.cree_le > now() - interval '6 hours')
  ) x
$$;
revoke all on function public.alertes_suivis() from public, anon, authenticated;

-- ───── Courbe du portefeuille ─────
create table if not exists public.valeurs (
  joueur uuid not null references public.joueurs(id) on delete cascade,
  h      timestamptz not null,
  total  numeric not null,
  primary key (joueur, h)
);
alter table public.valeurs enable row level security;
drop policy if exists "mes valeurs" on public.valeurs;
create policy "mes valeurs" on public.valeurs for select to authenticated using (auth.uid() = joueur);

-- un point par joueur et par heure (le dernier passage de l'heure gagne) ; appelé par presse.py
create or replace function public.noter_valeurs() returns void
language sql security definer set search_path = public as $$
  insert into valeurs (joueur, h, total)
  select j.id, date_trunc('hour', now()),
         round(j.solde + coalesce((select sum(p.quantite * prix(p.titre, j.id)) from positions p
                                   where p.joueur = j.id and p.quantite > 0), 0))
  from joueurs j
  on conflict (joueur, h) do update set total = excluded.total;
  delete from valeurs where h < now() - interval '400 days';
$$;
revoke all on function public.noter_valeurs() from public, anon, authenticated;

create or replace function public.ma_courbe(jours int default 30) returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_array(extract(epoch from h)::bigint, total) order by h), '[]'::json)
  from valeurs where joueur = auth.uid() and h > now() - make_interval(days => least(greatest(jours, 1), 400))
$$;
revoke all on function public.ma_courbe(int) from public, anon;
grant execute on function public.ma_courbe(int) to authenticated;

do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.noter_valeurs(), public.alertes_suivis() to service_role;
  end if;
end $$;

-- Une fois : on reconstitue l'historique depuis l'inscription de chaque joueur (une valeur par heure) à partir de ses
-- ordres et des courbes des mots. Approché : le bonus de série n'est pas daté (l'écart est de 50 pts par jour au plus).
insert into public.valeurs (joueur, h, total)
select j.id, g.h,
       round(j.solde
             + coalesce((select sum(case o.sens when 'investir' then o.montant else -o.montant end)
                         from ordres o where o.joueur = j.id and o.cree_le > g.h), 0)
             + coalesce((select sum(q.q * coalesce(prix_a(q.titre, g.h), 0)) from (
                           select o.titre, sum(case o.sens when 'investir' then o.quantite else -o.quantite end) as q
                           from ordres o where o.joueur = j.id and o.cree_le <= g.h group by o.titre) q where q.q > 0), 0))
from joueurs j
cross join lateral generate_series(date_trunc('hour', j.cree_le) + interval '1 hour', date_trunc('hour', now()) - interval '1 hour',
                                   interval '1 hour') g(h)
where not exists (select 1 from public.valeurs v where v.joueur = j.id)
on conflict do nothing;

select 'suivis-ok' as jeton, (select count(*) from public.valeurs) as points;
