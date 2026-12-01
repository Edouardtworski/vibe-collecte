-- STRILLO · variation sur 6 h pour Top / Flop tendance (1/12/2026). À exécuter après vitesse.sql. Rejouable.
-- Décision d'Eddy du 1/12 : sur le Marché, Top / Flop tendance en 6 h / 24 h (le 1 h aidait trop à suivre les soubresauts).
-- Le FLASH et les alertes téléphone restent sur 1 h (var1h).
-- var6h est calculée par un déclencheur sur la table cours : avancer_titre (univers.sql) n'est pas touchée.

alter table public.cours add column if not exists var6h numeric;

create or replace function public.cours_var6h() returns trigger
language plpgsql set search_path = public as $$
begin
  if new.base is not null and new.maj is not null then
    new.var6h := round((new.base / nullif(prix_a(new.titre, date_trunc('hour', new.maj) - interval '6 hours'), 0) - 1)::numeric, 4);
  end if;
  return new;
end $$;

drop trigger if exists cours_var6h on public.cours;
create trigger cours_var6h before insert or update of base, maj on public.cours
  for each row execute function public.cours_var6h();

-- même vue que vitesse.sql, avec var6h ajoutée à la fin
create or replace view public.cotes as
  with recents as (select distinct titre from public.ordres where cree_le > now() - interval '24 hours'),
       b as (select r.titre, bonus_joueurs(pression(r.titre)) as bj from recents r)
  select c.titre, c.cat, c.base, round(c.base * (1 + coalesce(b.bj, 0)), 1) as prix, c.var24h, c.mentions24h, c.maj, c.var1h,
         round(coalesce(b.bj, 0), 4) as joueurs, t.sensible, c.var6h
  from public.cours c join public.titres t on t.titre = c.titre left join b on b.titre = c.titre
  where t.statut = 'actif';
grant select on public.cotes to anon, authenticated;

select 'six-ok' as jeton, count(*) as mots, count(var6h) as avec_var6h from public.cours;
