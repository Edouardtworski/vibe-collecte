/* GeoKiosk (6/12/2026, essai réservé à l'admin) : retrouver sur la carte la ville cachée dans un titre de presse.
   Partie du jour : geokiosk.json (scripts/geokiosk.py). Carte : MapLibre GL + tuiles OpenFreeMap (OpenStreetMap), sans noms
   de lieux pendant le jeu. Résultats gardés dans ce téléphone (strillo-geo-<jour>). Ne touche ni aux cours ni aux strilli. */
(function () {
  const ML = 'https://cdn.jsdelivr.net/npm/maplibre-gl@5.19.0/dist/';
  const STYLE = 'https://tiles.openfreemap.org/styles/liberty';
  const PALIERS = [[100, '🎯', 100, 'Dans le mille !'], [500, '🟩', 75, 'Très près'], [1500, '🟨', 50, 'Pas loin'], [3000, '🟧', 25, 'Encore un effort'], [Infinity, '🟥', 0, 'Trop loin']];
  const MULT = [3, 2, 1], DUREE = 60, BLEU = '#3d6bff', ROUGE = '#CE2F4C';
  const CSS = `
#e-geo{max-width:none;position:fixed;inset:0;z-index:60;background:var(--papier);display:flex;flex-direction:column}
#e-geo[hidden]{display:none}
.gk-carte{position:absolute;inset:0;background:#0B1220;overflow:hidden}
.gk-carte .gk-map{position:absolute;inset:0}
.gk-verre{background:rgba(255,255,255,.9);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.6);box-shadow:0 10px 30px rgba(5,10,25,.28)}
.gk-tete{position:absolute;left:10px;right:10px;top:calc(10px + env(safe-area-inset-top,0px));z-index:4;border-radius:22px;padding:12px 14px 14px}
.gk-l1{display:flex;align-items:center;gap:8px;font:700 12px var(--texte);color:var(--gris)}
.gk-pil{display:inline-flex;align-items:center;gap:5px;background:#0B1220;color:#fff;border-radius:999px;padding:5px 10px;font:800 11.5px var(--texte);letter-spacing:.02em}
.gk-score{display:inline-flex;align-items:center;gap:4px;background:var(--lime);color:#0B1220;border-radius:999px;padding:5px 10px;font:800 12px var(--texte)}
.gk-x{margin-left:auto;border:0;background:rgba(11,18,32,.08);border-radius:999px;width:34px;height:34px;font-size:15px;color:#0B1220;display:grid;place-items:center}
.gk-prog{display:flex;gap:4px;margin-bottom:10px}.gk-prog i{flex:1;height:4px;border-radius:2px;background:rgba(11,18,32,.12)}.gk-prog i.f{background:#0B1220}.gk-prog i.c{background:${ROUGE}}
.gk-anneau{position:relative;width:38px;height:38px;flex:0 0 auto}.gk-anneau svg{transform:rotate(-90deg)}
.gk-anneau b{position:absolute;inset:0;display:grid;place-items:center;font:800 12px var(--mono);color:#0B1220}
.gk-anneau.vite b{color:${ROUGE}}
.gk-titre{font-family:Newsreader,Georgia,serif;font-size:21px;line-height:1.2;color:#0B1220;text-wrap:balance;margin-top:10px}
.gk-cache{display:inline-block;width:3.1em;height:.92em;vertical-align:-.08em;background:repeating-linear-gradient(135deg,#0B1220 0 6px,#26324a 6px 12px);border-radius:5px}
.gk-trouve{background:${ROUGE};color:#fff;border-radius:5px;padding:0 6px}
.gk-src{font-size:12px;color:var(--gris);margin-top:4px}
.gk-puces{display:flex;gap:6px;flex-wrap:wrap}.gk-puces:not(:empty){margin-top:8px}.gk-puces span{font:700 12px var(--texte);background:rgba(11,18,32,.07);border-radius:999px;padding:5px 10px}
.gk-piste{font-family:Newsreader,Georgia,serif;font-size:16.5px;line-height:1.25;background:rgba(11,18,32,.05);border-left:3px solid ${ROUGE};border-radius:10px;padding:7px 10px;margin-top:6px}
.gk-piste small{display:block;font:600 11.5px var(--texte);color:var(--gris);margin-top:2px}
.gk-astuce{position:absolute;left:50%;bottom:calc(96px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);z-index:3;background:rgba(11,18,32,.72);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);color:#fff;font:600 12.5px var(--texte);padding:7px 14px;border-radius:999px;pointer-events:none;white-space:nowrap;transition:opacity .4s}
.gk-pied{position:absolute;left:10px;right:10px;bottom:calc(12px + env(safe-area-inset-bottom,0px));z-index:4;display:flex;gap:8px;padding:8px;border-radius:24px}
.gk-b{flex:1;border:0;border-radius:18px;padding:15px;font:800 16px var(--texte);background:#0B1220;color:#fff;transition:transform .1s,opacity .2s}
.gk-b:active{transform:scale(.97)}
.gk-b.rouge{background:${ROUGE}}.gk-b.lime{background:var(--lime);color:#0B1220}.gk-b.bis{flex:0 0 auto;background:rgba(11,18,32,.07);color:#0B1220}.gk-b:disabled{opacity:.35}
.gk-volet{color:#0B1220;position:absolute;left:10px;right:10px;bottom:calc(12px + env(safe-area-inset-bottom,0px));z-index:6;background:#fff;border-radius:26px;box-shadow:0 18px 50px rgba(5,10,25,.45);padding:18px 18px 16px;transform:translateY(130%);transition:transform .45s cubic-bezier(.2,.9,.2,1.05);max-height:58%;overflow:auto}
.gk-volet.ouvert{transform:none}
.maplibregl-ctrl-bottom-right,.maplibregl-ctrl-bottom-left{bottom:calc(84px + env(safe-area-inset-bottom,0px))}
.maplibregl-ctrl-attrib.maplibregl-compact{background:rgba(255,255,255,.6)}
.gk-res{display:flex;align-items:center;gap:12px}.gk-res .p{font-size:40px;line-height:1}.gk-res .n{font:800 34px/1 var(--texte);letter-spacing:-.02em;color:#0B1220}.gk-res .t{font-size:14px;color:var(--gris);margin-top:3px}.gk-res .t b{color:var(--encre)}
.gk-art{margin:12px 0;padding:10px 0;border-top:1px solid var(--trait);border-bottom:1px solid var(--trait)}.gk-art .gk-titre{font-size:17px}.gk-art a{font-size:13px;color:var(--gris)}
.gk-pin{display:flex;flex-direction:column;align-items:center;font:700 13px var(--texte);color:var(--encre)}
.gk-pin i{width:18px;height:18px;border-radius:50%;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.45);display:block}
.gk-pin span{background:#fff;border-radius:6px;padding:1px 6px;margin-bottom:3px;box-shadow:0 1px 4px rgba(0,0,0,.25)}
.gk-page{flex:1;overflow:auto;padding:calc(18px + env(safe-area-inset-top,0px)) 18px calc(24px + env(safe-area-inset-bottom,0px));width:100%;background:radial-gradient(120% 70% at 50% 0%,#1c2a48 0%,#0B1220 60%);color:#EEF1F7}
.gk-page>*{max-width:480px;margin-left:auto;margin-right:auto}
.gk-page .gk-x{background:rgba(255,255,255,.1);color:#fff}
.gk-page .gk-bloc{background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.1);color:#EEF1F7}
.gk-page .gk-ligne{border-color:rgba(255,255,255,.1)}
.gk-page .gk-ligne a,.gk-page .gk-src{color:#9AA6BF}
.gk-page .gk-partage{background:rgba(255,255,255,.07);color:#fff}
.gk-page .gk-b.bis{background:rgba(255,255,255,.1);color:#fff}
.gk-page h1{font:800 38px/1.05 var(--texte);letter-spacing:-.02em;margin:18px 0 8px}.gk-page h1 i{font-style:normal;color:var(--lime)}
.gk-k{font:700 11px var(--mono);letter-spacing:.1em;color:#9AA6BF}
.gk-bloc{background:var(--blanc);border:1px solid var(--trait);border-radius:16px;padding:14px;margin:14px 0}
.gk-bloc ol{margin:0;padding-left:18px;line-height:1.5;font-size:14.5px}
.gk-grille{font-size:28px;letter-spacing:2px;margin:8px 0}
.gk-gros{font:800 60px/1 var(--texte);letter-spacing:-.03em;color:var(--lime)}
.gk-ligne{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-top:1px solid var(--trait);font-size:14px}
.gk-ligne a{color:var(--gris);font-size:12.5px;display:block}
.gk-partage{white-space:pre-wrap;font:600 14px var(--mono);background:var(--soft);border-radius:12px;padding:12px;margin:10px 0}
.gk-conf{position:absolute;top:-10px;width:8px;height:14px;border-radius:2px;z-index:70;pointer-events:none;animation:gkTombe 1.6s ease-in forwards}
@keyframes gkTombe{to{transform:translateY(105vh) rotate(720deg)}}
.maplibregl-ctrl-attrib{font-size:10px}`;

  let racine, P, map, ml, etat, minuteur, mPose, mVrai;
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const fmt = n => Number(n).toLocaleString('fr-FR');
  const cache = (m, nom) => esc(m).replaceAll('{X}', nom ? `<span class="gk-trouve">${esc(nom)}</span>` : '<span class="gk-cache"></span>');
  const cle = () => 'strillo-geo-' + (P && P.jour);
  const lire = () => { try { return JSON.parse(localStorage.getItem(cle()) || 'null'); } catch (e) { return null; } };
  const ecrire = v => { try { localStorage.setItem(cle(), JSON.stringify(v)); } catch (e) {} };
  function km(a, b) { const r = Math.PI / 180, dLat = (b.lat - a.lat) * r, dLon = (b.lon - a.lon) * r;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLon / 2) ** 2; return Math.round(12742 * Math.asin(Math.sqrt(h))); }
  const palier = d => PALIERS.find(p => d < p[0]);
  function arc(a, b, n = 64) {   // grand cercle (le plus court chemin sur la Terre)
    const r = Math.PI / 180, [l1, p1, l2, p2] = [a.lon * r, a.lat * r, b.lon * r, b.lat * r];
    const d = 2 * Math.asin(Math.sqrt(Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2));
    if (d < 1e-6) return [[a.lon, a.lat], [b.lon, b.lat]];
    const pts = [];
    for (let i = 0; i <= n; i++) { const f = i / n, A = Math.sin((1 - f) * d) / Math.sin(d), B = Math.sin(f * d) / Math.sin(d);
      const x = A * Math.cos(p1) * Math.cos(l1) + B * Math.cos(p2) * Math.cos(l2), y = A * Math.cos(p1) * Math.sin(l1) + B * Math.cos(p2) * Math.sin(l2), z = A * Math.sin(p1) + B * Math.sin(p2);
      pts.push([Math.atan2(y, x) / r, Math.atan2(z, Math.hypot(x, y)) / r]); }
    for (let i = 1; i < pts.length; i++) { while (pts[i][0] - pts[i - 1][0] > 180) pts[i][0] -= 360; while (pts[i][0] - pts[i - 1][0] < -180) pts[i][0] += 360; }
    return pts;
  }
  function charge(src, css) { return new Promise((ok, ko) => { const e = document.createElement(css ? 'link' : 'script');
    if (css) { e.rel = 'stylesheet'; e.href = src; } else e.src = src; e.onload = ok; e.onerror = ko; document.head.appendChild(e); }); }

  async function ouvrir(el) {
    racine = el;
    if (!document.getElementById('gk-css')) { const s = document.createElement('style'); s.id = 'gk-css'; s.textContent = CSS; document.head.appendChild(s); }
    racine.innerHTML = '<div class="gk-page"><p class="gk-k">GEOKIOSK</p><p>Chargement de la partie du jour…</p></div>';
    try { P = await (await fetch('geokiosk.json?t=' + Date.now(), {cache: 'no-store'})).json(); } catch (e) { P = null; }
    if (!P || !P.etapes || !P.etapes.length) { racine.innerHTML = '<div class="gk-page"><p class="gk-k">GEOKIOSK</p><h1>Pas encore de partie</h1><p>La partie du jour se prépare toute seule avec la collecte de presse. Reviens dans un quart d\'heure.</p><button class="gk-b" data-q>Retour</button></div>'; racine.querySelector('[data-q]').onclick = quitter; return; }
    const fait = lire(); if (fait && fait.fini) return bilan(fait.resultats);
    accueil();
  }
  function quitter() { clearInterval(minuteur); location.hash = 'compte'; }
  const nbLieux = () => P.etapes.length + (P.mystere ? 1 : 0);
  const date = () => new Date(P.jour + 'T12:00:00').toLocaleDateString('fr-FR', {weekday: 'long', day: 'numeric', month: 'long'});

  function accueil() {
    racine.innerHTML = `<div class="gk-page">
      <div class="gk-l1" style="padding:0"><span class="gk-k">GEOKIOSK · ESSAI ADMIN</span><button class="gk-x" data-q aria-label="Fermer">✕</button></div>
      <h1>Où se passe <i>l'actu</i>&nbsp;?</h1>
      <p style="color:var(--gris);margin:0">${esc(date())} · ${nbLieux()} lieux tirés des titres de presse d'hier et d'aujourd'hui</p>
      <div class="gk-bloc"><ol>
        <li>Lis le titre : le nom de la ville est caché.</li>
        <li>Pose ton épingle sur la carte (zoome avec deux doigts). 60 secondes par titre.</li>
        <li>🎯 moins de 100 km : 100 pts · 🟩 500 km : 75 · 🟨 1 500 km : 50 · 🟧 3 000 km : 25. Un indice coûte 25 pts.</li>
        ${P.mystere ? '<li>⭐ Lieu mystère à la fin : trouve-le avec un seul titre et tes points sont triplés.</li>' : ''}
      </ol></div>
      <button class="gk-b lime" style="width:100%" data-go>Jouer</button>
      <p class="gk-src" style="text-align:center;margin-top:10px">Rien à voir avec tes strilli : c'est un jeu à part, visible par toi seul pour l'instant.</p></div>`;
    racine.querySelector('[data-q]').onclick = quitter;
    racine.querySelector('[data-go]').onclick = jeu;
  }

  async function jeu() {
    racine.innerHTML = `<div class="gk-carte"><div class="gk-map" data-map></div><div class="gk-astuce" data-ast>Pince pour zoomer · touche pour poser ton épingle</div></div>
      <div class="gk-tete gk-verre"><div class="gk-prog" data-prog></div>
        <div class="gk-l1"><span class="gk-pil" data-et></span><span class="gk-score" data-sc>0 pt</span>
          <span class="gk-anneau" data-ch style="margin-left:auto"><svg width="38" height="38"><circle cx="19" cy="19" r="16" fill="none" stroke="rgba(11,18,32,.1)" stroke-width="4"/><circle data-arc cx="19" cy="19" r="16" fill="none" stroke="#0B1220" stroke-width="4" stroke-linecap="round" stroke-dasharray="100.5" stroke-dashoffset="0" style="transition:stroke-dashoffset 1s linear,stroke .3s"/></svg><b data-chn>60</b></span>
          <button class="gk-x" data-q aria-label="Fermer" style="margin-left:4px">✕</button></div>
        <div class="gk-titre" data-titre></div><div data-pistes></div><div class="gk-puces" data-ind></div></div>
      <div class="gk-pied gk-verre"><button class="gk-b bis" data-ind-b>💡 Indice</button><button class="gk-b" data-val disabled>Valider</button></div>
      <div class="gk-volet" data-volet></div>`;
    const q = s => racine.querySelector(s);
    q('[data-q]').onclick = () => { if (confirm('Quitter la partie ?')) quitter(); };
    if (!window.maplibregl) { await charge(ML + 'maplibre-gl.css', true); await charge(ML + 'maplibre-gl.js'); }
    ml = window.maplibregl;
    map = new ml.Map({container: q('[data-map]'), style: STYLE, center: [10, 30], zoom: 1.6, attributionControl: {compact: true}, dragRotate: false, pitchWithRotate: false});
    map.touchZoomRotate.disableRotation();
    map.on('style.load', () => {
      try { map.setProjection({type: 'globe'}); } catch (e) {}
      map.getStyle().layers.forEach(l => { if (l.type === 'symbol') map.setLayoutProperty(l.id, 'visibility', 'none'); });   // aucun nom de lieu
      map.addSource('gk-trajet', {type: 'geojson', data: {type: 'FeatureCollection', features: []}});
      map.addLayer({id: 'gk-trajet', type: 'line', source: 'gk-trajet', paint: {'line-color': '#191523', 'line-width': 3, 'line-dasharray': [2, 1.5]}});
    });
    map.on('click', e => poser(e.lngLat));
    etat = {etape: 0, resultats: []};
    q('[data-ind-b]').onclick = indice; q('[data-val]').onclick = valider;
    lancer();
  }
  const lieu = () => etat.etape < P.etapes.length ? P.etapes[etat.etape] : P.mystere;
  const mystere = () => etat.etape >= P.etapes.length;
  function pin(c, label) { const e = document.createElement('div'); e.className = 'gk-pin'; e.innerHTML = (label ? `<span>${esc(label)}</span>` : '') + `<i style="background:${c}"></i>`; return e; }
  function lancer() {
    const q = s => racine.querySelector(s), L = lieu(), n = nbLieux();
    Object.assign(etat, {pose: null, indices: 0, pistes: 1, valide: false, reste: DUREE});
    mPose && mPose.remove(); mVrai && mVrai.remove(); mPose = mVrai = null;
    if (map.getSource('gk-trajet')) map.getSource('gk-trajet').setData({type: 'FeatureCollection', features: []});
    map.flyTo({center: [10, 30], zoom: 1.6, duration: 700});
    q('[data-prog]').innerHTML = Array.from({length: n}, (_, i) => `<i class="${i < etat.etape ? 'f' : i === etat.etape ? 'c' : ''}"></i>`).join('');
    q('[data-et]').textContent = mystere() ? '⭐ MYSTÈRE' : `${etat.etape + 1} / ${P.etapes.length}`;
    const tot = etat.resultats.reduce((x, r) => x + r.pts, 0); q('[data-sc]').textContent = fmt(tot) + (tot > 1 ? ' pts' : ' pt');
    q('[data-ind]').innerHTML = ''; q('[data-val]').disabled = true; q('[data-ast]').style.opacity = 1;
    const b = q('[data-ind-b]'); b.disabled = false;
    if (mystere()) { q('[data-titre]').innerHTML = '<span style="font:15px var(--texte);color:var(--gris)">Quelle ville fait parler la presse ? Moins tu lis de titres, plus tu gagnes.</span>'; pistes(); b.textContent = '📰 Titre suivant'; }
    else { q('[data-titre]').innerHTML = cache(L.masque); q('[data-pistes]').innerHTML = ''; b.textContent = '💡 Indice'; }
    q('[data-volet]').classList.remove('ouvert'); q('.gk-pied').style.opacity = 1; setTimeout(() => { if (!etat.valide) q('[data-volet]').innerHTML = ''; }, 450);
    clearInterval(minuteur); chrono();
    minuteur = setInterval(() => { etat.reste--; chrono(); if (etat.reste <= 0) { clearInterval(minuteur); valider(); } }, 1000);
  }
  function pistes() { racine.querySelector('[data-pistes]').innerHTML = P.mystere.pistes.slice(0, etat.pistes).map((p, i) => `<div class="gk-piste">${cache(p.masque)}<small>Titre ${i + 1} sur 3 · tes points × ${MULT[i]}</small></div>`).join(''); }
  function chrono() { const c = racine.querySelector('[data-ch]'); if (!c) return;
    c.querySelector('[data-chn]').textContent = etat.reste; c.classList.toggle('vite', etat.reste <= 10);
    const a = c.querySelector('[data-arc]'); a.style.strokeDashoffset = 100.5 * (1 - etat.reste / DUREE); a.style.stroke = etat.reste <= 10 ? ROUGE : '#0B1220'; }
  function poser(ll) {
    if (etat.valide || etat.reste <= 0) return;
    etat.pose = {lat: ll.lat, lon: ((ll.lng + 540) % 360) - 180};
    if (!mPose) mPose = new ml.Marker({element: pin(BLEU), anchor: 'bottom'}).setLngLat(ll).addTo(map); else mPose.setLngLat(ll);
    racine.querySelector('[data-val]').disabled = false; racine.querySelector('[data-ast]').style.opacity = 0;
  }
  function indice() {
    if (etat.valide) return; const L = lieu(), b = racine.querySelector('[data-ind-b]');
    if (mystere()) { if (etat.pistes < 3) { etat.pistes++; pistes(); } if (etat.pistes >= 3) b.disabled = true; return; }
    etat.indices++;
    racine.querySelector('[data-ind]').insertAdjacentHTML('beforeend', `<span>${etat.indices === 1 ? '🌍 ' + esc(L.continent) : '🏳️ ' + esc(L.pays)} · −25 pts</span>`);
    if (etat.indices >= 2) b.disabled = true;
  }
  function valider() {
    if (etat.valide) return; etat.valide = true; clearInterval(minuteur);
    const q = s => racine.querySelector(s), L = lieu(), vrai = {lat: L.lat, lon: L.lon}, ep = etat.pose;
    q('[data-val]').disabled = true; q('[data-ind-b]').disabled = true;
    let dist = null, p = PALIERS[4], pts = 0;
    if (ep) { dist = km(ep, vrai); p = palier(dist); pts = mystere() ? p[2] * MULT[etat.pistes - 1] : Math.max(0, p[2] - 25 * etat.indices); }
    etat.resultats.push({lieu: L.lieu, pays: L.pays, dist, pts, carre: ep ? p[1] : '⬜', indices: etat.indices, pistes: etat.pistes, mystere: mystere(),
      titre: mystere() ? null : L.titre, source: L.source, url: L.url});
    q('[data-titre]').innerHTML = mystere() ? `<span style="font:15px var(--texte);color:var(--gris)">Le lieu mystère était…</span>` : cache(L.masque, L.lieu);
    if (mystere()) q('[data-pistes]').innerHTML = P.mystere.pistes.map(x => `<div class="gk-piste">${cache(x.masque, L.lieu)}</div>`).join('');
    mVrai = new ml.Marker({element: pin(ROUGE, L.lieu), anchor: 'bottom'}).setLngLat([L.lon, L.lat]).addTo(map);
    const h = q('.gk-carte').getBoundingClientRect().height, haut = Math.round(q('.gk-tete').getBoundingClientRect().bottom) + 20, bas = Math.round(h * .55);
    if (ep) {
      const ligne = arc(ep, vrai);
      map.getSource('gk-trajet') && map.getSource('gk-trajet').setData({type: 'Feature', geometry: {type: 'LineString', coordinates: ligne}});
      const lons = ligne.map(c => c[0]), lats = ligne.map(c => c[1]);
      map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], {padding: {top: haut, left: 40, right: 40, bottom: bas}, maxZoom: 9, duration: 1200});
    } else map.flyTo({center: [L.lon, L.lat], zoom: 5, padding: {top: haut, bottom: bas}, duration: 1200});
    if (p[1] === '🎯') confettis();
    const detail = dist === null ? '⏱ Temps écoulé, pas d’épingle' : mystere() ? `<b>${fmt(dist)} km</b> · ${p[2]} pts × ${MULT[etat.pistes - 1]}`
      : `<b>${fmt(dist)} km</b> d'erreur · ${p[3]}${etat.indices ? ` · ${etat.indices} indice${etat.indices > 1 ? 's' : ''} (−${25 * etat.indices})` : ''}`;
    const arts = (mystere() ? P.mystere.pistes : [L]).map(x => `<div class="gk-titre">${esc(x.titre)}</div><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.source)} · lire l'article ↗</a>`).join('<div style="height:8px"></div>');
    const dernier = etat.etape >= nbLieux() - 1;
    const v = q('[data-volet]');
    v.innerHTML = `<div class="gk-res"><div class="p">${dist === null ? '⬜' : p[1]}</div><div><div class="n">+${fmt(pts)} pts</div><div class="t">${detail}</div></div></div>
      <div class="gk-art">${arts}</div>
      <p class="gk-src" style="margin:0 0 12px">${esc(L.lieu)}, ${esc(L.pays)}${L.pop ? ' · ' + fmt(Math.round(L.pop / 1000) * 1000) + ' habitants' : ''} · cité par ${L.sites} site${L.sites > 1 ? 's' : ''} en 24 h</p>
      <button class="gk-b ${dernier ? 'lime' : ''}" data-suiv style="width:100%">${dernier ? 'Voir mon bilan' : etat.etape === P.etapes.length - 1 && P.mystere ? 'Vers le lieu mystère ⭐' : 'Titre suivant →'}</button>`;
    setTimeout(() => { v.classList.add('ouvert'); q('.gk-pied').style.opacity = 0; }, ep ? 1300 : 900);
    v.querySelector('[data-suiv]').onclick = () => { etat.etape++; if (etat.etape >= nbLieux()) { ecrire({fini: true, resultats: etat.resultats}); map.remove(); map = null; bilan(etat.resultats); } else lancer(); };
  }
  function confettis() { const cols = ['#CE2F4C', '#D9F24B', '#0C8F57', '#3d6bff', '#fff'];
    for (let i = 0; i < 50; i++) { const d = document.createElement('div'); d.className = 'gk-conf'; d.style.left = Math.random() * 100 + '%'; d.style.background = cols[i % 5]; d.style.animationDelay = Math.random() * .4 + 's'; racine.appendChild(d); setTimeout(() => d.remove(), 2300); }
    try { navigator.vibrate && navigator.vibrate([60, 40, 60]); } catch (e) {} }

  function bilan(res) {
    const total = res.reduce((s, r) => s + r.pts, 0), kmT = res.reduce((s, r) => s + (r.dist ?? 0), 0);
    const my = res.find(r => r.mystere), gr = res.filter(r => !r.mystere).map(r => r.carre).join('');
    const et = my ? (my.pts > 0 ? `⭐×${MULT[my.pistes - 1]}` : '⭐✖️') : '';
    const max = P.etapes.length * 100 + (P.mystere ? 300 : 0);
    const texte = `GeoKiosk · ${new Date(P.jour + 'T12:00:00').toLocaleDateString('fr-FR', {day: 'numeric', month: 'short'})} 🌍\n${gr} ${et}\n${fmt(total)} pts · ${fmt(kmT)} km d'erreur`;
    racine.innerHTML = `<div class="gk-page">
      <div class="gk-l1" style="padding:0"><span class="gk-k">GEOKIOSK · ${esc(date().toUpperCase())}</span><button class="gk-x" data-q aria-label="Fermer">✕</button></div>
      <div class="gk-gros" style="margin-top:14px">${fmt(total)} <span style="font-size:20px">pts</span></div>
      <div style="color:var(--gris)">sur ${max} possibles · ${fmt(kmT)} km d'erreur au total</div>
      <div class="gk-grille">${gr} <span style="font-size:22px">${et}</span></div>
      <div class="gk-bloc">${res.map(r => `<div class="gk-ligne"><span>${r.mystere ? '⭐' : r.carre} <b>${esc(r.lieu)}</b> <span style="color:var(--gris)">${esc(r.pays)}</span>
        ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.source)} ↗</a>` : ''}</span><span style="white-space:nowrap">${r.dist === null ? '—' : fmt(r.dist) + ' km'} · <b>${r.pts}</b></span></div>`).join('')}</div>
      <p class="gk-k">À PARTAGER (LES LIEUX RESTENT SECRETS)</p><div class="gk-partage" data-txt>${esc(texte)}</div>
      <button class="gk-b lime" style="width:100%" data-copier>📋 Copier</button>
      <p class="gk-src" style="text-align:center;margin:14px 0 6px">Demain, de nouveaux lieux de l'actu.</p>
      <button class="gk-b bis" style="width:100%" data-rejouer>Rejouer (admin)</button></div>`;
    racine.querySelector('[data-q]').onclick = quitter;
    racine.querySelector('[data-copier]').onclick = async () => {
      try { await navigator.clipboard.writeText(texte); window.dire && dire('Copié !'); }
      catch (e) { const r = document.createRange(); r.selectNodeContents(racine.querySelector('[data-txt]')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); } };
    racine.querySelector('[data-rejouer]').onclick = () => { try { localStorage.removeItem(cle()); } catch (e) {} accueil(); };
  }
  window.GeoKiosk = {ouvrir, fermer() { clearInterval(minuteur); if (map) { map.remove(); map = null; } }};
})();
