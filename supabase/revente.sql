-- STRILLO · revente automatique en %, au cours du mot ou à la valeur de la position (30/11/2026).
-- À exécuter après vivant.sql (et après correctifs.sql / pression.sql). Rejouable.
--   mode 'pct'   : haut / bas = gain / perte par rapport à l'investi (0.20 = +20 %)   — comme avant
--   mode 'cours' : haut / bas = cours du mot (ex. 300 / 150)
--   mode 'pts'   : haut / bas = valeur de la position en points (ex. 1 500 / 800)
--   mode 'date'  : revendre à la première mise à jour des cours après `quand` (2/12, décision d'Eddy) ; avant la fin de la saison

alter table public.ordres_auto add column if not exists mode text not null default 'pct';
alter table public.ordres_auto add column if not exists quand timestamptz;
alter table public.ordres_auto drop constraint if exists ordres_auto_haut_check;
alter table public.ordres_auto drop constraint if exists ordres_auto_bas_check;
alter table public.ordres_auto drop constraint if exists ordres_auto_mode_check;
alter table public.ordres_auto drop constraint if exists ordres_auto_seuils_check;
alter table public.ordres_auto add constraint ordres_auto_mode_check check (mode in ('pct', 'cours', 'pts', 'date'));
alter table public.ordres_auto add constraint ordres_auto_seuils_check check (
  (haut is null or haut > 0) and (bas is null or bas > 0)
  and (mode <> 'pct' or ((haut is null or haut between 0.01 and 10) and (bas is null or bas between 0.01 and 0.95)))
  and (mode <> 'date' or quand is not null));

drop function if exists public.regler_auto(text, numeric, numeric);
drop function if exists public.regler_auto(text, numeric, numeric, text);
create or replace function public.regler_auto(t text, p_haut numeric, p_bas numeric, p_mode text default 'pct',
                                              p_quand timestamptz default null) returns void
language plpgsql security definer set search_path = public as $$
declare pos record; px numeric; actuel numeric; m text := coalesce(p_mode, 'pct'); fin timestamptz;
begin
  if auth.uid() is null then raise exception 'Connecte-toi pour jouer'; end if;
  if m = 'date' then
    if not exists (select 1 from positions where joueur = auth.uid() and titre = t and quantite > 0) then
      raise exception 'Tu ne détiens pas ce titre';
    end if;
    if p_quand is null or p_quand < now() then raise exception 'Choisis une date à venir'; end if;
    select x.fin into fin from saisons x where x.id = saison_courante();
    if fin is not null and p_quand >= fin then raise exception 'Date trop lointaine : avant la fin du mois'; end if;
    insert into ordres_auto (joueur, titre, haut, bas, mode, quand) values (auth.uid(), t, null, null, 'date', p_quand)
      on conflict (joueur, titre) do update set haut = null, bas = null, mode = 'date', quand = excluded.quand, cree_le = now();
    return;
  end if;
  if p_haut is null and p_bas is null then
    delete from ordres_auto where joueur = auth.uid() and titre = t; return;
  end if;
  if m not in ('pct', 'cours', 'pts') then raise exception 'Type de seuil inconnu'; end if;
  select quantite, investi into pos from positions where joueur = auth.uid() and titre = t and quantite > 0;
  if pos.quantite is null then raise exception 'Tu ne détiens pas ce titre'; end if;
  px := prix(t, auth.uid());
  if m = 'pct' then
    if (p_haut is not null and not p_haut between 0.01 and 10) or (p_bas is not null and not p_bas between 0.01 and 0.95) then
      raise exception 'Seuils : de 1 à 1 000 %% à la hausse, de 1 à 95 %% à la baisse.';
    end if;
  else
    actuel := case when m = 'cours' then px else pos.quantite * px end;
    if p_haut is not null and p_haut <= actuel then
      raise exception 'Le seuil haut doit être au-dessus de la valeur actuelle (%).', round(actuel);
    end if;
    if p_bas is not null and (p_bas <= 0 or p_bas >= actuel) then
      raise exception 'Le seuil bas doit être en dessous de la valeur actuelle (%).', round(actuel);
    end if;
  end if;
  insert into ordres_auto (joueur, titre, haut, bas, mode, quand) values (auth.uid(), t, p_haut, p_bas, m, null)
    on conflict (joueur, titre) do update set haut = excluded.haut, bas = excluded.bas, mode = excluded.mode, quand = null, cree_le = now();
end $$;
grant execute on function public.regler_auto(text, numeric, numeric, text, timestamptz) to authenticated;
revoke all on function public.regler_auto(text, numeric, numeric, text, timestamptz) from anon;

create or replace function public.executer_ordres_auto() returns json
language plpgsql security definer set search_path = public as $$
declare a record; px numeric; perf numeric; x numeric; r json; faits jsonb := '[]'::jsonb;
begin
  for a in select oa.*, p.quantite, p.investi from ordres_auto oa
           join positions p on p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0 loop
    px := prix(a.titre, a.joueur);
    perf := a.quantite * px / nullif(a.investi, 0) - 1;
    if perf is null then continue; end if;
    x := case a.mode when 'cours' then px when 'pts' then a.quantite * px else perf end;
    if (a.mode = 'date' and now() >= a.quand)
       or (a.mode <> 'date' and a.haut is not null and x >= a.haut)
       or (a.mode <> 'date' and a.bas is not null and x <= case when a.mode = 'pct' then -a.bas else a.bas end) then
      r := retirer_pour(a.joueur, a.titre, null);
      faits := faits || jsonb_build_object('joueur', a.joueur, 'titre', a.titre, 'perf', round(perf, 4),
                                           'montant', r->'montant', 'mode', a.mode);
    end if;
  end loop;
  delete from ordres_auto oa where not exists
    (select 1 from positions p where p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0);
  return faits::json;
end $$;
revoke all on function public.executer_ordres_auto() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.executer_ordres_auto() to service_role;
  end if;
end $$;

select 'revente-ok' as jeton, count(*) as reventes_auto, count(*) filter (where mode = 'pct') as en_pct, count(*) filter (where mode = 'date') as a_date from public.ordres_auto;
