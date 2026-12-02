-- STRILLO · articles affichés : la presse de référence d'abord (1/12/2026). À exécuter après rattacher.sql. Rejouable.
-- Décision d'Eddy du 1/12 : dans « Pourquoi ça monte » (fiche d'un mot), le brief du matin, « L'actu de tes mots »,
-- « À la une » et le bandeau, on montre en priorité les médias reconnus. Ne change RIEN au calcul des cours.
--   rang 1 : presse nationale de référence (quotidiens, hebdos, service public, agences, presse spécialisée reconnue)
--   rang 2 : grands médias généralistes, chaînes d'info et grande presse régionale
--   rang 3 : tous les autres sites
-- Ordre : articles des dernières 24 h d'abord, puis le rang, puis le plus récent.

create or replace function public.rang_media(s text) returns int
language sql immutable set search_path = public as $$
  select case
    when d ~ '(^|\.)(madame\.lefigaro\.fr|tvmag\.lefigaro\.fr)$' then 3   -- 2/12 : suppléments magazine = sites ordinaires
    when d ~ '(^|\.)(lemonde\.fr|lefigaro\.fr|liberation\.fr|la-croix\.com|lesechos\.fr|francetvinfo\.fr|franceinfo\.fr|radiofrance\.fr|franceinter\.fr|franceculture\.fr|afp\.com|lepoint\.fr|lexpress\.fr|nouvelobs\.com|mediapart\.fr|lopinion\.fr|humanite\.fr|courrierinternational\.com|telerama\.fr|lequipe\.fr|challenges\.fr|latribune\.fr|rfi\.fr|france24\.com|publicsenat\.fr|lcp\.fr|monde-diplomatique\.fr|theconversation\.com|arte\.tv|alternatives-economiques\.fr|lesinrocks\.com|sciencesetavenir\.fr|reporterre\.net)$' then 1
    when d ~ '(^|\.)(20minutes\.fr|leparisien\.fr|ouest-france\.fr|bfmtv\.com|tf1info\.fr|lci\.fr|rtl\.fr|europe1\.fr|ladepeche\.fr|sudouest\.fr|lavoixdunord\.fr|leprogres\.fr|ledauphine\.com|nicematin\.com|laprovence\.com|letelegramme\.fr|dna\.fr|estrepublicain\.fr|midilibre\.fr|lamontagne\.fr|capital\.fr|01net\.com|futura-sciences\.com|numerama\.com|lejdd\.fr|marianne\.net|valeursactuelles\.com|huffingtonpost\.fr|lalsace\.fr|republicain-lorrain\.fr|charentelibre\.fr|larepubliquedespyrenees\.fr|lanouvellerepublique\.fr|corsematin\.com|varmatin\.com|courrier-picard\.fr|paris-normandie\.fr|lunion\.fr|la1ere\.franceinfo\.fr|rmc\.bfmtv\.com|lindependant\.fr|lejsl\.com|bienpublic\.com|lest-eclair\.fr|centrepresseaveyron\.fr|lyoncapitale\.fr|ici\.fr|francebleu\.fr)$' then 2
    else 3 end
  from (select lower(regexp_replace(coalesce(s, ''), '^www\.', '')) as d) x
$$;

create or replace function public.pourquoi(t text) returns table (titre text, source text, url text, lot timestamptz)
language sql stable security definer set search_path = public as $$
  select d.titre, d.source, d.url, d.lot from (
    -- un article par source au plus (le plus récent de chaque source), sur 3 jours
    -- 2/12 : un seul article par groupe de presse (le même texte sort sur 9 sites EBRA) ; Le Progrès d'abord pour EBRA
    select distinct on (coalesce(groupe_media(p.source, 'infinity'), p.titre)) p.titre, p.source, p.url, p.lot
    from presse p, titres ti
    where ti.titre = t and p.titre is not null and p.lot > now() - interval '3 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by coalesce(groupe_media(p.source, 'infinity'), p.titre), (p.source ~ 'leprogres') desc, p.lot desc
  ) d
  order by (d.lot > now() - interval '24 hours') desc, rang_media(d.source), d.lot desc
  limit 5
$$;
grant execute on function public.pourquoi(text) to anon, authenticated;

create or replace function public.bandeau() returns table (titre text, var24h numeric, article text, source text, url text)
language sql stable security definer set search_path = public as $$
  with m as (
    select c.titre, c.var24h from cours c join titres t on t.titre = c.titre
    where c.var24h is not null and coalesce(c.mentions24h, 0) >= 3 and t.statut = 'actif' and not t.sensible
    order by abs(c.var24h) desc limit 12
  )
  select m.titre, m.var24h, a.titre, a.source, a.url
  from m cross join lateral (
    select p.titre, p.source, p.url from presse p, titres ti
    where ti.titre = m.titre and p.titre is not null and p.lot > now() - interval '2 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by (p.lot > now() - interval '24 hours') desc, rang_media(p.source), p.lot desc limit 1
  ) a
  order by abs(m.var24h) desc
$$;
grant execute on function public.bandeau() to anon, authenticated;

select 'qualite-ok' as jeton, rang_media('www.lemonde.fr') as r1, rang_media('actu.fr') as r2, rang_media('exemple.com') as r3;
