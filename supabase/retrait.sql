-- STRILLO — retirer n'importe quel mot coté (3/12, décision d'Eddy)
-- Écran Admin → « Retirer un mot » : on tape le nom, on voit les détenteurs, puis
--   « Retirer »                 : le mot disparaît du jeu (statut refuse, expressions gardées : il ne peut pas être recoté
--                                 tel quel ; un nom plus long qui le contient reste possible) ;
--   « Retirer + liste noire »   : idem, et le mot comme tout nom qui le contient sont bloqués pour toujours.
-- Si des joueurs le détiennent : leurs positions sont revendues au cours du moment (retirer_pour), leurs achats
-- programmés sur ce mot annulés (points libérés), le mot retiré de leurs mots suivis, et un message leur est laissé
-- (notifications.type = 'retire' : bandeau dans le jeu via mes_annonces ; notification téléphone par alertes.py,
-- qui passe ensuite le type à 'retire_envoye').
-- Rejouable.

create or replace function public.admin_retirer_mot(q text, noire boolean default false, confirmer boolean default false)
returns json
language plpgsql security definer set search_path = public as $$
declare r record; p record; res json; n integer := 0; pts numeric := 0; m numeric;
begin
  if not est_admin() then raise exception 'Réservé à l''administrateur'; end if;
  select titre, statut, expressions into r from titres
    where titre = q or titre = '$' || upper(trim(q)) or normaliser(q) = any (expressions)
    order by (statut = 'actif') desc limit 1;
  if r.titre is null then raise exception 'Mot introuvable.'; end if;

  if not confirmer then                      -- aperçu : rien ne change
    return json_build_object('titre', r.titre, 'statut', r.statut,
      'detenteurs', (select count(*) from positions where titre = r.titre and quantite > 0),
      'valeur', (select coalesce(round(sum(quantite * prix(r.titre, joueur))), 0) from positions where titre = r.titre and quantite > 0),
      'achats_prog', (select count(*) from achats_prog where titre = r.titre and statut = 'attente'));
  end if;

  for p in select joueur from positions where titre = r.titre and quantite > 0 loop
    res := retirer_pour(p.joueur, r.titre, null);
    m := (res->>'montant')::numeric; n := n + 1; pts := pts + m;
    insert into notifications (joueur, titre, texte, type) values (p.joueur, r.titre,
      upper(substr(r.titre, 2)) || ' a été retiré du jeu par l''administrateur : ta position a été revendue au cours du moment, '
        || to_char(m, 'FM999G999G999') || ' pts récupérés.', 'retire');
  end loop;
  update achats_prog set statut = 'annule', fini_le = now(), note = 'Mot retiré du jeu'
    where titre = r.titre and statut = 'attente';
  delete from ordres_auto where titre = r.titre;
  delete from suivis where titre = r.titre;
  update titres set statut = 'refuse',
    motif = case when noire then 'Retiré par l''administrateur (liste noire)' else 'Retiré par l''administrateur' end
    where titre = r.titre;
  if noire then
    insert into liste_noire (expression, motif)
      select e, 'Retiré par l''administrateur' from unnest(r.expressions) e
      on conflict do nothing;
  end if;
  return json_build_object('titre', r.titre, 'revendus', n, 'points', pts, 'noire', noire);
end $$;
revoke all on function public.admin_retirer_mot(text, boolean, boolean) from public, anon;
grant execute on function public.admin_retirer_mot(text, boolean, boolean) to authenticated;

-- le bandeau du jeu montre aussi les messages de retrait (remplace la version de sante.sql)
create or replace function public.mes_annonces() returns json
language plpgsql security definer set search_path = public as $$
declare r json;
begin
  if auth.uid() is null then return '[]'::json; end if;
  select coalesce(json_agg(json_build_object('titre', titre, 'texte', texte, 'type', type) order by cree_le), '[]'::json) into r
    from notifications where joueur = auth.uid() and type in ('valide', 'sante', 'retire', 'retire_envoye') and not vu;
  update notifications set vu = true where joueur = auth.uid() and type in ('valide', 'sante', 'retire', 'retire_envoye') and not vu;
  return r;
end $$;

select 'retrait-ok' as jeton;
