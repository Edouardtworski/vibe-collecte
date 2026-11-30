-- STRILLO · familles de mots et synonymes (30/11/2026). À exécuter après admin.sql. Rejouable.
--   A. Un mot seul d'au moins 6 lettres compte aussi ses variantes proches :
--      pluriel (+s), -ie ↔ -ique (cryptographie / cryptographique), -al ↔ -aux / -ale.
--      Appliqué à la création d'un mot (coter, creer_titre) et une fois aux mots existants.
--   B. L'administrateur modifie les synonymes d'un mot (écran Admin) ; le mot est alors recalculé
--      sur les 31 jours de presse disponibles (la mémoire de la formule ne remonte pas plus loin en pratique).
-- Les points de courbe de plus de 31 jours ne sont pas recalculés.

-- ═════════════ A. Familles ═════════════
create or replace function public.variantes(e text) returns text[]
language plpgsql immutable as $$
declare w text := trim(e); v text[];
begin
  if w = '' then return array[]::text[]; end if;
  v := array[w];
  if position(' ' in w) = 0 and length(w) >= 6 and w !~ '^[0-9]+$' then
    if right(w, 1) not in ('s', 'x') then v := v || (w || 's'); end if;
    if right(w, 2) = 'ie' then v := v || (left(w, -2) || 'ique') || (left(w, -2) || 'iques'); end if;
    if right(w, 4) = 'ique' then v := v || (left(w, -4) || 'ie') || (left(w, -4) || 'ies') || (left(w, -4) || 'iques'); end if;
    if right(w, 2) = 'al' then v := v || (left(w, -2) || 'aux') || (w || 'e') || (w || 'es'); end if;
  end if;
  return array(select ' ' || x || ' ' from unnest(v) x);
end $$;

create or replace function public.familles(ex text[]) returns text[]
language sql immutable as $$
  select coalesce(array_agg(x order by o), array[]::text[]) from (
    select x, min(o) as o from (
      select x, (i * 10 + j) as o
      from unnest(ex) with ordinality a(e, i), unnest(public.variantes(a.e)) with ordinality b(x, j)
    ) y group by x
  ) z
$$;

-- recalcul complet d'un mot sur la presse disponible (31 jours), sans toucher à son statut ni à sa catégorie
alter table public.titres add column if not exists a_recalculer boolean not null default false;
create or replace function public.recalculer_titre(t text) returns numeric
language plpgsql security definer set search_path = public, extensions as $$
declare px numeric;
begin
  update titres set m = 0, v = 0, plancher = 100, dernier_mention = null, dernier_lot = null, a_recalculer = false
    where titre = t;
  px := avancer_titre(t);
  return px;
end $$;

-- création d'un mot : familles appliquées (reprise de creer_titre et coter avec cette seule différence)
create or replace function public.creer_titre(titre text, expressions text[], cat text default 'actu')
returns numeric language plpgsql security definer set search_path = public, extensions as $$
#variable_conflict use_column
declare ex text[] := familles(array(select normaliser(e) from unnest(expressions) e));
begin
  insert into titres (titre, expressions, cat) values (creer_titre.titre, ex, coalesce(creer_titre.cat, 'actu'))
    on conflict (titre) do update set expressions = excluded.expressions, cat = excluded.cat,
      m = 0, v = 0, plancher = 100, dernier_mention = null, dernier_lot = null, prix = null;
  delete from courbes h where h.titre = creer_titre.titre;
  return avancer_titre(creer_titre.titre);
end $$;

create or replace function public.coter(x text) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare
  uid uuid := auth.uid();
  e text := normaliser(x);
  existant record;
  n integer;
  nom text;
  st text;
begin
  if uid is null then raise exception 'Connecte-toi pour coter un titre'; end if;
  if length(trim(e)) < 2 then raise exception 'Tape au moins 2 lettres'; end if;
  if length(e) > 42 then raise exception 'Trop long : 40 caractères maximum'; end if;

  select titre, statut into existant from titres where e = any (expressions) limit 1;
  if existant.titre is not null then
    if existant.statut = 'refuse' then
      raise exception 'Ce sujet ne peut pas être coté (règles STRILLO : pas de victimes, de drames ni de personnes privées).';
    end if;
    return json_build_object('titre', existant.titre, 'nouveau', false, 'attente', existant.statut = 'attente');
  end if;

  if exists (select 1 from liste_noire b where e like '%' || b.expression || '%' or b.expression like '%' || e || '%') then
    raise exception 'Ce sujet ne peut pas être coté (règles STRILLO : pas de victimes, de drames ni de personnes privées).';
  end if;

  select count(*) into n from presse where texte like any (array(select '%' || f || '%' from unnest(familles(array[e])) f));

  if (select count(*) from titres where cree_par = uid and cree_le > now() - interval '1 day') >= 20 then
    raise exception 'Maximum 20 nouveaux titres par jour et par joueur.';
  end if;

  nom := '$' || upper(left(regexp_replace(trim(x), '\s+', ' ', 'g'), 30));
  if exists (select 1 from titres where titre = nom) then
    raise exception 'Un titre % existe déjà sous une autre forme.', nom;
  end if;
  insert into titres (titre, expressions, cree_par) values (nom, familles(array[e]), uid);
  update titres set cat = deviner_cat(nom) where titre = nom;
  perform avancer_titre(nom);
  st := admettre(nom);
  return json_build_object('titre', nom, 'nouveau', true, 'articles', n, 'attente', st = 'attente');
end $$;

-- ═════════════ B. Synonymes modifiables par l'administrateur ═════════════
create or replace function public.admin_mot(t text) returns json
language plpgsql stable security definer set search_path = public as $$
declare r record;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select titre, expressions, statut, prix into r from titres
    where titre = t or titre = '$' || upper(trim(t)) or normaliser(t) = any (expressions) limit 1;
  if r.titre is null then return null; end if;
  return json_build_object('titre', r.titre, 'expressions', (select array_agg(trim(x)) from unnest(r.expressions) x),
    'statut', r.statut, 'prix', r.prix,
    'articles', (select count(*) from presse p where p.texte like any (array(select '%' || x || '%' from unnest(r.expressions) x))));
end $$;

create or replace function public.admin_synonymes(t text, ex text[]) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare nv text[];
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  nv := familles(array(select normaliser(e) from unnest(ex) e where length(trim(normaliser(e))) >= 2));
  if coalesce(array_length(nv, 1), 0) = 0 then raise exception 'Il faut au moins un mot.'; end if;
  if exists (select 1 from titres where titre <> t and expressions && nv) then
    raise exception 'Un de ces mots appartient déjà à un autre titre : %',
      (select string_agg(titre, ', ') from titres where titre <> t and expressions && nv);
  end if;
  update titres set expressions = nv where titre = t;
  if not found then raise exception 'Titre inconnu'; end if;
  perform recalculer_titre(t);
  return admin_mot(t);
end $$;

revoke all on function public.recalculer_titre(text), public.admin_mot(text), public.admin_synonymes(text, text[]) from public, anon;
grant execute on function public.admin_mot(text), public.admin_synonymes(text, text[]) to authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.recalculer_titre(text) to service_role;
  end if;
end $$;

-- ═════════════ Une fois : familles appliquées aux mots existants ═════════════
-- (une variante déjà utilisée par un autre mot n'est pas ajoutée) ; la collecte recalcule ensuite
-- ces mots par paquets (presse.py, colonne a_recalculer).
update public.titres t set expressions = n.nv, a_recalculer = true
from (
  select t2.titre, array(select x from unnest(familles(t2.expressions)) x
                         where x = any (t2.expressions)
                            or not exists (select 1 from public.titres o where o.titre <> t2.titre and x = any (o.expressions))) as nv
  from public.titres t2
) n
where n.titre = t.titre and n.nv is distinct from t.expressions;
