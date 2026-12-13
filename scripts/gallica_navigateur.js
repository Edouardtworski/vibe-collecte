// Recherche d'articles d'époque sur Gallica — À COLLER DANS LE NAVIGATEUR INTÉGRÉ du PC d'Eddy, onglet gallica.bnf.fr
// (Gallica refuse les serveurs ; depuis un navigateur il répond). 11/12/2026, 4e recherche : tous les événements
// datés au jour de 1814 au 14/8/1944 pas encore cherchés (surtout batailles, traités… de Wikidata).
// Seulement services/Issues (numéros d'une année) et services/ContentSearch (recherche dans un numéro) : jamais refusés.
// Résultats dans window.G3 et dans la mémoire du navigateur (strillo-gallica3) : la recherche reprend où elle s'est arrêtée.
// Rien n'est lu ni écrit dans la base du jeu. Les réponses sont ensuite relues à la main → scripts/gallica_trouves.json.
// Deux passes : gallica(1) = G3 (journaux principaux, 1814-1944) ; gallica(2) = G4 (autres journaux, 1789-1955,
// événements restés sans réponse ; attend la fin de G3). Décision d'Eddy du 11/12 : « no limit » en dates et en journaux.
const gallica = passe => {
  const CLE = passe === 3 ? 'strillo-gallica5' : passe === 2 ? 'strillo-gallica4' : 'strillo-gallica3';
  const J = {pp: ['cb34419111x', 'Le Petit Parisien'], temps: ['cb34431794k', 'Le Temps'], debats: ['cb39294634r', 'Journal des débats'],
             matin: ['cb328123058', 'Le Matin'], siecle: ['cb32868136g', 'Le Siècle'], constit: ['cb32747578p', 'Le Constitutionnel']};
  Object.assign(J, {moniteur: ['cb34452336z', 'Le Moniteur universel', 1789, 1901], presse: ['cb34448033b', 'La Presse', 1836, 1955],
    pj: ['cb32895690j', 'Le Petit Journal', 1863, 1944], figaro: ['cb34355551z', 'Le Figaro', 1866, 1955],
    gaulois: ['cb32779904b', 'Le Gaulois', 1868, 1929], croix: ['cb343631418', 'La Croix', 1880, 1955],
    journal: ['cb34473289x', 'Le Journal', 1892, 1944], huma: ['cb327877302', "L'Humanité", 1904, 1955],
    echo: ['cb34429768r', "L'Écho de Paris", 1884, 1938], parissoir: ['cb34519208g', 'Paris-soir', 1923, 1944],
    ouest: ['cb32830550k', "L'Ouest-Éclair", 1899, 1944]});
  // 13/12 au soir (3e passe, PC d'Eddy allumé) : journaux pas encore utilisés, arks vérifiés le 13/12 (services/Issues répond)
  Object.assign(J, {intran: ['cb32793876w', "L'Intransigeant", 1880, 1948], excelsior: ['cb32771891w', 'Excelsior', 1910, 1940],
    af: ['cb326819451', "L'Action française", 1908, 1944], gilblas: ['cb328020951', 'Gil Blas', 1879, 1914],
    xix: ['cb32757974m', 'Le XIXe siècle', 1871, 1921], rappel: ['cb328479063', 'Le Rappel', 1869, 1933],
    aurore: ['cb32706846t', "L'Aurore", 1897, 1914]});
  const journaux1 = d => d >= '1942-12' ? ['pp', 'matin'] : d >= '1876-06' ? ['pp', 'temps'] : d >= '1861-05' ? ['temps', 'debats']
    : d >= '1836-08' ? ['debats', 'siecle'] : d >= '1819-06' ? ['debats', 'constit'] : ['debats'];
  const journaux2 = d => (d < '1836-07' ? ['moniteur'] : d < '1863-02' ? ['presse', 'moniteur'] : d < '1880-06' ? ['pj', 'figaro', 'gaulois', 'presse']
    : d < '1904-04' ? ['figaro', 'pj', 'croix', 'gaulois'] : d < '1930' ? ['figaro', 'journal', 'huma', 'echo']
    : d < '1944-08-15' ? ['figaro', 'journal', 'parissoir', 'ouest'] : ['figaro', 'croix', 'huma', 'presse'])
    .filter(j => +d.slice(0, 4) >= J[j][2] && +d.slice(0, 4) <= J[j][3]);
  const journaux3 = d => (d < '1879' ? ['rappel', 'xix'] : d < '1897' ? ['rappel', 'xix', 'intran', 'gilblas']
    : d < '1908' ? ['intran', 'gilblas', 'aurore', 'rappel'] : d < '1915' ? ['intran', 'af', 'aurore', 'gilblas']
    : d < '1933' ? ['intran', 'af', 'excelsior', 'rappel'] : ['intran', 'af', 'excelsior'])
    .filter(j => +d.slice(0, 4) >= J[j][2] && +d.slice(0, 4) <= J[j][3]);
  const journaux = passe === 3 ? journaux3 : passe === 2 ? journaux2 : journaux1;
  // avant le télégraphe, la nouvelle met des jours (des semaines sous l'Empire)
  const ecarts = d => d >= '1870' ? [1, 2, 3, 4] : d >= '1850' ? [1, 2, 4, 6] : d >= '1836' ? [2, 4, 7, 11] : [2, 5, 9, 14];
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, ' ');
  const VIDES = new Set(('le la les un une des du de dans elle il ils cette ces son ses leur lors apres avant pendant entre selon sous sur avec pour par ' +
    'janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre bataille traite guerre siege pacte accord conference ' +
    'convention armee empire royaume republique paix revolte insurrection soulevement exposition universelle congres armistice prise combat ' +
    'campagne operation offensive premiere seconde deuxieme troisieme grande france francais francaise allemagne allemand allemande allemands ' +
    'angleterre anglais russie russe russes italie italien autriche europe etats unis union nord sud est ouest saint sainte mondiale ' +
    'britannique britanniques americain americaine royal imperial imperiale national nationale forces troupes front general marechal ' +
    'president ministre gouvernement histoire evenement aussi connue appelee egalement').split(' '));
  const mots = s => norm(s).split(/[^a-z0-9]+/).filter(w => w.length >= 4 && !VIDES.has(w) && !/^\d+$/.test(w));
  const pause = ms => new Promise(r => setTimeout(r, ms));
  const html = s => { const t = document.createElement('textarea'); t.innerHTML = s; t.innerHTML = t.value; return t.value; };

  let garde = {};
  try { garde = JSON.parse(localStorage[CLE] || '{}'); } catch (e) {}
  const G = window[passe === 3 ? 'G5' : passe === 2 ? 'G4' : 'G3'] = {res: garde.res || {}, faits: garde.faits || {}, prog: 0, n: 0, req: 0, refus: 0, stop: false, fini: false,
                         etat: 'démarrage', log: [], trouves: 0};
  const sauver = () => { try { localStorage[CLE] = JSON.stringify({res: G.res, faits: G.faits}); } catch (e) { G.log.push('sauvegarde ' + e); } };

  const numeros = {};                                   // journal|année → [[jour de l'année, ark, texte]]
  async function lire(url) {
    for (let essai = 0; essai < 3; essai++) {
      G.req++;
      try {
        const r = await fetch(url);
        if (r.ok) { G.suite = 0; await pause(3200); return await r.text(); }
        if (r.status === 404) { await pause(3200); return ''; }
        G.refus++; G.suite = (G.suite || 0) + 1; G.log.push(r.status + ' ' + url.slice(0, 90));
      } catch (e) { G.suite = (G.suite || 0) + 1; G.log.push('' + e); }
      if (G.suite >= 6) { G.stop = true; G.etat = 'arrêt : 6 refus de suite'; return ''; }
      await pause(60000);
    }
    return '';
  }
  async function annee(j, a) {
    const k = j + '|' + a;
    if (!numeros[k]) {
      const t = await lire('/services/Issues?ark=ark:/12148/' + J[j][0] + '/date&date=' + a);
      numeros[k] = [...t.matchAll(/<issue ark="([^"]+)" dayOfYear="(\d+)">([^<]*)</g)].map(m => [+m[2], m[1], m[3]]);
    }
    return numeros[k];
  }
  const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  function iso(txt) {                                   // « 19 janvier 1928 » → 1928-01-19
    const m = txt.match(/(\d{1,2})\s+(\S+)\s+(\d{4})/); if (!m) return '';
    const i = MOIS.indexOf(m[2].toLowerCase()); return i < 0 ? '' : m[3] + '-' + String(i + 1).padStart(2, '0') + '-' + m[1].padStart(2, '0');
  }
  async function suivants(j, d, ec) {                   // numéros parus aux écarts voulus après la date (au plus tôt ce jour-là)
    const t0 = Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)), pris = [], vus = new Set();
    for (const e of ec) {
      const c = new Date(t0 + e * 864e5), a = c.getUTCFullYear(), doy = Math.round((c - Date.UTC(a, 0, 1)) / 864e5) + 1;
      const n = (await annee(j, a)).find(x => x[0] >= doy && x[0] <= doy + 2 && !vus.has(x[1]));
      if (n) { vus.add(n[1]); pris.push(n); }
    }
    return pris;
  }
  function termes(x) {
    const lieu = mots(x.l);
    let titre = [];
    try { titre = mots(decodeURIComponent((x.r || x.w || '').split('/wiki/')[1] || '').replace(/_/g, ' ').replace(/\(.*?\)/g, '')); } catch (e) {}
    const propres = [];
    for (const m of (x.t || '').slice(0, 420).matchAll(/[A-ZÀ-Ý][a-zà-ÿ]+(?:[-’'][A-Za-zÀ-ÿ]+)*/g)) for (const w of mots(m[0])) propres.push(w);
    const autres = [...new Set([...titre, ...propres])].filter(w => !lieu.includes(w)).slice(0, 6);
    return {lieu, autres, titre: titre.filter(w => !lieu.includes(w))};
  }
  const proche = (h, w) => h === w || (w.length >= 5 && h.length >= 5 && (h.startsWith(w.slice(0, Math.max(5, w.length - 2))) || w.startsWith(h.slice(0, Math.max(5, h.length - 2)))));

  async function chercher(x) {
    const T = termes(x); if (!T.lieu.length && T.autres.length < 2) return null;
    const q = [...new Set([x.l, ...T.autres])].join(' ');
    let meilleur = null;
    for (const j of journaux(x.d)) {
      for (const [doy, ark, txt] of await suivants(j, x.d, ecarts(x.d))) {
        if (G.stop) return meilleur;
        const r = await lire('/services/ContentSearch?ark=' + ark + '&query=' + encodeURIComponent(q));
        for (const it of r.matchAll(/<p_id>PAG_(\d+)<\/p_id>[\s\S]*?<content>([\s\S]*?)<\/content>/g)) {
          const c = html(it[2]);
          const H = [...c.matchAll(/<span class='highlight'>([^<]*)<\/span>/g)].map(m => m[1]);
          const hn = [...new Set(H.flatMap(h => mots(h).concat(norm(h).split(/[^a-z0-9]+/).filter(w => w.length >= 4))))];
          const lieuOk = T.lieu.some(w => hn.some(h => proche(h, w)));
          const autres = T.autres.filter(w => hn.some(h => proche(h, w)));
          const titreOk = T.titre.filter(w => autres.includes(w)).length;
          if (!((lieuOk && autres.length >= 1) || autres.length >= 3 || (titreOk && autres.length >= 2))) continue;
          const sc = (lieuOk ? 2 : 0) + autres.length + titreOk;
          if (!meilleur || sc > meilleur.sc) {
            const mot = H.find(h => T.lieu.some(w => proche(norm(h), w))) || H.find(h => autres.some(w => proche(norm(h), w))) || H[0];
            meilleur = {a: ark, p: +it[1], j: iso(txt), n: J[j][1], m: mot, x: c.replace(/<[^>]+>/g, '').slice(0, 520), sc, q, lieuOk, autres};
          }
        }
        if (meilleur && meilleur.sc >= 5) return meilleur;
      }
      if (meilleur && meilleur.sc >= 4) return meilleur;
    }
    return meilleur;
  }

  G.lancer = async () => {
    G.etat = 'liste des événements';
    const ordre = ['1914-1918', '1919-1938', '1939-1945', '1870-1913', 'avant-1870'], deja = new Set();
    if (passe === 3) {                                   // 3e passe : 1869-1948, ce qui n'a de réponse ni à la 1re ni à la 2e
      ordre.push('1946-1975');
      while (window.U100 && !window.U100.fini && !window.U100.stop) { G.etat = 'attend la fin de la une d\'il y a 100 ans'; await pause(30000); if (G.stop) return; }
      for (const src of ['strillo-gallica3', 'strillo-gallica4']) {
        try { const o = JSON.parse(localStorage[src] || '{}'); for (const k of Object.keys(o.res || {})) deja.add(k.split('|').slice(0, 2).join('|')); } catch (e) {}
      }
    } else if (passe === 2) {                                   // 2e passe : tout ce qui n'a pas de réponse à la 1re, y compris les anciens « rien »
      ordre.push('1946-1975');
      while (!(window.G3 && window.G3.fini)) { G.etat = 'attend la fin de la 1re passe'; await pause(30000); if (G.stop) return; }
      for (const k of Object.keys(window.G3.res)) deja.add(k.split('|').slice(0, 2).join('|'));
    } else for (const src of ['strillo-gallica', 'strillo-gallica2']) {
      try { const o = JSON.parse(localStorage[src] || '{}'); for (const k of Object.keys(o.res || o)) deja.add(k.split('|').slice(0, 2).join('|')); } catch (e) {}
    }
    const debut = passe === 3 ? '1869-01' : passe === 2 ? '1789-05' : '1814-04', fin = passe === 3 ? '1949' : passe === 2 ? '1956' : '1944-08-15';
    let liste = [];
    for (const id of ordre) {
      const l = await (await fetch('https://strillo.fr/histoire/' + id + '.json', {cache: 'no-store'})).json();
      const f = l.filter(m => String(m.d).length === 10 && m.d >= debut && m.d < fin && !m.g && !deja.has(m.d + '|' + m.l));
      if (id === 'avant-1870') f.sort((a, b) => a.d < b.d ? 1 : -1);
      liste = liste.concat(f);
    }
    G.n = liste.length; G.etat = 'en cours';
    for (const x of liste) {
      if (G.stop) break;
      G.prog++;
      const k = x.d + '|' + x.l + '|' + (x.m || '').slice(0, 60);
      if (G.faits[k]) continue;
      try {
        const r = await chercher(x);
        if (G.stop) break;
        if (r) { r.t = (x.t || '').slice(0, 200); r.e = x.r || x.w || ''; G.res[k] = r; G.trouves++; }
        G.faits[k] = 1;
      } catch (e) { G.log.push(k.slice(0, 40) + ' ' + e); }
      if (G.prog % 5 === 0) sauver();
    }
    sauver();
    if (!G.stop) { G.fini = true; G.etat = 'fini'; }
  };
  G.essai = async x => chercher(x);
  return G;
};
// gallica(1).lancer();   puis, sans attendre :   gallica(2).lancer();   3e passe (attend la une d'il y a 100 ans) : gallica(3).lancer();
