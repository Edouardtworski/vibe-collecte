-- Compteurs d'acquisition réparés (24/12, décision d'Eddy après l'étude « pas de nouveaux joueurs ») :
-- · une vraie personne = un visiteur sans compte qui a touché l'écran (les robots ouvrent la page sans y toucher) ;
-- · on note l'appareil (iPhone, Android, tablette, ordinateur) et le navigateur intégré d'une appli (Instagram…) ;
-- · on note les étapes de l'inscription : formulaire affiché, bouton Google touché, formulaire envoyé, erreur ;
-- · l'alerte « Présentation ouverte » ne part plus que pour une vraie personne.
-- Aucune donnée personnelle : toujours l'identifiant du téléphone tiré au hasard (strillo-visiteur).
-- Rejouable. À appliquer après visiteurs.sql et visites.sql. Ne redéfinit que arrivees_a_signaler (de visiteurs.sql).
alter table public.visiteurs add column if not exists touche boolean not null default false;      -- a touché l'écran
alter table public.visiteurs add column if not exists appareil text;                              -- iphone, android, tablette, ordi, autre
alter table public.visiteurs add column if not exists appli text;                                 -- navigateur intégré : insta, facebook, tiktok, linkedin, snapchat
alter table public.visiteurs add column if not exists etapes jsonb not null default '{}'::jsonb;  -- {"form": heure, "google": heure, "envoi": heure, "erreur": code, "joueur": heure}

-- page, sans compte : une étape du parcours d'un visiteur
--   arrivee (détail « appareil:appli »), touche, form, google, envoi, erreur (détail = code court),
--   joueur (un joueur déjà inscrit se connecte sur ce téléphone : il sort du compte des visiteurs)
create or replace function public.noter_etape(p_id text, p_etape text, p_detail text default null) returns void
language plpgsql security definer set search_path = public as $$
declare e text := lower(coalesce(p_etape, ''));
        d text := left(regexp_replace(lower(coalesce(p_detail, '')), '[^a-z0-9_:-]', '', 'g'), 40);
        h text := to_char(now() at time zone 'utc', 'YYYY-MM-DD"T"HH24:MI:SS"Z"');
begin
  if p_id is null or length(p_id) not between 10 and 40 then return; end if;
  if e not in ('arrivee', 'touche', 'form', 'google', 'envoi', 'erreur', 'joueur') then return; end if;
  if e = 'joueur' then                                                -- jamais de nouvelle ligne pour un joueur
    update visiteurs set etapes = etapes || jsonb_build_object('joueur', h) where id = p_id and not etapes ? 'joueur';
    return;
  end if;
  if not exists (select 1 from visiteurs where id = p_id) then
    if (select count(*) from visiteurs where vu_le > now() - interval '1 hour') > 200 then return; end if;   -- garde-fou
    insert into visiteurs (id, ecran) values (p_id, 0) on conflict (id) do nothing;   -- écran 0 : présentation pas (encore) ouverte
  end if;
  update visiteurs set
    appareil = case when e = 'arrivee' and split_part(d, ':', 1) in ('iphone', 'android', 'tablette', 'ordi', 'autre') then split_part(d, ':', 1) else appareil end,
    appli    = case when e = 'arrivee' and split_part(d, ':', 2) in ('insta', 'facebook', 'tiktok', 'linkedin', 'snapchat') then split_part(d, ':', 2) else appli end,
    touche   = touche or e in ('touche', 'google', 'envoi'),
    etapes   = case when e in ('form', 'google', 'envoi') and not etapes ? e then etapes || jsonb_build_object(e, h)
                    when e = 'erreur' then etapes || jsonb_build_object('erreur', coalesce(nullif(d, ''), 'autre'), 'erreur_le', h)
                    else etapes end
   where id = p_id;
end $$;

-- serveur (alertes.py) : ce qu'il faut signaler aux admins, puis marqué comme signalé
-- 24/12 : seulement les vraies personnes (écran touché) qui ont ouvert la présentation ; les autres ne sont jamais signalés
create or replace function public.arrivees_a_signaler() returns json
language plpgsql security definer set search_path = public as $$
declare v json; j json;
begin
  with s as (
    update visiteurs vi set signale = true
     where not vi.signale and vi.inscrit is null and vi.touche and vi.ecran >= 1 and not vi.etapes ? 'joueur'
       and vi.vu_le < now() - interval '5 minutes'
    returning vi.id, vi.vu_le, vi.ecran, vi.appareil, vi.appli, vi.etapes)
  select coalesce(json_agg(json_build_object('vu_le', s.vu_le, 'ecran', s.ecran, 'appareil', s.appareil, 'appli', s.appli,
           'source', (select w.source from visites w where w.visiteur = s.id order by w.le limit 1),
           'form', s.etapes ? 'form', 'google', s.etapes ? 'google', 'envoi', s.etapes ? 'envoi', 'erreur', s.etapes->>'erreur')
           order by s.vu_le), '[]') into v from s;
  -- le reste : inscrits, joueurs connus, et passages sans toucher l'écran au bout d'un jour (robots probables)
  update visiteurs set signale = true
   where not signale and (inscrit is not null or etapes ? 'joueur' or vu_le < now() - interval '1 day');
  select coalesce(json_agg(json_build_object('pseudo', x.pseudo, 'cree_le', x.cree_le,
           'vu_le', (select min(vu_le) from visiteurs where inscrit = x.id)) order by x.cree_le), '[]') into j
    from joueurs x where x.signale_le is null;
  update joueurs set signale_le = now() where signale_le is null;
  return json_build_object('visites', v, 'inscrits', j,
    'admins', (select coalesce(json_agg(id), '[]') from joueurs where admin));
end $$;

-- admin : de la visite à l'inscription, pour les téléphones sans compte vus pour la première fois sur la période
create or replace function public.admin_parcours(p_jours integer default 7) returns json
language plpgsql security definer set search_path = public as $$
declare d timestamptz := date_trunc('day', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' - make_interval(days => greatest(1, least(coalesce(p_jours, 7), 90)) - 1);
        r json;
begin
  if not coalesce((select admin from joueurs where id = auth.uid()), false) then raise exception 'Réservé à l''admin'; end if;
  with v as (
    select vi.*, (vi.touche or vi.inscrit is not null) as vraie,
           coalesce((select w.source from visites w where w.visiteur = vi.id order by w.le limit 1), 'inconnue') as source
      from visiteurs vi where vi.vu_le >= d and not vi.etapes ? 'joueur')
  select json_build_object(
    'depuis', d,
    'mesure_depuis', (select min(vu_le) from visiteurs where touche),
    'passages', count(*),
    'personnes', count(*) filter (where vraie),
    'sans_toucher', count(*) filter (where not vraie),
    'presentation', count(*) filter (where vraie and ecran >= 1),
    'ecran2', count(*) filter (where vraie and ecran >= 2),
    'fin', count(*) filter (where vraie and ecran >= 4),
    'form', count(*) filter (where vraie and (etapes ? 'form' or etapes ? 'google' or etapes ? 'envoi' or inscrit is not null)),
    'google', count(*) filter (where etapes ? 'google'),
    'envoi', count(*) filter (where etapes ? 'envoi'),
    'erreurs', count(*) filter (where etapes ? 'erreur' and inscrit is null),
    'inscrits', count(*) filter (where inscrit is not null),
    'appareils', (select coalesce(json_agg(x order by x.n desc), '[]') from (
        select coalesce(appareil, 'inconnu') as a, count(*) as n, count(*) filter (where inscrit is not null) as i from v where vraie group by 1) x),
    'applis', (select coalesce(json_agg(x order by x.n desc), '[]') from (
        select appli as a, count(*) as n, count(*) filter (where inscrit is not null) as i from v where vraie and appli is not null group by 1) x),
    'sources', (select coalesce(json_agg(x order by x.n desc), '[]') from (
        select source as s, count(*) as n, count(*) filter (where inscrit is not null) as i, count(*) filter (where etapes ? 'form') as f from v where vraie group by 1) x),
    'liste_erreurs', (select coalesce(json_agg(x order by x.n desc), '[]') from (
        select etapes->>'erreur' as e, count(*) as n from v where etapes ? 'erreur' and inscrit is null group by 1) x)
  ) into r from v;
  return r;
end $$;

revoke all on function public.noter_etape(text, text, text), public.arrivees_a_signaler(), public.admin_parcours(integer) from public, anon, authenticated;
grant execute on function public.noter_etape(text, text, text) to anon, authenticated;
grant execute on function public.admin_parcours(integer) to authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.arrivees_a_signaler() to service_role;
  end if;
end $$;
