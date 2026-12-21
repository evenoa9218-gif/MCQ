#!/usr/bin/env python3
"""기출 전 회차 자료 — 원본 문제지(raw/) + 공식 정답(raw/keys_*.json)으로 회차마다 전 문항을 세운다.
같은 회차·문번이 책 모듈(유니온·기출 원본·26년 모의)에 있으면 그 문항(글·정답·해설)을 그대로 쓰고,
없으면 원본 문제지 글과 공식 정답으로 세운다(해설은 비워 둠 — tools/rounds/exp/ 의 AI 해설이 있으면 붙임).
  python3 tools/rounds/build.py     → data/rounds/{민사,형사,공법}.json · data/rounds/index.json · tools/rounds/report.txt
행: [id, 문제(제문§보기), 정답, 해설, 과목, 선지, 기록 모듈, 원 파일, 회차, 문번, 새 문항이면 1]
민사의 가족법 문항(family.json)은 과목을 「가족법」으로 두고, 단원을 붙여 data/가족법5지.json 도 만든다."""
import json, re, os, glob, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = os.path.dirname(os.path.abspath(__file__))
A = {'민사': dict(full=70, files=[('민법총칙5지','민법총칙5지','민법총칙'),('물권법5지','물권법5지','물권법'),('채권총론5지','채권총론5지','채권총론'),('채권각론5지','채권각론5지','채권각론'),('민사소송법5지','민사소송법5지','민사소송법'),('상법전체5지','상법전체','상법'),('민사모의26','민사모의26',None)],
                band={'민법총칙':'민법','물권법':'민법','채권총론':'민법','채권각론':'민법','민법':'민법','민사소송법':'민사소송법','상법':'상법'}, mod='기출민사', word='민사법'),
     '형사': dict(full=40, files=[('형법총론5지','형법총론5지','형법총론'),('형법각론5지','형법각론5지','형법각론'),('형사소송법5지','형사소송법5지','형사소송법'),('형사모의26','형사모의26',None)],
                band={'형법총론':'형법','형법각론':'형법','형법':'형법','형사소송법':'형사소송법'}, mod='기출형사', word='형사법'),
     '공법': dict(full=40, files=[('헌법5지','헌법5지','헌법'),('행정법총론5지','행정법총론5지','행정법총론'),('행정법각론5지','행정법각론5지','행정법각론'),('공법모의26','공법모의26',None)],
                band={'헌법':'헌법','행정법총론':'행정법','행정법각론':'행정법','행정법':'행정법'}, mod='기출공법', word='공법')}
def round_of(row):
    i = str(row[0]); m = re.match(r'^원*(변\d+|모\d+-\d)-(\d+)$', i) or re.match(r'^.(모26-\d)-(\d+)$', i)
    if m: return m[1], int(m[2])
    tag = str(row[6] if len(row) > 6 else ''); src = str(row[3] or '').split('\n')[0]; n = re.search(r'문\s*(\d+)', src); k = None
    t = re.match(r'^(\d\d)변시$', tag)
    if t: k = '변%02d' % (int(t[1]) - 11)
    t = re.match(r'^(\d\d)\.(06|08|10)모$', tag)
    if t: k = '모' + t[1] + '-' + {'06': '1', '08': '2', '10': '3'}[t[2]]
    return (k, int(n[1])) if k and n else None
def label(k):
    m = re.match(r'^변(\d+)$', k)
    if m: return f'{2011 + int(m[1])}년 제{int(m[1])}회 변호사시험'
    m = re.match(r'^모(\d\d)-(\d)$', k); return f"20{m[1]}년 {['6','8','10'][int(m[2])-1]}월 법전협 모의"
def tail(s): return re.sub(r'\s*(?:공법 1책형 쪽\s*)?이하부터는 여백입니다\.?\s*$', '', s) if isinstance(s, str) else s  # 시험지 끝 표지가 마지막 선지에 붙은 것
def clean(s): return tail(re.sub(r'\s*<그림>\s*$', '', str(s).replace('', '·')).strip())
report = []; index = {}
os.makedirs(os.path.join(ROOT, 'data', 'rounds'), exist_ok=True)
for area, C in A.items():
    have = {}
    for f, mod, sub in C['files']:
        for row in json.load(open(os.path.join(ROOT, 'data', f + '.json'))):
            if not isinstance(row[5], list) or len(row[5]) < 2 or row[2] is None: continue
            r = round_of(row)
            if not r or r in have: continue
            s = sub or (str(row[6]) if len(row) > 6 and str(row[6]) in C['band'] else None) or (str(row[4]) if str(row[4]) in C['band'] else None)
            have[r] = (row, mod, f, s)
    keys = json.load(open(os.path.join(HERE, 'raw', f'keys_{area}.json')))
    exp = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'exp', area, '*.json'))): exp.update(json.load(open(p)))
    rounds = sorted({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HERE, 'raw', area, '*.json'))} | {k for k, _ in have})
    out = []; index[area] = {}
    for rk in rounds:
        p = os.path.join(HERE, 'raw', area, rk + '.json'); raw = {q['no']: q for q in json.load(open(p))} if os.path.exists(p) else {}
        nos = sorted(set(raw) | {n for k, n in have if k == rk}); nos = [n for n in nos if 1 <= n <= C['full']]
        known = {n: C['band'].get(have[(rk, n)][3]) for n in nos if (rk, n) in have and have[(rk, n)][3]}
        def band(n):
            if area == '민사' and n <= 35: return '민법'  # 민사법 문1~35는 변시·모의 모두 민법(끝의 가족법이 이웃 상법 문항에 끌려가던 것)
            if known:
                k = min(known, key=lambda x: (abs(x - n), x))
                if area != '민사' or rk not in ('모15-1', '모15-2', '모15-3', '모19-3', '모20-2'): return known[k]  # 이 회차들은 책에 상법 문항만 있어 이웃을 따르면 민소가 상법으로 잡힘 — 번호대로
            return {'민사': '민법' if n <= 35 else ('민사소송법' if n <= (53 if rk in ('모15-1', '모15-2') else 52) else '상법'), '형사': '형법' if n <= (18 if rk in ('모15-1', '모15-2', '모15-3', '모19-3', '모20-2') else 20) else '형사소송법', '공법': '헌법' if n <= 20 else '행정법'}[area]
        st = collections.Counter(); miss = []
        for n in nos:
            if (rk, n) in have:
                row, mod, f, s = have[(rk, n)]
                out.append([row[0], row[1], row[2], row[3], s or band(n), [[c[0], tail(c[1])] + list(c[2:]) for c in row[5]], mod, f, rk, n]); st['책'] += 1; continue
            q = raw[n]; a = (keys.get(rk) or {}).get(str(n))
            if a is None: miss.append(n); continue
            ch = [[c[0], clean(c[1])] for c in q['choices']]
            if len(ch) < 2: miss.append(n); continue
            box = '\n'.join((f'{b[0]}. {clean(b[1])}' if b[0] else clean(b[1])) for b in q.get('box') or [])
            i = f'{rk}-{n:02d}'
            e = f"▸ 출처: {label(rk)} {C['word']} 선택형 문{n}" + ('\n' + exp[i] if i in exp else '\n▸ 해설 준비 중 — 원본 문제지와 공식 정답으로 세운 문항입니다. 정답은 공식 정답 그대로이고, 해설은 차례로 붙이고 있습니다.')
            out.append([i, clean(q['stem']) + ('§' + box if box else ''), a, e, band(n), ch, C['mod'], '', rk, n, 1]); st['새' if i not in exp else '새+해설'] += 1
        tot = sum(st.values()); index[area][rk] = [tot, st['새'] + st['새+해설'], st['새']]
        report.append(f"{area} {rk}: {tot}/{C['full']}문 (책 {st['책']} · 새로 {st['새']+st['새+해설']}, 그 가운데 해설 없음 {st['새']})" + (f" · 정답표 없음/못 넣음 {miss[:8]}{'…' if len(miss)>8 else ''} {len(miss)}문" if miss else ''))
    if area == '민사':  # 가족법 — 책 모듈이 없어 「민법」으로 잡히던 가족법 문항을 과목 「가족법」으로(tools/rounds/family.json: id → 단원)
        fam = json.load(open(os.path.join(HERE, 'family.json')))
        for r in out:
            if r[0] in fam: r[4] = '가족법'
        TOP = ['가족법총설', '약혼·혼인·이혼', '부모와자녀', '친권·후견·부양', '상속', '유언·유류분']
        def tag(rk):
            m = re.match(r'^변(\d+)$', rk)
            if m: return f'{int(m[1]) + 11}변시'
            m = re.match(r'^모(\d\d)-(\d)$', rk); return f"{m[1]}.{['06', '08', '10'][int(m[2]) - 1]}모"
        f5 = [[r[0], r[1], r[2], r[3], fam[r[0]], r[5], tag(r[8])] for r in out if r[0] in fam]
        f5.sort(key=lambda r: (TOP.index(r[4]), r[6][-2:] == '변시', r[6]))
        json.dump(f5, open(os.path.join(ROOT, 'data', '가족법5지.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
        miss = sorted(set(fam) - {r[0] for r in out})
        report.append(f'== 가족법5지: {len(f5)}문항' + (f' · family.json 에 있으나 회차 자료에 없는 id {miss}' if miss else ''))
    json.dump(out, open(os.path.join(ROOT, 'data', 'rounds', area + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    report.append(f'== {area}: {len(out)}문항, 새 문항 {sum(1 for r in out if len(r) > 10)}')
json.dump(index, open(os.path.join(ROOT, 'data', 'rounds', 'index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
open(os.path.join(HERE, 'report.txt'), 'w').write('\n'.join(report) + '\n'); print('\n'.join(r for r in report if r.startswith('==') or '정답표' in r))
