-- STRILLO · revente automatique et achats programmés dans les portefeuilles de ligue (5/12/2026, demande d'Eddy). Rejouable.
-- Mêmes options qu'au portefeuille général (revente.sql, achats.sql) :
--   · revente auto : en % de l'investi, au cours du mot, à la valeur de la position, ou à une date (avant la fin de la ligue) ;
--   · achat programmé : à un cours (descend sous / dépasse) ou à un moment ; strilli de la ligue réservés ; 7 jours au plus,
--     jamais après la fin de la ligue ; rien ne se déclenche avant le départ de la ligue.
-- Exécuté par alertes.py (executer_ligues_auto) : message écrit dans `notifications` (type 'lg_auto'), envoyé comme les autres messages de ligue.
-- À appliquer après ligues3.sql : redéfinit investir_ligue et retirer_ligue (même corps, déplacé dans _investir_ligue_pour / _retirer_ligue_pour).

create table if not exists public.ligue_ordres_auto (
  ligue   bigint not null references public.ligues(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  titre   text not null,
  haut    numeric,
  bas     numeric,
  mode    text not null default 'pct' check (mode in ('pct', 'cours', 'pts', 'date')),
  quand   timestamptz,
  cree_le timestamptz not null default now(),
  primary key (ligue, joueur, titre)
);
alter table public.ligue_ordres_auto enable row level security;

create table if not exists public.ligue_achats_prog (
  id       bigint generated always as identity primary key,
  ligue    bigint not null references public.ligues(id) on delete cascade,
  joueur   uuid not null references public.joueurs(id) on delete cascade,
  titre    text not null,
  montant  numeric not null check (montant >= 10),
  mode     text not null check (mode in ('cours', 'moment')),
  sens     text check (sens in ('sous', 'dessus')),
  seuil    numeric,
  quand    timestamptz,
  expire   timestamptz not null,
  statut   text not null default 'attente' check (statut in ('attente', 'fait', 'annule', 'expire', 'echec')),
  note     text,
  cree_le  timestamptz not null default now(),
  fini_le  timestamptz
);
create index if not exists ligue_achats_prog_attente on public.ligue_achats_prog (statut) where statut = 'attente';
alter table public.ligue_achats_prog enable row level security;

create or replace function public.reserve_ligue(lid bigint, uid uuid) returns numeric
language sql stable security definer set search_path = public as $$
  select coalesce(sum(montant), 0) from ligue_achats_prog where ligue = lid and joueur = uid and statut = 'attente'
$$;
revoke all on function public.reserve_ligue(bigint, uuid) from public, anon, authenticated;

-- investir / revendre dans une ligue pour un joueur donné (corps repris de ligues3.sql)
create or replace function public._investir_ligue_pour(uid uuid, lid bigint, t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare l record; px numeric; s numeric; q numeric;
begin
  if not exists (select 1 from ligue_membres where ligue = lid and joueur = uid) then raise exception 'Tu ne fais pas partie de cette ligue.'; end if;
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
  if s - reserve_ligue(lid, uid) < montant then
    raise exception 'Pas assez de points dans ton portefeuille de ligue%.',
      case when reserve_ligue(lid, uid) > 0 then ' (' || round(reserve_ligue(lid, uid)) || ' pts réservés pour tes achats programmés)' else '' end;
  end if;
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

create or replace function public._retirer_ligue_pour(uid uuid, lid bigint, t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
declare pos record; px numeric; valeur numeric; part numeric; q numeric; recu numeric;
begin
  perform _ligue_ouverte(lid);
  select * into pos from ligue_positions where ligue = lid and joueur = uid and titre = t for update;
  if pos is null or pos.quantite <= 0 then raise exception 'Tu ne détiens pas ce mot dans cette ligue.'; end if;
  px := prix(t, uid); valeur := pos.quantite * px;
  if montant is null or montant >= valeur - 0.5 then part := 1; else
    if montant < 10 then raise exception 'Minimum : 10 points'; end if;
    part := montant / valeur;
  end if;
  q := pos.quantite * part; recu := round(q * px);
  if part = 1 then
    delete from ligue_positions where ligue = lid and joueur = uid and titre = t;
    delete from ligue_ordres_auto where ligue = lid and joueur = uid and titre = t;
  else update ligue_positions set quantite = quantite - q, investi = investi * (1 - part) where ligue = lid and joueur = uid and titre = t; end if;
  update ligue_membres set solde = solde + recu where ligue = lid and joueur = uid;
  insert into ligue_ordres (ligue, joueur, titre, sens, quantite, prix, montant) values (lid, uid, t, 'retirer', q, px, recu);
  return json_build_object('prix', px, 'montant', recu, 'perf', round(recu / nullif(pos.investi * part, 0) - 1, 4));
end $$;
revoke all on function public._investir_ligue_pour(uuid, bigint, text, numeric), public._retirer_ligue_pour(uuid, bigint, text, numeric)
  from public, anon, authenticated;

create or replace function public.investir_ligue(lid bigint, t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
begin
  perform _membre(lid);
  return _investir_ligue_pour(auth.uid(), lid, t, montant);
end $$;

create or replace function public.retirer_ligue(lid bigint, t text, montant numeric default null) returns json
language plpgsql security definer set search_path = public as $$
begin
  perform _membre(lid);
  return _retirer_ligue_pour(auth.uid(), lid, t, montant);
end $$;

-- revente automatique (joueur) : p_haut et p_bas vides (hors mode date) = désactiver
create or replace function public.regler_auto_ligue(lid bigint, t text, p_haut numeric, p_bas numeric, p_mode text default 'pct',
                                                    p_quand timestamptz default null) returns void
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); pos record; px numeric; actuel numeric; m text := coalesce(p_mode, 'pct'); l record;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  if m <> 'date' and p_haut is null and p_bas is null then
    delete from ligue_ordres_auto where ligue = lid and joueur = uid and titre = t; return;
  end if;
  if l.terminee or now() >= l.fin then raise exception 'Cette ligue est terminée.'; end if;
  select quantite, investi into pos from ligue_positions where ligue = lid and joueur = uid and titre = t and quantite > 0;
  if pos.quantite is null then raise exception 'Tu ne détiens pas ce mot dans cette ligue.'; end if;
  if m = 'date' then
    if p_quand is null or p_quand < now() then raise exception 'Choisis une date à venir'; end if;
    if p_quand >= l.fin then raise exception 'Date trop lointaine : avant la fin de la ligue (%).',
      to_char(l.fin at time zone 'Europe/Paris', 'DD/MM à HH24"h"MI'); end if;
    insert into ligue_ordres_auto (ligue, joueur, titre, haut, bas, mode, quand) values (lid, uid, t, null, null, 'date', p_quand)
      on conflict (ligue, joueur, titre) do update set haut = null, bas = null, mode = 'date', quand = excluded.quand, cree_le = now();
    return;
  end if;
  if m not in ('pct', 'cours', 'pts') then raise exception 'Type de seuil inconnu'; end if;
  px := prix(t, uid);
  if m = 'pct' then
    if (p_haut is not null and not p_haut between 0.01 and 10) or (p_bas is not null and not p_bas between 0.01 and 0.95) then
      raise exception 'Seuils : de 1 à 1 000 %% à la hausse, de 1 à 95 %% à la baisse.';
    end if;
  else
    actuel := case when m = 'cours' then px else pos.quantite * px end;
    if p_haut is not null and p_haut <= actuel then raise exception 'Le seuil haut doit être au-dessus de la valeur actuelle (%).', round(actuel); end if;
    if p_bas is not null and (p_bas <= 0 or p_bas >= actuel) then raise exception 'Le seuil bas doit être en dessous de la valeur actuelle (%).', round(actuel); end if;
  end if;
  insert into ligue_ordres_auto (ligue, joueur, titre, haut, bas, mode, quand) values (lid, uid, t, p_haut, p_bas, m, null)
    on conflict (ligue, joueur, titre) do update set haut = excluded.haut, bas = excluded.bas, mode = excluded.mode, quand = null, cree_le = now();
end $$;

-- achat programmé (joueur)
create or replace function public.programmer_achat_ligue(lid bigint, t text, montant numeric, p_mode text, p_sens text default null,
                                                         p_seuil numeric default null, p_quand timestamptz default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); l record; s numeric; exp timestamptz; i bigint;
begin
  perform _membre(lid);
  select * into l from ligues where id = lid;
  if l.terminee or now() >= l.fin then raise exception 'Cette ligue est terminée.'; end if;
  if not exists (select 1 from titres where titre = t and statut = 'actif') then raise exception 'Ce mot n''est pas disponible.'; end if;
  if l.theme is not null and (select cat from titres where titre = t) is distinct from l.theme then
    raise exception 'Ce mot ne fait pas partie du thème de la ligue.';
  end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  if (select count(*) from ligue_achats_prog where ligue = lid and joueur = uid and statut = 'attente') >= 20 then
    raise exception '20 achats programmés au plus en même temps dans une ligue';
  end if;
  select solde into s from ligue_membres where ligue = lid and joueur = uid for update;
  if s - reserve_ligue(lid, uid) < montant then raise exception 'Pas assez de points disponibles dans ton portefeuille de ligue'; end if;
  exp := least(greatest(now(), l.debut) + interval '7 days', l.fin);
  if p_mode = 'cours' then
    if p_sens not in ('sous', 'dessus') or p_seuil is null or p_seuil <= 0 then raise exception 'Choisis un cours'; end if;
    p_quand := null;
  elsif p_mode = 'moment' then
    if p_quand is null or p_quand < now() then raise exception 'Choisis une date à venir'; end if;
    if p_quand >= exp then raise exception 'Date trop lointaine : 7 jours au plus, avant la fin de la ligue'; end if;
    p_sens := null; p_seuil := null;
  else raise exception 'Mode inconnu'; end if;
  insert into ligue_achats_prog (ligue, joueur, titre, montant, mode, sens, seuil, quand, expire)
    values (lid, uid, t, montant, p_mode, p_sens, round(p_seuil, 1), p_quand, exp) returning id into i;
  return json_build_object('id', i, 'expire', exp);
end $$;

create or replace function public.annuler_achat_ligue(i bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  update ligue_achats_prog set statut = 'annule', fini_le = now() where id = i and joueur = auth.uid() and statut = 'attente';
end $$;

-- ce que la page affiche : mes reventes auto, mes achats programmés en attente, mes strilli réservés
create or replace function public.ligue_autos(lid bigint) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform _membre(lid);
  return json_build_object(
    'autos', (select coalesce(json_agg(json_build_object('titre', titre, 'haut', haut, 'bas', bas, 'mode', mode, 'quand', quand)), '[]'::json)
              from ligue_ordres_auto where ligue = lid and joueur = auth.uid()),
    'achats', (select coalesce(json_agg(json_build_object('id', id, 'titre', titre, 'montant', montant, 'mode', mode, 'sens', sens,
                                                          'seuil', seuil, 'quand', quand, 'expire', expire) order by cree_le), '[]'::json)
               from ligue_achats_prog where ligue = lid and joueur = auth.uid() and statut = 'attente'),
    'reserve', reserve_ligue(lid, auth.uid()));
end $$;

revoke all on function public.regler_auto_ligue(bigint, text, numeric, numeric, text, timestamptz),
  public.programmer_achat_ligue(bigint, text, numeric, text, text, numeric, timestamptz),
  public.annuler_achat_ligue(bigint), public.ligue_autos(bigint) from public, anon;
grant execute on function public.regler_auto_ligue(bigint, text, numeric, numeric, text, timestamptz),
  public.programmer_achat_ligue(bigint, text, numeric, text, text, numeric, timestamptz),
  public.annuler_achat_ligue(bigint), public.ligue_autos(bigint) to authenticated;

-- serveur (alertes.py, après chaque mise à jour) : reventes et achats des ligues en cours ; messages écrits dans `notifications`
create or replace function public.executer_ligues_auto() returns integer
language plpgsql security definer set search_path = public as $$
declare a record; px numeric; perf numeric; x numeric; r json; n integer := 0; f text;
begin
  -- reventes automatiques (seulement entre le départ et la fin : à la fin, la clôture revend tout)
  for a in select oa.*, p.quantite, p.investi, l.nom from ligue_ordres_auto oa
           join ligue_positions p on p.ligue = oa.ligue and p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0
           join ligues l on l.id = oa.ligue and not l.terminee and l.debut <= now() and now() < l.fin loop
    px := prix(a.titre, a.joueur);
    perf := a.quantite * px / nullif(a.investi, 0) - 1;
    if perf is null then continue; end if;
    x := case a.mode when 'cours' then px when 'pts' then a.quantite * px else perf end;
    if (a.mode = 'date' and now() >= a.quand)
       or (a.mode <> 'date' and a.haut is not null and x >= a.haut)
       or (a.mode <> 'date' and a.bas is not null and x <= case when a.mode = 'pct' then -a.bas else a.bas end) then
      begin
        r := _retirer_ligue_pour(a.joueur, a.ligue, a.titre, null);
        insert into notifications (joueur, titre, texte, type) values (a.joueur, a.nom,
          '⏱ ' || replace(a.titre, '$', '') || ' revendu à ' || replace(to_char(perf * 100, 'FMSG990D0'), '.', ',') || ' % : '
          || round((r->>'montant')::numeric) || ' Ⓢ récupérés dans ' || a.nom || '.', 'lg_auto');
        n := n + 1;
      exception when others then null;
      end;
    end if;
  end loop;
  delete from ligue_ordres_auto oa where not exists
    (select 1 from ligue_positions p where p.ligue = oa.ligue and p.joueur = oa.joueur and p.titre = oa.titre and p.quantite > 0);

  -- achats programmés
  for a in select ap.*, l.nom, l.debut as l_debut, l.terminee, exists (select 1 from ligue_membres m where m.ligue = ap.ligue and m.joueur = ap.joueur) as membre
           from ligue_achats_prog ap join ligues l on l.id = ap.ligue where ap.statut = 'attente' order by ap.cree_le loop
    if not a.membre then
      update ligue_achats_prog set statut = 'annule', fini_le = now() where id = a.id; continue;
    end if;
    if now() >= a.expire or a.terminee then
      update ligue_achats_prog set statut = 'expire', fini_le = now() where id = a.id;
      insert into notifications (joueur, titre, texte, type) values (a.joueur, a.nom,
        '⏱ Achat programmé expiré sur ' || replace(a.titre, '$', '') || ' : tes ' || round(a.montant) || ' Ⓢ de ' || a.nom || ' sont de nouveau disponibles.', 'lg_auto');
      n := n + 1; continue;
    end if;
    if now() < a.l_debut then continue; end if;
    if a.mode = 'moment' then
      if now() < a.quand then continue; end if;
    else
      px := prix(a.titre, a.joueur);
      if px is null or not ((a.sens = 'sous' and px <= a.seuil) or (a.sens = 'dessus' and px >= a.seuil)) then continue; end if;
    end if;
    update ligue_achats_prog set statut = 'fait', fini_le = now() where id = a.id;   -- libère sa réservation avant d'investir
    begin
      r := _investir_ligue_pour(a.joueur, a.ligue, a.titre, a.montant);
      f := '⏱ Achat programmé fait : ' || round(a.montant) || ' Ⓢ sur ' || replace(a.titre, '$', '') || ' au cours de ' || round((r->>'prix')::numeric) || ' dans ' || a.nom || '.';
    exception when others then
      update ligue_achats_prog set statut = 'echec', note = sqlerrm where id = a.id;
      f := '⏱ Achat programmé non passé sur ' || replace(a.titre, '$', '') || ' : ' || sqlerrm;
    end;
    insert into notifications (joueur, titre, texte, type) values (a.joueur, a.nom, f, 'lg_auto');
    n := n + 1;
  end loop;
  return n;
end $$;
revoke all on function public.executer_ligues_auto() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.executer_ligues_auto() to service_role;
  end if;
end $$;

select 'ligues-auto-ok' as jeton, (select count(*) from public.ligue_ordres_auto) as reventes, (select count(*) from public.ligue_achats_prog) as achats;
