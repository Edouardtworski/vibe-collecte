-- 6/12/2026 (demande d'Eddy) : veille tendances — nouvelle source « bluesky » (compte officiel de l'AFP, afp.com).
-- Rejouable. Ne touche à aucune table du jeu.
alter table public.tendances drop constraint if exists tendances_source_check;
alter table public.tendances add constraint tendances_source_check
  check (source in ('google', 'youtube', 'reddit', 'wikipedia', 'bluesky'));
