// 雲端同步衝突判斷的單元測試（不開瀏覽器、不連網路）。
// 用 Node vm 載入 js/cloud.js，換上假的 localStorage、假的 Supabase（記憶體裡的 saves 表）、假的 Store／U.modal。
// 所有 fetch 都由下面的 fakeFetch 回應，任何其他網址都會直接丟錯——不可能碰到真實 Supabase。
// 用法：node tools/cloud-sync-qa/check.cjs [要測的 cloud.js 路徑] [結果 json 路徑]
//   例：先測舊版  git show d7d5500:js/cloud.js > old.js ; node tools/cloud-sync-qa/check.cjs old.js
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.resolve(__dirname, '../..');
const SRC = path.resolve(process.argv[2] || path.join(ROOT, 'js/cloud.js'));
const OUT = process.argv[3] || path.join(ROOT, 'docs/cloud-sync/qa.json');
const code = fs.readFileSync(SRC, 'utf8');
const report = { at: new Date().toISOString(), src: path.relative(ROOT, SRC) || SRC, checks: [], issues: [] };
const ok = (name, cond, extra) => { report.checks.push({ name, pass: !!cond, ...(extra !== undefined ? { extra } : {}) }); if (!cond) report.issues.push(name); console.log((cond ? 'PASS ' : 'FAIL ') + name + (cond || extra === undefined ? '' : '  ' + JSON.stringify(extra))); };

const accNeed = lv => Math.round(120 * Math.pow(lv, 1.35));
/* 做一份假存檔：nq 題、每題作答 per 次、accLv／accXp、完成 les 課 */
function save({ nq, per = 1, lv = 1, xp = 0, les = 0, tag = '' }) {
  const qs = {}; for (let i = 0; i < nq; i++) qs['q' + i] = { a: per, c: per, w: 0, last: 1, t: 1 };
  const L = {}; for (let i = 0; i < les; i++) L['p:l' + i] = { i: 0, done: 1, best: 3 };
  return { v: 1, project: 't', profile: { accLv: lv, accXp: xp, gems: 0, stats: { answered: nq * per, correct: nq * per }, tag }, qs, wrong: {}, settings: {}, favorites: { folders: [], items: {} }, run: null, pomo: null, learn: { les: L }, peglin: null };
}
const T = s => Date.parse(s);

/* 建一台假裝置。cloudRow：雲端現有那一列（null＝沒有）；local：本機存檔；meta：本機 SKEY('cloud') 內容 */
function device({ cloudRow, local, meta, answer, baks, quota }) {
  const ls = new Map();
  const PFX = 'qg_t_';
  const SKEY = k => PFX + k;
  ls.set(SKEY('cloud'), JSON.stringify(Object.assign({ sess: { at: 'tok', rt: 'r', exp: 4e9, uid: 'u1', email: 'qa@example.com' } }, meta)));
  if (baks) ls.set(SKEY('cloud-bak'), JSON.stringify(baks));
  const st = { local: JSON.parse(JSON.stringify(local)), reloaded: 0, modals: [], toasts: [] };
  const db = { row: cloudRow ? JSON.parse(JSON.stringify(cloudRow)) : null, writes: [] };
  const localStorage = { getItem: k => ls.has(k) ? ls.get(k) : null, setItem: (k, v) => { if (quota && k === SKEY('cloud-bak') && String(v).length > quota) throw new Error('QuotaExceededError'); ls.set(k, String(v)); }, removeItem: k => ls.delete(k) };
  async function fakeFetch(url, opt = {}) {
    const u = new URL(url), m = opt.method || 'GET';
    if (u.origin !== 'https://fake-project.supabase.co') throw new Error('測試不允許連到 ' + u.origin);
    const res = (code, body) => ({ ok: code < 400, status: code, text: async () => JSON.stringify(body) });
    if (!u.pathname.startsWith('/rest/v1/saves')) return res(200, {});
    if (m === 'GET') return res(200, db.row ? [db.row] : []);
    const body = JSON.parse(opt.body || '{}');
    if (m === 'POST') { if (db.row) return res(409, { message: 'dup' }); db.row = body; db.writes.push(body); return res(201, [body]); }
    if (m === 'PATCH') {
      const want = u.searchParams.get('rev'); if (!db.row || (want && 'eq.' + db.row.rev !== want)) return res(200, []);
      Object.assign(db.row, body); db.writes.push(body); return res(200, [db.row]);
    }
    return res(400, {});
  }
  const U = {
    esc: s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])),
    toast: m => st.toasts.push(m),
    modal: o => { st.modals.push(o); const i = typeof answer === 'function' ? answer(o) : answer; setTimeout(() => o.buttons[i].onClick(), 0); return { body: {} }; },
    confirm: async () => true,
  };
  const Store = {
    get qs() { return st.local.qs; }, accNeed,
    exportAll: () => JSON.stringify(Object.assign({}, st.local, { at: new Date().toISOString() })),
    importAll: txt => { st.local = JSON.parse(txt); },
  };
  const LEARN_UI = { exportData: () => st.local.learn };
  const window = { QB: { meta: { id: 't' } }, CLOUD_CFG: { url: 'https://fake-project.supabase.co', key: 'k'.repeat(40) }, Store };
  const ctx = {
    window, QB: window.QB, SKEY, localStorage, fetch: fakeFetch, U, Store, LEARN_UI, console, JSON, Math, Date, Object, Array, String, Number, Promise, URL, encodeURIComponent, isNaN, parseInt,
    navigator: { userAgent: 'Windows' }, location: { reload: () => { st.reloaded++; } },
    document: { getElementById: () => null, addEventListener: () => {}, hidden: false, body: { contains: () => false } },
    setInterval: () => 0, setTimeout, atob: s => Buffer.from(s, 'base64').toString('binary'),
  };
  window.localStorage = localStorage;
  vm.createContext(ctx);
  vm.runInContext(code + '\n;this.CLOUD = CLOUD;', ctx);
  const cloudQ = () => db.row ? Object.keys(db.row.data.qs || {}).length : 0;
  const localQ = () => Object.keys(st.local.qs || {}).length;
  const baksOf = () => JSON.parse(ls.get(SKEY('cloud-bak')) || '[]');
  return { st, db, CLOUD: ctx.CLOUD, cloudQ, localQ, baksOf, meta: () => JSON.parse(ls.get(SKEY('cloud'))) };
}
const modalText = o => (o.title || '') + ' ' + (o.body || '');

(async () => {
  const BIG = save({ nq: 1093, per: 2, lv: 22, xp: 300, les: 96, tag: '11/25' });   // 雲端 11/25 的大進度
  const OLD = save({ nq: 866, per: 2, lv: 18, xp: 100, les: 80, tag: '11/01' });    // Brave 本機 11/01 的舊進度
  const cloudBig = { user_id: 'u1', project: 't', rev: 5, device: 'Windows-abcd', updated_at: '2026-11-25T02:47:00Z', data: BIG };

  /* ---- 1. 重現 11/26：舊進度、但本機改動時間較新（兩邊都改過） ---- */
  {
    const d = device({ cloudRow: cloudBig, local: OLD, answer: 1, meta: { rev: 3, hash: 'last-pushed', seenHash: 'x', localAt: T('2026-11-26T07:45:00Z'), lastActive: T('2026-11-26T07:45:00Z') } });
    await d.CLOUD.sync('start');
    ok('11/26 情境：舊進度但時間較新，雲端 1093 題沒有被默默蓋掉', d.cloudQ() === 1093, { cloudQ: d.cloudQ(), writes: d.db.writes.length });
    ok('11/26 情境：有跳出詢問', d.st.modals.length === 1, { modals: d.st.modals.length });
    const t = d.st.modals[0] ? modalText(d.st.modals[0]) : '';
    ok('詢問畫面列出雙方等級、經驗、題數', /Lv 18/.test(t) && /Lv 22/.test(t) && /866/.test(t) && /1,093/.test(t) && /經驗/.test(t), t.slice(0, 200));
    ok('詢問的醒目建議按鈕是進度多的「用雲端的進度」', d.st.modals[0] && d.st.modals[0].buttons[1].cls === 'gold' && /雲端/.test(d.st.modals[0].buttons[1].label));
    ok('選用雲端後本機換成 1093 題並重新整理，這台舊進度進了備份', d.localQ() === 1093 && d.st.reloaded === 1 && d.baksOf().some(b => Object.keys(JSON.parse(b.data).qs).length === 866));
  }
  /* ---- 1b. 同情境，使用者明確選「用這台的進度」：照使用者決定上傳，雲端那份進備份 ---- */
  {
    const d = device({ cloudRow: cloudBig, local: OLD, answer: 0, meta: { rev: 3, hash: 'last-pushed', seenHash: 'x', localAt: T('2026-11-26T07:45:00Z') } });
    await d.CLOUD.sync('start');
    ok('使用者明確選這台：才上傳舊進度，且雲端大進度先備份', d.st.modals.length === 1 && d.cloudQ() === 866 && d.baksOf().some(b => Object.keys(JSON.parse(b.data).qs).length === 1093));
  }
  /* ---- 2. 正常：本機進度多且較新（兩邊都改過）→ 不詢問，直接上傳 ---- */
  {
    const MORE = save({ nq: 1100, per: 2, lv: 22, xp: 500, les: 97 });
    const d = device({ cloudRow: cloudBig, local: MORE, answer: 1, meta: { rev: 3, hash: 'h', seenHash: 'x', localAt: T('2026-11-26T07:45:00Z') } });
    await d.CLOUD.sync('tick');
    ok('正常：本機進度多且較新 → 不跳詢問、直接上傳', d.st.modals.length === 0 && d.cloudQ() === 1100 && d.db.row.rev === 6, { modals: d.st.modals.length, cloudQ: d.cloudQ() });
  }
  /* ---- 3. 正常：雲端進度多且較新、本機也有小改動但較舊 → 不詢問，載入雲端 ---- */
  {
    // 註：sync 會用 touch() 把本機改動時間更新成「現在」，所以雲端時間要設在現在之後才算雲端較新
    const d = device({ cloudRow: Object.assign({}, cloudBig, { updated_at: new Date(Date.now() + 600000).toISOString() }), local: OLD, answer: 0, meta: { rev: 3, hash: 'h', seenHash: 'x', localAt: T('2026-11-26T00:00:00Z') } });
    await d.CLOUD.sync('tick');
    ok('正常：雲端進度多且較新 → 不跳詢問、載入雲端', d.st.modals.length === 0 && d.localQ() === 1093 && d.cloudQ() === 1093 && d.st.reloaded === 1, { modals: d.st.modals.length, localQ: d.localQ(), reloaded: d.st.reloaded });
  }
  /* ---- 4. 自動載入（本機沒改動，開遊戲）：雲端進度比本機少 → 詢問，不默默載入（12/03 Chrome 情境） ---- */
  {
    const cloudOld = Object.assign({}, cloudBig, { rev: 7, data: OLD, updated_at: '2026-11-26T07:45:00Z' });
    // 讓本機「沒改動」：先在雲端 rev 與本機相同時同步一次（上傳後 M.hash＝本機雜湊），再讓別台用舊進度覆蓋雲端
    const d2 = device({ cloudRow: Object.assign({}, cloudBig, { rev: 5 }), local: BIG, answer: 0, meta: { rev: 5, hash: 'none', seenHash: 'x', localAt: 1 } });
    await d2.CLOUD.sync('tick');                         // rev 相同且有改動 → 上傳，M.hash＝本機雜湊、rev 6
    d2.db.row = Object.assign({}, cloudOld, { rev: 9 }); // 之後別台用舊進度覆蓋雲端
    d2.st.modals.length = 0; d2.st.reloaded = 0;
    await d2.CLOUD.sync('start');
    ok('自動載入：雲端進度比本機少 → 跳詢問、本機 1093 題沒被換掉', d2.st.modals.length === 1 && d2.localQ() === 1093 && d2.st.reloaded === 0, { modals: d2.st.modals.length, localQ: d2.localQ(), reloaded: d2.st.reloaded });
    ok('自動載入詢問選保留這台 → 上傳回雲端、雲端舊份進備份', d2.cloudQ() === 1093 && d2.baksOf().some(b => Object.keys(JSON.parse(b.data).qs).length === 866));
    // 正常：別台進度更多 → 直接載入不詢問
    const d3 = device({ cloudRow: Object.assign({}, cloudBig, { rev: 5, data: OLD }), local: OLD, answer: 0, meta: { rev: 5, hash: 'none', seenHash: 'x', localAt: 1 } });
    await d3.CLOUD.sync('tick');
    d3.db.row = Object.assign({}, cloudBig, { rev: 9 }); d3.st.modals.length = 0;
    await d3.CLOUD.sync('start');
    ok('自動載入正常：雲端進度多 → 不詢問、直接載入', d3.st.modals.length === 0 && d3.localQ() === 1093 && d3.st.reloaded === 1);
  }
  /* ---- 5. 兩邊進度相同、都改過 → 看時間，不詢問 ---- */
  {
    const A = save({ nq: 500, lv: 10, les: 5, tag: 'A' }), B = save({ nq: 500, lv: 10, les: 5, tag: 'B' });
    const d = device({ cloudRow: Object.assign({}, cloudBig, { data: B, updated_at: '2026-11-20T00:00:00Z' }), local: A, answer: 1, meta: { rev: 3, hash: 'h', seenHash: 'x', localAt: T('2026-11-21T00:00:00Z') } });
    await d.CLOUD.sync('tick');
    ok('進度相同：較晚修改的這台為準、不詢問', d.st.modals.length === 0 && d.db.row.data.profile.tag === 'A');
  }
  /* ---- 6. 各有多有少（這台題數多、雲端完成課多）→ 詢問 ---- */
  {
    const A = save({ nq: 600, lv: 10, les: 5 }), B = save({ nq: 500, lv: 10, les: 9 });
    const d = device({ cloudRow: Object.assign({}, cloudBig, { data: B, updated_at: '2026-11-20T00:00:00Z' }), local: A, answer: 0, meta: { rev: 3, hash: 'h', seenHash: 'x', localAt: T('2026-11-21T00:00:00Z') } });
    await d.CLOUD.sync('tick');
    ok('各有多有少：跳詢問', d.st.modals.length === 1);
  }
  /* ---- 7. 新裝置第一次登入 ---- */
  {
    const EMPTY = save({ nq: 0 });
    const d = device({ cloudRow: cloudBig, local: EMPTY, answer: 0, meta: { rev: null, hash: null } });
    await d.CLOUD.sync('manual');
    ok('新裝置（本機空白）第一次登入：直接載入雲端、不詢問', d.st.modals.length === 0 && d.localQ() === 1093 && d.st.reloaded === 1);
    const d2 = device({ cloudRow: Object.assign({}, cloudBig, { data: EMPTY }), local: OLD, answer: 1, meta: { rev: null, hash: null } });
    await d2.CLOUD.sync('manual');
    ok('雲端是空存檔、本機有進度：保留本機上傳、不詢問', d2.st.modals.length === 0 && d2.cloudQ() === 866);
    const d3 = device({ cloudRow: cloudBig, local: OLD, answer: 1, meta: { rev: null, hash: null } });
    await d3.CLOUD.sync('manual');
    ok('兩邊都有進度：詢問並列出雙方題數，建議進度多的雲端', d3.st.modals.length === 1 && /1,093/.test(modalText(d3.st.modals[0])) && d3.st.modals[0].buttons[1].cls === 'gold' && d3.localQ() === 1093);
    const d4 = device({ cloudRow: null, local: OLD, answer: 0, meta: { rev: null, hash: null } });
    await d4.CLOUD.sync('manual');
    ok('雲端還沒有存檔：直接建立', d4.st.modals.length === 0 && d4.cloudQ() === 866 && d4.db.row.rev === 1);
  }
  /* ---- 8. 衝突備份：最多 10 份、進度最多的那份固定保留、重複還原不擠掉 ---- */
  {
    const d = device({ cloudRow: null, local: OLD, answer: 0, meta: { rev: null } });
    const B = d.CLOUD._t && d.CLOUD._t.backup;
    if (!B) ok('衝突備份 API 存在', false);
    else {
      B('雲端', BIG, '2026-11-25T02:47:00Z');                           // 最有價值的那份最早進來
      for (let i = 0; i < 14; i++) B('還原前的進度', save({ nq: 800 + i, lv: 15 }));
      const L = d.baksOf();
      ok('備份最多 10 份', L.length === 10, L.length);
      ok('進度最多（1093 題）的備份即使最舊也固定保留', L.some(b => Object.keys(JSON.parse(b.data).qs).length === 1093));
      const before = d.baksOf().length;
      for (let i = 0; i < 5; i++) B('還原前的進度', OLD);                 // 來回還原同一份
      const L2 = d.baksOf();
      ok('內容相同的備份不重複存（來回還原不會洗掉其他備份）', L2.filter(b => Object.keys(JSON.parse(b.data).qs).length === 866).length === 1 && L2.length === before, L2.length);
      ok('還原多次後 1093 題那份仍在', L2.some(b => Object.keys(JSON.parse(b.data).qs).length === 1093));
    }
  }
  /* ---- 9. 舊版備份（沒有 p／h 欄位、3 份）可以讀 ---- */
  {
    const old = [OLD, BIG, OLD].map((x, i) => ({ from: '雲端', at: '2026-11-0' + (i + 1) + 'T00:00:00Z', saved: 'x', data: JSON.stringify(Object.assign({}, x, { n: i })) }));
    const d = device({ cloudRow: null, local: OLD, answer: 0, meta: { rev: null }, baks: old });
    const B = d.CLOUD._t && d.CLOUD._t.backup;
    if (B) { for (let i = 0; i < 12; i++) B('還原前的進度', save({ nq: 10 + i })); }
    ok('舊格式備份可讀，其中進度最多的一份被固定保留', !!B && d.baksOf().length === 10 && d.baksOf().some(b => Object.keys(JSON.parse(b.data).qs).length === 1093));
  }

  /* ---- 10. 儲存空間不足：剛要備份的那份不會被丟掉；連一份都存不下時暫停同步、不蓋掉 ---- */
  {
    const one = JSON.stringify(BIG).length;
    // 空間只夠放 1 份大備份＋一點：已有一份大進度備份，再備份另一份 → 兩份都不能丟（剛加入的＝要被蓋掉的那份；最大的＝最有價值），
    // 所以回報失敗、原本的大備份留著；呼叫端（mustBackup）會暫停同步，不會在沒備份的情況下蓋掉進度
    const d = device({ cloudRow: null, local: OLD, answer: 0, meta: { rev: null }, quota: Math.round(one * 1.3) });
    const B = d.CLOUD._t && d.CLOUD._t.backup;
    const r0 = B && B('雲端', BIG), r = B && B('這台裝置', OLD);
    const L = d.baksOf();
    ok('空間不足時不丟剛加入的備份、也不丟進度最多的備份，而是回報失敗', r0 === true && r === false && L.length === 1 && Object.keys(JSON.parse(L[0].data).qs).length === 1093, { r0, r, L: L.map(b => Object.keys(JSON.parse(b.data).qs).length) });
    // 完全存不下：11/26 情境選了「用雲端」→ 不應套用（這台進度沒備份就不蓋掉）
    const d2 = device({ cloudRow: cloudBig, local: OLD, answer: 1, quota: 10, meta: { rev: 3, hash: 'h', seenHash: 'x', localAt: 1 } });
    await d2.CLOUD.sync('start');
    ok('連一份備份都存不下：暫停同步，兩邊都沒被蓋掉，並提示', d2.localQ() === 866 && d2.cloudQ() === 1093 && d2.st.reloaded === 0 && d2.st.toasts.some(t => /儲存空間不足/.test(t)), { localQ: d2.localQ(), cloudQ: d2.cloudQ(), toasts: d2.st.toasts });
  }

  report.pass = report.checks.filter(c => c.pass).length; report.total = report.checks.length;
  console.log(`\n${report.pass}/${report.total}`);
  fs.mkdirSync(path.dirname(OUT), { recursive: true }); fs.writeFileSync(OUT, JSON.stringify(report, null, 1));
  process.exit(report.issues.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
