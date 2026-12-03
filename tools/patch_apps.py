import re

CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' blob: data:; "
       "worker-src 'self' blob:; frame-src 'self' blob:; form-action 'none'; base-uri 'none'; object-src 'none'")
HEAD = ('<meta http-equiv="Content-Security-Policy" content="%s">\n'
        '<meta name="referrer" content="no-referrer">\n'
        '<script src="../../bridge.js"></script>\n') % CSP


def must(s, old, new, count=1):
    n = s.count(old)
    if n != count:
        raise SystemExit('patch target count %d != %d: %r' % (n, count, old[:90]))
    return s.replace(old, new)


def common(s):
    # 文字コード宣言の直後に、通信を止める設定と金庫への接続を入れる
    s = re.sub(r'(<meta charset="?utf-8"?>)', lambda m: m.group(1) + '\n' + HEAD, s, count=1, flags=re.I)
    assert 'bridge.js' in s
    s = re.sub(r'<link rel="manifest"[^>]*>\n?', '', s)
    s = re.sub(r'<link rel="(apple-touch-icon|icon)"[^>]*>\n?', '', s)
    s = re.sub(r'<link rel="(preconnect|stylesheet)" href="https://fonts[^>]*>\n?', '', s)
    s = re.sub(r'\blocalStorage\b', 'SuiteLS', s)
    s = re.sub(r'\bsessionStorage\b', 'SuiteLS', s)
    return s


# ---------------- シフトマネージャー ----------------
s = open('./index.html', encoding='utf-8').read()
s = common(s)
start = s.index('<script src="firebase-config.js"></script>')
end = s.index('</script>', s.index('window.__dbReady=new Promise')) + len('</script>')
s = s[:start] + '<script src="suite-db.js"></script>\n<script>window.FIREBASE_CONFIG=null;window.LOCAL_MODE=true;window.__dbReady=Promise.resolve();</script>' + s[end:]
s = must(s, "if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});", '')
s = must(s, "setTimeout(checkUpdate,3000);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')checkUpdate()});", '')
# LINEのスクショ読み取りは使わない
s = must(s, '${rcPanel()}', '')
# パスワードはトップページだけ：店舗のパスワード・閲覧用パスワードの欄を出さない
s = must(s, 'const storeSec=`<section class="panel"><h2>店舗とパスワード</h2>',
         'const storeSec=window.SUITE?`<section class="panel"><h2>店舗</h2>\n    <div class="bar"><label class="field"><span>店舗名</span><span class="bar"><input type="text" id="stName" value="${esc(cur.name)}"><button class="btn sm" data-act="saveStoreName">保存</button></span></label></div>\n    <p class="hint">パスワード・バックアップ・自動ロックは、トップページの「設定」で管理します（このアプリ専用のパスワードはありません）。</p></section>`:`<section class="panel"><h2>店舗とパスワード</h2>')
s = must(s, '  ${cryptPanel()}\n  <section class="panel"><h2>バックアップ</h2>', '  ${window.SUITE?\'\':cryptPanel()}\n  <section class="panel"><h2>バックアップ</h2>')
s = must(s, 'data-act="logout">ログアウト<', 'data-act="logout">${window.SUITE?\'トップへ\':\'ログアウト\'}<')
s = must(s, "function logout(){AU().signOut()}", "function logout(){if(window.SUITE){SuiteHome();return}AU().signOut()}")
# 以前に金額の閲覧用パスワードを使っていた店舗：一度入れたら金庫に覚えさせ、次からは自動で表示
s = must(s, "  S.dek=await importDek(raw);S.dekRaw=raw;await decPay();await decDays();S.unlockAsk=false;render()}",
         "  S.dek=await importDek(raw);S.dekRaw=raw;if(window.SUITE)try{SuiteLS.setItem('suite:shift-dek:'+S.store,b64(raw))}catch(_){}await decPay();await decDays();S.unlockAsk=false;render()}")
s = must(s, "S.crypt=sn.exists?sn.data():null;if(!S.crypt){S.dek=null;S.dekRaw=null}decPay()",
         "S.crypt=sn.exists?sn.data():null;if(!S.crypt){S.dek=null;S.dekRaw=null}(async()=>{if(window.SUITE&&S.crypt&&!S.dek){try{const t=SuiteLS.getItem('suite:shift-dek:'+S.store);if(t){const raw=unb64(t).buffer;S.dek=await importDek(raw);S.dekRaw=raw}}catch(_){}}})().then(()=>decPay())")
hook = r"""
/* ---------- 統合版：トップページから投げ込まれたファイルを受け取る ---------- */
window.SuiteAccept=async function(item){
  if(item.kind!=='shift-backup')return '対応していないファイルです';
  let d;try{d=JSON.parse(item.text)}catch(_){return 'ファイルを読めませんでした'}
  if(d.format==='shift-app-backup-enc'){try{d=await decBackup(d)}catch(m){return m||'取り込みをやめました'}}
  if(d.format!=='shift-app-backup')return 'シフトマネージャーのバックアップではありません';
  S.importInfo={data:d,msg:`「${d.store?.name||''}」のバックアップ（スタッフ${(d.staff||[]).length}人・${Object.keys(d.days||{}).length}日分）を、今の店舗「${S.stores[S.store]?.name||''}」に取り込みます。`};
  S.setSec='store';goTab('settings');return '内容を確認して「取り込む」を押してください';
};
window.SuiteGo=function(tab){try{goTab(tab)}catch(_){}};
window.SuiteReady=true;
"""
s = must(s, "(async()=>{\n  await window.__dbReady;", hook + "(async()=>{\n  await window.__dbReady;")
# OCRの読み込み先（使わないが、残っている参照を本体の場所に向けておく）
s = s.replace("'yosoku/ocr/", "'../../../yosoku/ocr/")
open('./suite/apps/shift/index.html', 'w', encoding='utf-8').write(s)

# ---------------- 数値マネージャー ----------------
s = open('./suuchi/index.html', encoding='utf-8').read()
s = common(s)
s = must(s, "function boot(){\n  if(S.settings.passHash){", "function boot(){\n  if(S.settings.passHash&&!window.SUITE){")
s = must(s, "if('serviceWorker' in navigator && (location.protocol==='https:'||location.hostname==='localhost')){ navigator.serviceWorker.register('./sw.js').catch(()=>{}); }", '')
hook = r"""
/* ---------- 統合版：店舗名の連携と、投げ込まれたファイルの受け取り ---------- */
if(window.SUITE){ renderBanner=function(){ try{updateFcDot();}catch(_){} const b=document.getElementById('backupBanner'); if(b){ b.innerHTML=''; b.style.display='none'; } }; } if(window.SUITE){ if(!S.settings.storeName&&window.SuiteStore&&SuiteStore.name){S.settings.storeName=SuiteStore.name;save();} S.settings.passHash=''; }
function suiteYM(name,text){
  const t=(name||'')+' '+String(text||'').slice(0,400);
  let m=t.match(/(20\d\d)[年\-\/_.]?\s*(1[0-2]|0?[1-9])(?!\d)/); if(m) return m[1]+'-'+String(m[2]).padStart(2,'0');
  return null;
}
window.SuiteAccept=async function(item){
  if(item.kind==='suuchi-backup'){
    let d;try{d=JSON.parse(item.text)}catch(_){return 'ファイルを読めませんでした'}
    if(!d.months||!d.days) return '数値マネージャーのバックアップではありません';
    if(!confirm('今のデータをバックアップの内容で置き換えます。よろしいですか？')) return '取り込みをやめました';
    S=Object.assign(defaultState(),d); S.settings=Object.assign(defaultState().settings,d.settings||{}); S.settings.passHash=''; save(); cur=latestSalesYM()||TODAY_YM; render(); return '復元しました';
  }
  if(item.kind==='pos-items'){
    goView('prod'); const sb=document.querySelector('#v-prod [data-ps="cnt"]')||document.querySelector('[data-ps="cnt"]'); if(sb) sb.click();
    const ta=document.getElementById('cntT'), mm=document.getElementById('cntM'), ym=suiteYM(item.name,item.text);
    if(ta) ta.value=item.text; if(mm&&ym) mm.value=ym;
    const msg=document.getElementById('cntMsg'); if(msg){msg.className='msg';msg.textContent=(ym?'':'対象の月を選んでから、')+'「取り込む」を押してください（'+item.name+'）';}
    return ym? ymLabel(ym)+'の出数としてセットしました。月を確認して「取り込む」を押してください' : '対象の月を選んで「取り込む」を押してください';
  }
  if(item.kind==='suuchi-table'){
    goView('imp'); const rows=splitRows(item.text); const k=(rows.length&&detectKind(rows))||'sales';
    IMP.kind=k; IMP.texts[k]=item.text; IMP.result=null; renderImp(); readPaste();
    return KNAME[k]+'として読み込みました。内容を確認して取り込んでください';
  }
  return '対応していないファイルです';
};
window.SuiteGo=function(v){try{goView(v)}catch(_){}};
window.SuiteReady=true;
"""
s = must(s, "\nboot();\n", "\n" + hook + "boot();\n")
open('./suite/apps/suuchi/index.html', 'w', encoding='utf-8').write(s)

# ---------------- 勤怠チェッカー ----------------
s = open('../jikan-kanri/kinmu-check/index.html', encoding='utf-8').read()
s = common(s)
start = s.index("if('serviceWorker' in navigator && location.protocol.startsWith('http')){")
end = s.index('}', s.index("controllerchange"))
end = s.index('\n}', end) + 2
s = s[:start] + s[end:]
# 28時間の対象：自分で決めていない人は、シフトマネージャーの名簿（留学生の28時間チェック）に合わせる
s = must(s, 'function isTarget(name){ return target[String(name||"").replace(/[\\s\\u3000]/g,"")]!==false; }',
         r'''function isTarget(name){ const k=String(name||"").replace(/[\s　]/g,"");
  if(window.SUITE){ if(k in target) return target[k]!==false; const r=suiteRoster(); if(k in r) return r[k]; return true; }
  return target[k]!==false; }
let _sr=null,_srT=0;
function suiteRoster(){ if(_sr&&Date.now()-_srT<4000) return _sr; const m={};
  try{ const st=(JSON.parse(SuiteLS.getItem("shiftapp-local-v1")||"{}").store)||{};
    for(const p in st){ if(/^stores\/[^/]+\/staff\/[^/]+$/.test(p)){ const v=st[p]; if(v&&v.name&&v.active!==false) m[String(v.name).replace(/[\s　]/g,"")]=!!v.limit28; } } }catch(_){}
  _sr=m; _srT=Date.now(); return m; }''')
s = must(s, 'if(cb.checked) delete target[cb.dataset.k]; else target[cb.dataset.k]=false;',
         'if(cb.checked){ if(window.SUITE) target[cb.dataset.k]=true; else delete target[cb.dataset.k]; } else target[cb.dataset.k]=false;')
hook = r"""
/* ===== 統合版：投げ込まれたファイルの受け取り ===== */
window.SuiteAccept=async function(item){
  if(item.kind==='kinmu-csv'){ await handleFiles([item.file]); return '勤怠CSVを読み込みました'; }
  if(item.kind==='kinmu-backup'){
    try{ const d=JSON.parse(item.text);
      if(d.yukyu){ Object.assign(yukyu,d.yukyu); try{ SuiteLS.setItem(YKEY,JSON.stringify(yukyu)); }catch(_){} }
      if(d.manual){ Object.assign(manual,d.manual); saveManual(); }
      if(d.target){ Object.assign(target,d.target); saveTarget(); }
      if(d.checked){ Object.assign(checked,d.checked); saveChecked(); }
      render(); return '控え（有給・手修正・対象者）を取り込みました'; }catch(_){ return '控えファイルを読み込めませんでした'; }
  }
  return '対応していないファイルです';
};
window.SuiteReady=true;
"""
idx = s.rindex('</script>')
s = s[:idx] + hook + s[idx:]
open('./suite/apps/kinmu/index.html', 'w', encoding='utf-8').write(s)
print('patched')
