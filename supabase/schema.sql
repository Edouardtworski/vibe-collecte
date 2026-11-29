-- STRILLO · bêta familiale · schéma Supabase
-- À coller une seule fois dans Supabase › SQL Editor › New query › Run.
-- Règles appliquées :
--   - 10 000 points de départ par joueur ;
--   - on investit un montant en points sur un titre, au cours du moment ;
--   - prix = cours presse (calculé par la collecte GitHub) × (1 + bonus joueurs),
--     bonus = part des joueurs actifs qui détiennent le titre, plafonnée à +30 % ;
--     seuls comptent les joueurs inscrits depuis plus de 7 jours (période d'essai)
--     et actifs (au moins un ordre dans les 7 derniers jours).

-- ───────────── Tables ─────────────
create table if not exists public.cours (
  titre        text primary key,
  cat          text not null,
  base         numeric not null,          -- cours presse F6, sans bonus joueurs
  var24h       numeric,
  mentions24h  integer,
  maj          timestamptz not null default now()
);

create table if not exists public.joueurs (
  id       uuid primary key references auth.users(id) on delete cascade,
  pseudo   text not null,
  solde    numeric not null default 10000 check (solde >= 0),
  cree_le  timestamptz not null default now()
);

create table if not exists public.positions (
  joueur    uuid not null references public.joueurs(id) on delete cascade,
  titre     text not null references public.cours(titre),
  quantite  numeric not null check (quantite >= 0),
  investi   numeric not null check (investi >= 0),
  primary key (joueur, titre)
);

create table if not exists public.ordres (
  id        bigint generated always as identity primary key,
  joueur    uuid not null references public.joueurs(id) on delete cascade,
  titre     text not null references public.cours(titre),
  sens      text not null check (sens in ('investir', 'retirer')),
  quantite  numeric not null,
  prix      numeric not null,
  montant   numeric not null,
  cree_le   timestamptz not null default now()
);
create index if not exists ordres_joueur_date on public.ordres (joueur, cree_le desc);

-- ───────────── Sécurité : chacun ne voit que ses propres données ─────────────
alter table public.cours     enable row level security;
alter table public.joueurs   enable row level security;
alter table public.positions enable row level security;
alter table public.ordres    enable row level security;

drop policy if exists "cours lisibles" on public.cours;
create policy "cours lisibles" on public.cours for select using (true);
drop policy if exists "mon profil" on public.joueurs;
create policy "mon profil" on public.joueurs for select using (auth.uid() = id);
drop policy if exists "mes positions" on public.positions;
create policy "mes positions" on public.positions for select using (auth.uid() = joueur);
drop policy if exists "mes ordres" on public.ordres;
create policy "mes ordres" on public.ordres for select using (auth.uid() = joueur);
-- Aucune écriture directe : tout passe par les fonctions investir / retirer ci-dessous.

-- ───────────── Création automatique du joueur à l'inscription ─────────────
create or replace function public.nouveau_joueur() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.joueurs (id, pseudo)
  values (new.id, left(coalesce(nullif(trim(new.raw_user_meta_data->>'pseudo'), ''), split_part(new.email, '@', 1)), 24));
  return new;
end $$;
drop trigger if exists a_l_inscription on auth.users;
create trigger a_l_inscription after insert on auth.users
  for each row execute function public.nouveau_joueur();

-- ───────────── Prix d'un titre (cours presse × bonus joueurs) ─────────────
-- « sans » : joueur à exclure des détenteurs. Quand on retire, on vend au prix SANS sa propre présence,
-- pour qu'on ne puisse pas gonfler un cours en achetant puis revendre aussitôt avec son propre bonus.
create or replace function public.prix(t text, sans uuid default null) returns numeric
language sql stable security definer set search_path = public as $$
  with eligibles as (
    select j.id from joueurs j
    where j.cree_le < now() - interval '7 days'
      and exists (select 1 from ordres o where o.joueur = j.id and o.cree_le > now() - interval '7 days')
  ),
  a as (select count(*)::numeric n from eligibles),
  d as (select count(*)::numeric n from positions p join eligibles e on e.id = p.joueur
        where p.titre = t and p.quantite > 0 and p.joueur is distinct from sans)
  select round(c.base * (1 + case when a.n = 0 then 0 else least(0.3, d.n / a.n) end), 1)
  from cours c, a, d where c.titre = t
$$;

-- ───────────── Vues publiques : la cote et la ligue ─────────────
create or replace view public.cotes as
  select titre, cat, base, prix(titre) as prix, var24h, mentions24h, maj from public.cours;

create or replace view public.classement as
  select j.pseudo,
         round(j.solde + coalesce(sum(p.quantite * prix(p.titre, j.id)), 0)) as total,
         j.cree_le
  from public.joueurs j left join public.positions p on p.joueur = j.id and p.quantite > 0
  group by j.id;

-- ───────────── Mon portefeuille ─────────────
create or replace function public.mon_portefeuille() returns table (titre text, investi numeric, valeur numeric, prix numeric)
language sql stable security definer set search_path = public as $$
  -- valorisé au prix auquel on pourrait retirer (sans son propre bonus)
  select p.titre, round(p.investi), round(p.quantite * prix(p.titre, auth.uid())), prix(p.titre, auth.uid())
  from positions p where p.joueur = auth.uid() and p.quantite > 0
  order by 3 desc
$$;

-- ───────────── Investir un montant sur un titre ─────────────
create or replace function public.investir(t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); px numeric; s numeric; q numeric;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  px := prix(t);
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
  return json_build_object('prix', px, 'montant', montant);
end $$;

-- ───────────── Retirer (tout, ou un montant) d'un titre ─────────────
create or replace function public.retirer(t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); px numeric; pos record; valeur numeric; part numeric; q numeric; recu numeric;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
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
  return json_build_object('prix', px, 'montant', recu);
end $$;

-- ───────────── Droits ─────────────
revoke all on function public.investir(text, numeric), public.retirer(text, numeric), public.mon_portefeuille() from public, anon;
grant execute on function public.investir(text, numeric), public.retirer(text, numeric), public.mon_portefeuille() to authenticated;
grant select on public.cotes to anon, authenticated;
revoke all on public.classement from anon;
grant select on public.classement to authenticated;
-- Lecture des tables (filtrée par les règles de sécurité ci-dessus), même si l'accès automatique est désactivé
grant usage on schema public to anon, authenticated;
grant select on public.cours to anon, authenticated;
grant select on public.joueurs, public.positions, public.ordres to authenticated;
