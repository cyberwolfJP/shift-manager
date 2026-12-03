import re,sys
src=open('./local-db.js',encoding='utf-8').read()
s=src
s=s.replace("""    if (name === '[DEFAULT]') {
      try { const a = JSON.parse(localStorage.getItem(AUTH_KEY) || sessionStorage.getItem(AUTH_KEY) || 'null'); if (a && users[a.email]) current = makeUser(a.email); } catch (_) {}
    }""","""    if (name === '[DEFAULT]') {
      // 統合版：トップページで鍵を開けた店舗に、そのまま入る（このアプリ専用のパスワードはない）
      const sid = suiteSid(), email = sid + '.manager@example.com';
      if (!users[email]) users[email] = { uid: 'suite-' + sid, h: '-' };
      if (!store['stores/' + sid]) store['stores/' + sid] = { id: sid, name: (window.SuiteStore && SuiteStore.name) || '', managerUid: users[email].uid, staffUid: '', createdAt: new Date().toISOString() };
      persist(); current = makeUser(email);
    }""")
s=s.replace("""    function remember() {
      if (name !== '[DEFAULT]') return;
      try { localStorage.removeItem(AUTH_KEY); sessionStorage.removeItem(AUTH_KEY);
        if (current) (mode === 'local' ? localStorage : sessionStorage).setItem(AUTH_KEY, JSON.stringify({ email: current.email })); } catch (_) {}
    }""","""    function remember() {}""")
s=s.replace("""      async signOut() { current = null; fire(); }""","""      async signOut() { if (name === '[DEFAULT]') { if (window.SuiteHome) SuiteHome(); return; } current = null; fire(); }""")
s=s.replace("""  const err = code =>""","""  // 統合版：シフトのデータの中の店舗IDを選ぶ（引っ越してきた店舗があればそれ、なければトップページの店舗ID）
  function suiteSid() {
    const ids = [...new Set(Object.keys(store).filter(p => /^stores\\/[a-z0-9-]+$/.test(p)).map(p => p.split('/')[1]))].filter(id => id !== 'administrator');
    const want = (window.SuiteStore && SuiteStore.id) || 'store';
    return ids.includes(want) ? want : (ids[0] || want);
  }
  const err = code =>""")
s=s.replace("// この端末だけで動かすときの保存の仕組み（Firebaseと同じ使い方ができる小さな代役）。\n// データはこのブラウザ（localStorage）に保存されます。firebase-config.js を設定すると Firebase に切り替わります。",
 "// 統合版のシフトマネージャー用の保存の仕組み（Firebaseと同じ使い方ができる小さな代役）。\n// データはトップページの金庫（暗号化してこの端末だけに保存）に入ります。ネットには送りません。")
s=re.sub(r'\blocalStorage\b','SuiteLS',s)
s=re.sub(r'\bsessionStorage\b','SuiteLS',s)
assert s.count('suiteSid')==2 and 'SuiteHome' in s and 'function remember() {}' in s, 'patch failed'
open('./suite/apps/shift/suite-db.js','w',encoding='utf-8').write(s)
print('ok')
