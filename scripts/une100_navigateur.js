// « La une d'il y a 100 ans » en vraie partie GeoKiosk (13/12/2026, décision d'Eddy) — À COLLER DANS LE NAVIGATEUR INTÉGRÉ
// du PC d'Eddy, onglet gallica.bnf.fr. Lit le texte de la une du Petit Parisien (page 1, f1.texteBrut) pour chaque jour
// du 14/12/1926 au 31/12/1927 (l'année qui vient, « il y a 100 ans »). Attend la fin de la recherche G4 en cours.
// Lectures espacées de 15 s, nouvel essai 1 min après un refus, arrêt après 6 refus de suite (on n'insiste jamais).
// Texte gardé dans la mémoire du navigateur (strillo-une100, compressé) ; les villes et les titres sont repérés ensuite
// par Claude dans son espace de travail (mêmes outils que la partie du jour). Rien n'est écrit dans la base du jeu.
const une100 = () => {
  const CLE = 'strillo-une100', ARK = 'cb34419111x';
  const pause = ms => new Promise(r => setTimeout(r, ms));
  let garde = {};
  try { garde = JSON.parse(localStorage[CLE] || '{}'); } catch (e) {}
  const U = window.U100 = {txt: garde.txt || {}, prog: 0, n: 0, refus: 0, suite: 0, stop: false, fini: false, etat: 'démarrage', log: []};
  const sauver = () => { try { localStorage[CLE] = JSON.stringify({txt: U.txt}); } catch (e) { U.log.push('sauvegarde ' + e); } };
  async function lire(url) {
    for (let essai = 0; essai < 3; essai++) {
      try {
        const r = await fetch(url);
        if (r.ok) { U.suite = 0; const t = await r.text(); await pause(15000); return t; }
        if (r.status === 404) { await pause(5000); return ''; }
        U.refus++; U.suite++; U.log.push(r.status + ' ' + url.slice(0, 80));
      } catch (e) { U.suite++; U.log.push('' + e); }
      if (U.suite >= 6) { U.stop = true; U.etat = 'arrêt : 6 refus de suite'; return ''; }
      await pause(60000);
    }
    return '';
  }
  U.lancer = async () => {
    while (window.G4 && !window.G4.fini && !window.G4.stop) { U.etat = 'attend la fin de la recherche Gallica en cours'; await pause(30000); }
    U.etat = 'numéros';
    const nums = [];
    for (const a of [1926, 1927]) {
      const t = await lire(`/services/Issues?ark=ark:/12148/${ARK}/date&date=${a}`);
      for (const m of t.matchAll(/<issue ark="([^"]+)" dayOfYear="(\d+)">/g)) {
        const d = new Date(Date.UTC(a, 0, +m[2])).toISOString().slice(0, 10);
        if (d >= '1926-12-14' && d <= '1927-12-31') nums.push([d, m[1]]);
      }
    }
    U.n = nums.length; U.etat = 'en cours';
    for (const [d, ark] of nums) {
      if (U.stop) break;
      U.prog++;
      if (U.txt[d]) continue;
      const h = await lire(`/ark:/12148/${ark}/f1.texteBrut`);
      if (U.stop) break;
      const corps = h.replace(/[\s\S]*?<hr[^>]*>/i, '').replace(/<[^>]+>/g, ' ').replace(/&[a-z]+;|&#\d+;/g, ' ').replace(/\s+/g, ' ').trim();
      U.txt[d] = {a: ark, t: corps.slice(0, 14000)};
      if (U.prog % 3 === 0) sauver();
    }
    sauver();
    if (!U.stop) { U.fini = true; U.etat = 'fini'; }
  };
  return U;
};
// une100().lancer();
