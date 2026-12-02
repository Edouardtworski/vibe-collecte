-- STRILLO · calcul des cours plus léger (1/12/2026). À exécuter après taille.sql. Rejouable.
-- Mêmes règles qu'univers.sql (formule F6 inchangée). Seul changement : « mentions24h » n'est plus recompté en relisant
-- 24 h de presse à chaque quart d'heure : 0 si aucune mention depuis 24 h, sinon ancienne valeur + entrées − sorties.
-- 2/12 : un groupe de presse compte comme un seul site (groupe_media), pour les quarts d'heure après la bascule.
-- Cause : chaque passage de collecte occupait la base ~2 min 20 s ; pendant ce temps, la page mettait 4 à 6 s à répondre.

-- Groupes de presse (2/12/2026, décision d'Eddy, cas EBRA : le même article mot pour mot sur 9 sites du groupe).
-- Pour les quarts d'heure à partir du 2/12/2026 20 h 30 UTC (21 h 30 à Paris), un groupe compte comme UN seul site par mot
-- et par quart d'heure. Avant cette heure, rien ne change (les cours déjà acquis ne bougent pas, même lors d'un recalcul).
create or replace function public.groupe_media(s text, lot timestamptz) returns text
language sql immutable set search_path = public as $$
  select case when lot < '2026-12-02 20:30:00+00' then s else coalesce((select case
    when d ~ '(^|\.)(leprogres\.fr|ledauphine\.com|estrepublicain\.fr|republicain-lorrain\.fr|lejsl\.com|bienpublic\.com|lalsace\.fr|vosgesmatin\.fr|dna\.fr)$' then 'groupe:ebra'
    when d ~ '(^|\.)(lamontagne\.fr|leberry\.fr|lyonne\.fr|lepopulaire\.fr|larep\.fr|lejdc\.fr|leveil\.fr|lepays\.fr|lajournaldelahauteloire\.fr)$' then 'groupe:centre-france'
    when d ~ '(^|\.)(sudouest\.fr|charentelibre\.fr|larepubliquedespyrenees\.fr|dordognelibre\.fr)$' then 'groupe:sud-ouest'
    when d ~ '(^|\.)(ladepeche\.fr|midilibre\.fr|lindependant\.fr|centrepresseaveyron\.fr|nrpyrenees\.fr|petitbleu\.fr)$' then 'groupe:la-depeche'
    when d ~ '(^|\.)(nicematin\.com|varmatin\.com|corsematin\.com|monacomatin\.mc)$' then 'groupe:nice-matin'
    when d ~ '(^|\.)(lavoixdunord\.fr|courrier-picard\.fr|lunion\.fr|lardennais\.fr|lest-eclair\.fr|nordlittoral\.fr)$' then 'groupe:rossel'
    when d ~ '(^|\.)(ouest-france\.fr|lecourrierdelouest\.fr|lemainelibre\.fr|presseocean\.fr)$' then 'groupe:ouest-france'
    end from (select lower(regexp_replace(coalesce(s, ''), '^www\.', '')) as d) x), s) end
$$;

create or replace function public.avancer_titre(t text) returns numeric
language plpgsql security definer set search_path = public, extensions as $$
declare
  ancien_lot timestamptz; ajout integer := 0; avant integer; m24 integer;   -- mentions 24 h tenues à jour (1/12)
  st titres%rowtype;
  pats text[];
  r record;
  d double precision := power(0.5, 1.0 / (2.5 * 96));       -- mémoire : moitié tous les 2,5 jours
  u double precision := power(0.99, 1.0 / 96);              -- usure du plancher : 1 % par jour
  px double precision;
  h timestamptz; h_cour timestamptz := null; px_cour double precision;
  depart timestamptz;
  buf integer[]; buf_mois date := null; m_h date;          -- points horaires en attente d'écriture
begin
  select * into st from titres where titre = t for update;
  if not found then raise exception 'Titre inconnu : %', t; end if;
  pats := array(select '%' || e || '%' from unnest(st.expressions) e);
  depart := coalesce(st.dernier_lot, '-infinity'::timestamptz);
  ancien_lot := st.dernier_lot;
  px := st.prix;

  for r in
    select l.lot, l.volume, coalesce(c.n, 0) as n
    from presse_lots l
    -- une source compte une seule fois par quart d'heure : un site qui déverse 50 vieux articles d'un coup
    -- (GDELT parcourant ses archives) ne fait pas 50 mentions
    left join (select p.lot, count(distinct coalesce(groupe_media(p.source, p.lot), p.texte)) as n from presse p
               where p.lot > depart and p.texte like any (pats) group by p.lot) c on c.lot = l.lot
    where l.lot > depart and l.volume > 0
    order by l.lot
  loop
    st.m := st.m * d + r.n; ajout := ajout + r.n;
    st.v := st.v * d + r.volume;
    if r.n > 0 then
      -- le plancher remonte doucement (+5 par article) au lieu de sauter d'un coup à 100
      st.dernier_mention := r.lot; st.plancher := least(100, st.plancher + 5 * r.n);
    elsif coalesce(r.lot - st.dernier_mention, r.lot - st.cree_le) > interval '72 hours' then
      -- 72 h sans mention (ou, pour un mot jamais cité, 72 h après sa création) : le plancher s'use
      st.plancher := greatest(50, st.plancher * u);
    end if;
    px := greatest(st.plancher, case when st.v > 0 then 1000000 * st.m / st.v else 0 end);
    h := date_trunc('hour', r.lot);
    if h_cour is not null and h <> h_cour then
      m_h := (h_cour at time zone 'UTC')::date - (extract(day from h_cour at time zone 'UTC')::int - 1);
      if buf_mois is distinct from m_h then
        if buf_mois is not null then
          insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
            on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
        end if;
        buf_mois := m_h; buf := array[null]::integer[];
      end if;
      buf[(extract(epoch from h_cour - debut_mois(m_h)) / 3600)::int + 1] := round(px_cour * 10)::int;
    end if;
    h_cour := h; px_cour := px;
    st.dernier_lot := r.lot;
  end loop;
  if h_cour is not null then
    m_h := (h_cour at time zone 'UTC')::date - (extract(day from h_cour at time zone 'UTC')::int - 1);
    if buf_mois is distinct from m_h then
      if buf_mois is not null then
        insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
          on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
      end if;
      buf_mois := m_h; buf := array[null]::integer[];
    end if;
    buf[(extract(epoch from h_cour - debut_mois(m_h)) / 3600)::int + 1] := round(px_cour * 10)::int;
    insert into courbes (titre, mois, pas, v) values (t, buf_mois, 1, buf)
      on conflict (titre, mois) do update set v = fusion(courbes.v, excluded.v);
  end if;

  update titres set m = st.m, v = st.v, plancher = st.plancher, dernier_mention = st.dernier_mention,
                    dernier_lot = st.dernier_lot, prix = px
    where titre = t;

  if px is not null then
    -- mentions 24 h : ancienne valeur + mentions des nouveaux quarts d'heure − celles des quarts d'heure sortis de la fenêtre
    -- (lecture de quelques quarts d'heure seulement) ; recompte complet si pas d'ancienne valeur ou trou de plus de 24 h.
    -- Les titres sont lus « quart d'heure d'abord » (offset 0) : l'index trigramme était très lent sur les mots courts.
    select mentions24h into avant from cours where titre = t;
    if st.dernier_mention is null or st.dernier_mention <= st.dernier_lot - interval '24 hours' then
      m24 := 0;
    elsif avant is not null and ancien_lot is not null and st.dernier_lot - ancien_lot < interval '24 hours' then
      m24 := avant + ajout - (select count(distinct (p.lot, coalesce(groupe_media(p.source, p.lot), p.texte)))
                              from (select lot, source, texte from presse
                                    where lot > ancien_lot - interval '24 hours' and lot <= st.dernier_lot - interval '24 hours' offset 0) p
                              where p.texte like any (pats));
    else
      m24 := (select count(distinct (p.lot, coalesce(groupe_media(p.source, p.lot), p.texte)))
              from (select lot, source, texte from presse where lot > st.dernier_lot - interval '24 hours' offset 0) p
              where p.texte like any (pats));
    end if;
    insert into cours (titre, cat, base, var24h, mentions24h, maj, var1h)
    select t, st.cat, round(px::numeric, 1),
           round((px / nullif(prix_a(t, date_trunc('hour', st.dernier_lot) - interval '24 hours'), 0) - 1)::numeric, 4),
           greatest(0, m24),
           st.dernier_lot,
           round((px / nullif(prix_a(t, date_trunc('hour', st.dernier_lot) - interval '1 hour'), 0) - 1)::numeric, 4)
    on conflict (titre) do update
      set cat = excluded.cat, base = excluded.base, var24h = excluded.var24h,
          mentions24h = excluded.mentions24h, maj = excluded.maj, var1h = excluded.var1h;
  end if;
  return round(px::numeric, 1);
end $$;


select 'rapide-ok' as jeton;
