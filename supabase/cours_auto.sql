-- STRILLO · Supabase va chercher lui-même la cote publique toutes les 15 minutes.
-- Aucune clé secrète à poser dans GitHub. À coller une fois dans SQL Editor › Run.
create extension if not exists http with schema extensions;
create extension if not exists pg_cron;

create or replace function public.maj_cours() returns integer
language plpgsql security definer set search_path = public, extensions as $$
declare r extensions.http_response; d jsonb; n integer;
begin
  select * into r from extensions.http_get('https://edouardtworski.github.io/vibe-collecte/cours.json');
  if r.status <> 200 then
    raise warning 'STRILLO : cours.json a répondu HTTP %', r.status;
    return 0;
  end if;
  d := r.content::jsonb;
  insert into cours (titre, cat, base, var24h, mentions24h, maj)
  select e.k, e.v->>'cat', (e.v->>'cours')::numeric, (e.v->>'var24h')::numeric, (e.v->>'mentions24h')::integer,
         coalesce((d->>'maj')::timestamptz, now())
  from jsonb_each(d->'titres') as e(k, v)
  on conflict (titre) do update
    set cat = excluded.cat, base = excluded.base, var24h = excluded.var24h,
        mentions24h = excluded.mentions24h, maj = excluded.maj;
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.maj_cours() from public, anon, authenticated;

-- 10 minutes après chaque passage de la collecte (lancée à :00, :15, :30, :45)
select cron.schedule('strillo-cours', '10,25,40,55 * * * *', 'select public.maj_cours()');

-- Premier remplissage tout de suite
select public.maj_cours() as titres_charges;
