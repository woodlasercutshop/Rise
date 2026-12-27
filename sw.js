// Service Worker: работа без интернета и уведомления при закрытом приложении.
const V = 'rise-8';
const SHELL = ['./', 'index.html', 'config.js', 'manifest.webmanifest', 'css/app.css', 'css/fonts.css', 'js/app.js', 'js/ui.js', 'js/api.js', 'js/state.js', 'js/shop.js', 'js/icons.js', 'js/holidays.js', 'js/docs.js', 'icons/logo.webp', 'images/bg/logo-gradient.svg', 'icons/logo-head.webp', 'icons/rise-192.png', 'fonts/GolosText-cyrillic.woff2', 'fonts/GolosText-cyrillic-ext.woff2', 'fonts/Montserrat-cyrillic.woff2', 'fonts/Montserrat-cyrillic-ext.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== V).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const put = r => { if (r.ok) { const c = r.clone(); e.waitUntil(caches.open(V).then(x => x.put(e.request, c))); } return r; };
  // Фото, шрифты и демо-база: сначала память. Код приложения: сначала интернет.
  if (/\/(images|fonts|icons|posters|demo)\//.test(u.pathname)) e.respondWith(caches.match(e.request).then(m => m || fetch(e.request).then(put)));
  else e.respondWith(fetch(e.request).then(put).catch(async () => await caches.match(e.request, { ignoreSearch: true }) || (e.request.mode === 'navigate' ? caches.match('index.html') : Response.error())));
});
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch { /* пустое уведомление */ }
  e.waitUntil((async () => {
    const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }); list.forEach(c => c.postMessage({ type: 'push', data: d }));
    await self.registration.showNotification('Rise', { body: d.text || 'Rise', icon: 'icons/rise-192.png', badge: 'icons/rise-badge.png', tag: 'rise-' + (d.id || Date.now()), renotify: true, silent: false, vibrate: [200, 100, 200, 100, 200], requireInteraction: ['order', 'request', 'payment', 'reminder'].includes(d.type), data: { link: d.link || '#/' } });
  })());
});
self.addEventListener('notificationclick', e => { e.notification.close(); const link = e.notification.data?.link || '#/'; e.waitUntil((async () => { const l = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }); if (l[0]) { l[0].postMessage({ type: 'open', link }); return l[0].focus(); } return self.clients.openWindow('./' + link); })()); });
