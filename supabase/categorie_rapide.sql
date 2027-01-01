-- STRILLO · catégorie d'un nouveau mot, même résultat en beaucoup moins de temps (1/1/2027, cas PIRATAGE). Rejouable.
-- deviner_cat prenait ~7 s sur les ~7,4 s de « coter » (délai de la base pour un joueur : 8 s) :
-- 1. les articles du mot étaient cherchés en relisant toute la presse, du plus récent au plus ancien → « offset 0 » force la
--    recherche par l'index du texte ; 2. chaque article était comparé à chacun des ~6 000 mots du jeu → on découpe l'article
--    en suites de mots et on cherche celles qui sont des mots du jeu. Mêmes votes, mêmes règles. À rejouer après univers.sql.
create or replace function public.deviner_cat(t text) returns text
language plpgsql stable security definer set search_path = public as $$
declare
  ex text[]; pats text[]; gagnant text; pts int; total int; bonus text; kmax int;
begin
  select expressions into ex from titres where titre = t;
  if ex is null then return 'actu'; end if;
  pats := array(select '%' || e || '%' from unnest(ex) e);
  select r.cat into bonus from rubriques r
    where r.mot = any (array(select w from unnest(ex) e, regexp_split_to_table(trim(e), ' ') w)) limit 1;
  select coalesce(max(length(trim(e)) - length(replace(trim(e), ' ', '')) + 1), 1) into kmax from titres, unnest(expressions) e;
  with art as materialized (
    select row_number() over () as id, p.texte, p.url from (
      select q.texte, q.url from (select lot, texte, url from presse where texte like any (pats) offset 0) q
      order by q.lot desc limit 500) p
  ), mots as materialized (
    select a.id, regexp_split_to_array(trim(a.texte), ' ') as w from art a
  ), suites as materialized (
    select distinct m.id, ' ' || array_to_string(m.w[i:i + k - 1], ' ') || ' ' as s
    from mots m cross join generate_series(1, kmax) k cross join lateral generate_series(1, array_length(m.w, 1) - k + 1) i
  ), connus as materialized (
    select distinct e, d.cat from titres d, unnest(d.expressions) e where d.titre <> t and d.cat <> 'actu'
  ), votes as (
    select r.cat, 2 as pts from art a cross join lateral (
      select rb.cat from regexp_split_to_table(
               lower(regexp_replace(coalesce(a.url, ''), '^https?://([^/?#]+)([^?#]*).*$', '\1/\2')), '[/.]')
             with ordinality s(tok, i)
      join rubriques rb on rb.mot = s.tok order by s.i limit 1) r
    union all
    select x.cat, 1 from (
      select s.id, c.cat from suites s join connus c on c.e = s.s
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
revoke all on function public.deviner_cat(text) from public, anon, authenticated;
