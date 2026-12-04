-- STRILLO · index de recherche de la presse sans « liste d'attente » (4/12/2026, cas HANDBALL). Rejouable.
-- Avec fastupdate (réglage par défaut), les nouveaux articles s'empilent dans une liste d'attente de l'index que chaque
-- recherche relit en entier : une recherche rare (« handballs ») prenait plus de 9 s et « coter » dépassait le délai.
-- Sans liste d'attente, chaque ajout range l'article tout de suite (un peu plus lent à l'écriture, négligeable ici).
alter index public.presse_recherche set (fastupdate = off);
select 'index-presse-ok' as jeton, gin_clean_pending_list('public.presse_recherche'::regclass) as pages_videes;
-- puis, dans une exécution séparée (hors transaction) : vacuum (analyze) public.presse;
