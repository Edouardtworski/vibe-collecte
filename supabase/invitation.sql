-- Invitation de ligue qui dit qui invite (26/12, décision d'Eddy « A » après maquette) :
-- un visiteur SANS COMPTE qui ouvre un lien d'invitation (strillo.fr/jouer.html?ligue=CODE&de=…) voit la ligue avant de
-- s'inscrire : son nom, son emblème, son thème, ses dates, le nombre de joueurs, le pseudo de l'ami qui a partagé le lien
-- et trois pseudos de membres au plus. Rien d'autre : ni identifiant de joueur, ni photo, ni portefeuille, ni classement.
-- « de » = les 8 premiers caractères de l'identifiant du joueur qui partage (jamais son pseudo ni son e-mail dans le lien) ;
-- il n'est reconnu que s'il est membre de la ligue. Sans « de », ou inconnu : l'organisateur.
-- Mêmes champs que apercu_ligue (ligues3.sql), qui reste réservée aux joueurs connectés et n'est pas modifiée.
-- Rejouable. À appliquer après ligues3.sql. Ne redéfinit rien.
create or replace function public.invitation_ligue(p_code text, p_de text default null) returns json
language sql stable security definer set search_path = public as $$
  with l as (select * from ligues where code = upper(replace(btrim(coalesce(p_code, '')), '-', '')) limit 1),
       de as (select j.id, j.pseudo
                from l join ligue_membres m on m.ligue = l.id join joueurs j on j.id = m.joueur
               where coalesce(p_de, '') ~ '^[0-9a-f]{8,32}$' and replace(j.id::text, '-', '') like p_de || '%'
               order by m.rejoint_le limit 1)
  select json_build_object('id', l.id, 'nom', l.nom, 'emo', l.emo, 'theme', l.theme, 'porte', l.porte,
    'membres', (select count(*) from ligue_membres m where m.ligue = l.id),
    'organisateur', (select pseudo from joueurs where id = l.organisateur),
    'invite_par', coalesce((select pseudo from de), (select pseudo from joueurs where id = l.organisateur)),
    -- trois pseudos au plus : l'ami qui invite d'abord, puis l'organisateur, puis les plus anciens membres
    'joueurs', (select coalesce(json_agg(x.pseudo order by x.ordre), '[]'::json) from (
        select j.pseudo, row_number() over (order by coalesce(j.id = (select id from de), false) desc,
                                                     coalesce(j.id = l.organisateur, false) desc, m.rejoint_le) as ordre
          from ligue_membres m join joueurs j on j.id = m.joueur where m.ligue = l.id) x where x.ordre <= 3),
    'debut', l.debut, 'fin', l.fin, 'duree', l.duree, 'terminee', l.terminee,
    'deja', exists (select 1 from ligue_membres m where m.ligue = l.id and m.joueur = auth.uid()))
  from l
$$;

revoke all on function public.invitation_ligue(text, text) from public, anon, authenticated;
grant execute on function public.invitation_ligue(text, text) to anon, authenticated;
