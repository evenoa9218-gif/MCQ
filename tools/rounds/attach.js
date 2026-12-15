// 새로 세운 기출 문항의 지문을 OX 책 모듈 지문과 맞대, 글이 같고 정오도 같은 것만 그 책 해설을 가져온다 → exp/<영역>/book.json
// node tools/rounds/attach.js   (oxDerive 는 exam.html 에서 떼어 낸 사본을 쓴다: OXLIB=경로)
const fs = require('fs'), path = require('path'), N = require(process.env.OXLIB || '/home/user/_w/oxlib2.js');
const ROOT = path.join(__dirname, '..', '..'), D = f => JSON.parse(fs.readFileSync(path.join(ROOT, 'data', f + '.json'), 'utf8'));
const BOOKS = { '민사': [['민법총칙', '정연석 3000제'], ['물권법', '정연석 3000제'], ['채권총론', '정연석 3000제'], ['채권각론', '정연석 3000제'], ['민사소송법', '정연석 3000제'], ['상법전체OX', ''], ['상법', '상법 OX']],
  '형사': [['형법총론', '김기용 COMPACT OX'], ['형법각론', '김기용 COMPACT OX'], ['형사소송법', '김기용 COMPACT OX']],
  '공법': [['헌법', '헌법 OX 책'], ['행정법총론', '행정법 OX 책'], ['행정법각론', '행정법 OX 책']] };
const norm = s => String(s).replace(/^.*§/s, '').replace(/[★☆]/g, '').replace(/[\s.,·ㆍ･‘’“”'"「」｢｣()（）\[\]]/g, '');
const grams = s => { const g = new Set(); for (let i = 0; i + 4 <= s.length; i++) g.add(s.slice(i, i + 4)); return g; };
const stat = {};
for (const area of Object.keys(BOOKS)) {
  const exact = new Map(), inv = new Map(), pool = [];
  for (const [f, name] of BOOKS[area]) for (const r of D(f)) { if (typeof r[2] !== 'boolean' || !r[3]) continue; const n = norm(r[1]); if (n.length < 12) continue;
    const o = { n, a: r[2], e: String(r[3]), name, g: null }; pool.push(o); if (!exact.has(n)) exact.set(n, o);
    for (let i = 0; i + 8 <= n.length; i += 8) { const k = n.slice(i, i + 8); (inv.get(k) || inv.set(k, []).get(k)).push(o); } }
  const out = {}; let q = 0, st = 0, hit = 0, flip = 0;
  for (const r of D('rounds/' + area)) { if (!r[10]) continue; q++;
    const d = N.oxDerive({ q: String(r[1]), a: String(r[2]), e: '', ch: r[5] }); if (!d.items.length || d.pred) continue;
    const lines = [];
    for (const it of d.items) { st++; const n = norm(it.t); let m = exact.get(n);
      if (!m && n.length >= 16) { const c = new Map(); for (let i = 0; i + 8 <= n.length; i++) for (const o of inv.get(n.slice(i, i + 8)) || []) c.set(o, (c.get(o) || 0) + 1);
        const g = grams(n); let best = 0; for (const [o, k] of c) { if (k < 2) continue; o.g = o.g || grams(o.n); let x = 0; for (const t of g) if (o.g.has(t)) x++; const j = x / (g.size + o.g.size - x); if (j > best) { best = j; m = o; } }
        if (best < 0.9) m = null; }
      if (!m) { lines.push(null); continue; }
      if (m.a !== it.a) { flip++; lines.push(null); continue; }
      hit++; const body = m.e.split('\n').filter(l => !/^▸ 출처/.test(l)).map(l => l.replace(/^▸\s*/, '')).join(' ').trim();
      lines.push(`▸ ${it.lb} (${it.a ? 'O' : 'X'}) ${m.name && !/\[AI해설\]|〔보완〕/.test(body) ? `〔${m.name}〕 ` : ''}${body}`); }
    if (lines.some(Boolean)) out[r[0]] = d.items.map((it, i) => lines[i] || `▸ ${it.lb} (${it.a ? 'O' : 'X'})`).join('\n'); }
  fs.mkdirSync(path.join(__dirname, 'exp', area), { recursive: true }); fs.writeFileSync(path.join(__dirname, 'exp', area, 'book.json'), JSON.stringify(out, null, 0));
  stat[area] = { 새문항: q, 지문: st, 책해설붙음: hit, 정오다름_안붙임: flip, 문항: Object.keys(out).length };
}
console.log(JSON.stringify(stat));
