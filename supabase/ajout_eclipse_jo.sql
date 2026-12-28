-- STRILLO · ajout de deux mots (28/12/2026, accord d'Eddy : « Oui »), avant la rétrospective Instagram. Rejouable sans effet.
-- coter_auto les refusait (« existe ») : TOTAL ECLIPSE contient « eclipse », JO 2030 et JO-2026 contiennent « jo ».
-- JO : « jo » seul compterait aussi des prénoms (Jo Nesbø, Anisha Jo) et le Journal officiel (« au JO ») → expressions précises.
-- Même admission que tous les mots (admettre). La courbe d'un an est refaite par la collecte (rattrape = false).
do $$
declare r record;
begin
  for r in select * from (values
      ('$ÉCLIPSE', array[' eclipse ', ' eclipses '], 'tech'),
      ('$JO', array[' les jo ', ' des jo ', ' aux jo ', ' jo d hiver ', ' jo d ete ', ' jo de paris ', ' jo de milan ', ' jo 2028 ', ' jeux olympiques ', ' jeux d hiver '], 'sport')
    ) v(nom, ex, c) loop
    if not exists (select 1 from titres where titre = r.nom) then
      insert into titres (titre, expressions, cree_par, auto, en_masse, cat) values (r.nom, r.ex, null, true, true, r.c);
      perform avancer_titre(r.nom);
      perform admettre(r.nom);
    end if;
  end loop;
end $$;
