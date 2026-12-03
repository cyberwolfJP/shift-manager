// 各アプリ（apps/ の中）を、トップページの「金庫」につなぐ小さな部品。
// ・データは端末の localStorage には一切書かず、トップページが暗号化して保存する
// ・トップページで鍵を開けていない（直接このURLを開いた）ときは、何も表示せずトップへ戻す
(function () {
  var P = null;
  try { if (window.parent !== window && window.parent.Suite && window.parent.Suite.unlocked()) P = window.parent.Suite; } catch (_) { P = null; }
  if (!P) {
    try { document.documentElement.innerHTML = ''; } catch (_) {}
    location.replace(new URL('../../', location.href).href);
    throw new Error('suite-locked');
  }
  window.SUITE = true;
  window.SuiteLS = {
    getItem: function (k) { return P.get(String(k)); },
    setItem: function (k, v) { P.set(String(k), String(v)); },
    removeItem: function (k) { P.del(String(k)); },
    key: function (i) { return P.keys()[i] || null; },
    clear: function () {},
    get length() { return P.keys().length; }
  };
  window.SuiteHome = function () { P.home(); };
  window.SuiteStore = P.store();
  ['pointerdown', 'keydown', 'touchstart', 'wheel'].forEach(function (ev) {
    window.addEventListener(ev, function () { P.touch(); }, { passive: true, capture: true });
  });
})();
