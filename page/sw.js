// STRILLO · service worker : affiche les notifications envoyées par le jeu
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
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
