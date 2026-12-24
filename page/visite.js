// 13/12 (demande d'Eddy) : compte chaque arrivée sur le site et d'où elle vient (Instagram, X, WhatsApp, Google, lien direct…).
// Une fois par session du navigateur. Aucune donnée personnelle : identifiant du téléphone tiré au hasard (strillo-visiteur).
// 24/12 (compteurs réparés, supabase/compteurs.sql) :
//  · jamais comptés : les robots déclarés, les appareils de l'équipe (« strillo-equipe », posé par ?equipe=1 ou par une
//    connexion de l'admin) et une arrivée par notification sans compte (une notification ne va qu'à un joueur) ;
//  · pour un visiteur sans compte : l'appareil (iPhone, Android, tablette, ordinateur), le navigateur intégré d'une appli,
//    et « a touché l'écran » au premier vrai geste — c'est ce qui sépare une personne d'un robot ;
//  · window.STRILLO_VISITE = {muet, id, appareil, appli, source, connecte} pour la page.
(function () {
  var V = window.STRILLO_VISITE = {muet: true, id: null, appareil: 'autre', appli: '', source: '', connecte: false};
  try {
    var ua = navigator.userAgent || '';
    var q = new URLSearchParams(location.search);
    try { if (q.get('equipe') === '1') localStorage.setItem('strillo-equipe', '1'); else if (q.get('equipe') === '0') localStorage.removeItem('strillo-equipe'); } catch (e) {}
    // navigateur intégré d'une appli, et appareil
    V.appli = /Instagram/i.test(ua) ? 'insta' : /FBAN|FBAV|FB_IAB|FBIOS/.test(ua) ? 'facebook' : /musical_ly|BytedanceWebview|TikTok/i.test(ua) ? 'tiktok'
      : /LinkedInApp/i.test(ua) ? 'linkedin' : /Snapchat/i.test(ua) ? 'snapchat' : '';
    V.appareil = /iPhone|iPod/.test(ua) ? 'iphone' : /iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'tablette'
      : /Android/.test(ua) ? (/Mobile/.test(ua) ? 'android' : 'tablette') : /Windows|Macintosh|Linux|CrOS/.test(ua) ? 'ordi' : 'autre';
    var co = false, equipe = false;
    try {
      for (var i = 0; i < localStorage.length; i++) if (/^sb-.*-auth-token$/.test(localStorage.key(i))) { co = true; break; }
      equipe = localStorage.getItem('strillo-equipe') === '1';
    } catch (e) {}
    V.connecte = co;
    // invitation de ligue : la page retire ?ligue=CODE de l'adresse avant ce script (elle le garde pour la session) ;
    // jusqu'au 24/12 ces arrivées étaient donc comptées « lien direct ». Un lien de duel GeoKiosk reste « invitation ».
    var lig = q.get('ligue'); try { lig = lig || sessionStorage.getItem('strillo-ligue-code'); } catch (e) {}
    var s = lig ? 'ligue' : (q.get('src') || '').toLowerCase();
    if (!s && q.get('geo')) s = 'invitation';
    var h = '';
    try { h = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) {}
    if (!s) s = V.appli;
    if (!s && h && !/(^|\.)strillo\.fr$|github\.io$/.test(h)) {         // page d'où vient le clic
      s = /instagram/.test(h) ? 'insta' : /facebook|(^|\.)fb\.(com|me)$/.test(h) ? 'facebook' : /(^|\.)t\.co$|twitter|(^|\.)x\.com$/.test(h) ? 'x'
        : /linkedin|lnkd/.test(h) ? 'linkedin' : /bsky/.test(h) ? 'bluesky' : /threads/.test(h) ? 'threads' : /whatsapp/.test(h) ? 'whatsapp'
        : /google/.test(h) ? 'google' : /bing/.test(h) ? 'bing' : /qwant|duckduckgo|ecosia|yahoo/.test(h) ? 'moteur'
        : /tiktok/.test(h) ? 'tiktok' : /snapchat/.test(h) ? 'snapchat' : 'autre';
    }
    if (!s) s = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone ? 'appli' : 'direct';
    V.source = s = s.replace(/[^a-z0-9_-]/g, '').slice(0, 20) || 'direct';
    // robots déclarés (dont le robot du matin), équipe, notification sans compte : jamais comptés
    var ROBOT = /[Bb]ot(?:[\/;:)\-]|$)|crawl|spider|slurp|[Hh]eadless|[Ll]ighthouse|PageSpeed|GTmetrix|Pingdom|[Uu]ptime|StatusCake|Datadog|Site24x7|[Pp]review|facebookexternalhit|meta-external|PhantomJS|Puppeteer|Playwright|Selenium|Prerender|archive\.org|ia_archiver/;
    if (navigator.webdriver || ROBOT.test(ua)) return;
    if (!co && (equipe || s === 'notif')) return;
    var C = window.STRILLO_CONFIG; if (!C) return;
    var id = localStorage.getItem('strillo-visiteur');
    if (!id) { id = Date.now().toString(36) + Math.random().toString(36).slice(2, 12); localStorage.setItem('strillo-visiteur', id); }
    V.id = id; V.muet = false;
    var envoi = function (f, corps) {
      try { fetch(C.url + '/rest/v1/rpc/' + f, {method: 'POST', keepalive: true,
        headers: {'Content-Type': 'application/json', apikey: C.cle, Authorization: 'Bearer ' + C.cle},
        body: JSON.stringify(corps)}).catch(function () {}); } catch (e) {}
    };
    if (!sessionStorage.getItem('strillo-arrivee')) {                    // une arrivée par session du navigateur
      sessionStorage.setItem('strillo-arrivee', '1');
      var page = /geokiosk/.test(location.pathname) ? 'geo' : /jouer/.test(location.pathname) ? 'jeu' : 'cote';
      envoi('noter_visite', {p_id: id, p_source: s, p_page: page, p_connecte: co});
      if (!co) envoi('noter_etape', {p_id: id, p_etape: 'arrivee', p_detail: V.appareil + ':' + V.appli});
    }
    if (!co && !sessionStorage.getItem('strillo-touche')) {              // premier vrai geste d'un visiteur sans compte
      var gestes = ['pointerdown', 'touchstart', 'keydown', 'wheel', 'mousemove'], fait = false;
      var geste = function (e) {
        if (fait || (e && e.isTrusted === false)) return; fait = true;
        gestes.forEach(function (g) { window.removeEventListener(g, geste, true); });
        try { sessionStorage.setItem('strillo-touche', '1'); } catch (x) {}
        var encore = false;                                              // connecté entre-temps : ce n'est plus un visiteur
        try { for (var k = 0; k < localStorage.length; k++) if (/^sb-.*-auth-token$/.test(localStorage.key(k))) { encore = true; break; } } catch (x) {}
        if (!encore) envoi('noter_etape', {p_id: id, p_etape: 'touche'});
      };
      gestes.forEach(function (g) { window.addEventListener(g, geste, {capture: true, passive: true}); });
    }
  } catch (e) {}
})();
