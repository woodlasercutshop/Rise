// Service Worker: работа без интернета и уведомления при закрытом приложении.
const V = 'rise-33';
const SHELL = ['./', 'index.html', 'config.js', 'manifest.webmanifest', 'css/app.css', 'css/fonts.css', 'js/protect.js', 'js/app.js', 'js/ui.js', 'js/api.js', 'js/state.js', 'js/shop.js', 'js/chat.js', 'js/icons.js', 'js/holidays.js', 'js/docs.js', 'icons/logo.webp', 'images/bg/logo-gradient.svg', 'icons/logo-head.webp', 'icons/rise-192.png', 'fonts/GolosText-cyrillic.woff2', 'fonts/GolosText-cyrillic-ext.woff2', 'fonts/Montserrat-cyrillic.woff2', 'fonts/Montserrat-cyrillic-ext.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL.map(x => new Request(x, { cache: 'no-cache' })))).then(() => self.skipWaiting())));
// На этом же сайте работают другие приложения. Удаляем только старый кэш Rise.
self.addEventListener('activate', e => e.waitUntil((async () => {
  const old = (await caches.keys()).filter(x => x.startsWith('rise-') && x !== V); await Promise.all(old.map(x => caches.delete(x))); await self.clients.claim();
  if (old.length) for (const c of await self.clients.matchAll({ type: 'window' })) fresh(c);
})()));
// Новая версия: открытая страница обновляет себя сама. Страница со старым кодом не отвечает, её обновляет Service Worker.
function fresh(c) { const m = new MessageChannel(), t = setTimeout(() => c.navigate(c.url).catch(() => {}), 1500); m.port1.onmessage = () => clearTimeout(t); c.postMessage({ type: 'fresh' }, [m.port2]); }
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (/\/(private|kaspi|health)(\/|$)/.test(u.pathname)) return;   // чеки и служебные ответы домашнего сервера не храним
  const put = r => { if (r.ok) { const c = r.clone(); e.waitUntil(caches.open(V).then(x => x.put(e.request, c))); } return r; };
  // Фото, шрифты и демо-база: сначала память. Код приложения: сначала интернет, без кэша браузера (GitHub Pages разрешает хранить файлы 10 минут).
  if (/\/(images|fonts|icons|posters|demo)\//.test(u.pathname)) e.respondWith(caches.match(e.request).then(m => m || fetch(e.request).then(put)));
  else e.respondWith(fetch(e.request, { cache: 'no-cache' }).then(put).catch(async () => await caches.match(e.request, { ignoreSearch: true }) || (e.request.mode === 'navigate' ? caches.match('index.html') : Response.error())));
});
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch { /* пустое уведомление */ }
  e.waitUntil((async () => {
    const list = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }); list.forEach(c => c.postMessage({ type: 'push', data: d }));
    await self.registration.showNotification('Rise', { body: d.text || 'Rise', icon: 'icons/rise-192.png', badge: 'icons/rise-badge.png', tag: 'rise-' + (d.id || Date.now()), renotify: true, silent: false, vibrate: [200, 100, 200, 100, 200], requireInteraction: ['order', 'request', 'payment', 'reminder', 'chat'].includes(d.type), data: { link: d.link || '#/' } });
  })());
});
self.addEventListener('notificationclick', e => { e.notification.close(); const link = e.notification.data?.link || '#/'; e.waitUntil((async () => { const l = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }); if (l[0]) { l[0].postMessage({ type: 'open', link }); return l[0].focus(); } return self.clients.openWindow('./' + link); })()); });
