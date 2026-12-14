#!/usr/bin/env python3
"""개정 확인 표(data/lawrev.json)를 법제처 국가법령정보 조회로 만든다 — 2026-12-14

build.py(legalize-kr 사본 기준)와 무엇이 다른가
  · 조문과 개정 내역을 법제처 MCP 서버(https://www.law.go.kr/lawmcp)에서 바로 받는다.
    legalize-kr 사본은 [전문개정]·[본조신설] 꼬리표가 없고 헌법재판소법처럼 옛 판에 멈춘 파일이 있었다.
  · 「출제 뒤 바뀌었는가」를 꼬리표가 아니라 **법제처의 두 시점 대조**(compare_law_versions: 출제 달 말일 시행본 ↔ 현행)로 확정한다.
    날짜 표시·띄어쓰기만 다른 것은 법제처가 개정으로 세지 않는다.
  · 내용은 그대로이고 **번호만 옮겨진 항**(법제처 답의 번호만_바뀐_곳, 예: 상법 제368조 제3항→제2항)도 바뀐 것으로 친다 — 해설이 든 번호가 지금 조문에서는 다른 번호다.
    호·목 번호만 옮겨진 것은 그 항을 든 인용과 조만 든 인용에 표시한다(항 없는 조의 호는 조만 든 인용에만).
  · 표의 날짜는 공포일이 아니라 **시행일**이다(meta.dk = '시행').

순서
  1) 문항 해설에서 「법 이름 + 제N조」 인용과 출제 시점을 모은다(build.py 의 규칙 그대로).
  2) 법마다 가장 이른 출제 시점부터 지금까지 시행된 개정 목록을 받고, 개정 하나하나가 건드린 조문을 받는다 → 후보.
  3) 후보 (법, 조, 출제 달 말일)마다 그 조만 두 시점 대조해 확정하고, 현행 조문 전문을 거기서 얻는다.
  확인 불가(법제처 조회 실패)로 끝난 것은 표에 넣지 않고 끝에 따로 적는다 — 추측으로 채우지 않는다.

쓰는 법 (law.go.kr 에 닿는 곳에서 — 클라우드 작업 환경에서는 막혀 있다)
  python tools/lawrev/build_lawgo.py --cache D      # 받은 답을 D 에 간직(다시 돌리면 이어서 한다)
  python tools/lawrev/build_lawgo.py --cache D --dry # data/lawrev.json 을 쓰지 않고 통계만
"""
import json, re, os, sys, glob, time, hashlib, datetime, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import LAWS, WHOLE, DATA, round_key, exam_end, exam_label, cites, same_title, norm

MCP = 'https://www.law.go.kr/lawmcp'
PAUSE = 0.4            # 법제처 서버를 몰아 두드리지 않는다
_id = [0]; _net = [0]

class Unsure(Exception): pass      # 조회 실패 — 없다는 뜻이 아니다

def rpc(method, params=None, notify=False):
    _id[0] += 1
    body = {'jsonrpc': '2.0', 'method': method}
    if params is not None: body['params'] = params
    if not notify: body['id'] = _id[0]
    req = urllib.request.Request(MCP, data=json.dumps(body, ensure_ascii=False).encode('utf-8'), method='POST', headers={
        'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'MCP-Protocol-Version': '2025-06-18',
        'User-Agent': 'law-study-app-build/1.0'})
    with urllib.request.urlopen(req, timeout=90) as r:
        raw = r.read().decode('utf-8')
        if notify: return None
        if 'text/event-stream' in (r.headers.get('Content-Type') or ''):
            for blk in re.split(r'\r?\n\r?\n', raw):
                data = '\n'.join(l[5:].lstrip(' ') for l in blk.splitlines() if l.startswith('data:'))
                if data:
                    m = json.loads(data)
                    if m.get('id') == _id[0]: return m
            raise Unsure('답을 읽지 못함')
        return json.loads(raw)

_ready = [False]
def call(tool, args, cache):
    """→ (ok, data). 받은 답은 cache 에 간직한다(실패는 간직하지 않는다)."""
    key = hashlib.sha1((tool + json.dumps(args, ensure_ascii=False, sort_keys=True)).encode('utf-8')).hexdigest()
    p = os.path.join(cache, key + '.json')
    if os.path.exists(p): return tuple(json.load(open(p, encoding='utf-8')))
    last = None
    for attempt in range(3):
        try:
            if not _ready[0]:
                rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'law-study-app-build', 'version': '1.0'}})
                try: rpc('notifications/initialized', notify=True)
                except Exception: pass
                _ready[0] = True
            time.sleep(PAUSE); _net[0] += 1
            m = rpc('tools/call', {'name': tool, 'arguments': args})
            if m.get('error'): raise Unsure(str(m['error'].get('message')))
            res = m.get('result') or {}
            text = '\n'.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
            if res.get('isError'): out = (False, text)
            else:
                try: out = (True, json.loads(text))
                except ValueError: out = (True, text)
            # '확인 불가'(법제처 API 쪽 오류)는 간직하지 않는다 — 다시 돌리면 다시 묻는다.
            if not (out[0] and isinstance(out[1], dict) and out[1].get('결과') == '확인 불가'):
                json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
            return out
        except Exception as e:
            last = e; _ready[0] = False; time.sleep(2 + 3 * attempt)
    raise Unsure('%s %s: %s' % (tool, args, last))

def ymd(s):
    s = re.sub(r'\D', '', str(s or ''))
    return '%s-%s-%s' % (s[:4], s[4:6], s[6:8]) if len(s) == 8 else ''
def art_key(label):
    m = re.match(r'\s*제(\d+)조(?:의(\d+))?', str(label or ''))
    return (m.group(1) + ('의' + m.group(2) if m.group(2) else '')) if m else None
def para_of(pos):
    m = re.match(r'\s*제(\d+)항', str(pos or ''))
    return int(m.group(1)) if m else None
def changed(diff):
    """대비 블록 → [(조, 항|None, 구분)] — 줄여서 이름만 온 조(생략)도 넣는다."""
    out = []
    for a in (diff or {}).get('변경조문') or []:
        k = art_key(a.get('조문'))
        if not k: continue
        parts = a.get('바뀐_부분') or []
        if not parts: out.append((k, None, a.get('구분') or '개정'))
        for p in parts: out.append((k, para_of(p.get('위치')), p.get('구분') or a.get('구분') or '개정'))
        # 번호만 옮겨진 곳('제3항→제2항', '제5항제1호→제6항제1호', '제6호→제7호') — 옛 번호의 항으로 적는다. 항 없이 호만 온 것은 0(조만 든 인용에만 걸린다).
        for s in a.get('번호만_바뀐_곳') or []:
            m = re.match(r'\s*제(\d+)항', str(s).split('→')[0])
            out.append((k, int(m.group(1)) if m else 0, '번호'))
    def walk(o):
        if isinstance(o, str):
            k = art_key(o)
            if k: out.append((k, None, '개정'))
        elif isinstance(o, list):
            for x in o: walk(x)
        elif isinstance(o, dict):
            if art_key(o.get('조문')): out.append((art_key(o.get('조문')), None, o.get('구분') or '개정'))
            else:
                for x in o.values(): walk(x)
    walk((diff or {}).get('생략'))
    return out

def main():
    cache = sys.argv[sys.argv.index('--cache') + 1] if '--cache' in sys.argv else None
    if not cache:
        import tempfile; cache = tempfile.mkdtemp(prefix='lawgo_')
    os.makedirs(cache, exist_ok=True)
    dry = '--dry' in sys.argv
    today = datetime.date.today().isoformat()

    # 1) 인용과 출제 시점
    files = {}
    for f in sorted(glob.glob(os.path.join(DATA, '*.json'))):
        n = os.path.basename(f)[:-5]
        if n.startswith('br_') or n in ('lawrev',) or '회차' in n or n.endswith('.exam'): continue
        d = json.load(open(f, encoding='utf-8'))
        if isinstance(d, list) and d and isinstance(d[0], list): files[n] = d
    parents = {n[:-2]: {str(r[0]): r for r in rows} for n, rows in files.items() if n.endswith('5지')}
    want = []                  # (파일, 문항 id, 회차 열쇠, 말일, [(법, 조, 항, 제목)])
    for n, rows in files.items():
        for r in rows:
            key = round_key(r)
            if not key and '.' in str(r[0]) and n in parents:
                p = parents[n].get(str(r[0]).split('.')[0])
                if p and norm(p[1]) == norm(r[1]): key = round_key(p)
            end = exam_end(key) if key else None
            if not end: continue
            cs = [c for c in sorted(cites(str(r[3])), key=lambda c: (c[0], c[1], c[2] or 0, c[3] or '')) if not (c[0] in WHOLE and end < WHOLE[c[0]])]
            if cs: want.append((n, str(r[0]), key, end, cs))
    first = {}
    for _, _, _, end, cs in want:
        for c in cs: first[c[0]] = min(first.get(c[0], end), end)
    print('인용이 있는 문항', len(want), '· 법', len(first))

    # 2) 법마다 개정 목록 → 개정마다 건드린 조문
    am, meta, unsure, born = {}, {}, [], {}      # born[법] = 제정 시행일(출제 시점 범위 안에서 제정된 법)      # am[법][조] = [(시행일, 항, 구분)]
    for law in LAWS:
        if law not in first: continue
        try:
            ok, d = call('compare_law_versions', {'law_name': law, 'from_date': first[law]}, cache)
            # 전체 대조(대비)가 '확인 불가'여도 이 호출에서 쓰는 것은 현행 시행본과 개정 목록뿐이다 — 그 둘이 왔으면 쓴다.
            if not ok or not isinstance(d, dict) or d.get('결과') is None or not isinstance(d.get('사이에_시행된_개정'), list) \
               or not (d.get('끝_시점') or {}).get('시행본'): raise Unsure(str(d)[:120])
            if d.get('법령명') and d['법령명'] != law: raise Unsure('다른 법령이 조회됨: ' + str(d.get('법령명')))
            ev = (d.get('끝_시점') or {}).get('시행본') or {}
            meta[law] = {'공포일자': ymd(ev.get('공포일자')), '시행일자': ymd(ev.get('시행일자')), '공포번호': str(ev.get('공포번호') or '')}
            revs = sorted({x.get('시행일자') for x in d.get('사이에_시행된_개정') or [] if x.get('시행일자')})
            tab = am.setdefault(law, {})
            for rv in revs:
                ok2, d2 = call('compare_law_versions', {'law_name': law, 'date': rv}, cache)
                if not ok2 or not isinstance(d2, dict): raise Unsure('%s %s: %s' % (law, rv, str(d2)[:100]))
                if not isinstance(d2.get('대비'), dict):
                    # 법제처가 신구조문대비표를 주지 않거나(결과 '대비 없음') 그 개정 대조가 '확인 불가'인 때 — 답의 안내대로 직전 시행본과 그 시행본을 두 시점으로 대조한다.
                    prev = ymd((d2.get('직전_시행본') or {}).get('시행일자'))
                    if not prev and (d2.get('대상') or {}).get('제개정구분') == '제정':
                        born[law] = ymd(rv); continue          # 제정 — 그 전 시행본이 없으니 바뀐 조도 없다
                    if not prev: raise Unsure('%s %s: 대비 없음(직전 시행본을 알 수 없음)' % (law, rv))
                    ok2, d2 = call('compare_law_versions', {'law_name': law, 'from_date': prev, 'to_date': ymd(rv)}, cache)
                    if not ok2 or not isinstance(d2, dict) or not isinstance(d2.get('대비'), dict): raise Unsure('%s %s: %s' % (law, rv, str(d2)[:100]))
                for k, para, kind in changed(d2.get('대비')): tab.setdefault(k, []).append((ymd(rv), para, kind))
            print('%-10s 개정 %3d건 · 바뀐 조 %4d · 현행 시행 %s' % (law, len(revs), len(tab), meta[law]['시행일자']))
        except Unsure as e:
            unsure.append(('법 전체', law, str(e))); am.pop(law, None); print('!! 확인 불가', law, e)

    # 3) 후보를 조 단위 두 시점 대조로 확정
    confirm = {}                # (법, 조, 말일) → None | {'paras': {항…}|None, 't', 'x'}
    def check(law, art, end):
        k = (law, art, end)
        if k in confirm: return confirm[k]
        confirm[k] = None
        try:
            # 출제 뒤에 제정된 법은 출제 달 말일에 시행본이 없다('시작일에 시행 전') — 제정 시행본부터 견준다.
            ok, d = call('compare_law_versions', {'law_name': law, 'no': art, 'from_date': max(end, born.get(law, end))}, cache)
            if not ok or not isinstance(d, dict): raise Unsure(str(d)[:120])
            if d.get('결과') != '비교함':
                if d.get('결과') == '확인 불가': raise Unsure('확인 불가')
                return None                                     # 조 없음·같은 버전 등 — 바뀐 것으로 치지 않는다
            if not isinstance(d.get('대비'), dict): raise Unsure('대비 없음: ' + str(d.get('대비_없음_사유') or d.get('대비'))[:80])
            ch = [c for c in changed(d.get('대비')) if c[0] == art]
            if not ch: return None
            full = ((d.get('조문_전문') or {}).get('끝_시점') or '').strip()
            if not full: return None                            # 지금은 없는 조 — 보여 줄 현행 조문이 없다(build.py 와 같게 뺀다)
            head, _, rest = full.partition('\n')
            hm = re.match(r'^(제\d+조(?:의\d+)?)\s*(?:\((.*?)\))?\s*(.*)$', head, re.S)
            t = (hm.group(1) + (' (' + hm.group(2) + ')' if hm.group(2) else '')) if hm else head
            x = ((hm.group(3).strip() + '\n') if hm and hm.group(3).strip() else '') + rest
            paras = None if any(p is None for _, p, _ in ch) else {p for _, p, _ in ch}
            confirm[k] = {'paras': paras, 't': t, 'x': x.strip()}
        except Unsure as e:
            unsure.append(('조문', '%s 제%s조 (%s)' % (law, art, end), str(e)))
        return confirm[k]

    mods, used, stat, skipped = {}, {}, {}, []
    for n, qid, key, end, cs in want:
        hits = []
        for law, art, para, title in cs:
            if law not in am: continue
            ds = sorted({d for d, p, k in am[law].get(art, []) if d > end and (para is None or p is None or p == para)})
            if not ds or any(h[0] == law + '|' + art for h in hits): continue
            c = check(law, art, end)
            if not c: continue
            if para is not None and c['paras'] is not None and para not in c['paras']: continue      # 든 항은 그대로다
            if not same_title(title, c['t']): skipped.append((n, qid, law, art, title, c['t'])); continue
            hits.append([law + '|' + art] + ds); used[law + '|' + art] = {'t': c['t'], 'x': c['x']}
        if hits:
            mods.setdefault(n, {})[qid] = [exam_label(key)] + hits
            stat[n] = stat.get(n, 0) + 1
    res = {'meta': {'made': today, 'src': '법제처 국가법령정보(law.go.kr) 조회', 'dk': '시행',
                    'laws': {k: meta[k] for k in LAWS if k in meta and any(u.startswith(k + '|') for u in used)}},
           'arts': {k: used[k] for k in sorted(used)}, 'mods': mods}
    out = os.path.join(DATA, 'lawrev.json')
    if not dry: json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('제목이 달라 뺀 인용', len(skipped)); [print('  ', x) for x in skipped[:12]]
    print('확인 불가로 뺀 것', len(unsure)); [print('  ', x) for x in unsure[:30]]
    print('문항', stat, '· 문항 합계', sum(stat.values()), '· 조문', len(used), '· 법제처 호출', _net[0], '' if dry else '· 크기 %d' % os.path.getsize(out))

if __name__ == '__main__':
    main()
