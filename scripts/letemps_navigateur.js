// Recherche d'articles d'époque dans les archives du Temps (Journal de Genève 1826-1998, Gazette de Lausanne 1798-1998)
// — À COLLER DANS LE NAVIGATEUR INTÉGRÉ du PC d'Eddy, onglet letempsarchives.ch (13/12/2026, choix d'Eddy : « Archives Le Temps »).
// Les archives refusent les machines GitHub ; depuis un navigateur elles répondent. Recherche du site (/rechercheAjax) :
// « +lieu +nom +nom » limitée aux numéros parus 1 à 4 jours après l'événement (champ id : GDL_AAAA_MM_JJ*, JDG_…).
// Le site ne donne pas le texte (l'extrait est une image) : un article n'est gardé que si le lieu ET deux autres noms de
// l'événement s'y trouvent (niveau 1), ou le lieu et le nom propre de l'événement (niveau 2, relu avant d'être ajouté).
// Résultats dans window.LT et dans la mémoire du navigateur (strillo-letemps) : la recherche reprend où elle s'est arrêtée.
// Rien n'est lu ni écrit dans la base du jeu. Réponses relues → scripts/letemps_trouves.json (même forme que gallica_trouves.json).
const letemps = () => {
  const CLE = 'strillo-letemps';
  const NOMS = {GDL: 'la Gazette de Lausanne', JDG: 'le Journal de Genève'};
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, ' ');
  const VIDES = new Set(('le la les un une des du de dans elle il ils cette ces son ses leur lors apres avant pendant entre selon sous sur avec pour par ' +
    'janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre bataille traite guerre siege pacte accord conference ' +
    'convention armee empire royaume republique paix revolte insurrection soulevement exposition universelle congres armistice prise combat ' +
    'campagne operation offensive premiere seconde deuxieme troisieme grande france francais francaise allemagne allemand allemande allemands ' +
    'angleterre anglais russie russe russes italie italien autriche europe etats unis union nord sud est ouest saint sainte mondiale ' +
    'britannique britanniques americain americaine royal imperial imperiale national nationale forces troupes front general marechal ' +
    'president ministre gouvernement histoire evenement aussi connue appelee egalement suisse geneve lausanne ville pays premier annee ' +
    'jour deux trois quatre cinq plus tres sont etait avait sera dont mais leurs tous toutes nouvelle nouveau').split(' '));
  const mots = s => norm(s).split(/[^a-z0-9]+/).filter(w => w.length >= 4 && !VIDES.has(w) && !/^\d+$/.test(w));
  const pause = ms => new Promise(r => setTimeout(r, ms));
  let garde = {};
  try { garde = JSON.parse(localStorage[CLE] || '{}'); } catch (e) {}
  const L = window.LT = {res: garde.res || {}, faits: garde.faits || {}, prog: 0, n: 0, req: 0, refus: 0, suite: 0, stop: false, fini: false,
                         etat: 'démarrage', log: [], trouves: 0};
  const sauver = () => { try { localStorage[CLE] = JSON.stringify({res: L.res, faits: L.faits}); } catch (e) { L.log.push('sauvegarde ' + e); } };

  async function chercherQ(qry) {
    for (let essai = 0; essai < 3; essai++) {
      L.req++;
      try {
        const r = await fetch('/rechercheAjax', {method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded', 'X-Requested-With': 'XMLHttpRequest'},
          body: new URLSearchParams({type: 'articles', qry, skip: 0, sort: ''})});
        if (r.ok) {
          L.suite = 0; await pause(1500);
          const j = JSON.parse(await r.text());
          return [...(j.documentsResults || '').matchAll(/href="(\/page\/(GDL|JDG)_(\d{4})_(\d\d)_(\d\d)\/(\d+)\/article\/(\d+)\/[^"]*)"/g)]
            .map(m => ({u: `https://www.letempsarchives.ch/page/${m[2]}_${m[3]}_${m[4]}_${m[5]}/${m[6]}/article/${m[7]}/`, s: m[2], j: `${m[3]}-${m[4]}-${m[5]}`, p: +m[6]}));
        }
        L.refus++; L.suite++; L.log.push(r.status + ' ' + qry.slice(0, 80));
      } catch (e) { L.suite++; L.log.push('' + e); }
      if (L.suite >= 6) { L.stop = true; L.etat = 'arrêt : 6 refus de suite'; return []; }
      await pause(30000);
    }
    return [];
  }
  function jours(d) {                                   // numéros parus 1 à 4 jours après (6 avant 1900 : la nouvelle mettait du temps)
    const t0 = Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)), n = d < '1900' ? 6 : 4, ids = [];
    for (let e = 1; e <= n; e++) { const c = new Date(t0 + e * 864e5).toISOString().slice(0, 10).replaceAll('-', '_'); ids.push(`id:GDL_${c}*`, `id:JDG_${c}*`); }
    return '(' + ids.join(' OR ') + ')';
  }
  function termes(x) {
    const lieu = mots(x.l);
    let titre = [];
    try { titre = mots(decodeURIComponent((x.r || x.w || '').split('/wiki/')[1] || '').replace(/_/g, ' ').replace(/\(.*?\)/g, '')); } catch (e) {}
    const propres = [];
    for (const m of (x.t || '').slice(0, 420).matchAll(/[A-ZÀ-Ý][a-zà-ÿ]+(?:[-’'][A-Za-zÀ-ÿ]+)*/g)) for (const w of mots(m[0])) propres.push(w);
    const autres = [...new Set([...titre, ...propres])].filter(w => !lieu.includes(w)).slice(0, 5);
    return {lieu, autres, titre: titre.filter(w => !lieu.includes(w))};
  }
  const meilleur = l => l.find(r => r.p === 1) || l[0];      // la une d'abord, sinon le plus pertinent
  const fiche = (l, niv, q) => { const b = meilleur(l); return {...b, u: b.u + encodeURIComponent(q), n: NOMS[b.s], niv, q, nb: l.length}; };
  async function chercher(x) {
    const T = termes(x); if (!T.lieu.length) return null;
    const lieu = '+(' + T.lieu.join(' ') + ')', J = jours(x.d);
    for (let i = 0; i < T.autres.length - 1 && i < 3; i++) {             // niveau 1 : lieu + deux autres noms
      const q = `${lieu} +${T.autres[i]} +${T.autres[i + 1]} +${J}`, l = await chercherQ(q);
      if (L.stop) return null;
      if (l.length) return fiche(l, 1, [x.l, T.autres[i], T.autres[i + 1]].join(' '));
    }
    for (const w of T.titre.slice(0, 2)) {                               // niveau 2 : lieu + nom de l'événement (à relire)
      const l = await chercherQ(`${lieu} +${w} +${J}`);
      if (L.stop) return null;
      if (l.length) return fiche(l, 2, [x.l, w].join(' '));
    }
    return null;
  }
  L.lancer = async () => {
    L.etat = 'liste des événements';
    // d'abord 1956-1998 (après Gallica), puis les événements plus anciens restés sans article de Gallica
    const ordre = ['1946-1975', '1976-1999', '1939-1945', '1919-1938', '1914-1918', '1870-1913', 'avant-1870'];
    let liste = [];
    for (const id of ordre) {
      const l = await (await fetch('https://strillo.fr/histoire/' + id + '.json', {cache: 'no-store'})).json();
      liste = liste.concat(l.filter(m => String(m.d).length === 10 && m.d >= '1798-02' && m.d < '1998-12-28' && (m.d >= '1956' || !m.g)));
    }
    L.n = liste.length; L.etat = 'en cours';
    for (const x of liste) {
      if (L.stop) break;
      L.prog++;
      const k = x.d + '|' + x.l + '|';
      if (L.faits[k]) continue;
      try {
        const r = await chercher(x);
        if (L.stop) break;
        if (r) { r.t = (x.t || '').slice(0, 200); r.e = x.r || x.w || ''; L.res[k] = r; L.trouves++; }
        L.faits[k] = 1;
      } catch (e) { L.log.push(k + ' ' + e); }
      if (L.prog % 5 === 0) sauver();
    }
    sauver();
    if (!L.stop) { L.fini = true; L.etat = 'fini'; }
  };
  L.essai = async x => chercher(x);
  return L;
};
// letemps().lancer();
