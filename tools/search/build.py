#!/usr/bin/env python3
"""통합 검색(허브 /search.html)이 읽는 선택형 색인을 만든다.

    python3 tools/search/build.py        →  data/search/{민사,형사,공법}.json

문항 글(지문·선지)만 싣고 해설은 싣지 않는다 — 해설까지 실으면 60MB가 넘는다.
대신 해설에 나오는 조문·판례 번호를 꼬리표로 뽑아 둔다(「상법 제401조」·「2003다64688」로 찾기).
정답과 해설은 검색 화면이 그 문항을 펼칠 때 data/<모듈>.json 에서 받아 온다.

⚠ 문항 데이터를 고치거나 책을 더한 뒤에는 다시 돌릴 것(tools/lawrev/build.py 와 같이).
   OX 로 쪼갠 지문(id 가 「변01-36.ㄱ」 꼴)은 같은 과목 5지에 원문항이 있으면 싣지 않는다 — 5지 쪽에서 찾힌다.
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(DATA, 'search')

# (파일, 화면에 보일 이름, 조문 앞에 법 이름이 없을 때의 법)
AREAS = {
    '민사': [('민법총칙', '민법총칙', '민법'), ('물권법', '물권법', '민법'), ('채권총론', '채권총론', '민법'),
             ('채권각론', '채권각론', '민법'), ('가족법', '가족법', '민법'), ('민사소송법', '민사소송법', '민사소송법'),
             ('상법전체', '상법', '상법'), ('상법', '상법(옛 책)', '상법'), ('민사모의26', '민사 2026 모의', None)],
    '형사': [('형법총론', '형법총론', '형법'), ('형법각론', '형법각론', '형법'),
             ('형사소송법', '형사소송법', '형사소송법'), ('형사모의26', '형사 2026 모의', None)],
    '공법': [('헌법', '헌법', '헌법'), ('행정법총론', '행정법총론', None), ('행정법각론', '행정법각론', None),
             ('공법모의26', '공법 2026 모의', None)],
}
ALIAS = {'형소법': '형사소송법', '민소법': '민사소송법', '민집법': '민사집행법', '헌재법': '헌법재판소법',
         '행소법': '행정소송법', '행심법': '행정심판법', '국배법': '국가배상법', '주임법': '주택임대차보호법',
         '상임법': '상가건물 임대차보호법', '상가임대차법': '상가건물 임대차보호법'}
VAGUE = {'법', '법률', '동법', '같은법', '위법', '이법', '령', '규칙', '시행령', '시행규칙', '구법', '신법', '개정법', '현행법'}

CITE = re.compile(r'([가-힣]*(?:법|법률|령|규칙))?\s?제\s?(\d+)\s?조(?:\s?의\s?(\d+))?')
CASE = re.compile(r'(?<![0-9])((?:19|20)\d{2}|[4-9]\d)\s?(헌[가-힣]|[가-힣]{1,2})\s?(\d{1,6})(?![0-9])')
CASE_KIND = set('다 도 두 누 마 므 스 그 카 나 노 구 추 후 모 부 초 오 재 르 느 무 아 수 우 허'.split()) | \
    {'다카', '도합', '카합', '가합', '카기', '재다', '재두', '초기', '헌가', '헌나', '헌다', '헌라', '헌마', '헌바', '헌사', '헌아'}
DERIVED = re.compile(r'^(.*)\.[^.]+$')


def tokens(text, deflaw):
    out, last = [], deflaw
    for m in CITE.finditer(text):
        law = m.group(1)
        if law:
            law = ALIAS.get(law, law)
            if law in VAGUE or len(law) < 2:
                law = last
            else:
                last = law
        else:
            law = deflaw
        if not law:
            continue
        t = law.replace(' ', '') + '#' + m.group(2) + ('의' + m.group(3) if m.group(3) else '')
        if t not in out:
            out.append(t)
    for m in CASE.finditer(text):
        if m.group(2) not in CASE_KIND:
            continue
        t = m.group(1) + m.group(2) + m.group(3)
        if t not in out:
            out.append(t)
    return out


def load(name):
    p = os.path.join(DATA, name + '.json')
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    return d if isinstance(d, list) else None


def main():
    os.makedirs(OUT, exist_ok=True)
    made = datetime.date.today().isoformat()
    for area, mods in AREAS.items():
        files, rows = [], []
        for base, label, deflaw in mods:
            five = load(base + '5지') if not base.endswith('26') else load(base)
            ox = load(base + 'OX') or (load(base) if not base.endswith('26') else None)
            five_ids = set(r[0] for r in five) if five else set()
            if five:
                fname = (base if base.endswith('26') else base + '5지') + '.json'
                fi = len(files); files.append([fname, label + ' 5지', len(five)])
                for r in five:
                    exp = r[3] if len(r) > 3 and isinstance(r[3], str) else ''
                    ch = r[5] if len(r) > 5 and isinstance(r[5], list) else []
                    text = r[1] + ''.join('\n%s %s' % (c[0], c[1]) for c in ch if isinstance(c, list) and len(c) > 1)
                    rows.append([fi, r[0], text, ' '.join(tokens(text + '\n' + exp, deflaw))])
            if ox:
                fname = (base + 'OX.json') if load(base + 'OX') else base + '.json'
                keep = []
                for r in ox:
                    m = DERIVED.match(r[0])
                    if m and m.group(1) in five_ids:
                        continue
                    keep.append(r)
                if keep:
                    fi = len(files); files.append([fname, label + ' OX', len(keep)])
                    for r in keep:
                        exp = r[3] if len(r) > 3 and isinstance(r[3], str) else ''
                        rows.append([fi, r[0], r[1], ' '.join(tokens(r[1] + '\n' + exp, deflaw))])
        out = {'made': made, 'area': area, 'files': files, 'rows': rows}
        p = os.path.join(OUT, area + '.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        print(area, len(rows), '문항', os.path.getsize(p), 'bytes', [(x[1], x[2]) for x in files])


def offline_list():
    """「자료 미리 받기」(/prefs.js)가 읽는 파일 목록 — data/offline.json. [이름, 바이트, 영역]"""
    files = []
    for n in sorted(os.listdir(DATA)):
        if not n.endswith('.json') or n == 'offline.json':
            continue
        area = '공통' if n in ('lawrev.json', 'br_index.json') else \
            '형사' if re.search('형법|형사', n) else '공법' if re.search('헌법|행정법|공법', n) else '민사'
        files.append([n, os.path.getsize(os.path.join(DATA, n)), area])
    with open(os.path.join(DATA, 'offline.json'), 'w', encoding='utf-8') as f:
        json.dump({'made': datetime.date.today().isoformat(), 'files': files}, f, ensure_ascii=False, separators=(',', ':'))
    print('offline.json', len(files), '파일', {a: round(sum(x[1] for x in files if x[2] == a) / 1e6, 1) for a in ('민사', '형사', '공법', '공통')}, 'MB')


if __name__ == '__main__':
    offline_list()

    sys.exit(main())
