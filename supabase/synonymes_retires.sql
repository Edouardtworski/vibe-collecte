-- Synonymes : un mot retiré du jeu (statut « refuse ») cède ses expressions (7/12, cas LYCÉE / LYCÉENS).
-- Avant, un mot retiré gardait ses expressions et bloquait leur ajout comme synonyme d'un autre mot.
-- Rejouable ; remplace la version de familles.sql.
create or replace function public.admin_synonymes(t text, ex text[]) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare nv text[];
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  nv := familles(array(select normaliser(e) from unnest(ex) e where length(trim(normaliser(e))) >= 2));
  if coalesce(array_length(nv, 1), 0) = 0 then raise exception 'Il faut au moins un mot.'; end if;
  if exists (select 1 from titres where titre <> t and statut <> 'refuse' and expressions && nv) then
    raise exception 'Un de ces mots appartient déjà à un autre titre : % (retire-le d''abord du jeu)',
      (select string_agg(upper(substr(titre, 2)), ', ') from titres where titre <> t and statut <> 'refuse' and expressions && nv);
  end if;
  update titres set expressions = array(select e from unnest(expressions) e where not e = any (nv))
    where titre <> t and statut = 'refuse' and expressions && nv;
  update titres set expressions = nv where titre = t;
  if not found then raise exception 'Titre inconnu'; end if;
  perform recalculer_titre(t);
  return admin_mot(t);
end $$;
revoke all on function public.admin_synonymes(text, text[]) from public, anon;
grant execute on function public.admin_synonymes(text, text[]) to authenticated;
