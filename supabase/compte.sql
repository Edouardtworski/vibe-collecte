-- STRILLO · écran « Mon compte » : photo, pseudo, remarques, suppression du compte.
-- À coller une fois dans SQL Editor › Run (après schema.sql et univers.sql).

alter table public.joueurs add column if not exists avatar text;

-- le classement montre aussi la photo
create or replace view public.classement as
  select j.pseudo,
         round(j.solde + coalesce(sum(p.quantite * prix(p.titre, j.id)), 0)) as total,
         j.cree_le, j.avatar
  from public.joueurs j left join public.positions p on p.joueur = j.id and p.quantite > 0
  group by j.id;

-- profil : pseudo et photo (une chaîne vide retire la photo)
create or replace function public.maj_profil(p_pseudo text default null, p_avatar text default null) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'Connecte-toi'; end if;
  if p_pseudo is not null and length(trim(p_pseudo)) < 2 then raise exception 'Pseudo : 2 caractères minimum'; end if;
  update joueurs set
    pseudo = coalesce(left(nullif(trim(p_pseudo), ''), 24), pseudo),
    avatar = case when p_avatar is null then avatar when p_avatar = '' then null else left(p_avatar, 500) end
  where id = auth.uid();
end $$;

-- remarques des testeurs (lisibles dans Supabase › Table Editor › remarques)
create table if not exists public.remarques (
  id       bigint generated always as identity primary key,
  joueur   uuid references public.joueurs(id) on delete set null,
  pseudo   text,
  texte    text not null check (length(texte) between 2 and 2000),
  cree_le  timestamptz not null default now()
);
alter table public.remarques enable row level security;
create or replace function public.envoyer_remarque(t text) returns void
language sql security definer set search_path = public as $$
  insert into remarques (joueur, pseudo, texte)
  select auth.uid(), (select pseudo from joueurs where id = auth.uid()), left(trim(t), 2000)
  where auth.uid() is not null
$$;

-- suppression du compte (RGPD) : efface le joueur, ses positions et ses ordres
create or replace function public.supprimer_compte() returns void
language sql security definer set search_path = public, auth as $$
  delete from auth.users where id = auth.uid()
$$;

revoke all on function public.maj_profil(text, text), public.envoyer_remarque(text), public.supprimer_compte() from public, anon;
grant execute on function public.maj_profil(text, text), public.envoyer_remarque(text), public.supprimer_compte() to authenticated;
grant select on public.classement to authenticated;

-- photos de profil : un dossier par joueur, lisibles par tous, 2 Mo max
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('avatars', 'avatars', true, 2097152, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do nothing;
drop policy if exists "avatar ajout" on storage.objects;
create policy "avatar ajout" on storage.objects for insert to authenticated
  with check (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "avatar modif" on storage.objects;
create policy "avatar modif" on storage.objects for update to authenticated
  using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "avatar suppr" on storage.objects;
create policy "avatar suppr" on storage.objects for delete to authenticated
  using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);

select 'ok' as compte;

-- fil « en direct » : les derniers ordres de tous les joueurs
create or replace function public.fil_ordres(n integer default 20)
returns table (pseudo text, avatar text, sens text, titre text, montant numeric, prix numeric, cree_le timestamptz)
language sql stable security definer set search_path = public as $$
  select j.pseudo, j.avatar, o.sens, o.titre, round(o.montant), o.prix, o.cree_le
  from ordres o join joueurs j on j.id = o.joueur
  order by o.cree_le desc limit least(coalesce(n, 20), 50)
$$;
revoke all on function public.fil_ordres(integer) from public, anon;
grant execute on function public.fil_ordres(integer) to authenticated;
