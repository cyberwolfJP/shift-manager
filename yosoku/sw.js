// 翌月予測マネージャーは使用終了のため削除しました。
// 以前ホーム画面に追加した端末に残っている、このアプリの保存ファイルを消して、自分自身も外します。
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const ks = await caches.keys();
    await Promise.all(ks.filter(k => k.startsWith('yosoku-')).map(k => caches.delete(k)));
    await self.registration.unregister();
    const cs = await self.clients.matchAll({ type: 'window' });
    cs.forEach(c => c.navigate(c.url));
  })());
});
