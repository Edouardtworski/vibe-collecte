-- Passage de l'historique (une ligne par prix) au format compact (une ligne par titre et par mois).
-- À exécuter une fois, après univers.sql. Étape 2 (supprimer l'ancienne table) quand la page lit les courbes.

-- Étape 1 : recopier l'historique horaire dans les courbes
with h as (
  select titre, (date_trunc('month', heure at time zone 'UTC'))::date as mois, prix,
         (extract(epoch from heure - debut_mois((date_trunc('month', heure at time zone 'UTC'))::date)) / 3600)::int + 1 as i
  from public.historique
), g as (select titre, mois, max(i) as n from h group by 1, 2)
insert into public.courbes (titre, mois, pas, v)
select g.titre, g.mois, 1, array_agg(round(h.prix * 10)::int order by s.i)
from g cross join lateral generate_series(1, g.n) s(i)
left join h on h.titre = g.titre and h.mois = g.mois and h.i = s.i
group by g.titre, g.mois
on conflict (titre, mois) do update set v = public.fusion(public.courbes.v, excluded.v);

-- Étape 2 (plus tard) :
-- drop table public.historique;
