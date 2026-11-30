/* 네 앱 주고받기 — 선택형 쪽. 세 화면(index · criminal · public-law)이 같이 쓴다.
 *
 * 네 앱(암기장·선택형·사례형·기록형)과 허브가 같은 주소 아래라 localStorage 를 같이 본다.
 *   lawmj_inbox_v1   → 암기장.  틀린 문항이 「암기장의 이 줄」이라고 보낸다. 암기장이 열릴 때 그 줄을 「모름(?)」으로 찍는다.
 *   lawmj_order_v1   ← 암기장·허브.  「이 문항들을 시간 재고 풀겠다」는 주문. 읽고 지운다.
 *                       { to:'mcq', mod:'형법총론5지', ids:[…], label }            암기장 단원의 기출 5지
 *                       { to:'mcq', page:'criminal.html', pick:20, seed, set, label }  허브의 주간 실전 세트
 *   lawmj_scores_v1  → 허브 점수판.  주문으로 푼 묶음의 결과.
 *
 * 문항이 암기장의 어느 줄인지는 data/br_<모듈>.json 이 안다(Core_Notes/tools/build_bridge.js 가 만든다).
 * 표의 값은 "과목번호|단원|블록id". 블록 id 가 비어 있으면 줄은 못 찾았고 단원만 아는 문항이다 —
 * 그때는 { s, u, q:문항 } 으로 보내고, 암기장은 그 단원 제목에 「선택형 오답 N」을 띄운다.
 * 표에 아예 없는 문항은 돌아갈 곳이 없다 — 그때는 아무것도 하지 않는다.
 */
(function () {
  var INBOX = 'lawmj_inbox_v1', ORDER = 'lawmj_order_v1', SCORES = 'lawmj_scores_v1';
  var idx = null, maps = {};
  function get(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }
  function set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function json(url, d) { return fetch(url).then(function (r) { return r.ok ? r.json() : d; }).catch(function () { return d; }); }
  function loadIdx() { return idx || (idx = json('data/br_index.json', { subs: [], mods: [] })); }
  function loadMap(mod) {
    return loadIdx().then(function (ix) {
      if (ix.mods.indexOf(mod) < 0) return null;
      return maps[mod] || (maps[mod] = json('data/br_' + encodeURIComponent(mod) + '.json', null));
    });
  }
  var letters = function (t) { return (String(t || '').match(/[ㄱ-ㅎ]/g) || []); };

  // 5지 — 어느 선지·보기를 잘못 알았나. 고른 선지와 정답 선지가 그것이다.
  // 보기(ㄱㄴㄷ) 조합 문제면 두 조합에서 서로 다른 보기가 잘못 안 보기다.
  function pick5(v, q, choice) {
    var labs = [], ch = q.choices || [], ans = String(q.answer || '');
    var text = function (l) { for (var i = 0; i < ch.length; i++) if (ch[i][0] === l) return ch[i][1]; return ''; };
    var boxed = Object.keys(v).some(function (k) { return /[ㄱ-ㅎ]/.test(k); });
    if (boxed) {
      var mine = choice ? letters(text(choice)) : [], right = letters(text(ans.charAt(0)));
      labs = mine.filter(function (x) { return right.indexOf(x) < 0; }).concat(right.filter(function (x) { return mine.indexOf(x) < 0; }));
    } else {
      if (choice) labs.push(choice);
      ans.split('').forEach(function (a) { if (labs.indexOf(a) < 0) labs.push(a); });
    }
    var refs = [];
    labs.forEach(function (l) { if (v[l]) refs = refs.concat(v[l].split(';')); });
    if (!refs.length) Object.keys(v).forEach(function (l) { refs = refs.concat(v[l].split(';')); });   // 잘못 안 선지에 줄이 없으면 그 문항의 줄
    return refs.filter(function (r, i) { return refs.indexOf(r) === i; }).slice(0, 3);
  }

  function push(rows) {
    if (!rows.length) return;
    var a = get(INBOX, []);
    // 줄(b)은 같은 줄을 두 번 안 넣는다. 단원만 아는 오답(b 없음)은 같은 문항·같은 단원이면 한 번.
    rows.forEach(function (x) {
      if (!a.some(function (y) { return x.b ? y.b === x.b : (!y.b && y.q === x.q && y.u === x.u); })) a.push(x);
    });
    set(INBOX, a.slice(-400));
  }

  window.Bridge = {
    // 오답 하나. mod = 그 문항이 든 모듈(5지는 「…5지」), q = 문항, choice = 고른 선지(시간 초과면 null)
    miss: function (mod, q, choice) {
      if (!q) return;
      var id = String(q.srcId || q.id);
      if (q.srcMod) mod = q.srcMod;                         // 회차별 모아풀기 — 원래 모듈로
      loadMap(mod).then(function (m) {
        var v = m && m[id];
        if (!v) return;
        var refs = typeof v === 'string' ? v.split(';') : pick5(v, q, choice);
        return loadIdx().then(function (ix) {
          push(refs.map(function (r) {
            var p = r.split('|');
            // 블록 id 자리가 비었으면 「줄은 못 찾았고 단원만 안다」 — 암기장이 그 단원 제목에 오답 수를 띄운다.
            var row = { s: ix.subs[+p[0]], u: p[1], f: '선택형', t: Date.now() };
            if (p[2]) row.b = p[2]; else row.q = mod.replace(/5지$/, '') + '|' + id;
            return row;
          }).filter(function (x) { return x.s && x.u && (x.b || x.q); }));
        });
      });
    },
    // 기다리는 주문(없으면 null). 30분 넘은 것은 버린다 — 눌러 놓고 잊은 주문이 다음 날 튀어나오지 않게.
    order: function () {
      var o = get(ORDER, null);
      if (!o || o.to !== 'mcq') return null;
      if (!o.at || Date.now() - o.at > 30 * 60 * 1000) { try { localStorage.removeItem(ORDER); } catch (e) {} return null; }
      return o;
    },
    clearOrder: function () { try { localStorage.removeItem(ORDER); } catch (e) {} },
    // 묶음 결과 → 허브 점수판
    score: function (rec) { var a = get(SCORES, []); a.push(Object.assign({ t: Date.now() }, rec)); set(SCORES, a.slice(-300)); },
    // 씨앗이 같으면 같은 문항이 나온다(주간 세트는 그 주 동안 같은 20문)
    sample: function (pool, n, seed) {
      var h = 2166136261, s = String(seed || '');
      for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
      var rnd = function () { h += 0x6D2B79F5; var t = h; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
      var a = pool.slice();
      for (var j = a.length - 1; j > 0; j--) { var k = Math.floor(rnd() * (j + 1)); var x = a[j]; a[j] = a[k]; a[k] = x; }
      return a.slice(0, n);
    }
  };
})();
