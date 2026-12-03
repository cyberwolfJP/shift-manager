// 店舗トータルサポートを、ネットなしでも開けるようにするファイル。
// 保存するのはアプリのプログラムだけ（店舗のデータは保存しない・送らない）。
// アプリを更新したら VERSION の数字を1つ上げてください。
const VERSION = 'ts-v1';
const FILES = ['./', './index.html', './bridge.js', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png',
  './apps/shift/index.html', './apps/shift/suite-db.js', './apps/suuchi/index.html', './apps/kinmu/index.html'];
self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('ts-') && k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const base = new URL('./', self.registration.scope);
  if (url.origin !== location.origin || !url.pathname.startsWith(base.pathname)) return;
  // つながっていれば最新、つながらなければ保存済み
  e.respondWith(fetch(req, { cache: 'no-cache' }).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
    return res;
  }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || (req.mode === 'navigate' ? caches.match('./index.html') : undefined))));
});
