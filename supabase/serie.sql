-- Série de jours (décision d'Eddy du 2/12/2026) : +50 pts par jour joué, sans plafond (le plafond de 30 jours payés
-- sur la vie du joueur, correctifs.sql, est retiré). Avec les saisons mensuelles, les points comptent dans le mois en cours.
-- Remplace pointer() de correctifs.sql ; à rejouer après correctifs.sql. Rejouable.
create or replace function public.pointer() returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); jour date := (now() at time zone 'Europe/Paris')::date;
        n int; b int := 0; neuf boolean; deja int;
begin
  if uid is null then return null; end if;
  insert into presences values (uid, jour) on conflict do nothing;
  get diagnostics n = row_count; neuf := n > 0;
  select jours_bonus into deja from joueurs where id = uid;
  if neuf then
    b := 50; deja := deja + 1;
    update joueurs set solde = solde + b, jours_bonus = deja where id = uid;
  end if;
  perform verifier_badges(uid);
  return json_build_object('serie', serie(uid), 'bonus', b, 'jours_payes', deja);
end $$;
