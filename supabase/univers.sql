-- STRILLO · univers réel : toute l'actualité est cotable.
-- Les titres de presse des 30 derniers jours sont dans Supabase ; un joueur tape un nom,
-- et s'il est hors liste noire, il est coté (au plancher de 100 s'il n'est pas encore dans la presse),
-- il est coté sur-le-champ, avec son historique (formule F6).
-- À coller une fois dans SQL Editor › Run (après schema.sql).

create extension if not exists pg_trgm with schema extensions;
create extension if not exists unaccent with schema extensions;

-- La cote ne vient plus de la page publique (38 titres d'essai) : on arrête cette tâche.
do $$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    execute 'select cron.unschedule(jobid) from cron.job where jobname = ''strillo-cours''';
  end if;
end $$;
drop function if exists public.maj_cours();

-- ───────────── Presse ─────────────
create table if not exists public.presse_lots (
  lot     timestamptz primary key,          -- un quart d'heure de presse
  volume  integer not null                  -- nombre de titres d'articles dans ce quart d'heure
);
create table if not exists public.presse (
  id     bigint generated always as identity primary key,
  lot    timestamptz not null,
  texte  text not null                      -- titre normalisé : « macron recoit zelensky »
);
create index if not exists presse_par_lot on public.presse (lot);
create index if not exists presse_recherche on public.presse using gin (texte extensions.gin_trgm_ops);

-- ───────────── Titres cotés ─────────────
create table if not exists public.titres (
  titre            text primary key,        -- « $MACRON »
  expressions      text[] not null,         -- formes cherchées, normalisées : {" macron "}
  cat              text not null default 'actu',
  cree_le          timestamptz not null default now(),
  cree_par         uuid references public.joueurs(id) on delete set null,
  m                double precision not null default 0,   -- mémoire des mentions (demi-vie 2,5 j)
  v                double precision not null default 0,   -- mémoire du volume total
  plancher         double precision not null default 100,
  dernier_mention  timestamptz,
  dernier_lot      timestamptz,
  prix             double precision
);
create table if not exists public.historique (
  titre  text not null references public.titres(titre) on delete cascade,
  heure  timestamptz not null,
  prix   numeric not null,
  primary key (titre, heure)
);
create table if not exists public.liste_noire (
  expression  text primary key,             -- normalisée, mots entiers
  motif       text
);

alter table public.presse      enable row level security;
alter table public.presse_lots enable row level security;
alter table public.titres      enable row level security;
alter table public.historique  enable row level security;
alter table public.liste_noire enable row level security;
drop policy if exists "titres lisibles" on public.titres;
create policy "titres lisibles" on public.titres for select using (true);
drop policy if exists "historique lisible" on public.historique;
create policy "historique lisible" on public.historique for select using (true);
grant select (titre, cat, cree_le) on public.titres to anon, authenticated;
grant select on public.historique to anon, authenticated;
revoke all on public.presse, public.presse_lots, public.liste_noire from anon, authenticated;

-- ───────────── Normalisation (identique à scripts/presse.py) ─────────────
create or replace function public.normaliser(x text) returns text
language sql stable set search_path = public, extensions as $$
  select ' ' || trim(regexp_replace(
           extensions.unaccent(lower(replace(replace(replace(coalesce(x, ''), 'œ', 'oe'), 'Œ', 'oe'), 'æ', 'ae'))),
           '[^a-z0-9]+', ' ', 'g')) || ' '
$$;

-- ───────────── Avancer un titre jusqu'au dernier lot (formule F6) ─────────────
-- Reprend là où le titre s'était arrêté ; un titre neuf repart des 30 jours disponibles.
create or replace function public.avancer_titre(t text) returns numeric
language plpgsql security definer set search_path = public, extensions as $$
declare
  st titres%rowtype;
  pats text[];
  r record;
  d double precision := power(0.5, 1.0 / (2.5 * 96));       -- mémoire : moitié tous les 2,5 jours
  u double precision := power(0.99, 1.0 / 96);              -- usure du plancher : 1 % par jour
  px double precision;
  h timestamptz; h_cour timestamptz := null; px_cour double precision;
  depart timestamptz;
begin
  select * into st from titres where titre = t for update;
  if not found then raise exception 'Titre inconnu : %', t; end if;
  pats := array(select '%' || e || '%' from unnest(st.expressions) e);
  depart := coalesce(st.dernier_lot, '-infinity'::timestamptz);
  px := st.prix;

  for r in
    select l.lot, l.volume, coalesce(c.n, 0) as n
    from presse_lots l
    left join (select p.lot, count(*) as n from presse p
               where p.lot > depart and p.texte like any (pats) group by p.lot) c on c.lot = l.lot
    where l.lot > depart and l.volume > 0
    order by l.lot
  loop
    st.m := st.m * d + r.n;
    st.v := st.v * d + r.volume;
    if r.n > 0 then
      st.dernier_mention := r.lot; st.plancher := 100;
    elsif coalesce(r.lot - st.dernier_mention, r.lot - st.cree_le) > interval '72 hours' then
      -- 72 h sans mention (ou, pour un mot jamais cité, 72 h après sa création) : le plancher s'use
      st.plancher := greatest(50, st.plancher * u);
    end if;
    px := greatest(st.plancher, case when st.v > 0 then 1000000 * st.m / st.v else 0 end);
    h := date_trunc('hour', r.lot);
    if h_cour is not null and h <> h_cour then
      insert into historique values (t, h_cour, round(px_cour::numeric, 1))
        on conflict (titre, heure) do update set prix = excluded.prix;
    end if;
    h_cour := h; px_cour := px;
    st.dernier_lot := r.lot;
  end loop;
  if h_cour is not null then
    insert into historique values (t, h_cour, round(px_cour::numeric, 1))
      on conflict (titre, heure) do update set prix = excluded.prix;
  end if;

  update titres set m = st.m, v = st.v, plancher = st.plancher, dernier_mention = st.dernier_mention,
                    dernier_lot = st.dernier_lot, prix = px
    where titre = t;

  if px is not null then
    insert into cours (titre, cat, base, var24h, mentions24h, maj, var1h)
    select t, st.cat, round(px::numeric, 1),
           (select round((px / nullif(hh.prix, 0) - 1)::numeric, 4) from historique hh
             where hh.titre = t and hh.heure <= date_trunc('hour', st.dernier_lot) - interval '24 hours'
             order by hh.heure desc limit 1),
           (select count(*) from presse p where p.lot > st.dernier_lot - interval '24 hours' and p.texte like any (pats)),
           st.dernier_lot,
           (select round((px / nullif(hh.prix, 0) - 1)::numeric, 4) from historique hh
             where hh.titre = t and hh.heure <= date_trunc('hour', st.dernier_lot) - interval '1 hour'
             order by hh.heure desc limit 1)
    on conflict (titre) do update
      set cat = excluded.cat, base = excluded.base, var24h = excluded.var24h,
          mentions24h = excluded.mentions24h, maj = excluded.maj, var1h = excluded.var1h;
  end if;
  return round(px::numeric, 1);
end $$;

create or replace function public.avancer_plusieurs(ts text[]) returns integer
language sql security definer set search_path = public as $$
  select count(avancer_titre(t))::integer from unnest(ts) t
$$;

create or replace function public.avancer_tous() returns integer
language sql security definer set search_path = public as $$
  select count(avancer_titre(titre))::integer from titres
$$;

-- ───────────── Créer un titre (administration, pré-remplissage) ─────────────
create or replace function public.creer_titre(titre text, expressions text[], cat text default 'actu')
returns numeric language plpgsql security definer set search_path = public, extensions as $$
#variable_conflict use_column
declare ex text[] := array(select normaliser(e) from unnest(expressions) e);
begin
  insert into titres (titre, expressions, cat) values (creer_titre.titre, ex, coalesce(creer_titre.cat, 'actu'))
    on conflict (titre) do update set expressions = excluded.expressions, cat = excluded.cat,
      m = 0, v = 0, plancher = 100, dernier_mention = null, dernier_lot = null, prix = null;
  delete from historique h where h.titre = creer_titre.titre;
  return avancer_titre(creer_titre.titre);
end $$;

-- ───────────── Coter un nom tapé par un joueur ─────────────
create or replace function public.coter(x text) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare
  uid uuid := auth.uid();
  e text := normaliser(x);
  existant text;
  n integer;
  nom text;
begin
  if uid is null then raise exception 'Connecte-toi pour coter un titre'; end if;
  if length(trim(e)) < 2 then raise exception 'Tape au moins 2 lettres'; end if;
  if length(e) > 42 then raise exception 'Trop long : 40 caractères maximum'; end if;

  select titre into existant from titres where e = any (expressions) limit 1;
  if existant is not null then return json_build_object('titre', existant, 'nouveau', false); end if;

  if exists (select 1 from liste_noire b where e like '%' || b.expression || '%' or b.expression like '%' || e || '%') then
    raise exception 'Ce sujet ne peut pas être coté (règles STRILLO : pas de victimes, de drames ni de personnes privées).';
  end if;

  -- pas de minimum : un mot absent de la presse part au plancher (100) et montera s'il sort dans l'actu
  select count(*) into n from presse where texte like '%' || e || '%';

  if (select count(*) from titres where cree_par = uid and cree_le > now() - interval '1 day') >= 20 then
    raise exception 'Maximum 20 nouveaux titres par jour et par joueur.';
  end if;

  nom := '$' || upper(left(regexp_replace(trim(x), '\s+', ' ', 'g'), 30));
  if exists (select 1 from titres where titre = nom) then
    raise exception 'Un titre % existe déjà sous une autre forme.', nom;
  end if;
  insert into titres (titre, expressions, cree_par) values (nom, array[e], uid);
  perform avancer_titre(nom);
  return json_build_object('titre', nom, 'nouveau', true, 'articles', n);
end $$;

-- ───────────── Ménage : on garde 30 jours (+1 de marge) ─────────────
create or replace function public.nettoyer_presse() returns void
language sql security definer set search_path = public as $$
  delete from presse where lot < now() - interval '31 days';
  delete from presse_lots where lot < now() - interval '31 days';
  delete from historique where heure < now() - interval '31 days';
$$;

-- ───────────── Droits ─────────────
revoke all on function public.avancer_titre(text), public.avancer_plusieurs(text[]), public.avancer_tous(), public.creer_titre(text, text[], text),
  public.nettoyer_presse() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.avancer_titre(text), public.avancer_plusieurs(text[]), public.avancer_tous(), public.creer_titre(text, text[], text),
      public.nettoyer_presse() to service_role;
    grant all on public.presse, public.presse_lots, public.titres, public.historique, public.liste_noire to service_role;
  end if;
end $$;
revoke all on function public.coter(text) from public, anon;
grant execute on function public.coter(text) to authenticated;

-- ───────────── Liste noire de départ (à compléter) ─────────────
insert into liste_noire (expression, motif) values
  (' pelicot ', 'victime'), (' gisele pelicot ', 'victime'), (' jordan daval ', 'drame'),
  (' alexia daval ', 'victime'), (' lola ', 'victime (prénom trop générique sinon)'),
  (' philippine ', 'victime'), (' attentat ', 'drame'), (' viol ', 'drame'), (' meurtre ', 'drame'),
  (' assassinat ', 'drame'), (' feminicide ', 'drame'), (' pedocriminel ', 'drame'), (' suicide ', 'drame'),
  (' noyade ', 'drame'), (' incendie mortel ', 'drame'), (' fusillade ', 'drame'), (' victime ', 'drame'),
  (' victimes ', 'drame'), (' mort ', 'drame'), (' morts ', 'drame'), (' deces ', 'drame'),
  (' enfant tue ', 'drame'), (' agression ', 'drame'), (' terroriste ', 'drame')
on conflict do nothing;

-- ───────────── Fiche titre : jauges détenteurs / joueurs ─────────────
create or replace function public.infos_titre(t text) returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'detenteurs', (select count(*) from positions where titre = t and quantite > 0),
    'joueurs', (select count(*) from joueurs),
    'premier', (select j.pseudo from titres ti join joueurs j on j.id = ti.cree_par where ti.titre = t)
  )
$$;
grant execute on function public.infos_titre(text) to anon, authenticated;

-- ───────────── « Pourquoi ça bouge » : les articles d'origine, cliquables ─────────────
-- On garde le titre, le média et le lien 7 jours (au-delà, seul le texte normalisé reste, pour les cours).
alter table public.presse add column if not exists titre text, add column if not exists source text, add column if not exists url text;

create or replace function public.pourquoi(t text) returns table (titre text, source text, url text, lot timestamptz)
language sql stable security definer set search_path = public as $$
  select d.titre, d.source, d.url, d.lot from (
    select distinct on (p.titre) p.titre, p.source, p.url, p.lot
    from presse p, titres ti
    where ti.titre = t and p.titre is not null and p.lot > now() - interval '3 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by p.titre, p.lot desc
  ) d order by d.lot desc limit 5
$$;
grant execute on function public.pourquoi(text) to anon, authenticated;

create or replace function public.nettoyer_presse() returns void
language sql security definer set search_path = public as $$
  delete from presse where lot < now() - interval '31 days';
  delete from presse_lots where lot < now() - interval '31 days';
  delete from historique where heure < now() - interval '31 days';
  update presse set titre = null, source = null, url = null where lot < now() - interval '7 days' and titre is not null;
$$;

-- ───────────── Bandeau défilant : les titres qui bougent le plus, avec l'article qui les fait bouger ─────────────
create or replace function public.bandeau() returns table (titre text, var24h numeric, article text, source text, url text)
language sql stable security definer set search_path = public as $$
  with m as (
    select c.titre, c.var24h from cours c join titres t on t.titre = c.titre
    where c.var24h is not null and coalesce(c.mentions24h, 0) >= 3
    order by abs(c.var24h) desc limit 12
  )
  select m.titre, m.var24h, a.titre, a.source, a.url
  from m cross join lateral (
    select p.titre, p.source, p.url from presse p, titres ti
    where ti.titre = m.titre and p.titre is not null and p.lot > now() - interval '2 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by p.lot desc limit 1
  ) a
  order by abs(m.var24h) desc
$$;
grant execute on function public.bandeau() to anon, authenticated;


-- ───────────── Variation sur 1 heure (onglet « 1 h » du Marché) ─────────────
alter table public.cours add column if not exists var1h numeric;
create or replace view public.cotes as
  select titre, cat, base, prix(titre) as prix, var24h, mentions24h, maj, var1h from public.cours;
grant select on public.cotes to anon, authenticated;
