// 13/12 (demande d'Eddy) : compte chaque arrivée sur le site et d'où elle vient (Instagram, X, WhatsApp, Google, lien direct…).
// Une fois par session du navigateur. Aucune donnée personnelle : identifiant du téléphone tiré au hasard (strillo-visiteur).
(function () {
  try {
    if (navigator.webdriver) return;                                    // robots (dont le robot du matin) jamais comptés
    if (sessionStorage.getItem('strillo-arrivee')) return;
    sessionStorage.setItem('strillo-arrivee', '1');
    var q = new URLSearchParams(location.search), s = (q.get('src') || '').toLowerCase();
    if (!s && (q.get('ligue') || q.get('geo'))) s = 'invitation';
    var ua = navigator.userAgent, h = '';
    try { h = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) {}
    if (!s) {                                                           // navigateur intégré d'une appli
      if (/Instagram/i.test(ua)) s = 'insta';
      else if (/FBAN|FBAV|FB_IAB|FBIOS/.test(ua)) s = 'facebook';
      else if (/musical_ly|BytedanceWebview|TikTok/i.test(ua)) s = 'tiktok';
      else if (/LinkedInApp/i.test(ua)) s = 'linkedin';
      else if (/Snapchat/i.test(ua)) s = 'snapchat';
    }
    if (!s && h && !/(^|\.)strillo\.fr$|github\.io$/.test(h)) {         // page d'où vient le clic
      s = /instagram/.test(h) ? 'insta' : /facebook|(^|\.)fb\.(com|me)$/.test(h) ? 'facebook' : /(^|\.)t\.co$|twitter|(^|\.)x\.com$/.test(h) ? 'x'
        : /linkedin|lnkd/.test(h) ? 'linkedin' : /bsky/.test(h) ? 'bluesky' : /threads/.test(h) ? 'threads' : /whatsapp/.test(h) ? 'whatsapp'
        : /google/.test(h) ? 'google' : /bing/.test(h) ? 'bing' : /qwant|duckduckgo|ecosia|yahoo/.test(h) ? 'moteur'
        : /tiktok/.test(h) ? 'tiktok' : /snapchat/.test(h) ? 'snapchat' : 'autre';
    }
    if (!s) s = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone ? 'appli' : 'direct';
    s = s.replace(/[^a-z0-9_-]/g, '').slice(0, 20) || 'direct';
    var id = localStorage.getItem('strillo-visiteur');
    if (!id) { id = Date.now().toString(36) + Math.random().toString(36).slice(2, 12); localStorage.setItem('strillo-visiteur', id); }
    var co = false;
    for (var i = 0; i < localStorage.length; i++) if (/^sb-.*-auth-token$/.test(localStorage.key(i))) { co = true; break; }
    var C = window.STRILLO_CONFIG; if (!C) return;
    var page = /geokiosk/.test(location.pathname) ? 'geo' : /jouer/.test(location.pathname) ? 'jeu' : 'cote';
    fetch(C.url + '/rest/v1/rpc/noter_visite', {method: 'POST', keepalive: true,
      headers: {'Content-Type': 'application/json', apikey: C.cle, Authorization: 'Bearer ' + C.cle},
      body: JSON.stringify({p_id: id, p_source: s, p_page: page, p_connecte: co})}).catch(function () {});
  } catch (e) {}
})();
