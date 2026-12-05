-- STRILLO · veille tendances (5/12/2026, demande d'Eddy) — module d'essai, séparé du jeu. Rejouable.
-- Toutes les 15 min (scripts/tendances.py, workflow tendances.yml) : sujets tendance en France relevés sur
-- Google Trends, YouTube, Reddit, et chaque heure Wikipédia FR (pages les plus vues).
-- Une ligne par (source, sujet) : premier relevé, dernier relevé, nombre de relevés, meilleur rang.
-- Analyse prévue après 2 à 3 semaines : délai « réseaux → presse → cours STRILLO » par source. Ne touche à aucune table du jeu.

create table if not exists public.tendances (
  id      bigint generated always as identity primary key,
  source  text not null check (source in ('google', 'youtube', 'reddit', 'wikipedia')),
  sujet   text not null,
  cle     text not null,                        -- texte normalisé comme presse.texte (minuscules, sans accents, espaces autour)
  premier timestamptz not null default now(),   -- première apparition (Wikipédia : l'heure des consultations)
  dernier timestamptz not null default now(),
  vus     integer not null default 1,
  rang    integer,                              -- meilleur rang atteint
  info    jsonb,                                -- volume (recherches, vues, votes), adresse, publication…
  unique (source, cle)
);
create index if not exists tendances_premier on public.tendances (premier);
alter table public.tendances enable row level security;   -- aucune lecture publique : serveur seulement

create table if not exists public.tendances_releves (
  id      bigint generated always as identity primary key,
  quand   timestamptz not null default now(),
  source  text not null,
  nb      integer not null default 0,           -- sujets relevés
  nouveaux integer not null default 0,
  erreur  text
);
alter table public.tendances_releves enable row level security;

-- courbes d'intérêt par mot coté (Google Trends : 0 à 100, relatif à chaque mot ; une valeur par heure)
create table if not exists public.tendances_courbes (
  source  text not null,
  titre   text not null,                         -- mot STRILLO (ex. $MACRON)
  heure   timestamptz not null,
  valeur  integer not null,
  primary key (source, titre, heure)
);
alter table public.tendances_courbes enable row level security;

-- serveur : enregistre un relevé (lignes = [{sujet, cle, rang, info, vu}])
create or replace function public.noter_tendances(p_source text, lignes jsonb, p_erreur text default null) returns integer
language plpgsql security definer set search_path = public as $$
declare x jsonb; n integer := 0; neuf integer := 0; v timestamptz; ins boolean;
begin
  for x in select * from jsonb_array_elements(coalesce(lignes, '[]'::jsonb)) loop
    v := coalesce((x->>'vu')::timestamptz, now());
    insert into tendances (source, sujet, cle, premier, dernier, rang, info)
      values (p_source, left(x->>'sujet', 300), left(x->>'cle', 300), v, v, (x->>'rang')::int, x->'info')
    on conflict (source, cle) do update set
      premier = least(tendances.premier, excluded.premier),      -- historique rejoué dans le désordre : on garde la plus ancienne
      dernier = greatest(tendances.dernier, excluded.dernier), vus = tendances.vus + 1,
      rang = least(tendances.rang, excluded.rang), info = coalesce(excluded.info, tendances.info)
    returning (xmax = 0) into ins;
    n := n + 1; if ins then neuf := neuf + 1; end if;
  end loop;
  insert into tendances_releves (source, nb, nouveaux, erreur) values (p_source, n, neuf, left(p_erreur, 500));
  return neuf;
end $$;
revoke all on function public.noter_tendances(text, jsonb, text) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.noter_tendances(text, jsonb, text) to service_role;
  end if;
end $$;

select 'tendances-ok' as jeton, (select count(*) from public.tendances) as sujets;
