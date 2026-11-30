-- STRILLO · un jeu plus vivant
--   1. le cours réagit en direct aux ordres des joueurs (« pression des joueurs »)
--   7. badges            8. série de jours joués        9. ordres programmés (revente auto)
--  10. réactions sur le fil des ordres                  5. notifications (abonnements, envoi par scripts/alertes.py)
-- À exécuter après schema.sql, compte.sql, joueurs.sql et univers.sql. Rejouable.

-- ═════════════ 1. Pression des joueurs ═════════════
-- Les points nets investis sur un mot par les autres joueurs ces dernières 24 h
-- (un ordre compte pleinement tout de suite, puis de moins en moins jusqu'à zéro au bout de 24 h).
-- Garde-fous (bêta) :
--   · chaque joueur pèse au plus 2 000 pts par mot (au-delà, ses ordres ne poussent plus le cours) ;
--   · l'effet se dilue avec la taille du marché : échelle = 3 000 × √(joueurs actifs / 2) ;
--   · bonus borné à ±10 % : bonus = 10 % × tanh(pression / échelle).
--   ex. 2 joueurs actifs : un joueur à fond → +6 % ; 10 actifs : un → +3 %, cinq → +9 %.
-- Ses propres ordres ne comptent jamais dans le prix qu'on paie ou qu'on touche (pas d'auto-gonflage).
create index if not exists ordres_titre_date on public.ordres (titre, cree_le desc);

create or replace function public.pression(t text, sans uuid default null) returns numeric
language sql stable security definer set search_path = public as $$
  select coalesce(sum(greatest(-2000, least(2000, x.f))), 0) from (
    select sum((case when o.sens = 'investir' then o.montant else -o.montant end)
               * greatest(0, 1 - extract(epoch from now() - o.cree_le) / 86400)) as f
    from ordres o
    where o.titre = t and o.cree_le > now() - interval '24 hours' and o.joueur is distinct from sans
    group by o.joueur
  ) x
$$;

-- joueurs actifs = au moins un ordre ces 7 derniers jours (2 au minimum)
create or replace function public.echelle_joueurs() returns numeric
language sql stable security definer set search_path = public as $$
  select 3000 * sqrt(greatest(2, count(distinct joueur)) / 2.0)
  from ordres where cree_le > now() - interval '7 days'
$$;

create or replace function public.bonus_joueurs(p numeric) returns numeric
language sql stable security definer set search_path = public as $$
  select 0.10 * tanh(p / echelle_joueurs())
$$;

create or replace function public.prix(t text, sans uuid default null) returns numeric
language sql stable security definer set search_path = public as $$
  select round(c.base * (1 + bonus_joueurs(pression(t, sans))), 1) from cours c where c.titre = t
$$;

create or replace view public.cotes as
  select titre, cat, base, prix(titre) as prix, var24h, mentions24h, maj, var1h,
         round(bonus_joueurs(pression(titre)), 4) as joueurs
  from public.cours;
grant select on public.cotes to anon, authenticated;

-- ═════════════ 7. Badges (gardés une fois obtenus) ═════════════
create table if not exists public.badges (
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  code    text not null,
  le      timestamptz not null default now(),
  primary key (joueur, code)
);
alter table public.badges enable row level security;
drop policy if exists "badges lisibles" on public.badges;
create policy "badges lisibles" on public.badges for select to authenticated using (true);
grant select on public.badges to authenticated;

-- ═════════════ 8. Série de jours joués ═════════════
create table if not exists public.presences (
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  jour    date not null,
  primary key (joueur, jour)
);
alter table public.presences enable row level security;

create or replace function public.serie(j uuid) returns integer
language sql stable security definer set search_path = public as $$
  with d as (select jour, row_number() over (order by jour desc) as r from presences where joueur = j),
       aujourdhui as (select (now() at time zone 'Europe/Paris')::date as a)
  select count(*)::int from d, aujourdhui
  where d.jour = (select max(jour) from presences where joueur = j) - (d.r - 1)::int
    and (select max(jour) from presences where joueur = j) >= aujourdhui.a - 1
$$;

-- appelé à l'ouverture du jeu : note la journée, verse le bonus de série la première fois du jour
--   +25 pts par jour de série, plafonné à 250 (10 jours et plus)
create or replace function public.pointer() returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); jour date := (now() at time zone 'Europe/Paris')::date; n int; b int := 0; neuf boolean;
begin
  if uid is null then return null; end if;
  insert into presences values (uid, jour) on conflict do nothing;
  get diagnostics n = row_count; neuf := n > 0;
  n := serie(uid);
  if neuf and n >= 2 then
    b := least(250, 25 * n);
    update joueurs set solde = solde + b where id = uid;
  end if;
  perform verifier_badges(uid);
  return json_build_object('serie', n, 'bonus', b);
end $$;

-- ═════════════ 9. Ordres programmés (revente automatique) ═════════════
create table if not exists public.ordres_auto (
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  titre   text not null references public.cours(titre),
  haut    numeric check (haut is null or haut between 0.01 and 10),     -- revendre si +haut (0.20 = +20 %)
  bas     numeric check (bas is null or bas between 0.01 and 0.95),     -- revendre si −bas
  cree_le timestamptz not null default now(),
  primary key (joueur, titre)
);
alter table public.ordres_auto enable row level security;
drop policy if exists "mes ordres auto" on public.ordres_auto;
create policy "mes ordres auto" on public.ordres_auto for select using (auth.uid() = joueur);
grant select on public.ordres_auto to authenticated;

create or replace function public.regler_auto(t text, p_haut numeric, p_bas numeric) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer'; end if;
  if p_haut is null and p_bas is null then
    delete from ordres_auto where joueur = auth.uid() and titre = t; return;
  end if;
  if not exists (select 1 from positions where joueur = auth.uid() and titre = t and quantite > 0) then
    raise exception 'Tu ne détiens pas ce titre';
  end if;
  insert into ordres_auto (joueur, titre, haut, bas) values (auth.uid(), t, p_haut, p_bas)
    on conflict (joueur, titre) do update set haut = excluded.haut, bas = excluded.bas, cree_le = now();
end $$;

-- ═════════════ Ordres : investir / retirer (réécrits pour la pression et les badges) ═════════════
create or replace function public.retirer_pour(uid uuid, t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare px numeric; pos record; valeur numeric; part numeric; q numeric; recu numeric;
begin
  select * into pos from positions where joueur = uid and titre = t for update;
  if pos is null or pos.quantite <= 0 then raise exception 'Tu ne détiens pas ce titre'; end if;
  px := prix(t, uid);
  valeur := pos.quantite * px;
  if montant is null or montant >= valeur - 0.5 then part := 1; else
    if montant < 10 then raise exception 'Minimum : 10 points'; end if;
    part := montant / valeur;
  end if;
  q := pos.quantite * part;
  recu := round(q * px);
  update positions set quantite = case when part = 1 then 0 else quantite - q end,
                       investi  = case when part = 1 then 0 else investi * (1 - part) end
    where joueur = uid and titre = t;
  update joueurs set solde = solde + recu where id = uid;
  insert into ordres (joueur, titre, sens, quantite, prix, montant) values (uid, t, 'retirer', q, px, recu);
  if part = 1 then delete from ordres_auto where joueur = uid and titre = t; end if;
  perform verifier_badges(uid);
  return json_build_object('prix', px, 'montant', recu);
end $$;
revoke all on function public.retirer_pour(uuid, text, numeric) from public, anon, authenticated;

create or replace function public.retirer(t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare r json; nouveaux json;
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer'; end if;
  r := retirer_pour(auth.uid(), t, montant);
  select coalesce(json_agg(code), '[]'::json) into nouveaux from badges
    where joueur = auth.uid() and le > now() - interval '3 seconds';
  return (r::jsonb || jsonb_build_object('badges', nouveaux))::json;
end $$;

create or replace function public.investir(t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); px numeric; s numeric; q numeric; nouveaux json;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  px := prix(t, uid);
  if px is null or px <= 0 then raise exception 'Titre inconnu'; end if;
  select solde into s from joueurs where id = uid for update;
  if s is null then raise exception 'Joueur introuvable'; end if;
  if s < montant then raise exception 'Pas assez de points disponibles'; end if;
  q := montant / px;
  update joueurs set solde = solde - montant where id = uid;
  insert into positions (joueur, titre, quantite, investi) values (uid, t, q, montant)
    on conflict (joueur, titre) do update
    set quantite = positions.quantite + excluded.quantite, investi = positions.investi + excluded.investi;
  insert into ordres (joueur, titre, sens, quantite, prix, montant) values (uid, t, 'investir', q, px, montant);
  perform verifier_badges(uid);
  select coalesce(json_agg(code), '[]'::json) into nouveaux from badges
    where joueur = uid and le > now() - interval '3 seconds';
  return json_build_object('prix', px, 'montant', montant, 'badges', nouveaux);
end $$;

-- exécuté après chaque mise à jour des cours (scripts/alertes.py) : revend ce qui a atteint son seuil
create or replace function public.executer_ordres_auto() returns json
language plpgsql security definer set search_path = public as $$
declare a record; perf numeric; r json; faits jsonb := '[]'::jsonb;
begin
  for a in select oa.*, p.quantite, p.investi from ordres_auto oa
           join positions p on p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0 loop
    perf := a.quantite * prix(a.titre, a.joueur) / nullif(a.investi, 0) - 1;
    if perf is null then continue; end if;
    if (a.haut is not null and perf >= a.haut) or (a.bas is not null and perf <= -a.bas) then
      r := retirer_pour(a.joueur, a.titre, null);
      faits := faits || jsonb_build_object('joueur', a.joueur, 'titre', a.titre, 'perf', round(perf, 4),
                                           'montant', r->'montant');
    end if;
  end loop;
  delete from ordres_auto oa where not exists
    (select 1 from positions p where p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0);
  return faits::json;
end $$;
revoke all on function public.executer_ordres_auto() from public, anon, authenticated;

-- ═════════════ 7 (suite). Attribution des badges ═════════════
create or replace function public.verifier_badges(j uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  insert into badges (joueur, code)
  select j, b.code from (
    -- Baptême : premier ordre
    select 'bapteme' as code where exists (select 1 from ordres where joueur = j)
    -- Pionnier : a fait entrer un mot en bourse
    union all select 'pionnier' where exists (select 1 from titres where cree_par = j)
    -- Découvreur : premier joueur à investir sur un mot qui a depuis doublé
    union all select 'decouvreur' where exists (
      select 1 from ordres o where o.joueur = j and o.sens = 'investir'
        and not exists (select 1 from ordres o2 where o2.titre = o.titre and o2.sens = 'investir' and o2.cree_le < o.cree_le)
        and prix(o.titre) >= 2 * o.prix)
    -- Flair : une revente à +25 % ou plus
    -- Gros coup : une revente avec 1 000 pts de gain ou plus
    union all select x.code from (
      select r.montant - r.quantite * a.pm as gain, r.prix / nullif(a.pm, 0) - 1 as perf
      from ordres r cross join lateral (
        select sum(i.montant) / nullif(sum(i.quantite), 0) as pm from ordres i
        where i.joueur = j and i.titre = r.titre and i.sens = 'investir' and i.cree_le <= r.cree_le) a
      where r.joueur = j and r.sens = 'retirer'
    ) g cross join lateral (values ('flair', g.perf >= 0.25), ('gros_coup', g.gain >= 1000)) x(code, ok)
    where x.ok
    -- Sang-froid : garder une position 7 jours
    union all select 'sang_froid' where exists (
      select 1 from positions p where p.joueur = j and p.quantite > 0
        and (select min(cree_le) from ordres o where o.joueur = j and o.titre = p.titre and o.sens = 'investir') < now() - interval '7 days')
    -- Éclectique : des positions dans 5 catégories en même temps
    union all select 'eclectique' where (
      select count(distinct c.cat) from positions p join cours c on c.titre = p.titre
      where p.joueur = j and p.quantite > 0 and c.cat <> 'actu') >= 5
    -- Assidu : 7 jours de jeu d'affilée
    union all select 'assidu' where serie(j) >= 7
    -- Cap des 11 000 : valeur totale de 11 000 pts
    union all select 'cap_11000' where (
      select jo.solde + coalesce(sum(p.quantite * prix(p.titre, j)), 0)
      from joueurs jo left join positions p on p.joueur = jo.id and p.quantite > 0 where jo.id = j group by jo.solde) >= 11000
  ) b
  on conflict do nothing;
end $$;
revoke all on function public.verifier_badges(uuid) from public, anon, authenticated;
-- après chaque mise à jour : certains badges dépendent des cours (Découvreur, Cap des 11 000, Sang-froid)
create or replace function public.verifier_tous_badges() returns void
language plpgsql security definer set search_path = public as $$
declare j uuid;
begin
  for j in select id from joueurs loop perform verifier_badges(j); end loop;
end $$;
revoke all on function public.verifier_tous_badges() from public, anon, authenticated;

create or replace function public.mes_badges(j uuid default null) returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('code', code, 'le', le) order by le), '[]'::json)
  from badges where joueur = coalesce(j, auth.uid())
$$;

-- ═════════════ 10. Réactions sur le fil des ordres ═════════════
create table if not exists public.reactions (
  ordre   bigint not null references public.ordres(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  emoji   text not null check (emoji in ('🔥', '👏', '😬')),
  primary key (ordre, joueur)
);
alter table public.reactions enable row level security;

-- même emoji une 2e fois = on retire sa réaction ; un autre emoji = on change
create or replace function public.reagir(o bigint, e text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer'; end if;
  if exists (select 1 from reactions where ordre = o and joueur = auth.uid() and emoji = e) then
    delete from reactions where ordre = o and joueur = auth.uid();
  else
    insert into reactions values (o, auth.uid(), e) on conflict (ordre, joueur) do update set emoji = excluded.emoji;
  end if;
end $$;

drop function if exists public.fil_ordres(integer);
create or replace function public.fil_ordres(n integer default 20)
returns table (id bigint, pseudo text, avatar text, sens text, titre text, montant numeric, prix numeric,
               cree_le timestamptz, jid uuid, reactions json, ma_reaction text)
language sql stable security definer set search_path = public as $$
  select o.id, j.pseudo, j.avatar, o.sens, o.titre, round(o.montant), o.prix, o.cree_le, o.joueur,
         (select json_object_agg(r.emoji, r.n) from (select emoji, count(*) n from reactions where ordre = o.id group by emoji) r),
         (select emoji from reactions where ordre = o.id and joueur = auth.uid())
  from ordres o join joueurs j on j.id = o.joueur
  order by o.cree_le desc limit least(coalesce(n, 20), 50)
$$;

-- ═════════════ 5. Notifications sur le téléphone ═════════════
-- Les clés d'envoi sont créées par scripts/alertes.py au premier passage (personne ne les manipule).
create table if not exists public.cles_push (id int primary key default 1 check (id = 1), publique text not null, privee text not null);
create table if not exists public.abonnements_push (
  endpoint text primary key,
  joueur   uuid not null references public.joueurs(id) on delete cascade,
  p256dh   text not null,
  auth     text not null,
  cree_le  timestamptz not null default now()
);
create table if not exists public.notifications (
  id      bigint generated always as identity primary key,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  titre   text,
  texte   text not null,
  cree_le timestamptz not null default now()
);
alter table public.cles_push enable row level security;
alter table public.abonnements_push enable row level security;
alter table public.notifications enable row level security;
revoke all on public.cles_push, public.abonnements_push, public.notifications from anon, authenticated;

create or replace function public.cle_push() returns text
language sql stable security definer set search_path = public as $$ select publique from cles_push where id = 1 $$;

create or replace function public.abonner_push(p_endpoint text, p_p256dh text, p_auth text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer'; end if;
  insert into abonnements_push (endpoint, joueur, p256dh, auth) values (p_endpoint, auth.uid(), p_p256dh, p_auth)
    on conflict (endpoint) do update set joueur = excluded.joueur, p256dh = excluded.p256dh, auth = excluded.auth;
end $$;

create or replace function public.desabonner_push(p_endpoint text) returns void
language sql security definer set search_path = public as $$
  delete from abonnements_push where endpoint = p_endpoint and joueur = auth.uid()
$$;

-- alertes à envoyer : un mot détenu qui a bougé de ±10 % en 1 h (une alerte par mot et par joueur toutes les 6 h)
create or replace function public.alertes_a_envoyer() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x), '[]'::json) from (
    select p.joueur, c.titre, c.var1h
    from positions p join cours c on c.titre = p.titre
    where p.quantite > 0 and abs(c.var1h) >= 0.10
      and exists (select 1 from abonnements_push a where a.joueur = p.joueur)
      and not exists (select 1 from notifications n where n.joueur = p.joueur and n.titre = c.titre
                      and n.cree_le > now() - interval '6 hours')
  ) x
$$;
revoke all on function public.alertes_a_envoyer() from public, anon, authenticated;

-- ═════════════ Droits ═════════════
revoke all on function public.pression(text, uuid), public.pointer(), public.regler_auto(text, numeric, numeric),
  public.mes_badges(uuid), public.reagir(bigint, text), public.fil_ordres(integer), public.cle_push(),
  public.abonner_push(text, text, text), public.desabonner_push(text), public.serie(uuid) from public, anon;
grant execute on function public.pointer(), public.regler_auto(text, numeric, numeric), public.mes_badges(uuid),
  public.reagir(bigint, text), public.fil_ordres(integer), public.cle_push(), public.abonner_push(text, text, text),
  public.desabonner_push(text), public.investir(text, numeric), public.retirer(text, numeric) to authenticated;
grant execute on function public.pression(text, uuid), public.bonus_joueurs(numeric), public.echelle_joueurs() to anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.executer_ordres_auto(), public.alertes_a_envoyer(), public.verifier_badges(uuid), public.verifier_tous_badges()
      to service_role;
    grant all on public.cles_push, public.abonnements_push, public.notifications to service_role;
  end if;
end $$;
