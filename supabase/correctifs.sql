-- STRILLO · correctifs décidés le 30/11/2026 après les audits (à exécuter après vivant.sql). Rejouable.
--   A. série de jours : 50 pts par jour joué, sur les 30 premiers jours de jeu (1 500 pts max)
--   B. bonus joueurs visible mais non encaissable ; e-mail confirmé obligatoire ; « joueurs actifs » plus stricts
--   C. mots sensibles : mise en attente, validation par l'administrateur, exclusion du FLASH / top / gong / notifications
--   E. mesures de rétention : événements + tableau de bord administrateur
-- (D, le plancher à remontée progressive, est dans avancer_titre, univers.sql)

-- ═════════════ A. Série de jours ═════════════
-- +50 pts par jour de série (jours consécutifs) ; un jour manqué, la série repart au jour 1, les points
-- déjà gagnés restent. Plafond : 30 jours payés sur toute la vie du joueur, soit 1 500 pts.
alter table public.joueurs add column if not exists jours_bonus integer not null default 0;
create or replace function public.pointer() returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); jour date := (now() at time zone 'Europe/Paris')::date;
        n int; b int := 0; neuf boolean; deja int;
begin
  if uid is null then return null; end if;
  insert into presences values (uid, jour) on conflict do nothing;
  get diagnostics n = row_count; neuf := n > 0;
  select jours_bonus into deja from joueurs where id = uid;
  if neuf and deja < 30 then
    b := 50; deja := deja + 1;
    update joueurs set solde = solde + b, jours_bonus = deja where id = uid;
  end if;
  perform verifier_badges(uid);
  return json_build_object('serie', serie(uid), 'bonus', b, 'jours_payes', deja, 'jours_bonus', 30);
end $$;

-- ═════════════ Réglage bêta : confirmation d'e-mail non exigée (passer à true pour l'activer) ═════════════
create or replace function public.exige_email() returns boolean language sql immutable as $$ select false $$;

-- ═════════════ B. Bonus joueurs visible mais non encaissable ═════════════
-- Chaque position retient le bonus joueurs payé à l'achat (moyenne pondérée par la quantité).
-- À la revente et dans la valeur du portefeuille, on applique le plus petit des deux : le bonus actuel
-- (sans ses propres ordres) ou celui payé à l'achat. On ne gagne donc jamais sur l'élan créé par les autres
-- après son achat ; suivre la foule coûte quand l'élan retombe. La presse reste la seule source de gain.
alter table public.positions add column if not exists bonus_entree numeric not null default 0;

-- joueurs actifs : inscrits depuis plus de 24 h, au moins 3 ordres sur 7 jours (2 au minimum), e-mail confirmé si exigé
create or replace function public.echelle_joueurs() returns numeric
language sql stable security definer set search_path = public as $$
  select 3000 * sqrt(greatest(2, count(*)) / 2.0) from (
    select o.joueur from ordres o
      join joueurs j on j.id = o.joueur and j.cree_le < now() - interval '24 hours'
      join auth.users u on u.id = o.joueur and (not exige_email() or u.email_confirmed_at is not null)
    where o.cree_le > now() - interval '7 days'
    group by o.joueur having count(*) >= 3
  ) a
$$;

-- prix payé à l'achat : cours presse × (1 + bonus actuel, hors ses propres ordres)
create or replace function public.prix_achat(t text, j uuid) returns numeric
language sql stable security definer set search_path = public as $$
  select round(c.base * (1 + bonus_joueurs(pression(t, j))), 1) from cours c where c.titre = t
$$;

-- prix vu par un joueur (revente, valeur du portefeuille, classement) ; sans joueur : le cours public
create or replace function public.prix(t text, sans uuid default null) returns numeric
language sql stable security definer set search_path = public as $$
  select round(c.base * (1 + case when p.joueur is null then bonus_joueurs(pression(t, sans))
                                   else least(bonus_joueurs(pression(t, sans)), p.bonus_entree) end), 1)
  from cours c left join positions p on p.titre = c.titre and p.joueur = sans and p.quantite > 0
  where c.titre = t
$$;

create or replace function public.investir(t text, montant numeric) returns json
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); px numeric; b numeric; s numeric; q numeric; nouveaux json;
begin
  if uid is null then raise exception 'Connecte-toi pour jouer'; end if;
  if exige_email() and not exists (select 1 from auth.users where id = uid and email_confirmed_at is not null) then
    raise exception 'Confirme d''abord ton adresse e-mail (clique sur le lien reçu) pour pouvoir investir.';
  end if;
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
  if s < montant then raise exception 'Pas assez de points disponibles'; end if;
  q := montant / px;
  update joueurs set solde = solde - montant where id = uid;
  insert into positions (joueur, titre, quantite, investi, bonus_entree) values (uid, t, q, montant, b)
    on conflict (joueur, titre) do update
    set bonus_entree = (positions.quantite * positions.bonus_entree + excluded.quantite * excluded.bonus_entree)
                       / nullif(positions.quantite + excluded.quantite, 0),
        quantite = positions.quantite + excluded.quantite, investi = positions.investi + excluded.investi;
  insert into ordres (joueur, titre, sens, quantite, prix, montant) values (uid, t, 'investir', q, px, montant);
  perform verifier_badges(uid);
  select coalesce(json_agg(code), '[]'::json) into nouveaux from badges
    where joueur = uid and le > now() - interval '3 seconds';
  return json_build_object('prix', px, 'montant', montant, 'badges', nouveaux);
end $$;

-- ═════════════ C. Mots sensibles ═════════════
alter table public.titres add column if not exists statut text not null default 'actif'
  check (statut in ('actif', 'attente', 'refuse'));
alter table public.titres add column if not exists sensible boolean not null default false;
alter table public.titres add column if not exists motif text;

create table if not exists public.mots_drame (mot text primary key);
insert into public.mots_drame (mot) values
  (' mort '), (' morts '), (' morte '), (' mortes '), (' tue '), (' tuee '), (' tues '), (' tuees '), (' deces '),
  (' decede '), (' decedee '), (' disparu '), (' disparue '), (' disparition '), (' victime '), (' victimes '),
  (' meurtre '), (' assassinat '), (' assassine '), (' assassinee '), (' attentat '), (' attentats '), (' viol '),
  (' violee '), (' agression '), (' agresse '), (' agressee '), (' suicide '), (' noye '), (' noyade '),
  (' feminicide '), (' infanticide '),
  (' drame '), (' tragedie '), (' accident mortel '), (' sans vie '), (' obseques '), (' poignarde '), (' abattu '),
  (' enlevement '), (' pedocriminel '), (' inceste ')
on conflict do nothing;
-- la justice (procès, condamnation, mise en examen) n'est pas un drame : une personnalité publique jugée reste cotable
delete from public.mots_drame where mot in (' proces ', ' condamne ', ' condamnee ', ' mis en examen ', ' mise en examen ', ' interpelle ', ' garde a vue ');
alter table public.mots_drame enable row level security;

-- part des titres du mot (30 jours, 400 au plus) qui parlent d'un drame, nombre de sources distinctes connues
create or replace function public.analyser_mot(t text) returns json
language sql stable security definer set search_path = public as $$
  with ti as (select array(select '%' || e || '%' from unnest(expressions) e) as pats from titres where titre = t),
  a as (select p.texte, p.source from presse p, ti where p.texte like any (ti.pats) order by p.lot desc limit 400)
  select json_build_object(
    'articles', (select count(*) from a),
    'drame', round(coalesce((select count(*) filter (where exists (select 1 from mots_drame d where a.texte like '%' || d.mot || '%'))::numeric
                             / nullif(count(*), 0) from a), 0), 3),
    'sources', (select count(distinct source) from a where source is not null))
$$;

-- règle d'admission d'un mot nouveau :
--   · aucun article en 30 jours → en attente (peut-être une personne privée) ;
--   · 25 % ou plus de ses titres parlent d'un drame → sensible, et en attente si c'est 35 % ou plus ;
--   · nom en deux mots ou plus, 5 articles au plus, 2 sources au plus → en attente (personne privée probable).
create or replace function public.admettre(t text) returns text
language plpgsql security definer set search_path = public as $$
declare a json; n int; dr numeric; so int; mots int; st text := 'actif'; mo text := null;
begin
  a := analyser_mot(t); n := (a->>'articles')::int; dr := (a->>'drame')::numeric; so := (a->>'sources')::int;
  select coalesce(max(array_length(regexp_split_to_array(trim(e), ' '), 1)), 1) into mots
    from titres, unnest(expressions) e where titre = t;
  if n = 0 then st := 'attente'; mo := 'Aucun article en 30 jours';
  elsif dr >= 0.35 then st := 'attente'; mo := 'Sujet lié à un drame (' || round(dr * 100) || ' % des titres)';
  elsif mots >= 2 and n <= 5 and so <= 2 then st := 'attente'; mo := 'Personne privée possible (' || n || ' article(s), ' || so || ' source(s))';
  end if;
  update titres set statut = st, motif = mo, sensible = (dr >= 0.25) where titre = t;
  return st;
end $$;

-- coter : comme avant, puis admission
create or replace function public.coter(x text) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare
  uid uuid := auth.uid();
  e text := normaliser(x);
  existant record;
  n integer;
  nom text;
  st text;
begin
  if uid is null then raise exception 'Connecte-toi pour coter un titre'; end if;
  if length(trim(e)) < 2 then raise exception 'Tape au moins 2 lettres'; end if;
  if length(e) > 42 then raise exception 'Trop long : 40 caractères maximum'; end if;

  select titre, statut into existant from titres where e = any (expressions) limit 1;
  if existant.titre is not null then
    if existant.statut = 'refuse' then
      raise exception 'Ce sujet ne peut pas être coté (règles STRILLO : pas de victimes, de drames ni de personnes privées).';
    end if;
    return json_build_object('titre', existant.titre, 'nouveau', false, 'attente', existant.statut = 'attente');
  end if;

  if exists (select 1 from liste_noire b where e like '%' || b.expression || '%' or b.expression like '%' || e || '%') then
    raise exception 'Ce sujet ne peut pas être coté (règles STRILLO : pas de victimes, de drames ni de personnes privées).';
  end if;

  select count(*) into n from presse where texte like '%' || e || '%';

  if (select count(*) from titres where cree_par = uid and cree_le > now() - interval '1 day') >= 20 then
    raise exception 'Maximum 20 nouveaux titres par jour et par joueur.';
  end if;

  nom := '$' || upper(left(regexp_replace(trim(x), '\s+', ' ', 'g'), 30));
  if exists (select 1 from titres where titre = nom) then
    raise exception 'Un titre % existe déjà sous une autre forme.', nom;
  end if;
  insert into titres (titre, expressions, cree_par) values (nom, array[e], uid);
  update titres set cat = deviner_cat(nom) where titre = nom;
  perform avancer_titre(nom);
  st := admettre(nom);
  return json_build_object('titre', nom, 'nouveau', true, 'articles', n, 'attente', st = 'attente');
end $$;

-- la cote publique ne montre que les mots admis ; « sensible » sert à les écarter du FLASH, du top, etc.
create or replace view public.cotes as
  select c.titre, c.cat, c.base, prix(c.titre) as prix, c.var24h, c.mentions24h, c.maj, c.var1h,
         round(bonus_joueurs(pression(c.titre)), 4) as joueurs, t.sensible
  from public.cours c join public.titres t on t.titre = c.titre
  where t.statut = 'actif';
grant select on public.cotes to anon, authenticated;

-- file de validation (administrateur)
create or replace function public.est_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select admin from joueurs where id = auth.uid()), false)
$$;

create or replace function public.mots_en_attente() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.cree_le desc), '[]'::json) from (
    select t.titre, t.motif, t.cree_le, j.pseudo as par, analyser_mot(t.titre) as stats,
           (select json_agg(p.titre) from (select p.titre from presse p
              where p.titre is not null and p.texte like any (array(select '%' || e || '%' from unnest(t.expressions) e))
              order by p.lot desc limit 5) p) as exemples
    from titres t left join joueurs j on j.id = t.cree_par
    where t.statut = 'attente') x);
end $$;

create or replace function public.valider_mot(t text, ok boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  if ok then
    update titres set statut = 'actif' where titre = t;
  else
    update titres set statut = 'refuse' where titre = t;
    insert into liste_noire (expression)
      select e from titres, unnest(expressions) e where titre = t
      on conflict do nothing;
  end if;
end $$;

-- le bandeau et les alertes ignorent les mots sensibles ou non admis
create or replace function public.bandeau() returns table (titre text, var24h numeric, article text, source text, url text)
language sql stable security definer set search_path = public as $$
  with m as (
    select c.titre, c.var24h from cours c join titres t on t.titre = c.titre
    where c.var24h is not null and coalesce(c.mentions24h, 0) >= 3 and t.statut = 'actif' and not t.sensible
    order by abs(c.var24h) desc limit 12
  )
  select m.titre, m.var24h, a.titre, a.source, a.url
  from m cross join lateral (
    select p.titre, p.source, p.url from presse p, titres ti
    where ti.titre = m.titre and p.titre is not null and p.lot > now() - interval '2 days'
      and p.texte like any (array(select '%' || e || '%' from unnest(ti.expressions) e))
    order by p.lot desc limit 1
  ) a
  order by abs(m.var24h) desc
$$;

create or replace function public.alertes_a_envoyer() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x), '[]'::json) from (
    select p.joueur, c.titre, c.var1h
    from positions p join cours c on c.titre = p.titre join titres t on t.titre = c.titre
    where p.quantite > 0 and abs(c.var1h) >= 0.10 and t.statut = 'actif' and not t.sensible
      and exists (select 1 from abonnements_push a where a.joueur = p.joueur)
      and not exists (select 1 from notifications n where n.joueur = p.joueur and n.titre = c.titre
                      and n.cree_le > now() - interval '6 hours')
  ) x
$$;

-- mots en attente pas encore signalés à l'administrateur (notification sur son téléphone)
create or replace function public.attente_a_signaler() returns json
language sql stable security definer set search_path = public as $$
  select coalesce(json_agg(x), '[]'::json) from (
    select j.id as joueur, t.titre, t.motif
    from titres t cross join joueurs j
    where t.statut = 'attente' and j.admin
      and not exists (select 1 from notifications n where n.joueur = j.id and n.titre = t.titre)
  ) x
$$;

-- ═════════════ E. Mesures de rétention ═════════════
create table if not exists public.evenements (
  id      bigint generated always as identity primary key,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  type    text not null check (type in ('ouverture', 'fiche', 'notif', 'partage', 'recherche')),
  titre   text,
  cree_le timestamptz not null default now()
);
create index if not exists evenements_date on public.evenements (cree_le desc);
alter table public.evenements enable row level security;

create or replace function public.noter(p_type text, p_titre text default null) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then return; end if;
  -- au plus un événement identique par minute (pas de gonflage par rechargement)
  if exists (select 1 from evenements where joueur = auth.uid() and type = p_type and titre is not distinct from p_titre
             and cree_le > now() - interval '1 minute') then return; end if;
  insert into evenements (joueur, type, titre) values (auth.uid(), p_type, left(p_titre, 60));
end $$;

create or replace function public.tableau_bord() returns json
language plpgsql stable security definer set search_path = public as $$
declare r json;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  with jours as (select generate_series((now() at time zone 'Europe/Paris')::date - 13,
                                        (now() at time zone 'Europe/Paris')::date, '1 day')::date as jour),
  insc as (select id, (cree_le at time zone 'Europe/Paris')::date as j0 from joueurs)
  select json_build_object(
    'inscrits', (select count(*) from joueurs),
    'actifs_jour', (select count(*) from presences where jour = (now() at time zone 'Europe/Paris')::date),
    'actifs_semaine', (select count(distinct joueur) from presences where jour > (now() at time zone 'Europe/Paris')::date - 7),
    'ayant_investi', (select count(distinct joueur) from ordres),
    'par_jour', (select json_agg(json_build_object(
        'jour', jours.jour,
        'joueurs', (select count(*) from presences p where p.jour = jours.jour),
        'inscriptions', (select count(*) from insc where insc.j0 = jours.jour),
        'ordres', (select count(*) from ordres o where (o.cree_le at time zone 'Europe/Paris')::date = jours.jour),
        'fiches', (select count(*) from evenements e where e.type = 'fiche' and (e.cree_le at time zone 'Europe/Paris')::date = jours.jour),
        'notifs', (select count(*) from evenements e where e.type = 'notif' and (e.cree_le at time zone 'Europe/Paris')::date = jours.jour),
        'messages', (select count(*) from messages m where (m.cree_le at time zone 'Europe/Paris')::date = jours.jour)
      ) order by jours.jour desc) from jours),
    -- rétention : part des inscrits d'un jour revenus 1, 7 et 30 jours après (seulement quand ce jour est passé)
    'cohortes', (select json_agg(c order by c.j0 desc) from (
        select insc.j0, count(*) as inscrits,
          case when insc.j0 + 1 <= (now() at time zone 'Europe/Paris')::date then
            round(100.0 * count(*) filter (where exists (select 1 from presences p where p.joueur = insc.id and p.jour = insc.j0 + 1)) / count(*)) end as j1,
          case when insc.j0 + 7 <= (now() at time zone 'Europe/Paris')::date then
            round(100.0 * count(*) filter (where exists (select 1 from presences p where p.joueur = insc.id and p.jour between insc.j0 + 6 and insc.j0 + 8)) / count(*)) end as j7,
          case when insc.j0 + 30 <= (now() at time zone 'Europe/Paris')::date then
            round(100.0 * count(*) filter (where exists (select 1 from presences p where p.joueur = insc.id and p.jour between insc.j0 + 28 and insc.j0 + 32)) / count(*)) end as j30
        from insc group by insc.j0) c),
    'mots_vus', (select json_agg(x) from (select titre, count(*) as vues from evenements
        where type = 'fiche' and cree_le > now() - interval '7 days' group by titre order by 2 desc limit 10) x)
  ) into r;
  return r;
end $$;

-- ═════════════ Droits ═════════════
revoke all on function public.prix_achat(text, uuid), public.analyser_mot(text), public.admettre(text),
  public.attente_a_signaler() from public, anon, authenticated;
revoke all on function public.mots_en_attente(), public.valider_mot(text, boolean), public.noter(text, text),
  public.tableau_bord(), public.est_admin() from public, anon;
grant execute on function public.mots_en_attente(), public.valider_mot(text, boolean), public.noter(text, text),
  public.tableau_bord(), public.est_admin(), public.investir(text, numeric), public.coter(text), public.pointer()
  to authenticated;
grant execute on function public.prix(text, uuid), public.echelle_joueurs() to anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.attente_a_signaler(), public.alertes_a_envoyer(), public.admettre(text),
      public.analyser_mot(text) to service_role;
  end if;
end $$;

-- marquage des mots déjà cotés : « sensible » seulement (ils restent admis)
update public.titres t set sensible = ((analyser_mot(t.titre)->>'drame')::numeric >= 0.25) where t.statut = 'actif';
