-- STRILLO · ligues entre amis : durée choisie à la création (4/12 au soir, décisions d'Eddy après maquette
-- https://claude.ai/artifact/LMVm1dDWVDuygX2vDwuZXS). Rejouable. À appliquer après ligues.sql et ligues2.sql.
--   · durée : week-end (créé du lundi au jeudi → départ vendredi 18 h ; sinon tout de suite ; fin dimanche 22 h), 1 semaine
--     (fin 7 jours plus tard à 22 h), 1 mois (30 jours plus tard à 22 h) ou date de fin libre (1 h à 8 semaines) ;
--   · on n'investit et on ne joue un bonus qu'entre le départ et la fin ; 5 bonus pour toute la ligue ;
--   · à la fin, la ligue s'arrête : positions revendues au cours de la fin, classement figé (ligue_resultats, saison = 'm' || manche),
--     notification ; l'organisateur peut relancer (même groupe, nouvelle durée, 10 000 pts chacun) ;
--   · plus de remise à zéro le 1er du mois (cloturer_ligues ne fait plus rien) ; rappel 2 h avant la fin ; annonce du départ.

alter table public.ligues add column if not exists debut timestamptz;
alter table public.ligues add column if not exists fin timestamptz;
alter table public.ligues add column if not exists duree text;
alter table public.ligues add column if not exists terminee boolean not null default false;
alter table public.ligues add column if not exists manche integer not null default 1;
alter table public.ligues add column if not exists rappel_le timestamptz;
alter table public.ligues add column if not exists depart_annonce boolean not null default false;
-- ligues existantes : jusqu'à la fin de décembre
update public.ligues set debut = cree_le, fin = timestamp '2027-01-01 00:00' at time zone 'Europe/Paris', duree = 'mois', depart_annonce = true
  where debut is null;

-- dates d'une ligue selon la durée choisie
create or replace function public._dates_ligue(p_duree text, p_fin timestamptz default null)
returns table (debut timestamptz, fin timestamptz) language plpgsql stable set search_path = public as $$
declare n timestamp := now() at time zone 'Europe/Paris'; d int := extract(isodow from n)::int; j date;
begin
  if p_duree = 'weekend' then
    if d in (5, 6) or (d = 7 and n::time < time '21:00') then
      debut := now(); j := n::date + (7 - d);
    else
      j := n::date + case when d = 7 then 5 else 5 - d end;
      debut := (j + time '18:00') at time zone 'Europe/Paris'; j := j + 2;
    end if;
    fin := (j + time '22:00') at time zone 'Europe/Paris';
  elsif p_duree = 'semaine' then debut := now(); fin := ((n::date + 7) + time '22:00') at time zone 'Europe/Paris';
  elsif p_duree = 'mois' then debut := now(); fin := ((n::date + 30) + time '22:00') at time zone 'Europe/Paris';
  elsif p_duree = 'libre' then
    if p_fin is null or p_fin < now() + interval '1 hour' then raise exception 'Choisis une date de fin dans plus d''une heure.'; end if;
    if p_fin > now() + interval '56 days' then raise exception 'Une ligue dure 8 semaines au plus.'; end if;
    debut := now(); fin := p_fin;
  else raise exception 'Durée inconnue.';
  end if;
  return next;
end $$;

-- ordres et bonus : seulement entre le départ et la fin
create or replace function public._ligue_ouverte(lid bigint) returns void
language plpgsql stable security definer set search_path = public as $$
declare l record;
begin
  select * into l from ligues where id = lid;
  if l.terminee or now() >= l.fin then raise exception 'Cette ligue est terminée.'; end if;
  if now() < l.debut then
    raise exception 'La ligue commence le %.', to_char(l.debut at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI');
  end if;
end $$;
revoke all on function public._ligue_ouverte(bigint), public._dates_ligue(text, timestamptz) from public, anon, authenticated;

drop function if exists public.creer_ligue(text, text, text, text);
create or replace function public.creer_ligue(p_nom text, p_emo text default '🏆', p_theme text default null, p_porte text default 'ligue',
                                              p_duree text default 'semaine', p_fin timestamptz default null)
returns json language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); n text := btrim(coalesce(p_nom, '')); lid bigint; c text; dt record;
begin
  if uid is null then raise exception 'Connecte-toi pour créer une ligue.'; end if;
  if not ligues_acces() then raise exception 'Les ligues arrivent bientôt.'; end if;
  if char_length(n) < 2 or char_length(n) > 30 then raise exception 'Le nom doit faire entre 2 et 30 caractères.'; end if;
  if p_theme is not null and p_theme not in ('politique', 'monde', 'société', 'entreprises', 'tech', 'sport', 'culture') then
    raise exception 'Thème inconnu.';
  end if;
  if (select count(*) from ligues where organisateur = uid and not terminee) >= 10 then raise exception 'Tu organises déjà 10 ligues en cours.'; end if;
  select * into dt from _dates_ligue(p_duree, p_fin);
  c := _code_ligue();
  insert into ligues (nom, emo, theme, porte, code, organisateur, debut, fin, duree, depart_annonce)
    values (filtrer(n), left(coalesce(nullif(p_emo, ''), '🏆'), 8), p_theme, 'ligue', c, uid, dt.debut, dt.fin, p_duree, dt.debut <= now())
    returning id into lid;
  insert into ligue_membres (ligue, joueur, solde) values (lid, uid, 10000);
  insert into ligue_messages (ligue, texte) values (lid, '🏁 Ligue créée par ' || (select pseudo from joueurs where id = uid)
    || ' · ' || case when dt.debut > now() then 'départ le ' || to_char(dt.debut at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI') || ', ' else '' end
    || 'fin le ' || to_char(dt.fin at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI'));
  return json_build_object('id', lid, 'code', c, 'debut', dt.debut, 'fin', dt.fin);
end $$;

-- relancer une ligue terminée : même groupe, nouvelle durée, tout le monde repart à 10 000 pts et 5 bonus
create or replace function public.relancer_ligue(lid bigint, p_duree text, p_fin timestamptz default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; dt record;
begin
  select * into l from ligues where id = lid;
  if l.organisateur is distinct from uid then raise exception 'Seul l''organisateur peut relancer la ligue.'; end if;
  if not l.terminee then raise exception 'La ligue n''est pas encore terminée.'; end if;
  select * into dt from _dates_ligue(p_duree, p_fin);
  delete from ligue_positions where ligue = lid;
  update ligue_membres set solde = 10000 where ligue = lid;
  update ligues set debut = dt.debut, fin = dt.fin, duree = p_duree, terminee = false, manche = manche + 1, rappel_le = null,
                    depart_annonce = dt.debut <= now() where id = lid;
  insert into ligue_messages (ligue, texte) values (lid, '🔁 Nouvelle ligue lancée par ' || (select pseudo from joueurs where id = uid)
    || ' : tout le monde repart à 10 000 pts · fin le ' || to_char(dt.fin at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI'));
  insert into notifications (joueur, titre, texte, type)
    select m.joueur, l.nom, '🔁 ' || l.nom || ' repart ! 10 000 pts et 5 bonus · fin le '
           || to_char(dt.fin at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI') || '.', 'lg_relance'
    from ligue_membres m where m.ligue = lid and m.joueur <> uid;
  return json_build_object('debut', dt.debut, 'fin', dt.fin);
end $$;

-- serveur (alertes.py, à chaque passage) : annonce des départs, rappel 2 h avant la fin, clôture des ligues finies
create or replace function public.cloturer_ligues_finies() returns integer
language plpgsql security definer set search_path = public as $$
declare l record; p record; px numeric; n integer := 0; s text;
begin
  for l in select * from ligues where not depart_annonce and debut <= now() and not terminee loop
    update ligues set depart_annonce = true where id = l.id;
    insert into ligue_messages (ligue, texte) values (l.id, '🏁 C''est parti ! 10 000 pts et 5 bonus chacun.');
    insert into notifications (joueur, titre, texte, type)
      select m.joueur, l.nom, '🏁 ' || l.nom || ' commence : 10 000 pts et 5 bonus, fin le '
             || to_char(l.fin at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI') || '.', 'lg_debut'
      from ligue_membres m where m.ligue = l.id;
  end loop;
  for l in select * from ligues where not terminee and rappel_le is null and debut <= now() and fin > now() and fin <= now() + interval '2 hours'
           and fin - debut > interval '12 hours' loop
    update ligues set rappel_le = now() where id = l.id;
    insert into notifications (joueur, titre, texte, type)
      select sc.jid, l.nom, '⏰ Plus que 2 h dans ' || l.nom || coalesce(' : tu es ' || z.rang || case when z.rang = 1 then 'er' else 'e' end || ' sur ' || z.nb, '') || '.', 'lg_rappel'
      from _scores_ligue(l.id) sc
      left join (select x.jid, (rank() over (order by x.pct desc))::int as rang, (count(*) over ())::int as nb from _scores_ligue(l.id) x where x.classe) z on z.jid = sc.jid;
  end loop;
  for l in select * from ligues where not terminee and fin <= now() loop
    s := 'm' || l.manche;
    -- positions revendues au cours de la fin
    for p in select * from ligue_positions where ligue = l.id and quantite > 0 loop
      px := coalesce(prix_a(p.titre, l.fin), prix(p.titre, p.joueur));
      update ligue_membres set solde = solde + round(p.quantite * px) where ligue = l.id and joueur = p.joueur;
      insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant, cree_le)
        values (l.id, p.joueur, p.titre, 'retirer', p.quantite, px, round(p.quantite * px), l.fin);
    end loop;
    delete from ligue_positions where ligue = l.id;
    insert into ligue_resultats (ligue, saison, joueur, rang, nb, pct)
      select l.id, s, z.jid, z.rang, z.nb, z.pct from (
        select sc.jid, sc.pct, (rank() over (order by sc.pct desc))::int as rang, (count(*) over ())::int as nb
        from _scores_ligue(l.id) sc where sc.classe) z
      on conflict do nothing;
    update ligues set terminee = true where id = l.id;
    insert into ligue_messages (ligue, texte)
      select l.id, '🏆 C''est fini ! ' || j.pseudo || ' remporte la ligue avec ' || replace(to_char(r.pct * 100, 'FMSG990D0'), '.', ',') || ' %.'
      from ligue_resultats r join joueurs j on j.id = r.joueur where r.ligue = l.id and r.saison = s and r.rang = 1 limit 1;
    insert into notifications (joueur, titre, texte, type)
      select m.joueur, l.nom,
             case when r.rang = 1 then '👑 Tu remportes ' || l.nom || ' avec ' || replace(to_char(r.pct * 100, 'FMSG990D0'), '.', ',') || ' % !'
                  when r.rang is not null then '🏁 ' || l.nom || ' est finie : tu termines ' || r.rang || 'e sur ' || r.nb || ' (' || replace(to_char(r.pct * 100, 'FMSG990D0'), '.', ',') || ' %).'
                  else '🏁 ' || l.nom || ' est finie. Regarde le classement final.' end,
             'lg_fin'
      from ligue_membres m left join ligue_resultats r on r.ligue = l.id and r.saison = s and r.joueur = m.joueur where m.ligue = l.id;
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.cloturer_ligues_finies() from public, anon, authenticated;

-- fin du mois : les ligues ont maintenant leur propre durée, plus rien à faire ici
create or replace function public.cloturer_ligues(s text) returns integer
language sql security definer set search_path = public as $$ select 0 $$;
revoke all on function public.cloturer_ligues(text) from public, anon, authenticated;

create or replace function public._bonus_cartes(lid bigint, j uuid, sid text default null) returns numeric
language sql stable security definer set search_path = public as $$
  with sa as (select debut, fin from ligues where id = lid)
  select coalesce((select sum(c.q * (case when now() < c.fin then prix(c.titre, j) else coalesce(prix_a(c.titre, c.fin), prix(c.titre, j)) end - c.px0))
                   from ligue_cartes c, sa where c.ligue = lid and c.joueur = j and c.carte = 'double' and not c.bloquee
                     and c.debut >= sa.debut and c.debut < sa.fin), 0)
       - coalesce((select sum(o.quantite * (prix(o.titre, j) - o.prix))
                   from ligue_cartes c join ligues l on l.id = c.ligue and l.porte = 'commun'
                   join ordres o on o.joueur = j and o.titre = c.titre and o.sens = 'investir' and o.cree_le between c.debut and c.fin, sa
                   where c.ligue = lid and c.cible = j and c.carte = 'gel' and not c.bloquee and c.debut >= sa.debut and c.debut < sa.fin), 0)
$$;
revoke all on function public._bonus_cartes(bigint, uuid, text) from public, anon, authenticated;

create or replace function public._scores_ligue(lid bigint, sid text default null)
returns table (jid uuid, valeur numeric, depart numeric, pct numeric, classe boolean)
language plpgsql stable security definer set search_path = public as $$
declare l record; sa text := coalesce(sid, saison_courante()); d0 timestamptz;
begin
  select * into l from ligues where id = lid;
  d0 := l.debut;
  if l.porte = 'commun' then
    return query
      select m.joueur, round(c.valeur + b.x), c.depart, round((c.valeur + b.x) / nullif(c.depart, 0) - 1, 4), c.jid is not null
      from ligue_membres m left join _calcul_saison(sa) c on c.jid = m.joueur, lateral (select _bonus_cartes(lid, m.joueur, sa) as x) b
      where m.ligue = lid;
  else
    return query
      select m.joueur, v.val, 10000::numeric, round(v.val / 10000 - 1, 4),
             exists (select 1 from ligue_ordres o where o.ligue = lid and o.joueur = m.joueur and o.cree_le >= d0)
      from ligue_membres m,
           lateral (select round(m.solde + coalesce((select sum(p.quantite * prix(p.titre, m.joueur)) from ligue_positions p
                                                    where p.ligue = lid and p.joueur = m.joueur and p.quantite > 0), 0)
                                 + _bonus_cartes(lid, m.joueur, sa)) as val) v
      where m.ligue = lid;
  end if;
end $$;
revoke all on function public._scores_ligue(bigint, text) from public, anon, authenticated;

create or replace function public._mots_differes(lid bigint, j uuid, retard interval default interval '24 hours') returns json
language sql stable security definer set search_path = public as $$
  with l as (select porte from ligues where id = lid),
  o as (
    select titre, sens, quantite, montant from ordres, l
     where l.porte = 'commun' and joueur = j and cree_le <= now() - retard
       and cree_le >= coalesce((select max(debut) from saisons where mode = 'remise' and debut <= now()), '-infinity')
    union all
    select titre, sens, quantite, montant from ligue_ordres, l
     where l.porte = 'ligue' and ligue = lid and joueur = j and cree_le <= now() - retard
       and cree_le >= (select debut from ligues where id = lid)
  ),
  g as (
    select titre, sum(case when sens = 'investir' then quantite else -quantite end) as q,
           sum(case when sens = 'investir' then montant end) / nullif(sum(case when sens = 'investir' then quantite end), 0) as pm
    from o group by titre
  )
  select coalesce(json_agg(json_build_object('t', titre, 'pct', round(prix(titre, j) / pm - 1, 4)) order by q * prix(titre, j) desc), '[]'::json)
  from (select * from g where q > 0.0001 and pm > 0 order by q * prix(titre, j) desc limit 8) x
$$;
revoke all on function public._mots_differes(bigint, uuid, interval) from public, anon, authenticated;

create or replace function public.apercu_ligue(p_code text) returns json
language sql stable security definer set search_path = public as $$
  select json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte,
    'membres', (select count(*) from ligue_membres m where m.ligue = l.id),
    'organisateur', (select pseudo from joueurs where id = l.organisateur),
    'debut', l.debut, 'fin', l.fin, 'duree', l.duree, 'terminee', l.terminee,
    'deja', exists (select 1 from ligue_membres m where m.ligue = l.id and m.joueur = auth.uid()))
  from ligues l where l.code = upper(replace(btrim(p_code), '-', ''))
$$;

create or replace function public.mes_ligues() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte, 'code', l.code,
    'orga', l.organisateur = auth.uid(), 'solde', m.solde,
    'debut', l.debut, 'fin', l.fin, 'duree', l.duree, 'terminee', l.terminee,
    'final', (select json_build_object('rang', r.rang, 'nb', r.nb, 'pct', r.pct) from ligue_resultats r where l.terminee and r.ligue = l.id and r.saison = 'm' || l.manche and r.joueur = auth.uid()),
    'mots', (select coalesce(json_agg(p.titre), '[]'::json) from ligue_positions p where p.ligue = l.id and p.joueur = auth.uid() and p.quantite > 0),
    'valeurs', (select coalesce(json_object_agg(p.titre, round(p.quantite * prix(p.titre, auth.uid()))), '{}'::json) from ligue_positions p
                where p.ligue = l.id and p.joueur = auth.uid() and p.quantite > 0),
    'membres', (select count(*) from ligue_membres x where x.ligue = l.id),
    'non_lus', (select count(*) from ligue_messages g where g.ligue = l.id and g.id > m.lu and g.joueur is distinct from auth.uid()),
    'rang', (select r from (select s.jid, rank() over (order by s.pct desc) r from _scores_ligue(l.id) s where s.classe) z where z.jid = auth.uid()))
    order by m.rejoint_le), '[]'::json)
  from ligue_membres m join ligues l on l.id = m.ligue where m.joueur = auth.uid()
$$;

create or replace function public.ligue_detail(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); r json; s text := saison_courante();
begin
  perform _membre(lid);
  select json_build_object(
    'ligue', (select json_build_object('id', id, 'nom', nom, 'emo', emo, 'theme', theme, 'porte', porte, 'code', code,
                                       'orga', organisateur = uid, 'organisateur', organisateur,
                                       'debut', debut, 'fin', fin, 'duree', duree, 'terminee', terminee, 'manche', manche) from ligues where id = lid),
    'resultats', (select coalesce(json_agg(json_build_object('jid', r.joueur, 'pseudo', j.pseudo, 'avatar', j.avatar, 'rang', r.rang, 'nb', r.nb, 'pct', r.pct)
                     order by r.rang), '[]'::json)
                  from ligue_resultats r join joueurs j on j.id = r.joueur, ligues l
                  where l.id = lid and l.terminee and r.ligue = lid and r.saison = 'm' || l.manche),
    'saison', (select json_build_object('id', id, 'debut', debut, 'fin', fin) from saisons where id = s),
    'membres', (select coalesce(json_agg(json_build_object('jid', j.id, 'pseudo', j.pseudo, 'avatar', j.avatar,
                   'valeur', sc.valeur, 'pct', sc.pct, 'classe', sc.classe, 'rang', z.rang,
                   'champion', false,
                   'nb_mots', (select count(*) from ligue_positions p where p.ligue = lid and p.joueur = j.id and p.quantite > 0),   -- 5/12 : en direct
                   'effets', (select coalesce(json_agg(distinct c.carte), '[]'::json) from ligue_cartes c where c.ligue = lid and not c.bloquee
                                and now() < c.fin and ((c.joueur = j.id and c.carte in ('double', 'brouillard')) or (c.cible = j.id and c.carte = 'gel'))),
                   'titre', (select r2.donnees->'titres'->>(j.id::text) from ligue_recaps r2 where r2.ligue = lid order by r2.semaine desc limit 1),
                   'espion', exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                       and not c.bloquee and now() < c.fin),
                   'cache', j.id <> uid and exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = j.id and c.carte = 'brouillard' and now() < c.fin)
                            and not exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                              and not c.bloquee and now() < c.fin),
                   'mots', case when j.id = uid then null
                                when exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.cible = j.id and c.carte = 'espion'
                                               and not c.bloquee and now() < c.fin) then _mots_differes(lid, j.id, interval '0')
                                when exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = j.id and c.carte = 'brouillard' and now() < c.fin) then null
                                else _mots_differes(lid, j.id) end)
                   order by sc.classe desc, sc.pct desc nulls last, j.pseudo), '[]'::json)
                 from _scores_ligue(lid) sc join joueurs j on j.id = sc.jid
                 left join (select x.jid, rank() over (order by x.pct desc) as rang from _scores_ligue(lid) x where x.classe) z on z.jid = sc.jid),
    'recap', (select json_build_object('semaine', semaine, 'donnees', donnees) from ligue_recaps where ligue = lid order by semaine desc limit 1),
    'cartes', json_build_object(
       'reste', 5 - (select count(*) from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.debut >= (select debut from ligues where id = lid)),
       'bouclier', exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.carte = 'bouclier' and c.fin is null),
       'gels', (select coalesce(json_agg(json_build_object('t', c.titre, 'fin', c.fin, 'par', (select pseudo from joueurs where id = c.joueur))), '[]'::json)
                from ligue_cartes c where c.ligue = lid and c.cible = uid and c.carte = 'gel' and not c.bloquee and now() < c.fin)),
    'moi', (select json_build_object('solde', m.solde, 'copie_le', m.copie_le,
              'positions', (select coalesce(json_agg(json_build_object('t', p.titre, 'q', p.quantite, 'investi', p.investi,
                              'valeur', round(p.quantite * prix(p.titre, uid))) order by p.quantite * prix(p.titre, uid) desc), '[]'::json)
                            from ligue_positions p where p.ligue = lid and p.joueur = uid and p.quantite > 0))
            from ligue_membres m where m.ligue = lid and m.joueur = uid)
  ) into r;
  return r;
end $$;

create or replace function public.investir_ligue(lid bigint, t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; px numeric; s numeric; q numeric;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  perform _ligue_ouverte(lid);
  if l.porte <> 'ligue' then raise exception 'Cette ligue utilise ton portefeuille habituel.'; end if;
  if not exists (select 1 from titres where titre = t and statut = 'actif') then raise exception 'Ce mot n''est pas disponible.'; end if;
  if l.theme is not null and (select cat from titres where titre = t) is distinct from l.theme then
    raise exception 'Ce mot ne fait pas partie du thème de la ligue.';
  end if;
  if exists (select 1 from ligue_cartes c where c.ligue = lid and c.cible = uid and c.carte = 'gel' and c.titre = t and not c.bloquee and now() < c.fin) then
    raise exception '🧊 Ce mot est gelé pour toi dans cette ligue jusqu''à %.', to_char((select max(fin) from ligue_cartes c where c.ligue = lid and c.cible = uid
      and c.carte = 'gel' and c.titre = t) at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI');
  end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  select solde into s from ligue_membres where ligue = lid and joueur = uid for update;
  if s < montant then raise exception 'Pas assez de points dans ton portefeuille de ligue.'; end if;
  px := prix(t, uid);
  if px is null or px <= 0 then raise exception 'Titre inconnu'; end if;
  q := montant / px;
  update ligue_membres set solde = solde - montant where ligue = lid and joueur = uid;
  insert into ligue_positions (ligue, joueur, titre, quantite, investi) values (lid, uid, t, q, montant)
    on conflict (ligue, joueur, titre) do update set quantite = ligue_positions.quantite + excluded.quantite,
                                                    investi = ligue_positions.investi + excluded.investi;
  insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, t, 'investir', q, px, montant);
  return json_build_object('prix', px, 'montant', montant);
end $$;

create or replace function public.retirer_ligue(lid bigint, t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); pos record; px numeric; valeur numeric; part numeric; q numeric; recu numeric;
begin
  perform _membre(lid);
  perform _ligue_ouverte(lid);
  select * into pos from ligue_positions where ligue = lid and joueur = uid and titre = t for update;
  if pos is null or pos.quantite <= 0 then raise exception 'Tu ne détiens pas ce mot dans cette ligue.'; end if;
  px := prix(t, uid); valeur := pos.quantite * px;
  if montant is null or montant >= valeur - 0.5 then part := 1; else
    if montant < 10 then raise exception 'Minimum : 10 points'; end if;
    part := montant / valeur;
  end if;
  q := pos.quantite * part; recu := round(q * px);
  if part = 1 then delete from ligue_positions where ligue = lid and joueur = uid and titre = t;
  else update ligue_positions set quantite = quantite - q, investi = investi * (1 - part) where ligue = lid and joueur = uid and titre = t; end if;
  update ligue_membres set solde = solde + recu where ligue = lid and joueur = uid;
  insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, t, 'retirer', q, px, recu);
  return json_build_object('prix', px, 'montant', recu);
end $$;

create or replace function public.jouer_carte(lid bigint, p_carte text, p_cible uuid default null, t text default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; moi_ text; cible_ text; q numeric; bouc bigint; bloque boolean := false; txt text; fin_ timestamptz;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  perform _ligue_ouverte(lid);
  if p_carte not in ('double', 'brouillard', 'bouclier', 'espion', 'gel') then raise exception 'Bonus inconnu.'; end if;
  if (select count(*) from ligue_cartes where ligue = lid and joueur = uid and debut >= l.debut) >= 5 then
    raise exception 'Tu as déjà joué tes 5 bonus dans cette ligue.';
  end if;
  moi_ := (select pseudo from joueurs where id = uid);
  if p_carte in ('espion', 'gel') then
    if p_cible is null or p_cible = uid or not exists (select 1 from ligue_membres where ligue = lid and joueur = p_cible) then raise exception 'Choisis un ami de la ligue.'; end if;
    cible_ := (select pseudo from joueurs where id = p_cible);
    select id into bouc from ligue_cartes where ligue = lid and joueur = p_cible and carte = 'bouclier' and fin is null order by debut limit 1;
    if bouc is not null then update ligue_cartes set fin = now() where id = bouc; bloque := true; end if;
  end if;
  if p_carte = 'gel' and (t is null or not exists (select 1 from titres where titre = t and statut = 'actif')) then raise exception 'Choisis un mot à geler.'; end if;
  if p_carte = 'double' then
    q := case when l.porte = 'ligue' then (select quantite from ligue_positions where ligue = lid and joueur = uid and titre = t)
              else (select quantite from positions where joueur = uid and titre = t) end;
    if coalesce(q, 0) <= 0 then raise exception 'Choisis un mot que tu détiens.'; end if;
  end if;
  if p_carte = 'bouclier' and exists (select 1 from ligue_cartes where ligue = lid and joueur = uid and carte = 'bouclier' and fin is null) then
    raise exception 'Ton bouclier est déjà prêt.';
  end if;
  fin_ := case p_carte when 'brouillard' then now() + interval '7 days' when 'bouclier' then null else now() + interval '24 hours' end;
  insert into ligue_cartes (ligue, joueur, carte, cible, titre, q, px0, fin, bloquee)
    values (lid, uid, p_carte, p_cible, t, q, case when p_carte = 'double' then prix(t, uid) end, fin_, bloque);
  txt := case p_carte
    when 'double' then '⚡ ' || moi_ || ' a doublé ' || replace(t, '$', '') || ' pour 24 h'
    when 'brouillard' then '🌫️ ' || moi_ || ' a caché son portefeuille pour 7 jours'
    when 'espion' then '🕵️ ' || moi_ || ' espionne ' || cible_ || ' pendant 24 h'
    when 'gel' then '🧊 ' || moi_ || ' a gelé ' || replace(t, '$', '') || ' pour ' || cible_ || ' pendant 24 h'
    else null end;
  if bloque then txt := '🛡️ Le bouclier de ' || cible_ || ' a arrêté le bonus de ' || moi_ || ' !'; end if;
  if txt is not null then insert into ligue_messages (ligue, texte) values (lid, txt); end if;
  if p_carte in ('espion', 'gel') then
    insert into notifications (joueur, titre, texte, type) values (p_cible, l.nom,
      case when bloque then '🛡️ Ton bouclier a arrêté ' || case p_carte when 'gel' then 'le Gel' else 'l''Espion' end || ' de ' || moi_ || '.'
           when p_carte = 'gel' then '🧊 ' || moi_ || ' t''a gelé ' || replace(t, '$', '') || ' pendant 24 h dans ' || l.nom || '. Riposte ?'
           else '🕵️ ' || moi_ || ' voit ton portefeuille en direct pendant 24 h dans ' || l.nom || '.' end, 'lg_carte');
  end if;
  return json_build_object('bloquee', bloque);
end $$;

create or replace function public.recap_ligues() returns integer
language plpgsql security definer set search_path = public as $$
declare l record; sem date := (date_trunc('week', now() at time zone 'Europe/Paris'))::date; d0 timestamptz := now() - interval '7 days';
        av jsonb; sc jsonb; ti jsonb; tete record; flair record; flop record; kami record; prud record; giro record; n integer := 0;
begin
  for l in select * from ligues where debut <= now() and not terminee and not exists (select 1 from ligue_recaps r where r.ligue = ligues.id and r.semaine = sem) loop
    if (select count(*) from ligue_membres where ligue = l.id) < 2 then continue; end if;
    av := coalesce((select donnees->'pct' from ligue_recaps where ligue = l.id order by semaine desc limit 1), '{}'::jsonb);
    sc := (select coalesce(jsonb_object_agg(jid::text, pct), '{}'::jsonb) from _scores_ligue(l.id) where classe);
    create temp table if not exists _r (jid uuid, pseudo text, pct numeric, evol numeric, nb int, gros numeric) on commit drop;
    truncate _r;
    insert into _r select s.jid, j.pseudo, s.pct, s.pct - coalesce((av->>(s.jid::text))::numeric, 0),
      (select count(*) from ordres o where l.porte = 'commun' and o.joueur = s.jid and o.cree_le >= d0)
        + (select count(*) from ligue_ordres o where l.porte = 'ligue' and o.ligue = l.id and o.joueur = s.jid and o.cree_le >= d0),
      greatest((select max(montant) from ordres o where l.porte = 'commun' and o.joueur = s.jid and o.cree_le >= d0 and o.sens = 'investir'),
               (select max(montant) from ligue_ordres o where l.porte = 'ligue' and o.ligue = l.id and o.joueur = s.jid and o.cree_le >= d0 and o.sens = 'investir'))
      from _scores_ligue(l.id) s join joueurs j on j.id = s.jid where s.classe;
    if not exists (select 1 from _r) then continue; end if;
    select * into tete from _r order by pct desc limit 1;
    select * into flair from _r order by evol desc limit 1;
    select * into flop from _r order by evol asc limit 1;
    select * into kami from _r where gros is not null order by gros desc limit 1;
    select * into prud from _r where nb > 0 order by abs(evol) asc limit 1;
    select * into giro from _r where nb > 0 order by nb desc limit 1;
    ti := jsonb_strip_nulls(jsonb_build_object());
    if flair.jid is not null and flair.evol > 0 then ti := ti || jsonb_build_object(flair.jid::text, 'Le Flair'); end if;
    if kami.jid is not null and not ti ? kami.jid::text then ti := ti || jsonb_build_object(kami.jid::text, 'Le Kamikaze'); end if;
    if prud.jid is not null and not ti ? prud.jid::text then ti := ti || jsonb_build_object(prud.jid::text, 'Le Prudent'); end if;
    if giro.jid is not null and giro.nb >= 3 and not ti ? giro.jid::text then ti := ti || jsonb_build_object(giro.jid::text, 'La Girouette'); end if;
    insert into ligue_recaps (ligue, semaine, donnees) values (l.id, sem, jsonb_build_object(
      'pct', sc, 'titres', ti,
      'tete', jsonb_build_object('pseudo', tete.pseudo, 'pct', tete.pct),
      'flair', case when flair.evol > 0 then jsonb_build_object('pseudo', flair.pseudo, 'evol', flair.evol) end,
      'flop', case when flop.evol < 0 then jsonb_build_object('pseudo', flop.pseudo, 'evol', flop.evol) end,
      'noms', (select jsonb_object_agg(jid::text, pseudo) from _r),
      'cartes', (select coalesce(jsonb_agg(jsonb_build_object('c', c.carte, 'par', (select pseudo from joueurs where id = c.joueur),
                   'sur', (select pseudo from joueurs where id = c.cible), 't', replace(c.titre, '$', ''))), '[]'::jsonb)
                 from ligue_cartes c where c.ligue = l.id and c.debut >= d0 and c.carte <> 'bouclier')));
    insert into ligue_messages (ligue, texte) values (l.id, '📋 Récap de la semaine : ' || tete.pseudo || ' mène'
      || coalesce(', coup de la semaine pour ' || case when flair.evol > 0 then flair.pseudo end, '') || '.');
    insert into notifications (joueur, titre, texte, type)
      select m.joueur, l.nom, '🏆 ' || l.nom || ' · ta semaine : ' || tete.pseudo || ' mène'
             || coalesce(', ' || case when flair.evol > 0 then flair.pseudo || ' a eu le meilleur flair' end, '')
             || coalesce('. Ton titre : ' || (ti->>(m.joueur::text)), '') || '.', 'lg_recap'
      from ligue_membres m where m.ligue = l.id;
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.recap_ligues() from public, anon, authenticated;

-- ligues2.sql, avec la fenêtre de la ligue au lieu du mois

-- Mes ordres dans une ligue (nombre d'achats, détail des achats, points sur la courbe du mot), mois en cours.
create or replace function public.ligue_mes_ordres(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform _membre(lid);
  return (select coalesce(json_agg(json_build_object('titre', o.titre, 'sens', o.sens, 'prix', o.prix, 'montant', o.montant, 'cree_le', o.cree_le)
                                   order by o.cree_le), '[]'::json)
          from ligue_ordres o where o.ligue = lid and o.joueur = auth.uid() and o.cree_le >= (select debut from ligues where id = lid));
end $$;

-- Courbe de la valeur de mon portefeuille de ligue : reconstituée depuis mes ordres et les courbes des mots.
-- Elle part du plus récent de : début du mois, arrivée dans la ligue, dernière copie du portefeuille général
-- (une copie remplace le portefeuille sans ordre de revente : avant elle, on ne sait pas reconstituer).
-- Un point par heure sur 7 jours, toutes les 3 h au-delà. Prix sans l'effet joueurs (le dernier point est la vraie valeur, ajoutée par la page).
create or replace function public.ma_courbe_ligue(lid bigint, jours int default 30) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); m record; d0 timestamptz; pas interval;
begin
  perform _membre(lid);
  select * into m from ligue_membres where ligue = lid and joueur = uid;
  d0 := greatest((select debut from ligues where id = lid), m.rejoint_le, coalesce(m.copie_le, '-infinity'), now() - make_interval(days => least(greatest(jours, 1), 56)));
  pas := case when now() - d0 <= interval '7 days' then interval '1 hour' else interval '3 hours' end;
  return (select coalesce(json_agg(json_build_array(extract(epoch from g.h)::bigint, v.total) order by g.h), '[]'::json)
    from generate_series(date_trunc('hour', d0) + interval '1 hour', date_trunc('hour', now()) - interval '1 hour', pas) g(h)
    cross join lateral (select round(m.solde
        + coalesce((select sum(case o.sens when 'investir' then o.montant else -o.montant end)
                    from ligue_ordres o where o.ligue = lid and o.joueur = uid and o.cree_le > g.h), 0)
        + coalesce((select sum(q.q * coalesce(prix_a(q.titre, g.h), 0)) from (
                      select o.titre, sum(case o.sens when 'investir' then o.quantite else -o.quantite end) as q
                      from ligue_ordres o where o.ligue = lid and o.joueur = uid and o.cree_le <= g.h
                        and o.cree_le >= coalesce(m.copie_le, '-infinity') - interval '1 minute'
                      group by o.titre) q where q.q > 0), 0)) as total) v);
end $$;

revoke all on function public.ligue_mes_ordres(bigint), public.ma_courbe_ligue(bigint, int) from public, anon;
grant execute on function public.ligue_mes_ordres(bigint), public.ma_courbe_ligue(bigint, int) to authenticated;

-- Fil des coups des amis sous le classement de la ligue (4/12 au soir, décision d'Eddy : « le direct va en dessous des
-- classements, ligue par ligue », avec 24 h de retard). Sans montants. Brouillard actif = coups cachés ; Espion actif sur
-- un ami = ses coups en direct, même sous Brouillard. Mes propres coups ne sont pas dans le fil (je les vois dans mon portefeuille). 7 jours, 40 lignes.
create or replace function public.ligue_fil(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid();
begin
  perform _membre(lid);
  return (select coalesce(json_agg(json_build_object('pseudo', x.pseudo, 'avatar', x.avatar, 't', x.titre, 'sens', x.sens, 'le', x.cree_le, 'direct', x.direct)
                                   order by x.cree_le desc), '[]'::json)
    from (select j.pseudo, j.avatar, o.titre, o.sens, o.cree_le, e.direct
          from ligue_ordres o join joueurs j on j.id = o.joueur
          cross join lateral (select exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = uid and c.carte = 'espion'
                                               and c.cible = o.joueur and not c.bloquee and now() < c.fin) as direct) e
          where o.ligue = lid and o.joueur <> uid and o.cree_le >= greatest((select debut from ligues where id = lid), now() - interval '7 days')
            and (e.direct or o.cree_le <= now() - interval '24 hours')
            and (e.direct or not exists (select 1 from ligue_cartes c where c.ligue = lid and c.joueur = o.joueur and c.carte = 'brouillard' and now() < c.fin))
          order by o.cree_le desc limit 40) x);
end $$;
revoke all on function public.ligue_fil(bigint) from public, anon;
grant execute on function public.ligue_fil(bigint) to authenticated;


grant execute on function public.creer_ligue(text, text, text, text, text, timestamptz), public.relancer_ligue(bigint, text, timestamptz)
  to authenticated;
