-- Achats programmés (décision d'Eddy du 2/12/2026, après maquette). Rejouable.
--   · « à un cours » : investir quand le prix d'achat du mot descend sous / dépasse un seuil ;
--   · « à un moment » : investir à la première mise à jour des cours après une date et une heure choisies ;
--   · les points sont réservés dès la programmation (le solde ne bouge pas, mais `investir` refuse de les dépenser) ;
--   · valable 7 jours au plus et toujours avant la fin de la saison en cours ; à l'échéance, l'ordre tombe (points libérés) ;
--   · exécuté par alertes.py après chaque mise à jour (executer_achats_prog), notification au joueur.
-- À appliquer après correctifs.sql et saisons.sql : redéfinit `investir` (même corps que correctifs.sql + points réservés).

create table if not exists public.achats_prog (
  id       bigint generated always as identity primary key,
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
create index if not exists achats_prog_attente on public.achats_prog (statut) where statut = 'attente';
alter table public.achats_prog enable row level security;
drop policy if exists "mes achats programmes" on public.achats_prog;
create policy "mes achats programmes" on public.achats_prog for select to authenticated using (joueur = auth.uid());

-- points réservés par les achats programmés en attente d'un joueur
create or replace function public.reserve_achats(uid uuid) returns numeric
language sql stable security definer set search_path = public as $$
  select coalesce(sum(montant), 0) from achats_prog where joueur = uid and statut = 'attente'
$$;
revoke all on function public.reserve_achats(uuid) from public, anon, authenticated;

-- investir pour un joueur donné (même corps que `investir` de correctifs.sql, sans la vérification d'e-mail) — à garder identique
create or replace function public.investir_pour(uid uuid, t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare px numeric; b numeric; s numeric; q numeric;
begin
  if not exists (select 1 from titres where titre = t and statut = 'actif') then
    raise exception 'Ce mot est en cours de vérification : il sera disponible après validation.';
  end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  b := bonus_joueurs(pression(t, uid));
  px := prix_achat(t, uid);
  if px is null or px <= 0 then raise exception 'Titre inconnu'; end if;
  select solde into s from joueurs where id = uid for update;
  if s is null then raise exception 'Joueur introuvable'; end if;
  if s - reserve_achats(uid) < montant then raise exception 'Pas assez de points disponibles'; end if;
  q := montant / px;
  update joueurs set solde = solde - montant where id = uid;
  insert into positions (joueur, titre, quantite, investi, bonus_entree) values (uid, t, q, montant, b)
    on conflict (joueur, titre) do update
    set bonus_entree = (positions.quantite * positions.bonus_entree + excluded.quantite * excluded.bonus_entree)
                       / nullif(positions.quantite + excluded.quantite, 0),
        quantite = positions.quantite + excluded.quantite, investi = positions.investi + excluded.investi;
  insert into ordres (joueur, titre, sens, quantite, prix, montant) values (uid, t, 'investir', q, px, montant);
  perform verifier_badges(uid);
  return json_build_object('prix', px, 'montant', montant);
end $$;
revoke all on function public.investir_pour(uuid, text, numeric) from public, anon, authenticated;

-- investir (joueur) : comme correctifs.sql, en tenant compte des points réservés
create or replace function public.investir(t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r json; nouveaux json;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
  if exige_email() and not exists (select 1 from auth.users where id = uid and email_confirmed_at is not null) then
    raise exception 'Confirme d''abord ton adresse e-mail (clique sur le lien reçu) pour pouvoir investir.';
  end if;
  if reserve_achats(uid) > 0 and (select solde from joueurs where id = uid) - reserve_achats(uid) < round(montant) then
    raise exception 'Pas assez de points disponibles : % pts sont réservés pour tes achats programmés.', round(reserve_achats(uid));
  end if;
  r := investir_pour(uid, t, montant);
  select coalesce(json_agg(code), '[]'::json) into nouveaux from badges
    where joueur = uid and le > now() - interval '3 seconds';
  return (r::jsonb || jsonb_build_object('badges', nouveaux))::json;
end $$;
revoke all on function public.investir(text, numeric) from public, anon;
grant execute on function public.investir(text, numeric) to authenticated;

-- programmer un achat
create or replace function public.programmer_achat(t text, montant numeric, p_mode text, p_sens text default null,
                                                   p_seuil numeric default null, p_quand timestamptz default null) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); s numeric; fin timestamptz; exp timestamptz; i bigint;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
  if not exists (select 1 from titres where titre = t and statut = 'actif') then
    raise exception 'Ce mot est en cours de vérification : il sera disponible après validation.';
  end if;
  montant := round(montant);
  if montant is null or montant < 10 then raise exception 'Minimum : 10 points'; end if;
  if (select count(*) from achats_prog where joueur = uid and statut = 'attente') >= 20 then
    raise exception '20 achats programmés au plus en même temps';
  end if;
  select solde into s from joueurs where id = uid for update;
  if s - reserve_achats(uid) < montant then raise exception 'Pas assez de points disponibles'; end if;
  select x.fin into fin from saisons x where x.id = saison_courante();
  exp := least(now() + interval '7 days', coalesce(fin, now() + interval '7 days'));
  if p_mode = 'cours' then
    if p_sens not in ('sous', 'dessus') or p_seuil is null or p_seuil <= 0 then raise exception 'Choisis un cours'; end if;
    p_quand := null;
  elsif p_mode = 'moment' then
    if p_quand is null or p_quand < now() then raise exception 'Choisis une date à venir'; end if;
    if p_quand >= exp then raise exception 'Date trop lointaine : 7 jours au plus, avant la fin du mois'; end if;
    p_sens := null; p_seuil := null;
  else raise exception 'Mode inconnu'; end if;
  insert into achats_prog (joueur, titre, montant, mode, sens, seuil, quand, expire)
    values (uid, t, montant, p_mode, p_sens, round(p_seuil, 1), p_quand, exp) returning id into i;
  return json_build_object('id', i, 'expire', exp);
end $$;
revoke all on function public.programmer_achat(text, numeric, text, text, numeric, timestamptz) from public, anon;
grant execute on function public.programmer_achat(text, numeric, text, text, numeric, timestamptz) to authenticated;

create or replace function public.annuler_achat(i bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  update achats_prog set statut = 'annule', fini_le = now() where id = i and joueur = auth.uid() and statut = 'attente';
end $$;
revoke all on function public.annuler_achat(bigint) from public, anon;
grant execute on function public.annuler_achat(bigint) to authenticated;

-- exécution (serveur, après chaque mise à jour des cours) : faits, échecs et échéances, pour les notifications
create or replace function public.executer_achats_prog() returns json
language plpgsql security definer set search_path = public as $$
declare a record; px numeric; r json; res jsonb := '[]'::jsonb;
begin
  for a in select * from achats_prog where statut = 'attente' order by cree_le loop
    if now() >= a.expire then
      update achats_prog set statut = 'expire', fini_le = now() where id = a.id;
      res := res || jsonb_build_object('joueur', a.joueur, 'titre', a.titre, 'etat', 'expire', 'montant', a.montant);
      continue;
    end if;
    if a.mode = 'moment' then
      if now() < a.quand then continue; end if;
    else
      px := prix_achat(a.titre, a.joueur);
      if px is null or not ((a.sens = 'sous' and px <= a.seuil) or (a.sens = 'dessus' and px >= a.seuil)) then continue; end if;
    end if;
    update achats_prog set statut = 'fait', fini_le = now() where id = a.id;   -- libère sa réservation avant d'investir
    begin
      r := investir_pour(a.joueur, a.titre, a.montant);
      res := res || jsonb_build_object('joueur', a.joueur, 'titre', a.titre, 'etat', 'fait', 'montant', a.montant, 'prix', r->'prix');
    exception when others then
      update achats_prog set statut = 'echec', note = sqlerrm where id = a.id;
      res := res || jsonb_build_object('joueur', a.joueur, 'titre', a.titre, 'etat', 'echec', 'montant', a.montant, 'note', sqlerrm);
    end;
  end loop;
  return res::json;
end $$;
revoke all on function public.executer_achats_prog() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.executer_achats_prog() to service_role;
  end if;
end $$;

select 'achats-ok' as jeton, (select count(*) from public.achats_prog) as achats_programmes;
