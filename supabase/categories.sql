-- STRILLO · catégories revues chaque nuit (5/12/2026, demande d'Eddy, cas AMBRE classé « politique » le 30/11). Rejouable.
-- Avant : la catégorie d'un mot était devinée une seule fois, à sa création (seuls les « Autres » récents étaient revus).
-- Maintenant : chaque nuit (2 h-3 h, heure de Paris), presse.py appelle reclasser_lot() par petits paquets (3 min au plus
-- par passage) ; chaque mot est revu à tour de rôle (le plus anciennement revu d'abord) avec les articles du mois, et sa
-- catégorie ne change que si l'ancienne est clairement fausse : la nouvelle a au moins 6 points et 60 % des points,
-- l'ancienne 20 % au plus, et la nouvelle n'est pas « Autres » (5/12 : un premier essai à 50 % passait SARKOZY de
-- politique à société à cause de son procès ; remis en politique). Même calcul que deviner_cat (univers.sql), sur les 200
-- articles les plus récents (500 dans deviner_cat) pour aller plus vite. Ne touche ni aux cours ni au calcul.

alter table public.titres add column if not exists cat_revu timestamptz;

-- les votes de deviner_cat (univers.sql), rendus avec leurs points
drop function if exists public._votes_cat(text);
create or replace function public._votes_cat(t text)
returns table (cat text, pts bigint, total bigint)
language plpgsql stable security definer set search_path = public as $$
declare ex text[]; pats text[]; bonus text;
begin
  select expressions into ex from titres where titre = t;
  if ex is null then return; end if;
  pats := array(select '%' || e || '%' from unnest(ex) e);
  select r.cat into bonus from rubriques r
    where r.mot = any (array(select w from unnest(ex) e, regexp_split_to_table(trim(e), ' ') w)) limit 1;
  return query
  with art as (
    select row_number() over () as id, p.texte, p.url from (
      select texte, url from presse where texte like any (pats) order by lot desc limit 200) p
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
  select v.cat, sum(v.pts)::bigint, (sum(sum(v.pts)) over ())::bigint from votes v group by v.cat order by 2 desc;
end $$;
revoke all on function public._votes_cat(text) from public, anon, authenticated;

-- serveur (presse.py, la nuit) : revoit n mots, renvoie les changements
create or replace function public.reclasser_lot(n int default 3) returns json
language plpgsql security definer set search_path = public as $$
declare r record; x record; t_cat text; t_pts numeric; tot numeric; ancien numeric; faits jsonb := '[]'::jsonb; vus int := 0;
begin
  for r in select titre, cat from titres where statut = 'actif'
           order by cat_revu nulls first, cree_le limit greatest(1, least(n, 50)) loop
    vus := vus + 1;
    t_cat := null; t_pts := 0; tot := 0; ancien := 0;
    for x in select * from _votes_cat(r.titre) loop                          -- un seul calcul par mot
      if t_cat is null then t_cat := x.cat; t_pts := x.pts; tot := x.total; end if;
      if x.cat = r.cat then ancien := x.pts; end if;
    end loop;
    update titres set cat_revu = now() where titre = r.titre;
    if t_cat is not null and t_cat <> 'actu' and t_cat is distinct from r.cat and t_pts >= 6 and t_pts >= 0.6 * tot
       and (r.cat = 'actu' or ancien <= 0.2 * tot) then
      update titres set cat = t_cat where titre = r.titre;
      update cours  set cat = t_cat where titre = r.titre;
      faits := faits || jsonb_build_object('titre', r.titre, 'avant', r.cat, 'apres', t_cat, 'pts', t_pts, 'total', tot);
    end if;
  end loop;
  return json_build_object('vus', vus, 'changes', faits);
end $$;
revoke all on function public.reclasser_lot(int) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.reclasser_lot(int) to service_role;
  end if;
end $$;

-- vocabulaire de la culture et de la télé (titres normalisés : minuscules, sans accents, espaces autour)
insert into public.lexique (mot, cat) values
  (' star academy ', 'culture'), (' star ac ', 'culture'), (' emission ', 'culture'), (' tele realite ', 'culture'),
  (' telerealite ', 'culture'), (' animateur ', 'culture'), (' animatrice ', 'culture'), (' humoriste ', 'culture'),
  (' rappeur ', 'culture'), (' rappeuse ', 'culture'), (' tournee ', 'culture'), (' single ', 'culture'),
  (' clip ', 'culture'), (' chanteurs ', 'culture'), (' concerts ', 'culture'), (' albums ', 'culture'),
  (' the voice ', 'culture'), (' koh lanta ', 'culture'), (' danse avec les stars ', 'culture'),
  (' eurovision ', 'culture'), (' victoires de la musique ', 'culture'),
  (' audience tv ', 'culture'), (' telefilm ', 'culture'), (' documentaire ', 'culture'),
  (' bande dessinee ', 'culture'), (' manga ', 'culture'), (' comedie ', 'culture'), (' comedien ', 'culture'),
  (' comedienne ', 'culture'), (' influenceur ', 'culture'), (' influenceuse ', 'culture'), (' youtubeur ', 'culture')
on conflict (mot) do update set cat = excluded.cat;

-- correction ponctuelle (5/12) : AMBRE (gagnante de la Star Academy) en culture
update public.titres set cat = 'culture', cat_revu = now() where titre = '$AMBRE';
update public.cours  set cat = 'culture' where titre = '$AMBRE';
update public.titres set cat = 'politique' where titre = '$SARKOZY';   -- premier essai du 5/12, annulé
update public.cours  set cat = 'politique' where titre = '$SARKOZY';

select 'categories-ok' as jeton, (select cat from public.titres where titre = '$AMBRE') as ambre, (select cat from public.titres where titre = '$SARKOZY') as sarkozy;
