-- 5/12 (décision d'Eddy) : les ligues entre amis ouvertes à tous les joueurs connectés.
-- Remplace la version de ligues.sql (admin + testeurs + membres). La table ligues_testeurs reste mais ne sert plus.
create or replace function public.ligues_acces() returns boolean
language sql stable security definer set search_path = public as $$
  select auth.uid() is not null
$$;
grant execute on function public.ligues_acces() to authenticated;
