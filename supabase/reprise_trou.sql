-- Reprise ponctuelle du trou de presse du 29 novembre 15 h UTC au 30 novembre ~11 h UTC.
-- GDELT publiait avec retard ; la collecte a marqué ces lots vides à tort. Une fois les lots
-- récupérés (collecte.py corrigé), on ramène chaque titre à son état du 29/11 15:00 UTC
-- (m et v sont linéaires : on retire exactement ce que les lots suivants y ont ajouté),
-- on efface la presse après ce point, et la collecte suivante renvoie tout et rejoue F6.

-- 1. calcul (par paquets de 30 titres, remplacer :o par 0, 30, 60…)
create table if not exists public.reprise_trou (
  titre text primary key, m0 double precision, v0 double precision, k int, lot_vu timestamptz);

with d as (select power(0.5, 1.0 / 240) as d),
lot as (select titre, expressions, dernier_lot, m, v from public.titres order by titre limit 30 offset :o),
ls as (select l.titre, pl.lot, pl.volume,
              row_number() over (partition by l.titre order by pl.lot) as idx,
              count(*) over (partition by l.titre) as k
       from lot l join public.presse_lots pl
         on pl.lot > '2026-11-29 15:00:00+00' and pl.lot <= l.dernier_lot and pl.volume > 0),
nn as (select ls.*, (select count(distinct coalesce(p.source, p.texte)) from public.presse p
                     where p.lot = ls.lot and p.texte like any (array(select '%' || e || '%' from unnest(l.expressions) e))) as n
       from ls join lot l using (titre)),
agg as (select titre, max(k) as k, sum(n * power(d.d, k - idx)) as sm, sum(volume * power(d.d, k - idx)) as sv
        from nn, d group by titre)
insert into public.reprise_trou
select l.titre, greatest(0, (l.m - coalesce(a.sm, 0)) / power(d.d, coalesce(a.k, 0))),
       greatest(0, (l.v - coalesce(a.sv, 0)) / power(d.d, coalesce(a.k, 0))), coalesce(a.k, 0), l.dernier_lot
from lot l left join agg a using (titre), d
on conflict (titre) do update set m0 = excluded.m0, v0 = excluded.v0, k = excluded.k, lot_vu = excluded.lot_vu;

-- 2. application (d'un bloc, hors passage de collecte ; refuse si un titre a bougé entre-temps)
do $$
begin
  if exists (select 1 from public.titres t left join public.reprise_trou r using (titre)
             where r.titre is null or t.dernier_lot is distinct from r.lot_vu) then
    raise exception 'Des titres ont avancé depuis le calcul : relancer l''étape 1';
  end if;
  update public.titres t set m = r.m0, v = r.v0,
         dernier_lot = least(t.dernier_lot, '2026-11-29 15:00:00+00')
  from public.reprise_trou r where r.titre = t.titre and t.dernier_lot > '2026-11-29 15:00:00+00';
  delete from public.presse where lot > '2026-11-29 15:00:00+00';
  delete from public.presse_lots where lot > '2026-11-29 15:00:00+00';
end $$;
drop table public.reprise_trou;
