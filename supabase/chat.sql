-- STRILLO · chat général (bêta)
-- Un salon commun, en direct. Modération légère :
--   · 500 caractères au plus, un message toutes les 5 secondes par joueur ;
--   · gros mots remplacés par des points ;
--   · « Signaler » : masqué automatiquement au 3e signalement ;
--   · chacun peut supprimer ses messages, l'administrateur (Eddy) tous les messages.

alter table public.joueurs add column if not exists admin boolean not null default false;
update public.joueurs set admin = true
  where id in (select id from auth.users where lower(email) = 'edouard.tworski@gmail.com');

create table if not exists public.messages (
  id      bigint generated always as identity primary key,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  texte   text not null check (char_length(texte) between 1 and 500),
  cree_le timestamptz not null default now(),
  masque  boolean not null default false
);
create index if not exists messages_date on public.messages (cree_le desc);

create table if not exists public.signalements (
  message bigint not null references public.messages(id) on delete cascade,
  joueur  uuid not null references public.joueurs(id) on delete cascade,
  cree_le timestamptz not null default now(),
  primary key (message, joueur)
);

create table if not exists public.gros_mots (mot text primary key);
insert into public.gros_mots (mot) values
  ('connard'), ('connards'), ('connasse'), ('connasses'), ('salope'), ('salopes'), ('salaud'), ('salauds'),
  ('pute'), ('putes'), ('putain'), ('enculé'), ('encule'), ('enculés'), ('enculer'), ('fdp'), ('ntm'),
  ('nique'), ('niquer'), ('batard'), ('bâtard'), ('bâtards'), ('pd'), ('pédé'), ('pede'), ('tapette'),
  ('bougnoule'), ('négro'), ('negro'), ('youpin'), ('bicot'), ('chintok'), ('gouine'), ('trisomique'),
  ('merde'), ('bite'), ('couille'), ('couilles'), ('chatte'), ('branleur'), ('branleuse'), ('abruti'),
  ('abrutie'), ('débile'), ('debile'), ('crétin'), ('cretin'), ('crétine'), ('ta gueule'), ('ferme ta gueule')
on conflict do nothing;

alter table public.messages     enable row level security;
alter table public.signalements enable row level security;
alter table public.gros_mots    enable row level security;

-- lecture directe (nécessaire au temps réel) : joueurs connectés, messages non masqués
drop policy if exists "messages lisibles" on public.messages;
create policy "messages lisibles" on public.messages for select to authenticated using (not masque);
grant select on public.messages to authenticated;
revoke insert, update, delete on public.messages from anon, authenticated;
revoke all on public.signalements, public.gros_mots from anon, authenticated;

-- temps réel : les nouveaux messages arrivent chez tous les joueurs connectés
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime'
                     and schemaname = 'public' and tablename = 'messages') then
    execute 'alter publication supabase_realtime add table public.messages';
  end if;
end $$;

create or replace function public.filtrer(t text) returns text
language plpgsql stable set search_path = public as $$
declare m text; r text := t;
begin
  for m in select mot from gros_mots order by char_length(mot) desc loop
    r := regexp_replace(r, '(^|[^[:alnum:]])' || m || '(?=$|[^[:alnum:]])', '\1' || repeat('•', char_length(m)), 'gi');
  end loop;
  return r;
end $$;

create or replace function public.envoyer_message(t text) returns bigint
language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); x text := btrim(coalesce(t, '')); nid bigint;
begin
  if uid is null then raise exception 'Connecte-toi pour écrire dans le chat.'; end if;
  if x = '' then raise exception 'Message vide.'; end if;
  if char_length(x) > 500 then raise exception 'Trop long : 500 caractères maximum.'; end if;
  if exists (select 1 from messages where joueur = uid and cree_le > now() - interval '5 seconds') then
    raise exception 'Doucement : un message toutes les 5 secondes.';
  end if;
  insert into messages (joueur, texte) values (uid, filtrer(x)) returning id into nid;
  return nid;
end $$;

create or replace function public.supprimer_message(m bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  update messages set masque = true
   where id = m and (joueur = auth.uid() or exists (select 1 from joueurs where id = auth.uid() and admin));
  if not found then raise exception 'Tu ne peux supprimer que tes propres messages.'; end if;
end $$;

create or replace function public.signaler_message(m bigint) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi.'; end if;
  insert into signalements (message, joueur) values (m, auth.uid()) on conflict do nothing;
  if (select count(*) from signalements where message = m) >= 3 then
    update messages set masque = true where id = m;
  end if;
end $$;

-- les n derniers messages, du plus ancien au plus récent
create or replace function public.chat(n integer default 80)
returns table (id bigint, jid uuid, pseudo text, avatar text, texte text, cree_le timestamptz, signale boolean)
language sql stable security definer set search_path = public as $$
  select * from (
    select m.id, m.joueur, j.pseudo, j.avatar, m.texte, m.cree_le,
           exists (select 1 from signalements s where s.message = m.id and s.joueur = auth.uid())
    from messages m join joueurs j on j.id = m.joueur
    where not m.masque
    order by m.cree_le desc limit least(coalesce(n, 80), 200)
  ) d order by d.cree_le
$$;

revoke all on function public.envoyer_message(text), public.supprimer_message(bigint), public.signaler_message(bigint),
  public.chat(integer), public.filtrer(text) from public, anon;
grant execute on function public.envoyer_message(text), public.supprimer_message(bigint), public.signaler_message(bigint),
  public.chat(integer) to authenticated;
