-- STRILLO · file des mots à valider : mots demandés par les joueurs d'abord + « Rattacher à un mot existant » (1/12/2026).
-- À exécuter après rapide.sql. Rejouable.
-- Décisions d'Eddy du 1/12 :
--   • les mots tapés par un joueur passent avant ceux ajoutés automatiquement ;
--   • un mot en attente peut être rattaché à un mot déjà coté (ex. MICAEL CAINE → CAINE) : son expression devient un
--     synonyme du mot existant (la recherche d'un joueur mène alors au mot existant), le mot en attente est retiré
--     (sans liste noire). Le mot existant n'est recalculé que si la nouvelle expression lui apporte des articles ;
--   • un mot en attente peut être retiré sans liste noire (faute de frappe…) : admin_retirer_attente.

create or replace function public.mots_en_attente(n int default 15) returns json
language plpgsql stable security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  return (select coalesce(json_agg(x order by x.joueur desc, x.cree_le), '[]'::json) from (
    select t.titre, t.motif, t.cree_le, j.pseudo as par, (t.cree_par is not null) as joueur, analyser_mot(t.titre) as stats,
           (select count(*) from titres where statut = 'attente') as total,
           (select json_agg(z.titre) from (select distinct on (x.id) x.titre, x.lot
              from unnest(t.expressions) e cross join lateral
                (select id, titre, lot from presse where texte like '%' || e || '%' and titre is not null offset 0) x
              order by x.id desc limit 5) z) as exemples,
           -- mots déjà cotés proches (l'un contient l'autre) : propositions pour « Rattacher »
           (select json_agg(p.titre) from (select distinct a.titre from titres a, unnest(a.expressions) ea, unnest(t.expressions) et
              where a.statut = 'actif' and a.titre <> t.titre and length(ea) >= 4
                and (position(ea in et) > 0 or position(et in ea) > 0) limit 3) p) as proches
    from (select * from titres where statut = 'attente' order by (cree_par is null), cree_le, titre limit n) t
    left join joueurs j on j.id = t.cree_par) x);
end $$;
revoke all on function public.mots_en_attente(int) from public, anon;
grant execute on function public.mots_en_attente(int) to authenticated;

create or replace function public.admin_rattacher(t text, cible text) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare ex text[]; ex_c text[]; nouv text[]; utile boolean;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select expressions into ex from titres where titre = t and statut = 'attente';
  if ex is null then raise exception 'Ce mot n''est plus en attente.'; end if;
  select expressions into ex_c from titres where titre = cible and statut = 'actif';
  if ex_c is null then raise exception 'Mot existant introuvable (il doit être coté).'; end if;
  nouv := array(select e from unnest(ex) e where not e = any (ex_c));
  -- la nouvelle expression apporte-t-elle des articles ? (non si elle contient déjà une expression du mot existant)
  utile := exists (select 1 from unnest(nouv) e where not exists (select 1 from unnest(ex_c) c where position(c in e) > 0));
  update titres set statut = 'refuse', expressions = '{}',
                    motif = 'Rattaché à ' || cible || ' par l''administrateur' where titre = t;
  update titres set expressions = ex_c || nouv where titre = cible;
  if utile then perform recalculer_titre(cible); end if;
  return json_build_object('cible', cible, 'ajoute', nouv, 'recalcule', utile);
end $$;
revoke all on function public.admin_rattacher(text, text) from public, anon;
grant execute on function public.admin_rattacher(text, text) to authenticated;

-- retirer un mot en attente SANS liste noire (faute de frappe, doublon…) : il pourra être tapé à nouveau plus tard
create or replace function public.admin_retirer_attente(t text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  update titres set statut = 'refuse', expressions = '{}', motif = 'Retiré par l''administrateur (sans liste noire)'
    where titre = t and statut = 'attente';
  if not found then raise exception 'Ce mot n''est plus en attente.'; end if;
end $$;
revoke all on function public.admin_retirer_attente(text) from public, anon;
grant execute on function public.admin_retirer_attente(text) to authenticated;

select 'rattacher-ok' as jeton;
