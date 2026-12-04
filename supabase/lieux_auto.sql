-- STRILLO · lieux jamais en attente (4/12 au soir, décision d'Eddy, cas NEBRASKA : « on avait dit que les lieux n'étaient pas
-- à valider »). Rejouable. Rappel de la décision du 2/12 : une ville, une région ou un pays est un sujet, pas une personne ;
-- un lieu lié à un drame est coté en « sensible » (investissable, jamais mis en avant).
--   · table lieux : noms de lieux normalisés comme les expressions (' nebraska ') — pays, régions, départements,
--     États américains, villes de plus de 20 000 habitants ; remplie par scripts/lieux.py (lieux.yml) et par l'admin ;
--   · admettre : un lieu n'est jamais mis en attente pour drame ni pour « personne privée possible » ; il est coté, en
--     sensible si sa part de titres « drame » atteint 25 % ;
--   · admin_lieu(t) : bouton « C'est un lieu » de l'écran Admin (le mot est ajouté à la table et coté en sensible).

create table if not exists public.lieux (nom text primary key);
alter table public.lieux enable row level security;
revoke all on public.lieux from anon, authenticated;

create or replace function public.est_lieu(t text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from titres, unnest(expressions) e join lieux l on l.nom = e where titres.titre = t)
$$;
revoke all on function public.est_lieu(text) from public, anon, authenticated;

create or replace function public.admettre(t text) returns text
language plpgsql security definer set search_path = public as $$
declare a json; n int; dr numeric; so int; mots int; st text := 'actif'; mo text := null; lieu boolean := est_lieu(t);
begin
  a := analyser_mot(t); n := (a->>'articles')::int; dr := (a->>'drame')::numeric; so := (a->>'sources')::int;
  select coalesce(max(array_length(regexp_split_to_array(trim(e), ' '), 1)), 1) into mots
    from titres, unnest(expressions) e where titre = t;
  if n = 0 then st := 'attente'; mo := 'Aucun article en 30 jours';
  elsif lieu then null;                          -- un lieu est toujours coté (sensible si drame ≥ 25 %)
  elsif dr >= 0.35 then st := 'attente'; mo := 'Sujet lié à un drame (' || round(dr * 100) || ' % des titres)';
  elsif mots >= 2 and n <= 5 and so <= 2 then st := 'attente'; mo := 'Personne privée possible (' || n || ' article(s), ' || so || ' source(s))';
  end if;
  update titres set statut = st, motif = mo, sensible = (dr >= 0.25),
                    valide_le = case when lieu and st = 'actif' then coalesce(valide_le, now()) else valide_le end
   where titre = t;
  return st;
end $$;

-- bouton « C'est un lieu » (Admin) : le mot devient un lieu connu et il est coté en sensible
create or replace function public.admin_lieu(t text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  insert into lieux (nom) select e from titres, unnest(expressions) e where titre = t on conflict do nothing;
  delete from liste_noire where expression in (select e from titres, unnest(expressions) e where titre = t);
  update titres set statut = 'actif', motif = null, sensible = true, valide_le = now() where titre = t;
end $$;
revoke all on function public.admin_lieu(text) from public, anon;
grant execute on function public.admin_lieu(text) to authenticated;

-- serveur : les lieux déjà en attente (drame ou personne privée possible) sont cotés en sensible
create or replace function public.liberer_lieux() returns integer
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  update titres set statut = 'actif', motif = null, sensible = true, valide_le = now()
   where statut = 'attente' and coalesce(motif, '') not like 'Aucun article%' and est_lieu(titre);
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.liberer_lieux() from public, anon, authenticated;

select 'lieux-ok' as jeton, (select count(*) from public.lieux) as lieux;
