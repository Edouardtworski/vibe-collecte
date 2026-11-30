-- STRILLO · mots ajoutés automatiquement (30/11/2026). À exécuter après revente.sql. Rejouable.
-- Décision d'Eddy du 30/11 : le jeu cote tout seul, sans limite, les noms et sujets qui montent dans la presse
-- (scripts/decouverte.py, à chaque heure). Ils passent par les mêmes règles d'admission qu'un mot tapé par
-- un joueur (admettre : drame → attente, personne peu citée → attente, part de drame → sensible).
-- L'administrateur voit les mots ajoutés automatiquement (7 jours) et peut les retirer s'ils ne sont détenus par personne.

alter table public.titres add column if not exists auto boolean not null default false;
-- vérification sur Google Actualités d'un mot de joueur que nos sources n'ont pas vu (scripts/decouverte.py verifier)
alter table public.titres add column if not exists verif_google timestamptz;

-- forcer : mot ancien trié à l'avance sur un an de titres (drame < 35 %, au moins 8 sites) → coté même sans article récent
-- sensible : part de drame ≥ 25 % mesurée sur l'année
drop function if exists public.coter_auto(text, text);
create or replace function public.coter_auto(x text, motif_auto text default null, forcer boolean default false,
                                             sensible boolean default false) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare e text := normaliser(x); nom text; st text; ex text[];
begin
  if length(trim(e)) < 2 or length(e) > 42 then return json_build_object('etat', 'invalide'); end if;
  ex := familles(array[e]);
  if exists (select 1 from titres t, unnest(t.expressions) te, unnest(ex) n
             where position(te in n) > 0 or position(n in te) > 0) then
    return json_build_object('etat', 'existe');
  end if;
  if exists (select 1 from liste_noire b where e like '%' || b.expression || '%' or b.expression like '%' || e || '%') then
    return json_build_object('etat', 'liste_noire');
  end if;
  nom := '$' || upper(left(regexp_replace(trim(x), '\s+', ' ', 'g'), 30));
  if exists (select 1 from titres where titre = nom) then return json_build_object('etat', 'existe'); end if;
  insert into titres (titre, expressions, cree_par, auto, motif) values (nom, ex, null, true, motif_auto);
  update titres set cat = deviner_cat(nom) where titre = nom;
  perform avancer_titre(nom);
  st := admettre(nom);
  if forcer and st = 'attente' and (select motif from titres where titre = nom) = 'Aucun article en 30 jours' then
    update titres set statut = 'actif', motif = null where titre = nom; st := 'actif';
  end if;
  if sensible then update titres set sensible = true where titre = nom; end if;
  if motif_auto is not null and st = 'actif' then            -- cas douteux : à valider par l'administrateur
    update titres set statut = 'attente', motif = motif_auto where titre = nom; st := 'attente';
  end if;
  return json_build_object('etat', st, 'titre', nom);
end $$;
revoke all on function public.coter_auto(text, text, boolean, boolean) from public, anon, authenticated;

create or replace function public.admin_auto() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.cree_le desc), '[]'::json) from (
    select t.titre, t.statut, t.sensible, t.cat, t.cree_le, c.prix, c.mentions24h,
           (select count(*) from positions p where p.titre = t.titre and p.quantite > 0) as detenteurs
    from titres t left join cotes c on c.titre = t.titre
    where t.auto and t.statut <> 'refuse' and t.cree_le > now() - interval '7 days') x);
end $$;

create or replace function public.admin_retirer_auto(t text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  if exists (select 1 from positions where titre = t and quantite > 0) then
    raise exception 'Des joueurs détiennent ce mot : il ne peut plus être retiré.';
  end if;
  update titres set statut = 'refuse', motif = 'Retiré par l''administrateur (ajout automatique)' where titre = t and auto;
end $$;
revoke all on function public.admin_auto(), public.admin_retirer_auto(text) from public, anon;
grant execute on function public.admin_auto(), public.admin_retirer_auto(text) to authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.coter_auto(text, text, boolean, boolean) to service_role;
  end if;
end $$;

select 'decouverte-ok' as jeton, count(*) filter (where auto) as mots_auto from public.titres;
