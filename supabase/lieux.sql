-- Lieux jamais en liste noire (2/12/2026, décision d'Eddy) : une ville, une région ou un pays est un sujet d'actualité,
-- pas une personne. Un lieu lié à un drame est coté en « sensible » (investissable, mais jamais dans le Top, le FLASH,
-- le bandeau ni les notifications). Correction ponctuelle des données (ne pas rejouer sans relire).
delete from public.liste_noire where expression in (' betharram ', ' betharrams ', ' tumbler ridge ');

-- lieux qui attendaient une validation : cotés en sensible
update public.titres set statut = 'actif', motif = null, sensible = true, valide_le = now()
where statut = 'attente' and titre in ('$BAVIERE', '$BONDI BEACH', '$BONDY', '$CHARLEVILLE MEZIERES', '$COURNEUVE', '$DNIPRO',
  '$FLEURANCE', '$GOA', '$GRAU DU ROI', '$JOHANNESBURG', '$MACEDOINE DU NORD', '$MALIBU', '$MASSY', '$MAZAN', '$MONTARGIS',
  '$NASHVILLE', '$NICARAGUA', '$OKINAWA', '$PENNSYLVANIE', '$PONTOISE', '$SAINT OUEN', '$SAN DIEGO', '$ZAPORIJJIA', '$ULM');

-- Bétharram et Tumbler Ridge : cotés en sensible
select public.coter_auto('Bétharram', null, true, true);
select public.coter_auto('Tumbler Ridge', null, true, true);
update public.titres set statut = 'actif', motif = null, sensible = true, valide_le = now()
where ' betharram ' = any(expressions) or ' tumbler ridge ' = any(expressions);

select 'lieux-ok' as jeton,
  (select count(*) from public.titres where sensible and statut = 'actif' and (titre in ('$BAVIERE', '$MAZAN') or ' betharram ' = any(expressions) or ' tumbler ridge ' = any(expressions))) as faits;
