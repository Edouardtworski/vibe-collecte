/* GeoKiosk (6/12/2026, essai) : retrouver sur la carte la ville cachée dans un titre de presse.
   · Partie du jour (solo) : geokiosk.json (scripts/geokiosk.py), 5 titres (lieu mystère retiré le 6/12, décision d'Eddy), résultats gardés dans ce téléphone.
   · Duel 1 contre 1 (supabase/geokiosk.sql) : en direct ou en différé, contre un ami (lien ?geo=CODE), un membre de ses ligues
     ou un joueur au hasard ; titres tirés de la réserve geo_lieux (jour, semaine, mois, année) ; réponses gardées sur le serveur.
   · Points façon GeoGuessr : 5 000 × e^(−distance / 1 500 km), 5 000 sous 25 km ; duel à 6 000 points de vie.
   Carte : MapLibre GL + tuiles OpenFreeMap (OpenStreetMap), sans noms de lieux pendant le jeu. Ne touche ni aux cours ni aux strilli. */
(function () {
  const ML = 'https://cdn.jsdelivr.net/npm/maplibre-gl@5.19.0/dist/';
  const STYLE = 'https://tiles.openfreemap.org/styles/liberty';
  const MULT_MY = [1, .6, .3], DUREE = 60, BLEU = '#3d6bff', ROUGE = '#CE2F4C', ORANGE = '#F08A24';
  const PERIODES = {jour: 'Aujourd’hui', semaine: 'La semaine', mois: 'Le mois', annee: 'L’année'};
  const LOGO = '<span class="gk-logo">ge<svg class="gk-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="none" stroke="#D9F24B" stroke-width="2.6"/><ellipse cx="12" cy="12" rx="4.3" ry="10" fill="none" stroke="#D9F24B" stroke-width="1.9"/><line x1="2" y1="12" x2="22" y2="12" stroke="#D9F24B" stroke-width="1.9"/></svg>K<span class="gk-lo">ı<svg viewBox="0 0 24 34" aria-hidden="true"><path d="M12 1C6 1 1 6 1 12c0 9 11 21 11 21s11-12 11-21C23 6 18 1 12 1z" fill="#CE2F4C"/><circle cx="12" cy="12" r="4.5" fill="#0B1220"/></svg></span>osk</span>';
  let IX = [];   // index des époques (histoire/index.json)
  const datesEp = i => i.groupe === 'annee' || i.groupe === 'theme' || i.groupe === 'jour' ? i.nom : i.id === 'avant-1870' ? '1700–1869' : i.id === '0001-1499' ? 'Avant 1500' : String(i.id).replace('-', '–');
  const EMO_THEME = {naissances: '👶', noms: '🏷️', patrimoine: '🏛️', sport: '🚴', tableaux: '🖼️'};
  const nomPer = p => PERIODES[p] || (/^cejour-/.test(p) ? '📅 Ce jour-là · ' + (+String(p).slice(10)) + ' ' + MOIS[+String(p).slice(7, 9) - 1] : null) || (() => { const t = IX.find(x => x.id === p && x.groupe === 'theme'); if (t) return '🎯 ' + t.nom; const i = IX.find(x => x.id === p); return i ? '🕰️ ' + datesEp(i) + (i.groupe === 'annee' ? '' : ' · ' + i.nom) : '🕰️ ' + String(p).replace(/^an-/, ''); })();
  const CSS = `#e-geo{max-width:none;position:fixed;inset:0;z-index:60;background:var(--papier);display:flex;flex-direction:column}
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
.maplibregl-ctrl-attrib{font-size:10px}
.gk-h{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:20px;padding:16px;margin:14px 0}
.gk-h h2{font:800 20px/1.15 var(--texte);margin:2px 0 4px;color:#fff}.gk-h p{margin:0;color:#9AA6BF;font-size:13.5px}
.gk-seg{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0 12px}
.gk-seg button{flex:1;min-width:0;border:1px solid rgba(255,255,255,.14);background:transparent;color:#EEF1F7;border-radius:12px;padding:10px 6px;font:700 13px var(--texte)}
.gk-seg button.on{background:var(--lime);border-color:var(--lime);color:#0B1220}.gk-seg button:disabled{opacity:.3}
.gk-choix{display:flex;flex-direction:column;gap:8px}
.gk-choix .gk-b{text-align:left;display:flex;align-items:center;gap:10px;background:rgba(255,255,255,.1);color:#fff}
.gk-choix .gk-b small{display:block;font:600 12px var(--texte);color:#9AA6BF;margin-top:2px}
.gk-d{display:flex;align-items:center;gap:10px;padding:11px 0;border-top:1px solid rgba(255,255,255,.1);font-size:14px;cursor:pointer}
.gk-d:first-child{border-top:0}.gk-d .e{margin-left:auto;font:800 12px var(--texte);border-radius:999px;padding:4px 9px;background:rgba(255,255,255,.1);white-space:nowrap}
.gk-d .e.a{background:var(--lime);color:#0B1220}.gk-d .e.g{background:#0C8F57;color:#fff}.gk-d .e.p{background:${ROUGE};color:#fff}
.gk-pvs{display:flex;gap:10px;margin-top:10px}.gk-pvb{flex:1;min-width:0}
.gk-pvb .n{display:flex;justify-content:space-between;font:700 11.5px var(--texte);color:#0B1220;margin-bottom:3px}.gk-pvb .n span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gk-pvb .b{height:8px;border-radius:4px;background:rgba(11,18,32,.1);overflow:hidden}.gk-pvb .b i{display:block;height:100%;border-radius:4px;transition:width 1s ease}
.gk-page .gk-pvb .n{color:#EEF1F7}.gk-page .gk-pvb .b{background:rgba(255,255,255,.12)}
.gk-flash{position:absolute;left:50%;top:calc(var(--gk-haut,180px) + 10px);transform:translateX(-50%);z-index:5;background:${ROUGE};color:#fff;font:800 13px var(--texte);padding:8px 14px;border-radius:999px;box-shadow:0 6px 20px rgba(206,47,76,.45);white-space:nowrap}
.gk-code{font:800 34px/1 var(--mono);letter-spacing:.12em;text-align:center;color:var(--lime);margin:12px 0}
.gk-pouls{width:14px;height:14px;border-radius:50%;background:var(--lime);display:inline-block;animation:gkP 1.2s ease-in-out infinite;vertical-align:middle;margin-right:8px}
@keyframes gkP{50%{transform:scale(.55);opacity:.5}}
.gk-vs{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:13.5px;padding:6px 0}.gk-vs b{font-size:15px}
.gk-amis{max-height:50vh;overflow:auto}
.gk-regles{list-style:none;padding:0;margin:14px 0 0}.gk-regles li{display:flex;gap:12px;align-items:flex-start;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:18px;padding:13px 14px;margin-bottom:9px;font-size:14.5px;line-height:1.4}
.gk-regles li>span{font-size:22px;line-height:1}.gk-regles b{color:#fff}.gk-regles small{display:block;color:#9AA6BF;font-size:12.5px;margin-top:3px}
.gk-date{font:800 11.5px var(--mono);letter-spacing:.08em;color:${ROUGE};text-transform:uppercase;margin-bottom:3px}
.gk-lire a{display:block;margin-top:7px;font:700 13.5px var(--texte);color:#2747c9;text-decoration:none}
.gk-comp{margin-top:10px;font-size:13.5px;line-height:1.45;color:#2b3550}.gk-comp b{display:block;font:800 12px var(--texte);color:#0B1220;margin-bottom:3px}
.gk-appris{padding:12px 0;border-top:1px solid rgba(255,255,255,.1)}.gk-appris:first-child{border-top:0}
.gk-appris .d{font:700 11px var(--mono);letter-spacing:.06em;color:#9AA6BF;text-transform:uppercase}
.gk-appris .f{font-family:Newsreader,Georgia,serif;font-size:16.5px;line-height:1.3;margin:3px 0}.gk-appris .gk-trouve{background:none;color:var(--lime);padding:0}
.gk-appris a{display:inline-block;margin:4px 12px 0 0;font-size:12.5px;color:#9AA6BF}
.gk-rang{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;margin:8px -18px 12px;padding:0 18px 4px;scrollbar-width:none}.gk-rang::-webkit-scrollbar{display:none}
.gk-rang button{flex:0 0 auto;scroll-snap-align:start;min-width:84px;max-width:150px;text-align:left;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.04);color:#EEF1F7;border-radius:14px;padding:10px 12px;font:700 13px var(--texte)}
.gk-rang button b{display:block;font:800 17px/1.1 var(--texte);letter-spacing:-.01em;color:#fff;white-space:nowrap}
.gk-rang button span{display:block;margin-top:4px;font-weight:600;font-size:12.5px;line-height:1.25;color:#C9D1E3;white-space:normal}
.gk-rang button small{display:block;margin-top:5px;font:600 11px var(--mono);color:#9AA6BF}
.gk-rang button.on{background:var(--lime);border-color:var(--lime)}.gk-rang button.on b,.gk-rang button.on span,.gk-rang button.on small{color:#0B1220}
.gk-logo{display:inline-block;font:700 1em/1 var(--texte);letter-spacing:-.02em;color:#fff;white-space:nowrap;padding-top:.3em}.gk-lg{width:.66em;height:.66em;vertical-align:-.04em;margin:0 .01em}.gk-lo{position:relative;display:inline-block}.gk-lo svg{position:absolute;left:50%;top:-.3em;width:.42em;height:.6em;transform:translateX(-50%)}.gk-base{font-family:Newsreader,Georgia,serif;font-style:italic;color:#C9D1E3;font-size:18px;margin:6px 0 0}
.gk-gal{margin-top:5px;font-size:12.5px;line-height:1.4;color:#5a6378}.gk-gal b{color:#0B1220}.gk-gal button{border:0;background:rgba(11,18,32,.08);border-radius:999px;padding:3px 9px;font:700 11.5px var(--texte);margin-left:4px}
.gk-page .gk-gal{color:#9AA6BF}.gk-page .gk-gal b{color:#fff}.gk-page .gk-gal button{background:rgba(255,255,255,.12);color:#fff}
.gk-jour{display:block;width:100%;text-align:center;border:0;border-radius:20px;padding:18px;margin:16px 0 4px;background:var(--lime);color:#0B1220}
.gk-jour b{display:block;font:800 20px/1.15 var(--texte)}.gk-jour small{display:block;margin-top:4px;font:600 13px var(--texte);opacity:.75}
.gk-tu{display:flex;align-items:center;gap:14px;width:100%;text-align:left;margin-top:10px;padding:18px 16px;border-radius:20px;border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.06);color:#fff}
.gk-tu em{font-style:normal;font-size:30px}.gk-tu b{display:block;font:800 19px/1.15 var(--texte)}.gk-tu small{display:block;margin-top:3px;font:600 13px var(--texte);color:#9AA6BF}
.gk-tu i,.gk-li i{font-style:normal;margin-left:auto;color:#9AA6BF;font-size:20px}
.gk-li{display:flex;align-items:center;gap:10px;width:100%;text-align:left;margin-top:8px;padding:14px 16px;border-radius:16px;border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.06);color:#fff}
.gk-li b{font:800 17px/1.15 var(--texte);white-space:nowrap}.gk-li span{min-width:0;font:600 13px/1.25 var(--texte);color:#9AA6BF}
.gk-ret{border:0;background:none;color:#9AA6BF;font:700 14px var(--texte);padding:8px 0}.gk-t2{font:800 24px/1.15 var(--texte);color:#fff;margin:4px 0 12px}
.gk-une{display:block;margin:10px 2px 0;color:#C9D1E3;font:600 13px var(--texte)}
.gk-vb{display:flex;align-items:center;gap:12px;width:100%;text-align:left;border:0;border-radius:16px;padding:14px;margin-top:8px;background:rgba(25,21,35,.07);color:inherit;font-weight:800;font-size:16px;font-family:inherit}
.gk-vb small{display:block;font-weight:600;font-size:12.5px;opacity:.65;margin-top:2px}.gk-vb.lime{background:#D9F24B;color:#0B1220}.gk-vb:disabled{opacity:.35}
.gk-vseg{display:flex;gap:6px;margin:10px 0 6px}.gk-vseg button{flex:1;border:1.5px solid rgba(25,21,35,.2);background:transparent;border-radius:12px;padding:10px;font-weight:700;font-size:14px;font-family:inherit;color:inherit}
.gk-vseg button.on{background:#0B1220;color:#fff;border-color:#0B1220}.gk-vm{font-size:12.5px;opacity:.7;margin:8px 2px 0}.gk-vret{border:0;background:none;color:inherit;opacity:.6;font-weight:700;font-size:14px;font-family:inherit;padding:0 0 8px}
.gk-aide{border:0;background:rgba(255,255,255,.1);color:#fff;border-radius:999px;padding:7px 12px;font:700 12.5px var(--texte);margin-left:auto}`;

  let racine, P, map, ml, etat, minuteur, sondage, mPose, mVrai, mAdv, duel, opts = {};
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const fmt = n => Number(n).toLocaleString('fr-FR');
  const cache = (m, nom) => esc(m).replaceAll('{X}', nom ? `<span class="gk-trouve">${esc(nom)}</span>` : '<span class="gk-cache"></span>');
  // 11/12 : événement de Wikidata — après la réponse on montre la phrase d'origine (le nom masqué n'est pas toujours celui du lieu)
  const revele = L => (L.k || L.genre) === 'evt' && L.titre ? esc(L.titre) : cache(L.masque, L.lieu);
  const cle = () => 'strillo-geo-' + (P && P.jour);
  const lire = () => { try { return JSON.parse(localStorage.getItem(cle()) || 'null'); } catch (e) { return null; } };
  const ecrire = v => { try { localStorage.setItem(cle(), JSON.stringify(v)); } catch (e) {} };
  const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  const dateTxt = d => { const [a, m, j] = String(d || '').split('-').map(Number); if (!a) return ''; if (!m) return String(a);
    return (j ? (j === 1 ? '1er' : j) + ' ' : '') + MOIS[m - 1] + ' ' + a; };
  const nomLieu = L => L.actuel ? `${L.lieu} (aujourd’hui ${L.actuel})` : L.lieu;
  const titreWiki = u => { try { return decodeURIComponent(u.split('/wiki/')[1].split('#')[0]).replaceAll('_', ' '); } catch (e) { return ''; } };
  // 10/12 (remarque d'Eddy, cas Trotski) : lien principal = la page du mois, ouverte et surlignée sur la ligne de l'événement
  // (fragment de texte #:~:text=, compris par Chrome et Safari ; sinon la page s'ouvre en haut) ; page de l'événement seulement
  // si c'en est un (bataille, traité… : champ r) ; la personne ou le sujet en lien secondaire (champ w)
  function surLigne(L) {
    const mots = String(L.titre || '').split(/\s+/);
    let best = [], cur = [];
    for (const w of mots) { if (/^[A-Za-zÀ-ÖØ-öø-ÿ]+$/.test(w)) { cur.push(w); if (cur.length > best.length) best = cur.slice(); } else cur = []; }
    best = best.slice(0, 6);
    return best.length >= 3 ? L.url + '#:~:text=' + encodeURIComponent(best.join(' ')) : L.url;
  }
  const jourTxt = d => { const [, m, j] = String(d || '').split('-').map(Number); return j ? `, au ${j === 1 ? '1er' : j} ${MOIS[m - 1]}` : ''; };
  // Gallica (10/12) : la recherche directe est bloquée par la protection de la BnF ; en attendant son accord, lien vers le
  // calendrier des numéros de l'année (page publique) : le joueur va lui-même au jour de l'événement et aux jours suivants
  function gallica(L) {
    if (!/^\d{4}-\d{2}/.test(L.date || '') || L.date > '1944-08-06' || L.date < '1854-01') return null;
    const y = +L.date.slice(0, 4);
    const j = y < 1863 ? ['Le Figaro', 'cb34355551z'] : y < 1876 ? ['Le Petit Journal', 'cb32895690j'] : ['Le Petit Parisien', 'cb34419111x'];
    // 10/12 (test d'Eddy : le lien vers un jour précis ouvre bien le bon numéro) : numéro du lendemain si la date est connue au jour
    if (/^\d{4}-\d{2}-\d{2}$/.test(L.date)) { const t = new Date(L.date + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + 1);
      const iso = t.toISOString().slice(0, 10);
      if (iso <= '1944-08-16') return {nom: j[0], y, jour: dateTxt(iso), url: `https://gallica.bnf.fr/ark:/12148/${j[1]}/date${iso.replaceAll('-', '')}`}; }
    return {nom: j[0], y, url: `https://gallica.bnf.fr/ark:/12148/${j[1]}/date${y}`};
  }
  function motGallica(L) {   // mot à chercher dans le journal : le nom de la personne ou du sujet (w), sinon le lieu tel qu'écrit à l'époque
    const t = L.w ? titreWiki(L.w).replace(/\s*\(.*\)$/, '') : '';
    return t.split(/\s+/).filter(x => x.length >= 4).pop() || (String(L.lieu || '').length >= 4 ? L.lieu : '');
  }
  function liens(L) {
    if (L.k === 'presse') return `<a href="${esc(L.url)}" target="_blank" rel="noopener">📰 ${esc(L.source)} · lire l'article ↗</a>`;
    // 11/12 : événements de Wikidata (k = evt) et modes à thème : pas de page du mois, l'article est dans « lire » ou « w » ;
    // archives de l'INA (simple lien de recherche) pour les événements depuis 1945
    const histo = !L.k || L.k === 'wiki' || L.k === 'evt';
    const g = histo ? gallica(L) : null, G = L.g;   // G : article retrouvé dans la presse de l'époque (10/12)
    const tete = L.k === 'wiki' || !L.k ? `<a href="${esc(surLigne(L))}" target="_blank" rel="noopener">📖 Wikipédia · ${esc(titreWiki(L.url))}${esc(jourTxt(L.date))} ↗</a>` : '';
    const qIna = histo && String(L.date || '') >= '1945' ? (L.lire ? titreWiki(L.lire).replace(/\s*\(.*\)$/, '') : `${L.lieu} ${String(L.date).slice(0, 4)}`) : '';
    const ina = qIna ? `<a href="https://www.ina.fr/recherche?q=${encodeURIComponent(qIna)}" target="_blank" rel="noopener">📺 Archives de l'INA · chercher « ${esc(qIna)} » ↗</a>` : '';
    if (G) return tete
      + (G.u   // 13/12 : article retrouvé dans les archives du Temps (Gazette de Lausanne, Journal de Genève)
        ? `<a href="${esc(G.u)}" target="_blank" rel="noopener">🗞️ ${esc(G.n.replace(/^(la|le) /, m => m[0].toUpperCase() + m.slice(1)))} du ${esc(dateTxt(G.j))}, ${G.p === 1 ? 'à la une' : 'page ' + G.p} · Archives Le Temps ↗</a>`
        : `<a href="https://gallica.bnf.fr/ark:/12148/${esc(G.a)}/f${G.p}.item.r=${encodeURIComponent(G.m || '')}" target="_blank" rel="noopener">🗞️ ${esc(G.n)} du ${esc(dateTxt(G.j))}, ${G.p === 1 ? 'à la une' : 'page ' + G.p} · Gallica (BnF) ↗</a>`)
      + (G.x ? `<div class="gk-gal">« ${esc(G.x)}… »</div>` : '')
      + (L.lire ? `<a href="${esc(L.lire)}" target="_blank" rel="noopener">🏛️ L'événement · ${esc(titreWiki(L.lire))} ↗</a>` : '')
      + (L.w ? `<a href="${esc(L.w)}" target="_blank" rel="noopener">🔎 En savoir plus · ${esc(titreWiki(L.w))} ↗</a>` : '') + ina;
    return tete
      + (L.lire ? `<a href="${esc(L.lire)}" target="_blank" rel="noopener">🏛️ L'événement · ${esc(titreWiki(L.lire))} ↗</a>` : '')
      + (L.w ? `<a href="${esc(L.w)}" target="_blank" rel="noopener">🔎 En savoir plus · ${esc(titreWiki(L.w))} ↗</a>` : '') + ina
      + (g ? (g.jour ? `<a href="${esc(g.url)}" target="_blank" rel="noopener">🗞️ ${esc(g.nom)} du ${esc(g.jour)} et des jours suivants · Gallica (BnF) ↗</a>`
          : `<a href="${esc(g.url)}" target="_blank" rel="noopener">🗞️ Feuilleter ${esc(g.nom)} de ${g.y} · Gallica (BnF) ↗</a>`)
        + (motGallica(L) ? `<div class="gk-gal">Pour trouver l'article : ${g.jour ? 'touche la loupe 🔍, puis la flèche → pour les jours suivants' : 'touche « Rechercher »'} et cherche <b>${esc(motGallica(L))}</b> <button type="button" data-gal="${esc(motGallica(L))}">Copier</button></div>` : '') : '');
  }
  async function comprendre(L, el) {   // début de la page Wikipédia de l'événement, sinon du sujet (texte libre, Wikipédia cité)
    const src = L.lire || L.w;
    if (!el || L.k === 'presse' || !src) return;
    try { const r = await (await fetch('https://fr.wikipedia.org/api/rest_v1/page/summary/' + encodeURIComponent(titreWiki(src)))).json();
      let x = (r.extract || '').trim(); if (x.length < 60) return;
      if (x.length > 460) x = x.slice(0, x.lastIndexOf(' ', 450)) + '…';
      el.innerHTML = `<b>Pour comprendre${L.lire ? '' : ' · ' + esc(titreWiki(src))}</b>${esc(x)}`; } catch (e) {}
  }
  const ptsDe = d => d == null ? 0 : d < 25 ? 5000 : Math.round(5000 * Math.exp(-d / 1500));
  const carre = p => p >= 4500 ? '🎯' : p >= 3500 ? '🟩' : p >= 2000 ? '🟨' : p >= 700 ? '🟧' : '🟥';
  const motPts = p => p >= 4500 ? 'Dans le mille !' : p >= 3500 ? 'Très près' : p >= 2000 ? 'Pas loin' : p >= 700 ? 'Encore un effort' : 'Trop loin';
  const q = s => racine.querySelector(s);
  async function rpc(f, a) { const r = await sb.rpc(f, a || {}); if (r.error) throw new Error(r.error.message); return r.data; }
  const dire2 = t => window.dire ? dire(t) : alert(t);
  function km(a, b) { const r = Math.PI / 180, dLat = (b.lat - a.lat) * r, dLon = (b.lon - a.lon) * r;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLon / 2) ** 2; return Math.round(12742 * Math.asin(Math.sqrt(h))); }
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
  function stop() { clearInterval(minuteur); clearInterval(sondage); clearTimeout(stop.t); }
  function finCarte() { stop(); if (map) { map.remove(); map = null; } mPose = mVrai = mAdv = null; }
  const page = html => { finCarte(); racine.innerHTML = `<div class="gk-page">${html}</div>`; const x = q('[data-q]'); if (x) x.onclick = quitter; };
  const entete = t => `<div class="gk-l1" style="padding:0"><span class="gk-k">${t}</span><button class="gk-x" data-q aria-label="Fermer">✕</button></div>`;

  // ───── règles (7/12, remarque d'Eddy : un nouveau joueur arrivait sans aucun contexte) ─────
  const REGLES_VUES = 'strillo-geo-regles';
  const reglesVues = () => { try { return !!localStorage.getItem(REGLES_VUES); } catch (e) { return true; } };
  function regles(suite) {
    page(entete('GEOKIOSK · LES RÈGLES') + `<h1>Où se passe <i>l'actu</i>&nbsp;?</h1>
      <ul class="gk-regles">
        <li><span>🗞️</span><div><b>Un vrai titre de presse, une ville cachée.</b><small>Le nom de la ville (et parfois du pays) est remplacé par une case noire. Les noms sont aussi effacés de la carte.</small></div></li>
        <li><span>📍</span><div><b>Pose ton épingle là où tu penses que ça se passe.</b><small>Pince pour zoomer, touche la carte, puis « Valider ». Tu as 60 secondes par titre.</small></div></li>
        <li><span>🎯</span><div><b>Plus tu es près, plus tu marques : jusqu'à 5 000 points.</b><small>5 000 à moins de 25 km · environ 3 600 à 500 km · 1 800 à 1 500 km.</small></div></li>
        <li><span>⚔️</span><div><b>En duel : 6 000 points de vie chacun.</b><small>À chaque titre, le plus loin perd l'écart de points entre vous deux. À partir du 4e titre, ça compte plus fort. Le premier à 0 a perdu.</small></div></li>
        <li><span>⚡</span><div><b>En direct ou en différé.</b><small>En direct : vous jouez en même temps (dès que l'un répond, l'autre a 15 s). En différé : 5 titres, chacun joue quand il veut.</small></div></li>
        <li><span>💡</span><div><b>Astuce : lis bien le titre.</b><small>Un club, un monument, un élu, une langue… tout est un indice. Ça ne change ni tes strilli ni tes cours.</small></div></li>
      </ul>
      <button class="gk-b lime" style="width:100%;margin-top:8px" data-go>C'est parti !</button>`);
    try { localStorage.setItem(REGLES_VUES, '1'); } catch (e) {}
    q('[data-go]').onclick = () => suite ? suite() : accueil();
  }

  // ───── ouverture et accueil ─────
  async function ouvrir(el, o) {
    racine = el; opts = o || {};
    if (!el.dataset.galBranche) { el.dataset.galBranche = 1; el.addEventListener('click', async ev => { const b = ev.target.closest('[data-gal]'); if (!b || b === el || !el.contains(b)) return;
      try { await navigator.clipboard.writeText(b.dataset.gal); b.textContent = 'Copié ✓'; } catch (e) { b.textContent = b.dataset.gal; } }); }
    if (!document.getElementById('gk-css')) { const s = document.createElement('style'); s.id = 'gk-css'; s.textContent = CSS; document.head.appendChild(s); }
    page(entete('GEOKIOSK') + '<p>Chargement…</p>');
    if (!reglesVues()) return regles(() => suiteOuvrir());
    return suiteOuvrir();
  }
  async function suiteOuvrir() {
    if (opts.code) {
      try { const r = await rpc('geo_rejoindre', {p_code: opts.code}); opts.code = null; return ouvrirDuel(r.id); }
      catch (e) { dire2(e.message); opts.code = null; }
    }
    accueil();
  }
  function quitter() { stop(); finCarte(); if (opts.quitter) opts.quitter(); else location.hash = 'compte'; }
  let choix = {mode: 'direct', periode: 'semaine'};
  try { Object.assign(choix, JSON.parse(localStorage.getItem('strillo-geo-choix') || '{}')); } catch (e) {}

  async function accueil() {
    duel = null;
    // 11/12, 13 h (décision d'Eddy après maquette, « solution A » : l'accueil était trop fourni) : un écran = une question.
    // Accueil = partie du jour + 3 tuiles (actu, histoire, thèmes) ; une tuile ouvre sa liste ; une partie touchée ouvre un volet
    // « Comment veux-tu jouer ? » : solo, défier un ami (direct / différé, puis lien, ligue, hasard), contre le Robot.
    const n0 = new Date(), mj = String(n0.getMonth() + 1).padStart(2, '0') + '-' + String(n0.getDate()).padStart(2, '0');
    const jl = (n0.getDate() === 1 ? '1er' : n0.getDate()) + ' ' + MOIS[n0.getMonth()];
    const CJ = {id: 'jour-' + mj, nom: 'Ce jour-là · ' + jl, groupe: 'jour'};
    // 14/12 : « il y a 100 ans » = lieux tirés de la une du Petit Parisien de ce jour-là, il y a un siècle (Gallica)
    const C100 = {id: 'cent-' + (n0.getFullYear() - 100) + '-' + mj, nom: 'Il y a 100 ans · ' + jl + ' ' + (n0.getFullYear() - 100), groupe: 'cent'};
    if (!['direct', 'differe'].includes(choix.comment)) choix.comment = 'direct';
    let reserve = null, actu = null, cjl = null, c100 = null, ix = [], ecran = 'accueil', duels = null, fv = null, etapeV = 'debut';
    page(entete('ESSAI') + `<div style="font-size:42px;margin-top:10px">${LOGO}</div><p class="gk-base" style="margin-bottom:10px">L’actu a une adresse.</p><div data-zone></div>`);
    const entree = () => ix.find(i => i.id === choix.partie);
    const nomPartie = () => PERIODES[choix.partie] ? 'L’actu · ' + PERIODES[choix.partie] : choix.partie === 'cejour' ? CJ.nom : choix.partie === 'cent' ? C100.nom
      : (() => { const i = entree(); return i ? (i.groupe === 'histoire' ? datesEp(i) + ' · ' + i.nom : i.nom) : ''; })();
    const perDuel = () => choix.partie === 'cejour' ? 'cejour-' + mj : choix.partie;
    const depuis = k => { const d = new Date(Date.now() - ({jour: 1, semaine: 7, mois: 31, annee: 366}[k]) * 864e5); return d.toISOString().slice(0, 10); };
    const listeActu = k => (actu || []).filter(m => m.d >= depuis(k));
    // ce qu'on peut lancer : en solo il faut le fichier de la partie, en duel assez de lieux dans la réserve du serveur
    const soloOk = () => { const p = choix.partie;
      if (p === 'jour') return !!(P && P.etapes && P.etapes.length);
      if (PERIODES[p]) return new Set(listeActu(p).map(m => m.l)).size >= 5;
      if (p === 'cejour') return !!(cjl && cjl.length >= 3);
      if (p === 'cent') return !!(c100 && c100.length >= 3);
      return !!entree(); };
    const duelOk = () => { if (!reserve) return false; const p = choix.partie;
      if (PERIODES[p]) return (reserve[p] || 0) >= 12;
      if (p === 'cejour') return (reserve.cejour || 0) >= 5;
      if (p === 'cent') return false;
      return ((reserve.epoques || {})[p] || 0) >= 12; };
    const garder = () => { try { localStorage.setItem('strillo-geo-choix', JSON.stringify(choix)); } catch (e) {} };
    const ligne = (v, t, s) => `<button class="gk-li" data-v="${esc(v)}"><b>${t}</b>${s ? `<span>${esc(s)}</span>` : ''}<i>›</i></button>`;
    const listeDuels = () => !duels || !duels.length ? '' : `<p class="gk-k" style="margin-top:22px">MES DUELS</p><div class="gk-h" style="margin-top:6px">${duels.map(d => { const [t, c] = etiquette(d);
      return `<div class="gk-d" data-id="${d.id}"><span>${d.mode === 'direct' ? '⚡' : '🕐'}</span><span><b>${esc(d.adv || (d.hasard ? 'Au hasard' : 'Ami invité'))}</b><br><small style="color:#9AA6BF">${esc(nomPer(d.periode))} · ${new Date(d.cree_le).toLocaleDateString('fr-FR', {day: 'numeric', month: 'short'})}</small></span><span class="e ${c}">${t}</span></div>`; }).join('')}</div>`;
    const dessiner = () => { const z = q('[data-zone]'); if (!z) return;
      const an = ix.filter(i => i.groupe === 'annee'), ep = ix.filter(i => i.groupe === 'histoire').sort((a, b) => b.debut - a.debut), th = ix.filter(i => i.groupe === 'theme');
      const f = lire(), fait = f && f.fini;
      if (ecran === 'accueil') z.innerHTML = `<div style="display:flex;align-items:center;gap:10px"><p style="color:#9AA6BF;margin:0">Un titre, un lieu caché : pose ton épingle sur la carte.</p><button class="gk-aide" data-aide>❓ Règles</button></div>
        <button class="gk-jour" data-v="jour"><b>${fait ? 'Partie du jour faite ✓' : 'Jouer la partie du jour'}</b><small>${fait ? `${fmt(f.resultats.reduce((s, r) => s + r.pts, 0))} pts sur ${fmt(maxSolo())} · voir mon bilan ou défier un ami` : '5 lieux · les titres d’aujourd’hui'}</small></button>
        <button class="gk-tu" data-e="actu"><em>📰</em><span><b>L’actu</b><small>La semaine, le mois, l’année</small></span><i>›</i></button>
        <button class="gk-tu" data-e="histoire"><em>🏛️</em><span><b>L’histoire</b><small>Ce jour-là, une année, une époque</small></span><i>›</i></button>
        ${th.length ? `<button class="gk-tu" data-e="themes"><em>🎯</em><span><b>Par thème</b><small>Naissances, anciens noms, sport…</small></span><i>›</i></button>` : ''}
        ${listeDuels()}`;
      else if (ecran === 'actu') z.innerHTML = `<button class="gk-ret" data-e="accueil">‹ Retour</button><h2 class="gk-t2">📰 L’actu</h2>
        ${ligne('jour', 'Aujourd’hui', 'les titres du jour')}${ligne('semaine', 'La semaine', '7 derniers jours')}${ligne('mois', 'Le mois', '30 derniers jours')}${ligne('annee', 'L’année', 'depuis un an')}`;
      else if (ecran === 'histoire') { const y = n0.getFullYear() - 100;
        z.innerHTML = `<button class="gk-ret" data-e="accueil">‹ Retour</button><h2 class="gk-t2">🏛️ L’histoire</h2>
        ${c100 && c100.length >= 3 ? ligne('cent', '🗞️ Il y a 100 ans', 'la une du Petit Parisien, autour du ' + jl + ' ' + y) : ''}
        ${cjl && cjl.length >= 3 ? ligne('cejour', 'Un ' + esc(jl), 'dans l’histoire') + (y <= 1943 && !(c100 && c100.length >= 3) ? `<a class="gk-une" target="_blank" rel="noopener" href="https://gallica.bnf.fr/ark:/12148/cb34419111x/date${y}${mj.replace('-', '')}">🗞️ Lire la une du Petit Parisien d’il y a 100 ans ↗</a>` : '') : ''}
        ${an.length ? `<p class="gk-k" style="margin-top:18px">UNE ANNÉE</p><div class="gk-rang">${an.map(i => `<button data-v="${esc(i.id)}"><b>${esc(datesEp(i))}</b></button>`).join('')}</div>` : ''}
        ${ep.length ? `<p class="gk-k" style="margin-top:10px">UNE ÉPOQUE</p>${ep.map(i => ligne(i.id, esc(datesEp(i)), i.nom)).join('')}` : ''}`; }
      else z.innerHTML = `<button class="gk-ret" data-e="accueil">‹ Retour</button><h2 class="gk-t2">🎯 Par thème</h2>
        ${th.map(i => ligne(i.id, (EMO_THEME[i.id.slice(6)] || '🎯') + ' ' + esc(i.nom))).join('')}`;
      z.querySelectorAll('[data-e]').forEach(b => b.onclick = () => { ecran = b.dataset.e; dessiner(); const pg = q('.gk-page'); if (pg) pg.scrollTop = 0; });
      z.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { choix.partie = b.dataset.v; garder(); volet(); });
      z.querySelectorAll('[data-id]').forEach(x => x.onclick = () => ouvrirDuel(x.dataset.id));
      const a = z.querySelector('[data-aide]'); if (a) a.onclick = () => regles(); };
    // volet « Comment veux-tu jouer ? »
    const fermer = () => { if (fv) fv.remove(); fv = null; };
    const duelPret = () => { choix.mode = choix.comment; choix.periode = perDuel(); garder(); };
    const remplir = () => { if (!fv || !fv.isConnected) return; const c = fv.querySelector('[data-c]'), p = choix.partie, f = lire(), so = soloOk(), du = duelOk();
      if (etapeV === 'debut') { c.innerHTML = `<div class="s">COMMENT VEUX-TU JOUER ?</div><h4>${esc(nomPartie())}</h4>
          <button class="gk-vb lime" data-solo ${so ? '' : 'disabled'}>👤<span>${p === 'jour' && f && f.fini ? 'Voir mon bilan' : 'Solo'}<small>${p === 'jour' ? 'Les mêmes titres pour tout le monde' : '5 lieux, 60 s chacun, de quoi lire après chaque réponse'}</small></span></button>
          <button class="gk-vb" data-ami ${du ? '' : 'disabled'}>⚔️<span>Défier un ami<small>En direct ou en différé</small></span></button>
          <button class="gk-vb" data-robot ${du ? '' : 'disabled'}>🤖<span>Contre le Robot<small>Tout de suite, pour tester</small></span></button>
          ${!so ? '<p class="gk-vm">Cette partie se prépare : le solo n’est pas encore prêt.</p>' : ''}${!du ? `<p class="gk-vm">${p === 'cent' ? 'Le duel sur la une d’il y a 100 ans arrive bientôt.' : reserve ? 'Pas encore assez de lieux pour un duel sur cette partie.' : 'Chargement des duels…'}</p>` : ''}`;
        c.querySelector('[data-solo]').onclick = () => { fermer();
          if (p === 'jour') return f && f.fini ? bilan(f.resultats) : solo();
          if (PERIODES[p]) return voyage({id: 'actu-' + p, nom: 'L’actu · ' + PERIODES[p], groupe: 'actu'}, listeActu(p));
          if (p === 'cejour') return voyage(CJ);
          if (p === 'cent') return voyage(C100, c100);
          const i = entree(); if (i) voyage(i); };
        c.querySelector('[data-ami]').onclick = () => { etapeV = 'ami'; remplir(); };
        c.querySelector('[data-robot]').onclick = async () => { choix.comment = 'direct'; duelPret(); fermer(); try { const r = await rpc('geo_robot', {p_mode: choix.mode, p_periode: choix.periode}); ouvrirDuel(r.id); } catch (e) { dire2(e.message); } };
      } else { c.innerHTML = `<button class="gk-vret" data-ret>‹ Retour</button><div class="s">${esc(nomPartie())}</div><h4>Défier un ami</h4>
          <div class="gk-vseg"><button data-m="direct" class="${choix.comment === 'direct' ? 'on' : ''}">⚡ En direct</button><button data-m="differe" class="${choix.comment === 'differe' ? 'on' : ''}">🕐 En différé</button></div>
          <p class="gk-vm">${choix.comment === 'direct' ? 'Vous jouez en même temps, 60 s par titre. 6 000 points de vie chacun, le plus loin perd l’écart de points.' : '5 titres, chacun joue quand il veut. Le résultat tombe quand vous avez joué tous les deux.'}</p>
          <button class="gk-vb" data-lien>🔗<span>Envoyer un lien<small>WhatsApp, SMS… il joue après inscription</small></span></button>
          <button class="gk-vb" data-amis>👥<span>Un membre de mes ligues<small>Il reçoit une notification</small></span></button>
          <button class="gk-vb" data-hasard>🎲<span>Adversaire au hasard<small>Un joueur qui cherche aussi, sinon le 🤖 Robot</small></span></button>`;
        c.querySelector('[data-ret]').onclick = () => { etapeV = 'debut'; remplir(); };
        c.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { choix.comment = b.dataset.m; garder(); remplir(); });
        c.querySelector('[data-lien]').onclick = () => { duelPret(); fermer(); creer(); };
        c.querySelector('[data-amis]').onclick = () => { duelPret(); fermer(); amis(); };
        c.querySelector('[data-hasard]').onclick = async () => { duelPret(); fermer(); try { const r = await rpc('geo_hasard', {p_mode: choix.mode, p_periode: choix.periode}); ouvrirDuel(r.id); } catch (e) { dire2(e.message); } }; } };
    const volet = () => { fermer(); etapeV = 'debut'; fv = feuille('<div data-c></div>'); remplir(); };
    const maj = () => { dessiner(); remplir(); };
    dessiner();
    // réserve du serveur (duels) : nombre de lieux par période
    rpc('geo_reserve').then(r => { reserve = r; maj(); }).catch(() => {});
    // années, époques et thèmes (fichiers histoire/*.json publiés avec la page)
    fetch('histoire/index.json?t=' + Date.now(), {cache: 'no-store'}).then(r => r.json()).then(x => { IX = x || []; ix = IX.filter(i => i.n >= 12); maj(); }).catch(() => {});
    // « Ce jour-là » : 5 événements d'histoire survenus le même jour
    fetch(`histoire/${C100.id}.json`).then(r => r.ok ? r.json() : []).then(l => { c100 = l || []; maj(); }).catch(() => {});
    fetch(`histoire/${CJ.id}.json`).then(r => r.ok ? r.json() : []).then(l => { cjl = l || []; maj(); }).catch(() => {});
    // l'actu en solo (semaine, mois, année) : titres de la réserve publiés en fichier
    fetch('geo-actu.json?t=' + Date.now(), {cache: 'no-store'}).then(r => r.ok ? r.json() : []).then(l => { actu = l || []; maj(); }).catch(() => {});
    // partie du jour
    try { P = await (await fetch('geokiosk.json?t=' + Date.now(), {cache: 'no-store'})).json(); } catch (e) { P = null; }
    if (P) P.mystere = null;   // 6/12 : lieu mystère retiré (décision d'Eddy : « il faut deviner un lieu, c'est tout »)
    maj();
    // mes duels
    try { duels = await rpc('geo_mes_duels'); maj(); } catch (e) {}
  }
  function etiquette(d) {
    if (d.statut === 'fini') return d.gagnant === 'moi' ? ['🏆 Gagné', 'g'] : d.gagnant === 'adv' ? ['Perdu', 'p'] : ['Égalité', ''];
    if (d.mode === 'differe' && d.a_jouer > 0) return ['À toi de jouer', 'a'];
    if (!d.adv) return ['En attente', ''];
    return d.mode === 'direct' ? ['En cours', 'a'] : [`Attend ${esc(d.adv)}`, ''];
  }
  async function creer(adv) {
    try { const r = await rpc('geo_creer', {p_mode: choix.mode, p_periode: choix.periode, p_adv: adv || null}); ouvrirDuel(r.id); }
    catch (e) { dire2(e.message); }
  }
  async function amis() {
    let l; try { l = await rpc('geo_amis'); } catch (e) { return dire2(e.message); }
    if (!l.length) return dire2('Tu n’as pas encore d’amis dans une ligue : défie-les par lien.');
    const f = feuille(`<h4>Qui veux-tu défier ?</h4><div class="s">${choix.mode === 'direct' ? '⚡ En direct' : '🕐 En différé'} · ${esc(nomPer(choix.periode))}</div>
      <div class="gk-amis">${l.map(a => `<button type="button" class="btn contour" style="margin-top:8px" data-a="${a.id}">${esc(a.pseudo)}</button>`).join('')}</div>`);
    f.classList.add('haut');
    f.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { f.remove(); creer(b.dataset.a); });
  }

  // ───── carte commune (solo et duel) ─────
  async function ecranCarte(pied) {
    finCarte();
    racine.innerHTML = `<div class="gk-carte"><div class="gk-map" data-map></div><div class="gk-astuce" data-ast>Pince pour zoomer · touche pour poser ton épingle</div></div>
      <div class="gk-tete gk-verre"><div class="gk-prog" data-prog></div>
        <div class="gk-l1"><span class="gk-pil" data-et></span><span class="gk-score" data-sc></span>
          <span class="gk-anneau" data-ch style="margin-left:auto"><svg width="38" height="38"><circle cx="19" cy="19" r="16" fill="none" stroke="rgba(11,18,32,.1)" stroke-width="4"/><circle data-arc cx="19" cy="19" r="16" fill="none" stroke="#0B1220" stroke-width="4" stroke-linecap="round" stroke-dasharray="100.5" stroke-dashoffset="0" style="transition:stroke-dashoffset 1s linear,stroke .3s"/></svg><b data-chn>60</b></span>
          <button class="gk-x" data-q aria-label="Fermer" style="margin-left:4px">✕</button></div>
        <div data-pvs></div>
        <div class="gk-titre" data-titre></div><div data-pistes></div></div>
      <div class="gk-pied gk-verre">${pied}</div>
      <div class="gk-volet" data-volet></div>`;
    q('[data-q]').onclick = () => { if (confirm(duel ? 'Quitter ? Le duel continue sans toi (0 point par titre non joué).' : 'Quitter la partie ?')) { stop(); accueil(); } };   // 8/12 : on revient à l'accueil GeoKiosk
    if (!window.maplibregl) { await charge(ML + 'maplibre-gl.css', true); await charge(ML + 'maplibre-gl.js'); }
    ml = window.maplibregl;
    map = new ml.Map({container: q('[data-map]'), style: STYLE, center: [10, 30], zoom: 1.6, attributionControl: {compact: true}, dragRotate: false, pitchWithRotate: false});
    map.touchZoomRotate.disableRotation();
    await new Promise(ok => map.on('style.load', () => {
      try { map.setProjection({type: 'globe'}); } catch (e) {}
      map.getStyle().layers.forEach(l => { if (l.type === 'symbol') map.setLayoutProperty(l.id, 'visibility', 'none'); });   // aucun nom de lieu
      map.addSource('gk-trajet', {type: 'geojson', data: {type: 'FeatureCollection', features: []}});
      map.addLayer({id: 'gk-trajet', type: 'line', source: 'gk-trajet', paint: {'line-color': ['get', 'c'], 'line-width': 3, 'line-dasharray': [2, 1.5]}});
      ok(); }));
    map.on('click', e => poser(e.lngLat));
  }
  function pin(c, label) { const e = document.createElement('div'); e.className = 'gk-pin'; e.innerHTML = (label ? `<span>${esc(label)}</span>` : '') + `<i style="background:${c}"></i>`; return e; }
  function nouvelleManche() {
    mPose && mPose.remove(); mVrai && mVrai.remove(); mAdv && mAdv.remove(); mPose = mVrai = mAdv = null;
    if (map.getSource('gk-trajet')) map.getSource('gk-trajet').setData({type: 'FeatureCollection', features: []});
    map.flyTo({center: [10, 30], zoom: 1.6, duration: 700});
    q('[data-volet]').classList.remove('ouvert'); q('.gk-pied').style.opacity = 1; setTimeout(() => { if (!etat.valide && q('[data-volet]')) q('[data-volet]').innerHTML = ''; }, 450);
    const f = q('.gk-flash'); f && f.remove();
    q('[data-ast]').style.opacity = 1; q('[data-val]').disabled = true;
  }
  function chrono() { const c = q('[data-ch]'); if (!c) return;
    c.querySelector('[data-chn]').textContent = Math.max(0, etat.reste); c.classList.toggle('vite', etat.reste <= 10);
    const a = c.querySelector('[data-arc]'); a.style.strokeDashoffset = 100.5 * (1 - Math.max(0, etat.reste) / DUREE); a.style.stroke = etat.reste <= 10 ? ROUGE : '#0B1220'; }
  function lancerChrono(fin) { clearInterval(minuteur); chrono(); minuteur = setInterval(() => { etat.reste--; chrono(); if (etat.reste <= 0) { clearInterval(minuteur); fin(); } }, 1000); }
  function poser(ll) {
    if (!etat || etat.valide || etat.reste <= 0) return;
    etat.pose = {lat: ll.lat, lon: ((ll.lng + 540) % 360) - 180};
    if (!mPose) mPose = new ml.Marker({element: pin(BLEU), anchor: 'bottom'}).setLngLat(ll).addTo(map); else mPose.setLngLat(ll);
    q('[data-val]').disabled = false; q('[data-ast]').style.opacity = 0;
  }
  // montre la bonne réponse, mon épingle et (en duel) celle de l'adversaire
  function montrer(vrai, nom, moiP, advP) {
    mVrai && mVrai.remove();
    mVrai = new ml.Marker({element: pin(ROUGE, nom), anchor: 'bottom'}).setLngLat([vrai.lon, vrai.lat]).addTo(map);
    if (moiP && moiP.lat != null && !mPose) mPose = new ml.Marker({element: pin(BLEU), anchor: 'bottom'}).setLngLat([moiP.lon, moiP.lat]).addTo(map);
    if (advP && advP.lat != null) { mAdv && mAdv.remove(); mAdv = new ml.Marker({element: pin(ORANGE, duel && duel.e.adv ? duel.e.adv.pseudo : ''), anchor: 'bottom'}).setLngLat([advP.lon, advP.lat]).addTo(map); }
    const lignes = [moiP, advP].filter(p => p && p.lat != null).map((p, i) => ({type: 'Feature', properties: {c: p === moiP ? '#191523' : ORANGE}, geometry: {type: 'LineString', coordinates: arc(p, vrai)}}));
    map.getSource('gk-trajet') && map.getSource('gk-trajet').setData({type: 'FeatureCollection', features: lignes});
    const h = q('.gk-carte').getBoundingClientRect().height, haut = Math.round(q('.gk-tete').getBoundingClientRect().bottom) + 20, bas = Math.round(h * .55);
    const pts = lignes.flatMap(l => l.geometry.coordinates);
    if (pts.length) { const lons = pts.map(c => c[0]), lats = pts.map(c => c[1]);
      map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], {padding: {top: haut, left: 40, right: 40, bottom: bas}, maxZoom: 9, duration: 1200}); }
    else map.flyTo({center: [vrai.lon, vrai.lat], zoom: 5, padding: {top: haut, bottom: bas}, duration: 1200});
  }
  function ouvrirVolet(html, delai) { const v = q('[data-volet]'); v.innerHTML = html; setTimeout(() => { v.classList.add('ouvert'); q('.gk-pied').style.opacity = 0; }, delai); return v; }
  function confettis() { const cols = ['#CE2F4C', '#D9F24B', '#0C8F57', '#3d6bff', '#fff'];
    for (let i = 0; i < 50; i++) { const d = document.createElement('div'); d.className = 'gk-conf'; d.style.left = Math.random() * 100 + '%'; d.style.background = cols[i % 5]; d.style.animationDelay = Math.random() * .4 + 's'; racine.appendChild(d); setTimeout(() => d.remove(), 2300); }
    try { navigator.vibrate && navigator.vibrate([60, 40, 60]); } catch (e) {} }

  // ───── voyage dans le temps (solo, 5 lieux tirés au hasard dans une année ou une époque) ─────
  async function voyage(i, liste) {
    let l; if (liste) { l = liste.slice(); i.liste = liste; }
    else try { l = await (await fetch(`histoire/${i.id}.json`)).json(); } catch (e) { return dire2('Impossible de charger cette partie.'); }
    for (let k = l.length - 1; k > 0; k--) { const r = Math.floor(Math.random() * (k + 1)); [l[k], l[r]] = [l[r], l[k]]; }
    l.sort((a, b) => (b.d.length === 10) - (a.d.length === 10));   // d'abord les événements datés au jour (lien vers la une du lendemain)
    if (i.groupe === 'cent') { const j = i.id.slice(5); l.sort((a, b) => (b.d === j) - (a.d === j)); }   // la une du jour d'abord, puis les jours voisins
    const pris = [], vus = new Set();
    for (const m of l) { const c = m.a || m.l; if (vus.has(c)) continue; vus.add(c); pris.push(m); if (pris.length === 5) break; }
    pris.sort((a, b) => a.d < b.d ? -1 : 1);
    P = {jour: 'voyage', voyage: i, etapes: pris.map(m => ({lieu: m.l, actuel: m.a, pays: m.p, lat: m.la, lon: m.lo, titre: m.t, masque: m.m,
      source: m.s, url: m.u, lire: m.r, w: m.w, g: m.g, date: m.d, k: m.k}))};
    solo();
  }
  function bilanVoyage(res) {
    const V = P.voyage, total = res.reduce((s, r) => s + r.pts, 0), gr = res.map(r => r.carre).join('');
    const texte = `GeoKiosk · ${V.nom} 🕰️\n${gr}\n${fmt(total)} / ${fmt(res.length * 5000)} pts`;
    if (V.groupe === 'jour') { try { const n = new Date(); const j = n.getFullYear() + '-' + V.id.slice(5);
      const av = JSON.parse(localStorage.getItem('strillo-geo-cj') || 'null'); if (!av || av.j !== j) localStorage.setItem('strillo-geo-cj', JSON.stringify({j, pts: total})); } catch (e) {} }
    page(entete('GEOKIOSK · ' + esc(String(V.nom).toUpperCase())) + `
      <div class="gk-gros" style="margin-top:14px">${fmt(total)} <span style="font-size:20px">pts</span></div>
      <div class="gk-grille">${gr}</div>
      <p class="gk-k">CE QUE TU AS APPRIS</p>
      <div class="gk-bloc">${res.map(r => `<div class="gk-appris"><div class="d">${r.carre} ${esc(dateTxt(r.date))} · ${esc(nomLieu(r))}, ${esc(r.pays)}</div>
        <div class="f">${revele(r)}</div>${liens(r)}</div>`).join('')}</div>
      <p class="gk-k">À PARTAGER</p><div class="gk-partage" data-txt>${esc(texte)}</div>
      <button class="gk-b lime" style="width:100%" data-encore>🔁 Rejouer · ${esc(V.nom)}</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-copier>📋 Copier</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-acc>Retour à l'accueil</button>`);
    q('[data-encore]').onclick = () => voyage(V, V.liste);
    q('[data-acc]').onclick = accueil;
    q('[data-copier]').onclick = async () => {
      try { await navigator.clipboard.writeText(texte); dire2('Copié !'); }
      catch (e) { const r = document.createRange(); r.selectNodeContents(q('[data-txt]')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); } };
  }

  // ───── partie du jour (solo) ─────
  const nbLieux = () => P.etapes.length + (P.mystere ? 1 : 0);
  const maxSolo = () => P.etapes.length * 5000 + (P.mystere ? 5000 : 0);
  const dateJour = () => new Date(P.jour + 'T12:00:00').toLocaleDateString('fr-FR', {weekday: 'long', day: 'numeric', month: 'long'});
  const lieu = () => etat.etape < P.etapes.length ? P.etapes[etat.etape] : P.mystere;
  const mystere = () => etat.etape >= P.etapes.length;
  async function solo() {
    duel = null;
    await ecranCarte('<button class="gk-b bis" data-ind-b hidden>📰 Titre suivant</button><button class="gk-b" data-val disabled>Valider</button>');
    etat = {etape: 0, resultats: []};
    q('[data-ind-b]').onclick = () => { if (etat.valide || etat.pistes >= 3) return; etat.pistes++; pistes(); if (etat.pistes >= 3) q('[data-ind-b]').disabled = true; };
    q('[data-val]').onclick = validerSolo;
    lancerSolo();
  }
  function pistes() { q('[data-pistes]').innerHTML = P.mystere.pistes.slice(0, etat.pistes).map((p, i) => `<div class="gk-piste">${cache(p.masque)}<small>Titre ${i + 1} sur 3 · ${fmt(5000 * MULT_MY[i])} pts au plus</small></div>`).join(''); }
  function lancerSolo() {
    const L = lieu(), n = nbLieux();
    Object.assign(etat, {pose: null, pistes: 1, valide: false, reste: DUREE});
    nouvelleManche();
    q('[data-prog]').innerHTML = Array.from({length: n}, (_, i) => `<i class="${i < etat.etape ? 'f' : i === etat.etape ? 'c' : ''}"></i>`).join('');
    q('[data-et]').textContent = mystere() ? '⭐ MYSTÈRE' : `${etat.etape + 1} / ${P.etapes.length}`;
    const tot = etat.resultats.reduce((x, r) => x + r.pts, 0); q('[data-sc]').textContent = fmt(tot) + ' pts';
    const b = q('[data-ind-b]'); b.hidden = !mystere(); b.disabled = false;
    if (mystere()) { q('[data-titre]').innerHTML = '<span style="font:15px var(--texte);color:var(--gris)">Quelle ville fait parler la presse ? Moins tu lis de titres, plus tu gagnes.</span>'; pistes(); }
    else { q('[data-titre]').innerHTML = (P.voyage ? `<div class="gk-date">${esc(dateTxt(L.date))}</div>` : '') + cache(L.masque); q('[data-pistes]').innerHTML = ''; }
    lancerChrono(validerSolo);
  }
  function validerSolo() {
    if (etat.valide) return; etat.valide = true; clearInterval(minuteur);
    const L = lieu(), vrai = {lat: L.lat, lon: L.lon}, ep = etat.pose;
    q('[data-val]').disabled = true; q('[data-ind-b]').disabled = true;
    const dist = ep ? km(ep, vrai) : null, brut = ptsDe(dist), mult = mystere() ? MULT_MY[etat.pistes - 1] : 1, pts = Math.round(brut * mult);
    etat.resultats.push({lieu: L.lieu, pays: L.pays, dist, pts, carre: ep ? carre(brut) : '⬜', pistes: etat.pistes, mystere: mystere(),
      titre: mystere() ? null : L.titre, source: L.source, url: L.url, masque: L.masque, date: L.date, actuel: L.actuel, lire: L.lire, w: L.w, g: L.g, k: L.k});
    q('[data-titre]').innerHTML = mystere() ? `<span style="font:15px var(--texte);color:var(--gris)">Le lieu mystère était…</span>` : (P.voyage ? `<div class="gk-date">${esc(dateTxt(L.date))}</div>` : '') + revele(L);
    if (mystere()) q('[data-pistes]').innerHTML = P.mystere.pistes.map(x => `<div class="gk-piste">${cache(x.masque, L.lieu)}</div>`).join('');
    montrer(vrai, P.voyage ? nomLieu(L) : L.lieu, ep, null);
    if (brut >= 4500) confettis();
    const detail = dist === null ? '⏱ Temps écoulé, pas d’épingle' : `<b>${fmt(dist)} km</b> d'erreur · ${motPts(brut)}${mult < 1 ? ` · ${etat.pistes} titres lus (× ${String(mult).replace('.', ',')})` : ''}`;
    const arts = (mystere() ? P.mystere.pistes : [L]).map(x => `<div class="gk-titre">${esc(x.titre)}</div><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.source)} · lire l'article ↗</a>`).join('<div style="height:8px"></div>');
    const dernier = etat.etape >= nbLieux() - 1;
    const v = ouvrirVolet(`<div class="gk-res"><div class="p">${dist === null ? '⬜' : carre(brut)}</div><div><div class="n">+${fmt(pts)} pts</div><div class="t">${detail}</div></div></div>
      ${P.voyage ? `<div class="gk-art"><p class="gk-src" style="margin:0">${esc(dateTxt(L.date))} · ${esc(nomLieu(L))}, ${esc(L.pays)}</p>
        <div class="gk-lire">${liens(L)}</div><div class="gk-comp" data-comp></div></div>` : `<div class="gk-art">${arts}</div>
      <p class="gk-src" style="margin:0 0 12px">${esc(L.lieu)}, ${esc(L.pays)}${L.pop ? ' · ' + fmt(Math.round(L.pop / 1000) * 1000) + ' habitants' : ''} · cité par ${L.sites} site${L.sites > 1 ? 's' : ''} en 24 h</p>`}
      <button class="gk-b ${dernier ? 'lime' : ''}" data-suiv style="width:100%">${dernier ? 'Voir mon bilan' : etat.etape === P.etapes.length - 1 && P.mystere ? 'Vers le lieu mystère ⭐' : 'Titre suivant →'}</button>`, ep ? 1300 : 900);
    comprendre(L, v.querySelector('[data-comp]'));
    v.querySelector('[data-suiv]').onclick = () => { etat.etape++; if (etat.etape >= nbLieux()) { if (P.voyage) return bilanVoyage(etat.resultats); ecrire({fini: true, resultats: etat.resultats}); bilan(etat.resultats); } else lancerSolo(); };
  }
  function bilan(res) {
    const total = res.reduce((s, r) => s + r.pts, 0), kmT = res.reduce((s, r) => s + (r.dist ?? 0), 0);
    const my = res.find(r => r.mystere), gr = res.filter(r => !r.mystere).map(r => r.carre).join('');
    const et = my ? (my.pts > 0 ? `⭐${my.carre}` : '⭐✖️') : '';
    const texte = `GeoKiosk · ${new Date(P.jour + 'T12:00:00').toLocaleDateString('fr-FR', {day: 'numeric', month: 'short'})} 🌍\n${gr} ${et}\n${fmt(total)} / ${fmt(maxSolo())} pts`;
    page(entete('GEOKIOSK · ' + esc(dateJour().toUpperCase())) + `
      <div class="gk-gros" style="margin-top:14px">${fmt(total)} <span style="font-size:20px">pts</span></div>
      <div style="color:#9AA6BF">sur ${fmt(maxSolo())} possibles · ${fmt(kmT)} km d'erreur au total</div>
      <div class="gk-grille">${gr} <span style="font-size:22px">${et}</span></div>
      <div class="gk-bloc">${res.map(r => `<div class="gk-ligne"><span>${r.mystere ? '⭐' : r.carre} <b>${esc(r.lieu)}</b> <span style="color:#9AA6BF">${esc(r.pays)}</span>
        ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.source)} ↗</a>` : ''}</span><span style="white-space:nowrap">${r.dist === null ? '—' : fmt(r.dist) + ' km'} · <b>${fmt(r.pts)}</b></span></div>`).join('')}</div>
      <p class="gk-k">À PARTAGER (LES LIEUX RESTENT SECRETS)</p><div class="gk-partage" data-txt>${esc(texte)}</div>
      <button class="gk-b lime" style="width:100%" data-copier>📋 Copier</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-acc>⚔️ Défier quelqu'un en duel</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-rejouer>Rejouer (admin)</button>`);
    q('[data-copier]').onclick = async () => {
      try { await navigator.clipboard.writeText(texte); dire2('Copié !'); }
      catch (e) { const r = document.createRange(); r.selectNodeContents(q('[data-txt]')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); } };
    q('[data-acc]').onclick = accueil;
    q('[data-rejouer]').onclick = () => { try { localStorage.removeItem(cle()); } catch (e) {} solo(); };
  }

  // ───── duel ─────
  const lienDuel = c => `https://strillo.fr/geokiosk.html?geo=${c}`;   // 8/12 : page à part
  async function ouvrirDuel(id) {
    stop(); duel = {id, e: null};
    try { duel.e = await rpc('geo_etat', {p_duel: id}); } catch (e) { dire2(e.message); return accueil(); }
    route();
  }
  // 13/12 (données sortantes de Supabase, décision d'Eddy « A ») : pendant l'attente, on demande seulement un petit « pouls »
  // du duel (geo_pouls) ; l'état complet (geo_etat) n'est relu que quand quelque chose a changé
  async function pouls() {
    if (!pouls.ko) {
      try { return await rpc('geo_pouls', {p_duel: duel.id}); }
      catch (e) { if (/geo_pouls/.test(e.message || '')) pouls.ko = true; else throw e; }
    }
    const x = await rpc('geo_etat', {p_duel: duel.id}); duel.e = x;
    return {statut: x.statut, adv: !!x.adv, adv_pseudo: x.adv ? x.adv.pseudo : null, resolues: x.resolues, courante: x.courante};
  }
  async function relire() { duel.e = await rpc('geo_etat', {p_duel: duel.id}); return duel.e; }
  function route() {
    const e = duel.e;
    if (e.statut === 'fini') return finDuel();
    if (e.statut === 'annule') return accueil();
    if (e.mode === 'direct') return e.adv ? jouerManche() : salon();
    return e.joues < e.n ? introDiffere() : attenteDiffere();
  }
  function barres(e, k) {
    const b = (nom, pv, c) => `<div class="gk-pvb"><div class="n"><span>${esc(nom)}</span><b>${fmt(pv)}</b></div><div class="b"><i style="width:${pv / 60}%;background:${c}"></i></div></div>`;
    return `<div class="gk-pvs">${b(e.moi ? e.moi.pseudo : 'Moi', e.pv[0], BLEU)}${b(e.adv ? e.adv.pseudo : '…', e.pv[1], ORANGE)}</div>`;
  }
  function partageDuel(e) {
    const t = `Je te défie à GeoKiosk 🌍 : retrouve sur la carte les villes cachées dans les titres de presse. Duel ${e.mode === 'direct' ? 'en direct' : 'en différé'} 👉`;
    return {t, lien: lienDuel(e.code)};
  }
  function blocInvit(e) {
    const {t, lien} = partageDuel(e);
    return `<div class="gk-code">${esc(e.code)}</div>
      <a class="gk-b" style="display:block;text-align:center;background:#25D366;text-decoration:none" href="https://wa.me/?text=${encodeURIComponent(t + ' ' + lien)}" target="_blank" rel="noopener">Envoyer le lien sur WhatsApp</a>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-cop>Copier le lien</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-rs>Autres réseaux…</button>`;
  }
  function brancherInvit(e) {
    const {t, lien} = partageDuel(e);
    const c = q('[data-cop]'); if (c) c.onclick = async () => { try { await navigator.clipboard.writeText(t + ' ' + lien); dire2('Lien copié.'); } catch (x) { dire2(lien); } };
    const r = q('[data-rs]'); if (r) r.onclick = () => window.partager ? partager(t, lien, 'Défi GeoKiosk') : dire2(lien);
  }
  function salon() {
    const e = duel.e;
    page(entete('DUEL · EN DIRECT') + (e.hasard
      ? `<h1><span class="gk-pouls"></span>On cherche…</h1><p style="color:#9AA6BF">Un adversaire au hasard. Si personne n'arrive en 8 secondes, tu joues contre le 🤖 Robot.</p>`
      : `<h1>Ton défi est prêt</h1><p style="color:#9AA6BF">Envoie le lien : la partie démarre dès que ton ami l'ouvre. Garde cet écran ouvert.</p>${blocInvit(e)}`)
      + `<p style="margin-top:16px" data-att><span class="gk-pouls"></span>En attente de ton adversaire…</p>
      <button class="gk-b bis" style="width:100%;margin-top:10px" data-ann>Annuler le défi</button>`);
    brancherInvit(e);
    q('[data-ann]').onclick = async () => { stop(); try { await rpc('geo_annuler', {p_duel: duel.id}); } catch (x) {} accueil(); };
    // 13/12 (décision d'Eddy « B ») : au bout de 5 min, on arrête de demander et on propose « Toujours là ? »
    const attendre = () => {
      const debut = Date.now();
      sondage = setInterval(async () => {
        if (Date.now() - debut > 5 * 60 * 1000) {
          stop();
          const z = q('[data-att]'); if (z) z.outerHTML = `<div data-att style="margin-top:16px"><p style="color:#9AA6BF;margin:0 0 8px">Ton adversaire n'est pas encore arrivé.</p><button class="gk-b lime" style="width:100%" data-la>Toujours là ? Continuer d'attendre</button></div>`;
          const b = q('[data-la]'); if (b) b.onclick = () => { const w = q('[data-att]'); if (w) w.outerHTML = `<p style="margin-top:16px" data-att><span class="gk-pouls"></span>En attente de ton adversaire…</p>`; attendre(); };
          return;
        }
        let p; try { p = await pouls(); } catch (x) { return; }
        if (p.adv || p.statut !== 'attente') { stop(); try { await relire(); } catch (x) { return; } trouve(); }
      }, 2000);
    };
    attendre();
  }
  function trouve() {
    const e = duel.e;
    page(entete('DUEL') + `<h1 style="text-align:center">⚔️</h1><h1 style="text-align:center;margin-top:0">${esc(e.moi.pseudo)} <i>vs</i> ${esc(e.adv.pseudo)}</h1>
      <p style="text-align:center;color:#9AA6BF">6 000 points de vie chacun · ${esc(nomPer(e.periode))}</p><p class="gk-gros" style="text-align:center" data-dec>3</p>`);
    let n = 3; sondage = setInterval(() => { n--; const d = q('[data-dec]'); if (d) d.textContent = n; if (n <= 0) { stop(); jouerManche(); } }, 1000);
  }
  function introDiffere() {
    const e = duel.e;
    page(entete('DUEL · EN DIFFÉRÉ') + `<h1>${e.adv ? `Toi <i>vs</i> ${esc(e.adv.pseudo)}` : e.hasard ? 'Défi <i>ouvert</i>' : 'Ton <i>défi</i>'}</h1>
      <p style="color:#9AA6BF">${e.n} titres · ${esc(nomPer(e.periode))} · 60 s par titre. ${e.joues ? `Tu en as joué ${e.joues}.` : ''}
      ${e.adv ? (e.adv_joues ? `${esc(e.adv.pseudo)} a déjà joué ${e.adv_joues} titre${e.adv_joues > 1 ? 's' : ''} : tu verras son épingle après chaque réponse.` : `${esc(e.adv.pseudo)} jouera quand il voudra.`) : e.hasard ? 'Le premier joueur qui cherche un adversaire au hasard jouera les mêmes titres.' : 'Joue tes titres, puis envoie le lien : ton ami jouera les mêmes.'}</p>
      ${e.adv ? barres(e) : ''}
      <button class="gk-b lime" style="width:100%;margin-top:16px" data-go>${e.joues ? 'Reprendre' : 'Jouer mes titres'}</button>
      ${!e.adv && !e.hasard ? `<p class="gk-k" style="margin-top:20px">OU ENVOIE LE LIEN D'ABORD</p>${blocInvit(e)}` : ''}`);
    brancherInvit(e);
    q('[data-go]').onclick = jouerManche;
  }
  function attenteDiffere() {
    const e = duel.e;
    page(entete('DUEL · EN DIFFÉRÉ') + `<h1>Tes titres sont <i>joués</i></h1>
      <p style="color:#9AA6BF">${e.adv ? `${esc(e.adv.pseudo)} en a joué ${e.adv_joues} sur ${e.n}. Tu recevras une notification à la fin.` : e.hasard ? 'Ton défi attend un adversaire au hasard.' : 'Envoie le lien : ton ami jouera les mêmes titres.'}</p>
      ${e.adv ? barres(e) : ''}${listeManches(e)}
      ${!e.adv && !e.hasard ? blocInvit(e) : ''}
      <button class="gk-b bis" style="width:100%;margin-top:10px" data-maj>Actualiser</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-acc>Retour à GeoKiosk</button>`);
    brancherInvit(e);
    q('[data-maj]').onclick = () => ouvrirDuel(duel.id); q('[data-acc]').onclick = accueil;
  }
  function listeManches(e) {
    if (!e.manches.length) return '';
    return `<div class="gk-bloc">${e.manches.map(m => `<div class="gk-ligne"><span>${carre(m.moi.pts)} <b>${esc(m.lieu)}</b> <span style="color:#9AA6BF">${esc(m.pays)}</span>
      ${m.url ? `<a href="${esc(m.url)}" target="_blank" rel="noopener">${esc(m.source)} ↗</a>` : ''}</span>
      <span style="text-align:right;white-space:nowrap">Toi <b>${fmt(m.moi.pts)}</b>${m.adv ? `<br><span style="color:#9AA6BF">${esc(e.adv.pseudo)} ${fmt(m.adv.pts)}</span>` : ''}</span></div>`).join('')}</div>`;
  }
  async function jouerManche() {
    stop();
    let m; try { m = await rpc('geo_manche', {p_duel: duel.id}); } catch (x) { dire2(x.message); return accueil(); }
    if (!m) { try { duel.e = await rpc('geo_etat', {p_duel: duel.id}); } catch (x) {} return duel.e.statut === 'fini' ? finDuel() : duel.e.mode === 'direct' ? attendreManche() : attenteDiffere(); }
    if (!map || !q('[data-map]')) { await ecranCarte('<button class="gk-b" data-val disabled>Valider</button>'); q('[data-val]').onclick = () => validerDuel(); }
    etat = {k: m.k, n: m.n, pose: null, valide: false, reste: m.reste, mult: Number(m.mult), flash: false};
    nouvelleManche();
    const e = duel.e;
    q('[data-prog]').innerHTML = Array.from({length: e.mode === 'direct' ? Math.max(5, m.k) : m.n}, (_, i) => `<i class="${i < m.k - 1 ? 'f' : i === m.k - 1 ? 'c' : ''}"></i>`).join('');
    q('[data-et]').textContent = `TITRE ${m.k}${e.mode === 'differe' ? ' / ' + m.n : ''}`;
    q('[data-sc]').textContent = etat.mult > 1 ? `dégâts × ${String(etat.mult).replace('.', ',')}` : '⚔️ duel'; q('[data-sc]').hidden = false;
    q('[data-pvs]').innerHTML = e.adv ? barres(e) : '';
    q('[data-titre]').innerHTML = (m.date ? `<div class="gk-date">${esc(dateTxt(m.date))}</div>` : '') + cache(m.masque); q('[data-pistes]').innerHTML = '';
    document.documentElement.style.setProperty('--gk-haut', Math.round(q('.gk-tete').getBoundingClientRect().bottom) + 'px');
    lancerChrono(() => validerDuel());
    if (e.mode === 'direct') sondage = setInterval(async () => {       // l'adversaire a-t-il répondu ? (il ne reste alors que 15 s)
      if (etat.valide) return;
      try { const x = await pouls();
        if (x.courante && x.courante.k === etat.k && x.courante.adv_repondu && !etat.flash) {
          etat.flash = true; etat.reste = Math.min(etat.reste, x.courante.reste); chrono();
          q('.gk-carte').insertAdjacentHTML('afterend', `<div class="gk-flash">⚡ ${esc(x.adv_pseudo || 'Ton adversaire')} a répondu · plus que ${etat.reste} s</div>`); }
        if (x.statut === 'fini' || (x.courante && x.courante.k > etat.k)) validerDuel();
      } catch (err) {} }, 1500);
  }
  async function validerDuel() {
    if (!etat || etat.valide) return; etat.valide = true; stop();
    q('[data-val]').disabled = true; const f = q('.gk-flash'); f && f.remove();
    try { duel.e = await rpc('geo_repondre', {p_duel: duel.id, p_k: etat.k, p_lat: etat.pose ? etat.pose.lat : null, p_lon: etat.pose ? etat.pose.lon : null}); }
    catch (x) { dire2(x.message); try { duel.e = await rpc('geo_etat', {p_duel: duel.id}); } catch (y) { return accueil(); } }
    resultatManche(true);
  }
  function resultatManche(premier) {
    const e = duel.e, m = e.manches.find(x => x.k === etat.k); if (!m) return jouerManche();
    const H = (m.date || m.lire || m.savoir) ? {k: m.genre, url: m.url, lire: m.lire, w: m.savoir, g: m.gallica, date: m.date, titre: m.titre, lieu: m.lieu, pays: m.pays, actuel: m.actuel, source: m.source} : null;
    if (premier) { q('[data-titre]').innerHTML = (H ? `<div class="gk-date">${esc(dateTxt(m.date))}</div>` : '') + revele(m); montrer(m, m.lieu, m.moi, m.adv); if (m.moi.pts >= 4500) confettis(); }
    else if (m.adv) montrer(m, m.lieu, m.moi, m.adv);
    q('[data-pvs]').innerHTML = e.adv ? barres(e) : '';
    const adv = e.adv ? e.adv.pseudo : 'ton adversaire';
    let ligneAdv;
    if (m.adv) { const ecart = Math.round(Math.abs(m.moi.pts - m.adv.pts) * m.mult);
      ligneAdv = `<div class="gk-vs"><span style="color:${ORANGE}">● ${esc(adv)}</span><span>${m.adv.dist == null ? 'pas d’épingle' : fmt(m.adv.dist) + ' km'} · <b>${fmt(m.adv.pts)}</b></span></div>
        <p style="margin:6px 0 0;font:800 15px var(--texte)">${ecart === 0 ? 'Égalité sur ce titre : personne ne perd de points de vie.' : m.moi.pts > m.adv.pts ? `💥 ${esc(adv)} perd ${fmt(ecart)} points de vie` : `💔 Tu perds ${fmt(ecart)} points de vie`}</p>`; }
    else ligneAdv = e.mode === 'direct' ? `<p style="margin:6px 0 0;color:var(--gris)"><span class="gk-pouls"></span>${esc(adv)} n'a pas encore répondu…</p>` : `<p style="margin:6px 0 0;color:var(--gris)">${esc(adv)} n'a pas encore joué ce titre.</p>`;
    const fini = e.statut === 'fini', dernierDiff = e.mode === 'differe' && e.joues >= e.n;
    const suite = e.mode === 'direct' && !m.regle ? '' : `<button class="gk-b ${fini || dernierDiff ? 'lime' : ''}" data-suiv style="width:100%">${fini ? 'Voir le résultat 🏁' : dernierDiff ? 'Terminer' : e.mode === 'direct' ? 'Titre suivant → <span data-dec></span>' : 'Titre suivant →'}</button>`;
    const html = `<div class="gk-vs"><span style="color:${BLEU}">● Toi</span><span>${m.moi.dist == null ? 'pas d’épingle' : fmt(m.moi.dist) + ' km'} · <b>${fmt(m.moi.pts)}</b></span></div>${ligneAdv}
      ${H ? `<div class="gk-art"><p class="gk-src" style="margin:0">${esc(dateTxt(m.date))} · ${esc(nomLieu(H))}, ${esc(m.pays)}</p>
        <div class="gk-lire">${liens(H)}</div><div class="gk-comp" data-comp></div></div>` : `<div class="gk-art"><div class="gk-titre">${esc(m.titre)}</div><a href="${esc(m.url)}" target="_blank" rel="noopener">${esc(m.source)} · lire l'article ↗</a></div>
      <p class="gk-src" style="margin:0 0 12px">${esc(m.lieu)}, ${esc(m.pays)}${m.pop ? ' · ' + fmt(Math.round(m.pop / 1000) * 1000) + ' habitants' : ''}</p>`}${suite}`;
    const v = premier ? ouvrirVolet(html, m.moi.lat != null ? 1300 : 900) : (q('[data-volet]').innerHTML = html, q('[data-volet]'));
    if (H && premier) comprendre(H, v.querySelector('[data-comp]'));
    const b = v.querySelector('[data-suiv]');
    if (b) { b.onclick = () => { stop(); fini ? finDuel() : dernierDiff ? attenteDiffere() : jouerManche(); };
      if (e.mode === 'direct' && !fini) { let n = 8; const d = () => { const z = v.querySelector('[data-dec]'); if (z) z.textContent = `(${n})`; };
        d(); minuteur = setInterval(() => { n--; d(); if (n <= 0) { stop(); jouerManche(); } }, 1000); } }
    if (e.mode === 'direct' && !m.regle) sondage = setInterval(async () => {      // attendre la réponse de l'adversaire (15 s au plus)
      try { const p = await pouls();
        if (p.resolues >= etat.k || p.statut === 'fini') { stop(); await relire(); resultatManche(false); } } catch (err) {} }, 1500);
  }
  function attendreManche() {   // direct : déjà répondu (après une reprise), on attend l'adversaire
    page(entete('DUEL · EN DIRECT') + `<h1><span class="gk-pouls"></span>Patience…</h1><p style="color:#9AA6BF">${esc(duel.e.adv ? duel.e.adv.pseudo : 'Ton adversaire')} termine le titre en cours.</p>${barres(duel.e)}`);
    sondage = setInterval(async () => { let p; try { p = await pouls(); } catch (x) { return; }
      if (p.statut === 'fini' || (p.courante && !p.courante.repondu)) { stop(); try { await relire(); } catch (x) { return; }
        duel.e.statut === 'fini' ? finDuel() : jouerManche(); } }, 2000);
  }
  function finDuel() {
    const e = duel.e, g = e.gagnant;
    const gr = e.manches.map(m => carre(m.moi.pts)).join('');
    const texte = `GeoKiosk · duel 🌍\n${e.moi.pseudo} ${gr}\n${g === 'moi' ? '🏆 Victoire' : g === 'adv' ? 'Défaite' : 'Égalité'} contre ${e.adv ? e.adv.pseudo : '?'} · ${fmt(e.pv[0])} PV à ${fmt(e.pv[1])}`;
    page(entete('DUEL TERMINÉ') + `<h1 style="text-align:center;font-size:44px">${g === 'moi' ? '🏆 <i>Victoire</i>' : g === 'adv' ? 'Défaite' : 'Égalité'}</h1>
      <p style="text-align:center;color:#9AA6BF;margin:0">contre ${esc(e.adv ? e.adv.pseudo : '?')} · ${e.manches.length} titre${e.manches.length > 1 ? 's' : ''} · ${esc(nomPer(e.periode))}</p>
      ${barres(e)}${listeManches(e)}
      <p class="gk-k">À PARTAGER</p><div class="gk-partage" data-txt>${esc(texte)}</div>
      <button class="gk-b lime" style="width:100%" data-copier>📋 Copier</button>
      <button class="gk-b bis" style="width:100%;margin-top:8px" data-acc>⚔️ Nouveau duel</button>`);
    if (g === 'moi') confettis();
    q('[data-copier]').onclick = async () => { try { await navigator.clipboard.writeText(texte); dire2('Copié !'); } catch (x) { dire2('Copie impossible : sélectionne le texte.'); } };
    q('[data-acc]').onclick = accueil;
  }
  window.GeoKiosk = {ouvrir, fermer() { finCarte(); }};
})();
