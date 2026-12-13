-- 13/12 (étude des données sortantes, décision d'Eddy « A ») : pendant un duel, le téléphone demandait tout l'état de la partie
-- (geo_etat : toutes les manches, titres, liens, extraits) toutes les 1,5 à 2 secondes. geo_pouls fait le même travail côté serveur
-- (manches réglées, robot, présence du créateur dans le salon) mais ne renvoie que quelques champs ; la page ne redemande
-- geo_etat que quand quelque chose a changé. À appliquer après geo_gallica.sql / geo_modes.sql (n'en modifie aucune fonction).

create or replace function public.geo_pouls(p_duel uuid) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels; moi uuid := auth.uid(); adv uuid; cour json; k int; r geo_reponses; o geo_reponses; reste numeric;
begin
  select * into g from geo_duels where id = p_duel;
  if g.id is null or moi not in (g.j1, coalesce(g.j2, g.j1)) then raise exception 'Duel introuvable'; end if;
  perform _geo_resoudre(p_duel);
  if g.statut = 'attente' and g.j1 = moi then update geo_duels set maj = now() where id = p_duel; end if;
  select * into g from geo_duels where id = p_duel;
  adv := case when moi = g.j1 then g.j2 else g.j1 end;
  k := case when g.mode = 'direct' then g.resolues + 1 else null end;
  if k is not null and g.statut = 'en_cours' then
    select * into r from geo_reponses where duel = g.id and manche = k and joueur = moi;
    select * into o from geo_reponses where duel = g.id and manche = k and joueur = adv;
    reste := case when r.vu_le is not null then 60 - extract(epoch from now() - r.vu_le) end;
    if _fait(o.repondu_le) and reste is not null then reste := least(reste, 15 - extract(epoch from now() - o.repondu_le)); end if;
    cour := json_build_object('k', k, 'ouverte', r.vu_le is not null, 'repondu', r.repondu_le is not null,
      'adv_repondu', _fait(o.repondu_le), 'reste', greatest(0, floor(coalesce(reste, 60))));
  end if;
  return json_build_object('statut', g.statut, 'adv', adv is not null, 'resolues', g.resolues,
    'adv_pseudo', coalesce((select pseudo from joueurs where id = adv), case when adv = _geo_robot() then '🤖 Robot' end),
    'courante', cour);
end $$;

revoke all on function public.geo_pouls(uuid) from public, anon;
grant execute on function public.geo_pouls(uuid) to authenticated;
