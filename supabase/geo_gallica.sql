-- GeoKiosk : article retrouvé dans la presse de l'époque sur Gallica (10/12, décision d'Eddy).
-- Colonne geo_lieux.gallica = {a: ark du numéro, p: page, j: date du numéro, n: journal, m: mot surligné, x: extrait},
-- remplie par histoire.py charger ; geo_etat la renvoie avec chaque manche révélée. Rejouable ; à rejouer après geo_histoire.sql.

alter table public.geo_lieux add column if not exists gallica jsonb;

-- état du duel : chaque manche révélée porte aussi sa date et ses liens « À lire »
create or replace function public.geo_etat(p_duel uuid) returns json
language plpgsql security definer set search_path = public as $$
declare g geo_duels; moi uuid := auth.uid(); adv uuid; res json; cour json; k int; r geo_reponses; o geo_reponses; reste numeric;
begin
  select * into g from geo_duels where id = p_duel;
  if g.id is null or moi not in (g.j1, coalesce(g.j2, g.j1)) then raise exception 'Duel introuvable'; end if;
  perform _geo_resoudre(p_duel);
  if g.statut = 'attente' and g.j1 = moi then update geo_duels set maj = now() where id = p_duel; end if;
  select * into g from geo_duels where id = p_duel;
  adv := case when moi = g.j1 then g.j2 else g.j1 end;
  select coalesce(json_agg(json_build_object(
      'k', m.k, 'lieu', l.lieu, 'pays', l.pays, 'lat', l.lat, 'lon', l.lon, 'titre', l.titre, 'source', l.source, 'url', l.url,
      'masque', l.masque, 'sites', l.sites, 'pop', l.pop,
      'date', l.date_txt, 'genre', l.genre, 'lire', l.lire, 'savoir', l.savoir, 'actuel', l.actuel, 'gallica', l.gallica,
      'moi', json_build_object('lat', a.lat, 'lon', a.lon, 'dist', a.dist, 'pts', coalesce(a.pts, 0)),
      'adv', case when _fait(b.repondu_le) and (g.mode = 'differe' or m.k <= g.resolues) then
               json_build_object('lat', b.lat, 'lon', b.lon, 'dist', b.dist, 'pts', coalesce(b.pts, 0)) end,
      'mult', _geo_mult(m.k), 'regle', m.k <= g.resolues) order by m.k), '[]') into res
    from (select u.id, u.k::int as k from unnest(g.manches) with ordinality u(id, k)) m
    join geo_lieux l on l.id = m.id
    join geo_reponses a on a.duel = g.id and a.manche = m.k and a.joueur = moi and a.repondu_le is not null
    left join geo_reponses b on b.duel = g.id and b.manche = m.k and b.joueur = adv;
  k := case when g.mode = 'direct' then g.resolues + 1 else null end;
  if k is not null and g.statut = 'en_cours' then
    select * into r from geo_reponses where duel = g.id and manche = k and joueur = moi;
    select * into o from geo_reponses where duel = g.id and manche = k and joueur = adv;
    reste := case when r.vu_le is not null then 60 - extract(epoch from now() - r.vu_le) end;
    if _fait(o.repondu_le) and reste is not null then reste := least(reste, 15 - extract(epoch from now() - o.repondu_le)); end if;
    cour := json_build_object('k', k, 'ouverte', r.vu_le is not null, 'repondu', r.repondu_le is not null,
      'adv_repondu', _fait(o.repondu_le), 'reste', greatest(0, floor(coalesce(reste, 60))));
  end if;
  return json_build_object('id', g.id, 'code', g.code, 'mode', g.mode, 'periode', g.periode, 'statut', g.statut, 'hasard', g.hasard,
    'n', array_length(g.manches, 1), 'resolues', g.resolues,
    'joues', (select count(*) from geo_reponses where duel = g.id and joueur = moi and repondu_le is not null),
    'adv_joues', (select count(*) from geo_reponses where duel = g.id and joueur = adv and _fait(repondu_le)),
    'pv', json_build_array(case when moi = g.j1 then g.pv1 else g.pv2 end, case when moi = g.j1 then g.pv2 else g.pv1 end),
    'moi', (select json_build_object('pseudo', pseudo, 'avatar', avatar) from joueurs where id = moi),
    'adv', coalesce((select json_build_object('pseudo', pseudo, 'avatar', avatar) from joueurs where id = adv),
             case when adv = _geo_robot() then json_build_object('pseudo', '🤖 Robot', 'avatar', null) end),
    'robot', adv = _geo_robot(),
    'gagnant', case when g.statut <> 'fini' then null when g.gagnant is null then 'egal' when g.gagnant = moi then 'moi' else 'adv' end,
    'manches', res, 'courante', cour);
end $$;

revoke all on function public.geo_etat(uuid) from public, anon;
grant execute on function public.geo_etat(uuid) to authenticated;
