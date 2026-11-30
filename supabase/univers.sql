-- STRILLO · univers réel : toute l'actualité est cotable.
-- Les titres de presse des 30 derniers jours sont dans Supabase ; un joueur tape un nom,
-- et s'il est hors liste noire, il est coté (au plancher de 100 s'il n'est pas encore dans la presse),
-- il est coté sur-le-champ, avec son historique (formule F6).
-- À coller une fois dans SQL Editor › Run (après schema.sql).
-- Si on le rejoue : rejouer ensuite vivant.sql puis correctifs.sql, qui remplacent certaines fonctions (coter, bandeau, prix…).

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
-- Courbes en format compact : une ligne par titre et par mois, les prix rangés à la suite.
--   v[i] = prix × 10 (entier) au point « début du mois (UTC) + (i-1) × pas heures » ; null = pas de point.
--   pas = 1 (un point par heure : les ~2 derniers mois), 24 (un par jour), 168 (un par semaine : mots endormis).
create table if not exists public.courbes (
  titre  text not null references public.titres(titre) on delete cascade,
  mois   date not null,
  pas    smallint not null default 1,
  v      integer[] not null,
  primary key (titre, mois)
) with (toast_tuple_target = 128);           -- compresse dès qu'une ligne dépasse 128 octets
alter table public.courbes alter column v set storage main;   -- compressé, mais gardé dans la ligne
create table if not exists public.liste_noire (
  expression  text primary key,             -- normalisée, mots entiers
  motif       text
);

alter table public.presse      enable row level security;
alter table public.presse_lots enable row level security;
alter table public.titres      enable row level security;
alter table public.courbes     enable row level security;
alter table public.liste_noire enable row level security;
drop policy if exists "titres lisibles" on public.titres;
create policy "titres lisibles" on public.titres for select using (true);
drop policy if exists "courbes lisibles" on public.courbes;
create policy "courbes lisibles" on public.courbes for select using (true);
grant select (titre, cat, cree_le) on public.titres to anon, authenticated;
grant select on public.courbes to anon, authenticated;
revoke all on public.presse, public.presse_lots, public.liste_noire from anon, authenticated;

-- ───────────── Courbes : outils ─────────────
create or replace function public.debut_mois(m date) returns timestamptz
language sql immutable as $$ select m::timestamp at time zone 'UTC' $$;

-- fusionne deux séries : les points de b remplacent ceux de a
create or replace function public.fusion(a integer[], b integer[]) returns integer[]
language sql immutable as $$
  select coalesce(array_agg(coalesce(b[i], a[i]) order by i), '{}')
  from generate_series(1, greatest(coalesce(array_length(a, 1), 0), coalesce(array_length(b, 1), 0))) i
$$;

-- prix du dernier point enregistré à l'heure h ou avant (cherche dans le mois de h et le précédent)
create or replace function public.prix_a(t text, h timestamptz) returns numeric
language plpgsql stable set search_path = public as $$
declare r record; i int;
begin
  for r in select c.mois, c.pas, c.v from courbes c
           where c.titre = t and c.mois <= (h at time zone 'UTC')::date order by c.mois desc limit 2 loop
    i := least(coalesce(array_length(r.v, 1), 0),
               floor(extract(epoch from h - debut_mois(r.mois)) / 3600 / r.pas)::int + 1);
    while i >= 1 loop
      if r.v[i] is not null then return r.v[i] / 10.0; end if;
      i := i - 1;
    end loop;
  end loop;
  return null;
end $$;

-- lecture d'une courbe (fiche titre, portefeuille) et des mini-courbes (listes)
create or replace function public.courbe(t text, depuis timestamptz default now() - interval '31 days')
returns table (heure timestamptz, prix numeric)
language sql stable security definer set search_path = public as $$
  select x.h, x.p / 10.0 from (
    select debut_mois(c.mois) + ((u.i - 1) * c.pas) * interval '1 hour' as h, u.p
    from courbes c, unnest(c.v) with ordinality u(p, i)
    where c.titre = t and c.mois >= (date_trunc('month', depuis at time zone 'UTC'))::date and u.p is not null
  ) x where x.h >= depuis order by x.h
$$;
create or replace function public.courbes_mini(ts text[], depuis timestamptz)
returns table (titre text, heure timestamptz, prix numeric)
language sql stable security definer set search_path = public as $$
  select x.titre, x.h, x.p / 10.0 from (
    select c.titre, debut_mois(c.mois) + ((u.i - 1) * c.pas) * interval '1 hour' as h, u.p
    from courbes c, unnest(c.v) with ordinality u(p, i)
    where c.titre = any (ts) and c.mois >= (date_trunc('month', depuis at time zone 'UTC'))::date and u.p is not null
  ) x where x.h >= depuis order by x.titre, x.h
$$;
grant execute on function public.courbe(text, timestamptz), public.courbes_mini(text[], timestamptz) to anon, authenticated;
-- mêmes lectures en un seul bloc JSON : l'API de Supabase coupe les réponses à 1 000 lignes
create or replace function public.courbe_json(t text, depuis timestamptz default now() - interval '31 days') returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_array(extract(epoch from c.heure)::bigint, c.prix) order by c.heure), '[]'::json)
  from courbe(t, depuis) c
$$;
create or replace function public.courbes_mini_json(ts text[], depuis timestamptz) returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_object_agg(x.titre, x.p), '{}'::json) from (
    select c.titre, json_agg(c.prix order by c.heure) as p from courbes_mini(ts, depuis) c group by c.titre
  ) x
$$;
grant execute on function public.courbe_json(text, timestamptz), public.courbes_mini_json(text[], timestamptz) to anon, authenticated;

-- Ménage des courbes :
--   · les mois entièrement plus vieux que 31 jours passent à un point par jour (le dernier prix de la journée) ;
--   · ceux d'un mot endormi (aucune mention depuis 90 jours, personne ne le détient) à un point par semaine ;
--   · au-delà d'un an, effacés.
create or replace function public.compacter_courbes() returns integer
language plpgsql security definer set search_path = public as $$
declare
  limite date := (date_trunc('month', (now() - interval '31 days') at time zone 'UTC'))::date;
  r record; nv integer[]; n int := 0;
begin
  delete from courbes where mois < (date_trunc('month', (now() - interval '1 year') at time zone 'UTC'))::date;
  for r in
    select c.titre, c.mois, c.pas, c.v, x.cible from courbes c join titres t on t.titre = c.titre
    cross join lateral (select case when coalesce(t.dernier_mention, t.cree_le) < now() - interval '90 days'
                                     and not exists (select 1 from positions p where p.titre = c.titre and p.quantite > 0)
                                    then 168 else 24 end as cible) x
    where c.mois < limite and c.pas < x.cible
  loop
    select coalesce(array_agg(g.p order by g.k), '{}') into nv from (
      select ((u.i - 1) * r.pas) / r.cible as k, (array_agg(u.p order by u.i desc) filter (where u.p is not null))[1] as p
      from unnest(r.v) with ordinality u(p, i) group by 1
    ) g;
    update courbes set pas = r.cible, v = nv where titre = r.titre and mois = r.mois;
    n := n + 1;
  end loop;
  return n;
end $$;

-- ───────────── Rattrapage d'un an (scripts/rattrapage.py) ─────────────
-- Les points rejoués depuis l'archive complètent les courbes ; les points déjà là gardent la priorité.
alter table public.titres add column if not exists rattrape boolean not null default false;
create or replace function public.completer_courbes(t text, lignes jsonb) returns integer
language plpgsql security definer set search_path = public as $$
declare l jsonb; n int := 0; vals integer[];
begin
  for l in select * from jsonb_array_elements(lignes) loop
    vals := array(select x::int from jsonb_array_elements_text(l->'v') with ordinality e(x, i) order by i);
    insert into courbes (titre, mois, pas, v) values (t, (l->>'mois')::date, 1, vals)
      on conflict (titre, mois) do update set v = fusion(excluded.v, courbes.v) where courbes.pas = 1;
    n := n + 1;
  end loop;
  update titres set rattrape = true where titre = t;
  return n;
end $$;
revoke all on function public.completer_courbes(text, jsonb) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.completer_courbes(text, jsonb), public.compacter_courbes() to service_role;
  end if;
end $$;

-- ───────────── Catégorie automatique des mots cherchés par les joueurs ─────────────
-- Trois indices, sur les articles qui citent le mot (30 derniers jours, 500 au plus) :
--   · la rubrique dans l'adresse de l'article (…/sport/…, lequipe.fr…)  : 2 points
--   · chaque mot déjà classé cité dans le même titre                     : 1 point par catégorie
--   · les mots typiques du titre (match, film, ministre…)                : 1 point par catégorie
-- Le mot contient une rubrique (rugby, rugby france, cinéma…) : 50 points.
-- Gagnant si au moins 3 points et 35 % du total, sinon « actu » (affiché « Autres »).
create table if not exists public.rubriques (mot text primary key, cat text not null);
create table if not exists public.lexique   (mot text primary key, cat text not null);
alter table public.rubriques enable row level security;
alter table public.lexique   enable row level security;
insert into public.rubriques (mot, cat) values
  ('01net', 'tech'),
  ('afrique', 'monde'),
  ('agriculture', 'entreprises'),
  ('allocine', 'culture'),
  ('amerique', 'monde'),
  ('ameriques', 'monde'),
  ('argent', 'entreprises'),
  ('arts', 'culture'),
  ('arts-stars', 'culture'),
  ('asie', 'monde'),
  ('assemblee', 'politique'),
  ('athletisme', 'sport'),
  ('auto', 'entreprises'),
  ('automobile', 'entreprises'),
  ('basket', 'sport'),
  ('basketball', 'sport'),
  ('bourse', 'entreprises'),
  ('boursorama', 'entreprises'),
  ('boxe', 'sport'),
  ('business', 'entreprises'),
  ('celebrites', 'culture'),
  ('cinema', 'culture'),
  ('climat', 'société'),
  ('closermag', 'culture'),
  ('conso', 'entreprises'),
  ('consommation', 'entreprises'),
  ('culture', 'culture'),
  ('cyclisme', 'sport'),
  ('digital', 'tech'),
  ('eco', 'entreprises'),
  ('economie', 'entreprises'),
  ('economy', 'entreprises'),
  ('education', 'société'),
  ('election', 'politique'),
  ('elections', 'politique'),
  ('emploi', 'entreprises'),
  ('energie', 'entreprises'),
  ('entreprise', 'entreprises'),
  ('entreprises', 'entreprises'),
  ('environnement', 'société'),
  ('espace', 'tech'),
  ('etats-unis', 'monde'),
  ('europe', 'monde'),
  ('eurosport', 'sport'),
  ('expositions', 'culture'),
  ('f1', 'sport'),
  ('fait-divers', 'société'),
  ('faits-divers', 'société'),
  ('faits_divers', 'société'),
  ('famille', 'société'),
  ('finance', 'entreprises'),
  ('finances', 'entreprises'),
  ('foot', 'sport'),
  ('football', 'sport'),
  ('footmercato', 'sport'),
  ('formule-1', 'sport'),
  ('france-societe', 'société'),
  ('frandroid', 'tech'),
  ('gala', 'culture'),
  ('geopolitique', 'monde'),
  ('golf', 'sport'),
  ('gouvernement', 'politique'),
  ('handball', 'sport'),
  ('high-tech', 'tech'),
  ('immobilier', 'entreprises'),
  ('industrie', 'entreprises'),
  ('informatique', 'tech'),
  ('innovation', 'tech'),
  ('international', 'monde'),
  ('jeux-video', 'tech'),
  ('jo', 'sport'),
  ('justice', 'société'),
  ('latribune', 'entreprises'),
  ('legislatives', 'politique'),
  ('lequipe', 'sport'),
  ('lesechos', 'entreprises'),
  ('lesnumeriques', 'tech'),
  ('ligue-1', 'sport'),
  ('litterature', 'culture'),
  ('livres', 'culture'),
  ('loisirs', 'culture'),
  ('marches', 'entreprises'),
  ('maxifoot', 'sport'),
  ('medias', 'culture'),
  ('meteo', 'société'),
  ('mma', 'sport'),
  ('monde', 'monde'),
  ('moyen-orient', 'monde'),
  ('municipales', 'politique'),
  ('musique', 'culture'),
  ('natation', 'sport'),
  ('numerama', 'tech'),
  ('numerique', 'tech'),
  ('omnisport', 'sport'),
  ('parlement', 'politique'),
  ('patrimoine', 'culture'),
  ('people', 'culture'),
  ('pixels', 'tech'),
  ('planete', 'monde'),
  ('police', 'société'),
  ('politics', 'politique'),
  ('politique', 'politique'),
  ('politiques', 'politique'),
  ('premiere', 'culture'),
  ('presidentielle', 'politique'),
  ('presidentielle-2027', 'politique'),
  ('proche-orient', 'monde'),
  ('religion', 'société'),
  ('rmcsport', 'sport'),
  ('rugby', 'sport'),
  ('russie', 'monde'),
  ('sante', 'société'),
  ('science', 'tech'),
  ('sciences', 'tech'),
  ('senat', 'politique'),
  ('series', 'culture'),
  ('ski', 'sport'),
  ('social', 'société'),
  ('societe', 'société'),
  ('sofoot', 'sport'),
  ('spectacles', 'culture'),
  ('sport', 'sport'),
  ('sports', 'sport'),
  ('stars', 'culture'),
  ('tech', 'tech'),
  ('technologie', 'tech'),
  ('technologies', 'tech'),
  ('technos', 'tech'),
  ('telerama', 'culture'),
  ('television', 'culture'),
  ('tennis', 'sport'),
  ('theatre', 'culture'),
  ('tradingsat', 'entreprises'),
  ('tv', 'culture'),
  ('ukraine', 'monde'),
  ('usa', 'monde'),
  ('vie-quotidienne', 'société'),
  ('voici', 'culture'),
  ('world', 'monde'),
  ('zdnet', 'tech')
on conflict (mot) do update set cat = excluded.cat;
insert into public.lexique (mot, cat) values
  (' 14 ', 'sport'),
  (' accident ', 'société'),
  (' acteur ', 'culture'),
  (' action ', 'entreprises'),
  (' actions ', 'entreprises'),
  (' actrice ', 'culture'),
  (' album ', 'culture'),
  (' ambassade ', 'monde'),
  (' android ', 'tech'),
  (' application ', 'tech'),
  (' armee ', 'monde'),
  (' artiste ', 'culture'),
  (' assemblee ', 'politique'),
  (' auteur ', 'culture'),
  (' bourse ', 'entreprises'),
  (' budget ', 'politique'),
  (' but ', 'sport'),
  (' buts ', 'sport'),
  (' campagne ', 'politique'),
  (' candidat ', 'politique'),
  (' censure ', 'politique'),
  (' cesar ', 'culture'),
  (' championnat ', 'sport'),
  (' chanson ', 'culture'),
  (' chanteur ', 'culture'),
  (' chanteuse ', 'culture'),
  (' cinema ', 'culture'),
  (' concert ', 'culture'),
  (' conflit ', 'monde'),
  (' coupe ', 'sport'),
  (' course ', 'sport'),
  (' croissance ', 'entreprises'),
  (' cyberattaque ', 'tech'),
  (' defaite ', 'sport'),
  (' demi-finale ', 'sport'),
  (' depute ', 'politique'),
  (' deputes ', 'politique'),
  (' diplomatie ', 'monde'),
  (' ecole ', 'société'),
  (' ecrivain ', 'culture'),
  (' election ', 'politique'),
  (' elections ', 'politique'),
  (' elysee ', 'politique'),
  (' emplois ', 'entreprises'),
  (' enfants ', 'société'),
  (' enseignants ', 'société'),
  (' entraineur ', 'sport'),
  (' entreprise ', 'entreprises'),
  (' equipe ', 'sport'),
  (' etape ', 'sport'),
  (' exposition ', 'culture'),
  (' famille ', 'société'),
  (' festival ', 'culture'),
  (' film ', 'culture'),
  (' films ', 'culture'),
  (' finale ', 'sport'),
  (' frappes ', 'monde'),
  (' frontiere ', 'monde'),
  (' fusee ', 'tech'),
  (' gendarmerie ', 'société'),
  (' goncourt ', 'culture'),
  (' gouvernement ', 'politique'),
  (' greve ', 'société'),
  (' guerre ', 'monde'),
  (' hopital ', 'société'),
  (' ia ', 'tech'),
  (' inflation ', 'entreprises'),
  (' international ', 'monde'),
  (' investissement ', 'entreprises'),
  (' iphone ', 'tech'),
  (' jo ', 'sport'),
  (' joueur ', 'sport'),
  (' joueuse ', 'sport'),
  (' justice ', 'société'),
  (' ligue ', 'sport'),
  (' livre ', 'culture'),
  (' logement ', 'société'),
  (' logiciel ', 'tech'),
  (' maillot ', 'sport'),
  (' manifestation ', 'société'),
  (' match ', 'sport'),
  (' matchs ', 'sport'),
  (' medaille ', 'sport'),
  (' mercato ', 'sport'),
  (' milliards ', 'entreprises'),
  (' ministre ', 'politique'),
  (' motion ', 'politique'),
  (' municipales ', 'politique'),
  (' musee ', 'culture'),
  (' negociations ', 'monde'),
  (' nul ', 'sport'),
  (' numerique ', 'tech'),
  (' oeuvre ', 'culture'),
  (' olympique ', 'sport'),
  (' onu ', 'monde'),
  (' oscar ', 'culture'),
  (' otan ', 'monde'),
  (' parti ', 'politique'),
  (' peintre ', 'culture'),
  (' pilote ', 'sport'),
  (' podium ', 'sport'),
  (' poesie ', 'culture'),
  (' poete ', 'culture'),
  (' police ', 'société'),
  (' proces ', 'société'),
  (' puce ', 'tech'),
  (' quinze ', 'sport'),
  (' rachat ', 'entreprises'),
  (' realisateur ', 'culture'),
  (' resultats ', 'entreprises'),
  (' robot ', 'tech'),
  (' roman ', 'culture'),
  (' salaries ', 'entreprises'),
  (' sante ', 'société'),
  (' satellite ', 'tech'),
  (' score ', 'sport'),
  (' selection ', 'sport'),
  (' senat ', 'politique'),
  (' senateur ', 'politique'),
  (' serie ', 'culture'),
  (' smartphone ', 'tech'),
  (' sommet ', 'monde'),
  (' spatial ', 'tech'),
  (' spectacle ', 'culture'),
  (' stade ', 'sport'),
  (' startup ', 'tech'),
  (' theatre ', 'culture'),
  (' top ', 'sport'),
  (' tournoi ', 'sport'),
  (' transfert ', 'sport'),
  (' tribunal ', 'société'),
  (' usine ', 'entreprises'),
  (' victoire ', 'sport'),
  (' vote ', 'politique'),
  (' xv ', 'sport')
on conflict (mot) do update set cat = excluded.cat;

create or replace function public.deviner_cat(t text) returns text
language plpgsql stable security definer set search_path = public as $$
declare
  ex text[]; pats text[]; gagnant text; pts int; total int; bonus text;
begin
  select expressions into ex from titres where titre = t;
  if ex is null then return 'actu'; end if;
  pats := array(select '%' || e || '%' from unnest(ex) e);
  select r.cat into bonus from rubriques r
    where r.mot = any (array(select w from unnest(ex) e, regexp_split_to_table(trim(e), ' ') w)) limit 1;
  with art as (
    select row_number() over () as id, p.texte, p.url from (
      select texte, url from presse where texte like any (pats) order by lot desc limit 500) p
  ), votes as (
    select r.cat, 2 as pts from art a cross join lateral (
      select rb.cat from regexp_split_to_table(
               lower(regexp_replace(coalesce(a.url, ''), '^https?://([^/?#]+)([^?#]*).*$', '\1/\2')), '[/.]')
             with ordinality s(tok, i)
      join rubriques rb on rb.mot = s.tok order by s.i limit 1) r
    union all
    select x.cat, 1 from (
      select distinct a.id, d.cat from art a join titres d
        on d.titre <> t and d.cat <> 'actu'
       and exists (select 1 from unnest(d.expressions) e where a.texte like '%' || e || '%')
      union
      select distinct a.id, l.cat from art a join lexique l on a.texte like '%' || l.mot || '%'
    ) x
    union all
    select bonus, 50 where bonus is not null
  )
  select v.cat, sum(v.pts), sum(sum(v.pts)) over () into gagnant, pts, total
  from votes v group by v.cat order by 2 desc limit 1;
  if gagnant is null or pts < 3 or pts < 0.35 * total then return 'actu'; end if;
  return gagnant;
end $$;

-- nouvelle tentative pour les mots restés « Autres » (créés depuis moins de 14 jours, 20 par passage)
create or replace function public.classer_autres() returns integer
language plpgsql security definer set search_path = public as $$
declare r record; c text; n int := 0;
begin
  for r in select titre from titres where cat = 'actu' and cree_le > now() - interval '14 days'
           order by cree_le desc limit 20 loop
    c := deviner_cat(r.titre);
    if c <> 'actu' then
      update titres set cat = c where titre = r.titre;
      update cours  set cat = c where titre = r.titre;
      n := n + 1;
    end if;
  end loop;
  return n;
end $$;
revoke all on function public.deviner_cat(text), public.classer_autres() from public, anon, authenticated;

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
  buf integer[]; buf_mois date := null; m_h date;          -- points horaires en attente d'écriture
begin
  select * into st from titres where titre = t for update;
  if not found then raise exception 'Titre inconnu : %', t; end if;
  pats := array(select '%' || e || '%' from unnest(st.expressions) e);
  depart := coalesce(st.dernier_lot, '-infinity'::timestamptz);
  px := st.prix;

  for r in
    select l.lot, l.volume, coalesce(c.n, 0) as n
    from presse_lots l
    -- une source compte une seule fois par quart d'heure : un site qui déverse 50 vieux articles d'un coup
    -- (GDELT parcourant ses archives) ne fait pas 50 mentions
    left join (select p.lot, count(distinct coalesce(p.source, p.texte)) as n from presse p
               where p.lot > depart and p.texte like any (pats) group by p.lot) c on c.lot = l.lot
    where l.lot > depart and l.volume > 0
    order by l.lot
  loop
    st.m := st.m * d + r.n;
    st.v := st.v * d + r.volume;
    if r.n > 0 then
      -- le plancher remonte doucement (+5 par article) au lieu de sauter d'un coup à 100
      st.dernier_mention := r.lot; st.plancher := least(100, st.plancher + 5 * r.n);
    elsif coalesce(r.lot - st.dernier_mention, r.lot - st.cree_le) > interval '72 hours' then
      -- 72 h sans mention (ou, pour un mot jamais cité, 72 h après sa création) : le plancher s'use
      st.plancher := greatest(50, st.plancher * u);
    end if;
    px := greatest(st.plancher, case when st.v > 0 then 1000000 * st.m / st.v else 0 end);
    h := date_trunc('hour', r.lot);
    if h_cour is not null and h <> h_cour then
      m_h := (h_cour at time zone 'UTC')::date - (extract(day from h_cour at time zone 'UTC')::int - 1);
      if buf_mois is distinct from m_h then
        if buf_mois is not null then
          insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
            on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
        end if;
        buf_mois := m_h; buf := array[null]::integer[];
      end if;
      buf[(extract(epoch from h_cour - debut_mois(m_h)) / 3600)::int + 1] := round(px_cour * 10)::int;
    end if;
    h_cour := h; px_cour := px;
    st.dernier_lot := r.lot;
  end loop;
  if h_cour is not null then
    m_h := (h_cour at time zone 'UTC')::date - (extract(day from h_cour at time zone 'UTC')::int - 1);
    if buf_mois is distinct from m_h then
      if buf_mois is not null then
        insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
          on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
      end if;
      buf_mois := m_h; buf := array[null]::integer[];
    end if;
    buf[(extract(epoch from h_cour - debut_mois(m_h)) / 3600)::int + 1] := round(px_cour * 10)::int;
    insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
      on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
  end if;

  update titres set m = st.m, v = st.v, plancher = st.plancher, dernier_mention = st.dernier_mention,
                    dernier_lot = st.dernier_lot, prix = px
    where titre = t;

  if px is not null then
    insert into cours (titre, cat, base, var24h, mentions24h, maj, var1h)
    select t, st.cat, round(px::numeric, 1),
           round((px / nullif(prix_a(t, date_trunc('hour', st.dernier_lot) - interval '24 hours'), 0) - 1)::numeric, 4),
           (select count(distinct (p.lot, coalesce(p.source, p.texte))) from presse p where p.lot > st.dernier_lot - interval '24 hours' and p.texte like any (pats)),
           st.dernier_lot,
           round((px / nullif(prix_a(t, date_trunc('hour', st.dernier_lot) - interval '1 hour'), 0) - 1)::numeric, 4)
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
  delete from courbes h where h.titre = creer_titre.titre;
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
  update titres set cat = deviner_cat(nom) where titre = nom;
  perform avancer_titre(nom);
  return json_build_object('titre', nom, 'nouveau', true, 'articles', n);
end $$;

-- ───────────── Ménage : on garde 30 jours (+1 de marge) ─────────────
create or replace function public.nettoyer_presse() returns void
language sql security definer set search_path = public as $$
  delete from presse where lot < now() - interval '31 days';
  delete from presse_lots where lot < now() - interval '31 days';
  select compacter_courbes();
$$;

-- ───────────── Droits ─────────────
revoke all on function public.avancer_titre(text), public.avancer_plusieurs(text[]), public.avancer_tous(), public.creer_titre(text, text[], text),
  public.nettoyer_presse(), public.compacter_courbes(), public.prix_a(text, timestamptz) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.avancer_titre(text), public.avancer_plusieurs(text[]), public.avancer_tous(), public.creer_titre(text, text[], text),
      public.nettoyer_presse(), public.compacter_courbes() to service_role;
    grant all on public.presse, public.presse_lots, public.titres, public.courbes, public.liste_noire to service_role;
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
    -- un article par source au plus : les 5 derniers, de 5 sources différentes
    select distinct on (coalesce(p.source, p.titre)) p.titre, p.source, p.url, p.lot
    from presse p, titres ti
    where ti.titre = t and p.titre is not null and p.lot > now() - interval '3 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by coalesce(p.source, p.titre), p.lot desc
  ) d order by d.lot desc limit 5
$$;
grant execute on function public.pourquoi(text) to anon, authenticated;

create or replace function public.nettoyer_presse() returns void
language sql security definer set search_path = public as $$
  delete from presse where lot < now() - interval '31 days';
  delete from presse_lots where lot < now() - interval '31 days';
  select compacter_courbes();
  select classer_autres();
  -- la source reste 30 jours (elle sert à compter une seule fois une source qui publie en rafale)
  update presse set titre = null, url = null where lot < now() - interval '7 days' and titre is not null;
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
