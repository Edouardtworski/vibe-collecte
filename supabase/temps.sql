-- STRILLO · temps passé dans l'appli, par joueur et par jour (10/12, demande d'Eddy). Rejouable.
-- La page compte le temps où l'appli est à l'écran ET où le joueur a touché l'écran dans les 90 dernières secondes
-- (un téléphone posé, écran allumé, ne compte pas), et l'envoie par paquets (toutes les 2 min et quand on quitte l'appli).
create table if not exists public.temps_jour (
  joueur   uuid not null references public.joueurs(id) on delete cascade,
  jour     date not null,
  secondes integer not null default 0,
  envois   integer not null default 0,
  primary key (joueur, jour)
);
alter table public.temps_jour enable row level security;   -- aucune lecture directe : serveur et admin seulement

create or replace function public.noter_temps(p_sec integer) returns void
language plpgsql security definer set search_path = public as $$
declare s integer := least(greatest(coalesce(p_sec, 0), 0), 300);   -- 5 min au plus par envoi
begin
  if auth.uid() is null or s = 0 then return; end if;
  insert into temps_jour (joueur, jour, secondes, envois)
  values (auth.uid(), (now() at time zone 'Europe/Paris')::date, s, 1)
  on conflict (joueur, jour) do update
    set secondes = least(temps_jour.secondes + excluded.secondes, 86400), envois = temps_jour.envois + 1;
end $$;
revoke all on function public.noter_temps(integer) from public, anon;
grant execute on function public.noter_temps(integer) to authenticated;

select 'temps-ok' as jeton, (select count(*) from public.temps_jour) as lignes;
