// STRILLO · service worker : affiche les notifications envoyées par le jeu
self.addEventListener('install', () => self.skipWaiting());

// 5/12 (demande d'Eddy : rapidité) : l'appli s'ouvre depuis une copie gardée dans le téléphone, puis se met à jour.
// · jouer.html : copie servie tout de suite, nouvelle version téléchargée en arrière-plan (la page vérifie version.txt
//   et recharge quand une nouvelle version est publiée) ; sans réseau, la copie suffit ;
// · icônes, config.js, bibliothèque Supabase, polices : gardées dans le téléphone ;
// · tout le reste (cours, base, revue, radio…) passe directement par le réseau.
const PAGE = 'strillo-page', LIB = 'strillo-lib-2';
const clePage = u => new Request(u.origin + u.pathname);   // ?ligue=… et #… ignorés : une seule copie
async function servirPage(e, req) {
  const c = await caches.open(PAGE), cle = clePage(new URL(req.url));
  const frais = fetch(req).then(r => { if (r.ok && r.type === 'basic') c.put(cle, r.clone()); return r; });
  const garde = await c.match(cle);
  if (garde) { e.waitUntil(frais.catch(() => {})); return garde; }
  return frais;
}
async function servirLib(e, req) {
  const c = await caches.open(LIB), garde = await c.match(req);
  const frais = fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; });   // 20/12 : jamais une réponse opaque (une erreur pouvait être gardée)
  if (garde) { e.waitUntil(frais.catch(() => {})); return garde; }
  return frais;
}
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  let u; try { u = new URL(r.url); } catch (x) { return; }
  try {
    if (u.origin === self.location.origin) {
      if (r.mode === 'navigate' && /\/jouer\.html$/.test(u.pathname)) return e.respondWith(servirPage(e, r).catch(() => fetch(r)));
      if (/\/(config\.js|manifest\.webmanifest|icone[^/]*|apple-touch-icon\.png)$/.test(u.pathname)) return e.respondWith(servirLib(e, r).catch(() => fetch(r)));
      return;
    }
    if (u.host === 'cdn.jsdelivr.net' || u.host === 'fonts.googleapis.com' || u.host === 'fonts.gstatic.com')
      return e.respondWith(servirLib(e, r).catch(() => fetch(r)));
  } catch (x) {}
});
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('strillo-lib-') && k !== LIB) await caches.delete(k);
  await self.clients.claim();
})()));
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = {texte: e.data && e.data.text()}; }
  e.waitUntil(self.registration.showNotification(d.titre || 'STRILLO', {
    body: d.texte || '', icon: 'icone-192.png', badge: 'icone-192.png', tag: d.tag || undefined,
    data: {url: d.url || 'jouer.html#portefeuille'}
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL(e.notification.data.url, self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({type: 'window', includeUncontrolled: true}).then(l => {
    for (const c of l) if (c.url.includes('jouer.html')) { c.focus(); return c.navigate(url); }
    return self.clients.openWindow(url);
  }));
});
