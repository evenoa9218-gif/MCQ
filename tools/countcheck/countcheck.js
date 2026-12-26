#!/usr/bin/env node
/* 문항 수 점검(countcheck) — 화면에 보이는 문항 수와 실제로 풀리는 문항이 어긋나지 않게 (2026-12-22)
 *
 * 계기: 사용자 의견 「3천제 구판 빼고에 919라고 나오는데 푸는 방식 OX 에는 1058로 나와요」.
 * 「푸는 방식」 단추·모듈 카드는 등록 수(count)를, 구판 카드는 구판을 뺀 자료 수를 보였다.
 * 같은 일이 다시 생기지 않게 자료(data/*.json)와 화면 코드를 함께 읽어 아래를 본다. 의존성 없이 node 만으로 돈다.
 *
 *  1. 모듈 등록 수(count)와 MC5_PAIRS 의 5지 문항 수 = data/<모듈>.json 문항 수
 *  2. 자료의 주제(topic)가 모두 그 모듈의 주제 목록에 있다 — 없으면 「전체」에는 세어지는데 「주제 선택」으로는 못 푼다
 *  3. 구판 목록(GUPAN_IDS)의 id 가 모두 자료에 있다 — 없으면 「구판 빼고」 수가 실제와 달라진다
 *  4. 화면 코드 규칙: 등록 수(mod.count·base.count·pair.count)를 화면에 그대로 찍지 않는다(liveCount 로 센다),
 *     오답·헷갈림 수(wCnt·mCnt·awCnt·amCnt·awTotal)는 기록 집합 크기(.size)가 아니라 지금 풀 수 있는 문항과 겹친 수로 센다.
 *
 * 쓰기: node tools/countcheck/countcheck.js        (어긋난 곳이 있으면 종료 코드 1)
 */
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..', '..');
const FILES = ['index.src.html', 'index.html', 'criminal.src.html', 'criminal.html', 'public-law.src.html', 'public-law.html'];
const errs = [];
const err = (f, m) => errs.push(`${f}: ${m}`);

// ── JS 식 하나를 잘라 낸다(문자열·주석·괄호 깊이를 따라 ; 또는 깊이 0의 줄바꿈까지)
function sliceExpr(s, i) {
  let d = 0, q = null, j = i;
  for (; j < s.length; j++) {
    const c = s[j], n = s[j + 1];
    if (q) { if (c === '\\') { j++; continue; } if (c === q) q = null; continue; }
    if (c === '"' || c === "'" || c === '`') { q = c; continue; }
    if (c === '/' && n === '/') { const e = s.indexOf('\n', j); j = e < 0 ? s.length : e - 1; continue; }
    if (c === '/' && n === '*') { j = s.indexOf('*/', j) + 1; continue; }
    if ('([{'.includes(c)) d++;
    else if (')]}'.includes(c)) { d--; if (d < 0) return s.slice(i, j); }
    else if (d === 0 && (c === ';' || c === '\n')) { if (c === '\n' && /[=,(\[{:?+\-*&|.]\s*$/.test(s.slice(i, j))) continue; return s.slice(i, j); }
  }
  return s.slice(i, j);
}
// ── 그 파일의 const 하나를 값으로(모르는 이름은 아무것도 하지 않는 빈 값으로 두고 다시 돈다)
function makeEval(src) {
  const cache = {};
  const stub = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : stub, apply: () => stub });
  function constVal(name, depth = 0) {
    if (name in cache) return cache[name];
    const m = new RegExp(`(?:^|\\n)\\s*(?:const|let|var)\\s+${name}\\s*=\\s*`).exec(src);
    if (!m || depth > 6) return (cache[name] = stub);
    cache[name] = stub;   // 되부름 막기
    return (cache[name] = evalExpr(sliceExpr(src, m.index + m[0].length), depth + 1));
  }
  function evalExpr(expr, depth = 0) {
    const names = [], vals = [];
    for (let k = 0; k < 40; k++) {
      try { return Function(...names, `"use strict"; return (${expr});`)(...vals); }
      catch (e) {
        const mm = e instanceof ReferenceError && /^(\S+) is not defined/.exec(e.message);
        if (!mm || names.includes(mm[1])) return stub;
        names.push(mm[1]); vals.push(constVal(mm[1], depth));
      }
    }
    return stub;
  }
  return { constVal, evalExpr };
}
const data = id => { const p = path.join(ROOT, 'data', id + '.json'); if (!fs.existsSync(p)) return null; const d = JSON.parse(fs.readFileSync(p, 'utf8')); return Array.isArray(d) ? d : null; };
const topicKeys = t => Array.isArray(t) ? new Set(t.filter(x => x && typeof x.key === 'string').map(x => x.key)) : null;
const dataTopics = d => new Set(d.filter(r => Array.isArray(r) && r.length > 4 && r[4] != null).map(r => String(r[4])));

for (const f of FILES) {
  const fp = path.join(ROOT, f); if (!fs.existsSync(fp)) continue;
  const src = fs.readFileSync(fp, 'utf8');
  const E = makeEval(src);
  // 1·2. 모듈 등록
  const reg = E.constVal('MODULE_REGISTRY');
  if (!Array.isArray(reg)) { err(f, 'MODULE_REGISTRY 를 읽지 못함'); continue; }
  const byId = {};
  for (const m of reg) {
    if (!m || typeof m.id !== 'string') continue;
    byId[m.id] = m;
    const d = data(m.id); if (!d) continue;
    const desc = Object.getOwnPropertyDescriptor(m, 'count');
    if (desc && 'value' in desc && typeof desc.value === 'number' && desc.value !== d.length)
      err(f, `${m.id} 등록 수 count:${desc.value} ≠ 자료 ${d.length}문항 (data/${m.id}.json)`);
    const tdesc = Object.getOwnPropertyDescriptor(m, 'topics');
    const tk = tdesc && 'value' in tdesc ? topicKeys(tdesc.value) : null;
    if (tk && tk.size) {
      const miss = [...dataTopics(d)].filter(t => !tk.has(t));
      if (miss.length) err(f, `${m.id} 주제 목록에 없는 자료 주제 ${miss.length}개 (${miss.slice(0, 5).join(', ')}) — 「전체」에는 세어지는데 「주제 선택」으로는 못 푼다`);
    }
  }
  // 1·2. 5지 짝
  const pairs = E.constVal('MC5_PAIRS');
  if (Array.isArray(pairs)) for (const p of pairs) {
    const [base, n, , keys] = p, d = data(base + '5지');
    if (!d) { err(f, `data/${base}5지.json 없음`); continue; }
    if (n !== d.length) err(f, `${base}5지 MC5_PAIRS 문항 수 ${n} ≠ 자료 ${d.length}문항`);
    const par = byId[base]; const ptk = par ? topicKeys(par.topics) : null;
    let extra = E.constVal('MC5_EXTRA'); extra = extra && Array.isArray(extra[base]) ? extra[base] : [];
    const allow = ptk ? new Set([...ptk, ...topicKeys(extra)]) : null;
    const keySet = Array.isArray(keys) ? new Set(keys) : null;
    const miss = [...dataTopics(d)].filter(t => (allow && !allow.has(t)) || (keySet && !keySet.has(t)));
    if (allow && miss.length) err(f, `${base}5지 주제 목록에 없는 자료 주제 ${miss.length}개 (${miss.slice(0, 5).join(', ')})`);
  }
  // 3. 구판 목록
  const gup = E.constVal('GUPAN_IDS');
  if (gup && typeof gup === 'object' && !(typeof gup === 'function')) for (const [mid, set] of Object.entries(gup)) {
    if (!(set instanceof Set)) continue;
    const d = data(mid); if (!d) { err(f, `구판 목록의 모듈 ${mid} 자료 없음`); continue; }
    const ids = new Set(d.map(r => String(r[0])));
    const miss = [...set].filter(x => !ids.has(String(x)));
    if (miss.length) err(f, `${mid} 구판 목록 가운데 자료에 없는 id ${miss.length}개 (${miss.slice(0, 5).join(', ')})`);
  }
  // 4. 화면 코드 규칙
  const bad = [
    [/[{,]\s*(?:mod|base|pair|card)\.count\s*[},|]/g, '등록 수(.count)를 화면에 그대로 찍음 — liveCount(모듈, 구판빼고) 로 센다'],
    [/\[\s*"ox"\s*,\s*"OX"\s*,\s*base\.count\s*\]/g, '「푸는 방식」 OX 수에 등록 수(base.count)를 씀 — liveCount 로 센다'],
    [/const\s+(wCnt|mCnt|awCnt|amCnt)\s*=\s*r\s*=>\s*\(.*?\)\.size\s*;/g, '오답·헷갈림 수를 기록 집합 크기(.size)로 셈 — 지금 풀 수 있는 문항과 겹친 수로 센다'],
    [/const\s+(wmCnt|awTotal)\s*=\s*r\s*=>\s*\{[^}]*?(?:\{[^}]*\}[^}]*?)*?\.size\s*;/g, '오답·헷갈림을 합친 수(wmCnt·awTotal)를 기록 집합 크기(.size)로 셈 — 지금 풀 수 있는 문항과 겹친 수로 센다'],
    [/cfgMode\s*===\s*"rnd100"\s*\?\s*100\s*:/g, '무작위 100 의 문제 수를 100 으로 못박음 — 문항이 100보다 적으면 실제 수와 다르다'],
  ];
  for (const [re, msg] of bad) for (const m of src.matchAll(re)) err(f, `${src.slice(0, m.index).split('\n').length}행: ${msg}`);
}
if (errs.length) { console.log(`문항 수 어긋남 ${errs.length}곳:\n- ` + errs.join('\n- ')); process.exit(1); }
console.log('문항 수 점검 통과 — 등록 수·주제·구판 목록·화면 수 규칙');
