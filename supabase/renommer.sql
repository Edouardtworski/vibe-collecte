-- STRILLO — renommer un mot en attente (12/12/2026, demande d'Eddy, cas « BRITANNIQUE ETHEL CATERHAM » : un mot ajouté
-- automatiquement et mal découpé). À rejouer après decouverte.sql et rattacher.sql.
--   admin_renommer(t, nouveau) : le mot en attente t est retiré (sans liste noire) et un mot « nouveau » est créé à sa place,
--   toujours en attente, avec le même motif et le même auteur ; l'admin le valide ensuite comme les autres.
--   Refusé si le nouveau nom existe déjà dans le jeu (→ « Rattacher ») ou s'il est en liste noire.

create or replace function public.admin_renommer(t text, nouveau text) returns json
language plpgsql security definer set search_path = public, extensions as $$
declare a titres%rowtype; e text := normaliser(nouveau); nom text; ex text[];
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select * into a from titres where titre = t and statut = 'attente';
  if not found then raise exception 'Ce mot n''est plus en attente.'; end if;
  if length(trim(e)) < 2 or length(e) > 42 then raise exception 'Nom trop court ou trop long.'; end if;
  nom := '$' || upper(left(regexp_replace(trim(nouveau), '\s+', ' ', 'g'), 30));
  if nom = t then raise exception 'C''est déjà son nom.'; end if;
  -- l'ancien mot rend d'abord ses expressions (sinon « britannique ethel caterham » bloquerait « ethel caterham »)
  update titres set statut = 'refuse', expressions = '{}', motif = 'Renommé en ' || substr(nom, 2) where titre = t;
  ex := familles(array[e]);
  if exists (select 1 from titres x, unnest(x.expressions) te, unnest(ex) n
             where position(te in n) > 0 or position(n in te) > 0) then
    raise exception 'Un mot proche existe déjà dans le jeu : utilise plutôt « Rattacher ».';
  end if;
  if exists (select 1 from liste_noire b where e like '%' || b.expression || '%' or b.expression like '%' || e || '%') then
    raise exception 'Ce nom est en liste noire.';
  end if;
  if exists (select 1 from titres where titre = nom) then            -- ancien mot retiré du même nom : on le reprend
    update titres set expressions = ex, statut = 'attente', motif = a.motif, cree_par = a.cree_par, auto = a.auto,
                      cree_le = now() where titre = nom and statut = 'refuse';
    if not found then raise exception 'Ce nom existe déjà.'; end if;
  else
    insert into titres (titre, expressions, cree_par, auto, motif, statut) values (nom, ex, a.cree_par, a.auto, a.motif, 'attente');
  end if;
  update titres set cat = deviner_cat(nom) where titre = nom;
  perform avancer_titre(nom);
  update titres set statut = 'attente', motif = a.motif where titre = nom;   -- reste à valider par l'admin
  return json_build_object('titre', nom);
end $$;
revoke all on function public.admin_renommer(text, text) from public, anon;
grant execute on function public.admin_renommer(text, text) to authenticated;

select 'renommer-ok' as jeton;
