#!/usr/bin/env python3
"""개정 확인 표(data/lawrev.json) 만들기 — 2026-12-13

무엇을 하나
  문항 해설이 「법 이름 + 제N조」로 **이름을 밝혀** 든 조문 가운데, 그 문항이 출제된 뒤에 개정·신설·삭제된 것을 찾아
  data/lawrev.json 에 적는다. 앱은 채점 뒤 해설 위에 〔개정 확인〕 줄을 띄우고 현행 조문을 보여 준다.

확인된 것만 적는다(추측 금지)
  · 조문 원문과 개정 날짜는 legalize-kr(법제처 국가법령정보 공개 자료를 옮긴 저장소)의 현행 법률 파일에서 읽는다.
    그 파일의 <개정 2014.12.30>·<신설 …>·「삭제 <…>」 꼬리표만 쓴다. 꼬리표가 없으면 개정되지 않은 것으로 치지 않고 **아무 표시도 하지 않는다**.
    (이 자료에는 [전문개정]·[본조신설] 대괄호 꼬리표가 실려 있지 않다 — 그런 개정은 여기서 잡히지 않는다.)
  · 법 이름이 바로 앞에 적힌 조문만 센다. 「제548조」처럼 이름 없이 적힌 것, 「같은 법」「동법」, 「구 민법」「개정 전」 따위는 세지 않는다.
  · 출제 시점은 회차에서 읽는다(변NN = 2011+NN년 1월, 모YY-K = 20YY년 6·8·10월). 그달 말일 뒤의 개정만 센다.
    회차를 모르는 문항(책 지문)은 건드리지 않는다.
  · 항이 적힌 인용(제N조 제K항)은 그 항(과 조문 전체)에 붙은 꼬리표만 본다.
  · 해설이 「제N조(제목)」으로 제목까지 적었는데 지금 조문의 제목과 다르면 번호가 옮겨진 것일 수 있어 뺀다(오탈자 정도의 차이는 같은 것으로 본다).
  · 전부개정으로 조 번호가 바뀐 법(WHOLE)은 그 시행 뒤에 출제된 문항만 본다.
  · 표시는 「출제 뒤 조문이 바뀌었다」는 사실까지다. 정답이 달라졌는지는 말하지 않는다.

쓰는 법
  python3 tools/lawrev/build.py            # 법령을 새로 받아 data/lawrev.json 을 다시 쓴다
  python3 tools/lawrev/build.py --cache D  # 받은 법령 파일을 D 에 두고 다시 쓴다(있으면 안 받는다)
"""
import json, re, os, sys, glob, datetime, urllib.request, urllib.parse, calendar

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'data')
RAW = 'https://raw.githubusercontent.com/legalize-kr/legalize-kr/main/kr/'
# 해설에 이름째로 자주 나오는 법률(헌법은 1987년 뒤 개정이 없어 뺀다). 이름은 법제처 표기 그대로, 띄어쓰기만 없앤 것이 폴더 이름이다.
LAWS = ['민법', '상법', '형법', '형사소송법', '민사소송법', '민사집행법', '어음법', '수표법', '헌법재판소법', '행정소송법', '행정심판법',
        '행정기본법', '행정절차법', '행정대집행법', '행정조사기본법', '질서위반행위규제법', '국가배상법', '지방자치법', '국회법', '법원조직법',
        '공직선거법', '국가공무원법', '지방공무원법', '정부조직법', '감사원법', '국가재정법', '도로교통법', '주택임대차보호법', '부동산등기법',
        '소년법', '통신비밀보호법', '국적법', '정당법']
ALIAS = {'형소법': '형사소송법', '민소법': '민사소송법'}   # 달리 읽힐 수 없는 줄임말만
# 전부개정으로 조 번호가 통째로 바뀐 법 — 그 시행 전에 출제된 문항의 해설은 옛 번호를 든 것일 수 있어 맞대지 않는다.
WHOLE = {'지방자치법': '2022-01-13', '정부조직법': '2013-03-23'}

def fetch(name, cache):
    p = os.path.join(cache, name + '.md')
    if not os.path.exists(p):
        url = RAW + urllib.parse.quote(name.replace(' ', '')) + '/' + urllib.parse.quote('법률.md')
        with urllib.request.urlopen(url, timeout=90) as r: body = r.read()
        open(p, 'wb').write(body)
    return open(p, encoding='utf-8').read()

DATE = r'(\d{4})\.\s?(\d{1,2})\.\s?(\d{1,2})\.?'
def dates(s):
    return ['%04d-%02d-%02d' % (int(y), int(m), int(d)) for y, m, d in re.findall(DATE, s)]

def parse(md):
    """→ (meta, {조: {'t':제목, 'x':본문, 'am':[(날짜, 항|None, 종류)]}})"""
    meta = {}
    m = re.match(r'---\n(.*?)\n---\n', md, re.S)
    if m:
        for k in ('공포일자', '시행일자', '공포번호'):
            mm = re.search(r'^%s:\s*[\'"]?([^\'"\n]+)' % k, m.group(1), re.M)
            if mm: meta[k] = mm.group(1).strip()
    body = md[m.end():] if m else md
    cut = re.search(r'^#+\s*부칙\s*$', body, re.M)
    if cut: body = body[:cut.start()]
    arts, cur, para = {}, None, None
    for line in body.split('\n'):
        h = re.match(r'^#{1,6}\s*제(\d+)조(?:의(\d+))?\s*(?:\((.*?)\))?', line)
        if h:
            key = h.group(1) + ('의' + h.group(2) if h.group(2) else '')
            cur = arts[key] = {'t': '제%s조%s%s' % (h.group(1), '의' + h.group(2) if h.group(2) else '', ' (' + h.group(3) + ')' if h.group(3) else ''), 'x': [], 'am': []}
            para = None
            for tag in re.findall(r'<([^<>]*)>', line):
                for d in dates(tag): cur['am'].append((d, None, '신설' if '신설' in tag else '개정'))
            continue
        if re.match(r'^#{1,6}\s', line): cur = None; continue      # 편·장·절 제목
        if cur is None or not line.strip(): continue
        pm = re.match(r'^\*\*([①-⑳])\*\*', line)
        if pm: para = ord(pm.group(1)) - ord('①') + 1
        cur['x'].append(line.replace('**', ''))
        for tag in re.findall(r'<([^<>]*)>', line):
            kind = '신설' if '신설' in tag else '삭제' if re.search(r'삭제\s*<' + re.escape(tag) + '>', line) else '개정' if ('개정' in tag or re.fullmatch(r'\s*' + DATE + r'(\s*,\s*' + DATE + r')*\s*', tag)) else None
            if kind is None: continue
            for d in dates(tag): cur['am'].append((d, para, kind))
    for a in arts.values(): a['x'] = '\n'.join(a['x']).strip()
    return meta, arts

# ── 출제 시점 ──
def round_key(row):
    i = str(row[0]).split('.')[0]
    m = re.match(r'^원*(변\d+|모\d+-\d)-\d+$', i)
    if m: return m.group(1)
    tag = str(row[6]) if len(row) > 6 else ''
    t = re.match(r'^(\d\d)변시$', tag)
    if t: return '변%02d' % (int(t.group(1)) - 11)
    t = re.match(r'^(\d\d)\.(06|08|10)모$', tag)
    if t: return '모%s-%d' % (t.group(1), {'06': 1, '08': 2, '10': 3}[t.group(2)])
    return None
def exam_end(key):
    """그 회차가 치러진 달의 말일(이 날 뒤의 개정만 센다)"""
    m = re.match(r'^변(\d+)$', key)
    if m: y, mo = 2011 + int(m.group(1)), 1
    else:
        m = re.match(r'^모(\d\d)-(\d)$', key)
        if not m: return None
        y, mo = 2000 + int(m.group(1)), {1: 6, 2: 8, 3: 10}.get(int(m.group(2)))
        if not mo: return None
    return '%04d-%02d-%02d' % (y, mo, calendar.monthrange(y, mo)[1])
def exam_label(key):
    m = re.match(r'^변(\d+)$', key)
    if m: return '%d년 제%d회 변호사시험' % (2011 + int(m.group(1)), int(m.group(1)))
    m = re.match(r'^모(\d\d)-(\d)$', key)
    return '20%s년 %s월 법전협 모의' % (m.group(1), {1: 6, 2: 8, 3: 10}[int(m.group(2))])

# ── 인용 찾기 ── 법 이름이 바로 앞에 붙은 「제N조(의M)( 제K항)」만
NAMES = sorted(set(LAWS) | set(ALIAS), key=len, reverse=True)
CITE = re.compile(r'(?:[「｢]\s*)?(' + '|'.join(map(re.escape, NAMES)) + r')(?:\s*[」｣])?\s?제(\d+)조(?:의(\d+))?(?:\s?제(\d+)항)?')
OLD = re.compile(r'(구|舊|개정\s?전|종전|당시|옛)\s*(?:의\s*)?[「｢]?\s*$')
def cites(text):
    out = set()
    for m in CITE.finditer(text):
        s = m.start()
        if s > 0 and re.match(r'[가-힣]', text[s - 1]): continue       # 「○○민법」처럼 더 긴 이름의 꼬리
        if OLD.search(text[max(0, s - 8):s]): continue                   # 구 민법 · 개정 전 형법
        law = ALIAS.get(m.group(1), m.group(1))
        tm = re.match(r'\s?[\(（]([^\)）\n]{1,40})[\)）]', text[m.end():]) if not m.group(4) else None
        out.add((law, m.group(2) + ('의' + m.group(3) if m.group(3) else ''), int(m.group(4)) if m.group(4) else None, tm.group(1).strip() if tm else None))
    return out
def same_title(cited, art_title):
    if not cited: return True
    cur = (re.search(r'\((.*)\)$', art_title) or [None, ''])[1]
    n = lambda x: re.sub(r'[\s·ㆍ,]', '', x)
    if not re.search(r'[가-힣]', cited) or re.search(r'\d', cited): return True     # 괄호 안이 제목이 아니라 날짜·번호 따위
    a, b = n(cited), n(cur)
    if a == b or (len(a) >= 3 and (a in b or b in a)): return True
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.6      # 해설 쪽 오탈자(「소별시효」)는 같은 제목으로 본다

def norm(s): return re.sub(r'\s+', '', str(s).split('§')[0])

def main():
    cache = None
    if '--cache' in sys.argv: cache = sys.argv[sys.argv.index('--cache') + 1]
    if not cache:
        import tempfile; cache = tempfile.mkdtemp(prefix='lawrev_')
    os.makedirs(cache, exist_ok=True)
    law_meta, law_arts = {}, {}
    for name in LAWS:
        meta, arts = parse(fetch(name, cache))
        if not arts: sys.exit('조문을 못 읽음: ' + name)
        law_meta[name], law_arts[name] = meta, arts
        print('%-12s 조문 %4d · 꼬리표 %4d · 공포 %s' % (name, len(arts), sum(len(a['am']) for a in arts.values()), meta.get('공포일자')))

    files = {}
    for f in sorted(glob.glob(os.path.join(DATA, '*.json'))):
        n = os.path.basename(f)[:-5]
        if n.startswith('br_') or n in ('lawrev',) or '회차' in n or n.endswith('.exam'): continue
        d = json.load(open(f, encoding='utf-8'))
        if isinstance(d, list) and d and isinstance(d[0], list): files[n] = d
    # OX 지문의 회차 — 제 id 에 없으면 같은 과목 5지선다의 같은 번호 문항(발문이 같을 때만)에서 빌린다
    parents = {}
    for n, rows in files.items():
        if n.endswith('5지'): parents[n[:-2]] = {str(r[0]): r for r in rows}
    mods, used, stat, skipped = {}, set(), {}, []
    for n, rows in files.items():
        out = {}
        for r in rows:
            key = round_key(r)
            if not key and '.' in str(r[0]) and n in parents:
                p = parents[n].get(str(r[0]).split('.')[0])
                if p and norm(p[1]) == norm(r[1]): key = round_key(p)
            if not key: continue
            end = exam_end(key)
            if not end: continue
            hits = []
            for law, art, para, title in sorted(cites(str(r[3])), key=lambda c: (c[0], c[1], c[2] or 0, c[3] or '')):
                a = law_arts[law].get(art)
                if not a: continue
                if law in WHOLE and end < WHOLE[law]: continue
                if not same_title(title, a['t']): skipped.append((n, str(r[0]), law, art, title, a['t'])); continue
                ds = sorted({d for d, p, k in a['am'] if d > end and (para is None or p is None or p == para)})
                if ds and not any(h[0] == law + '|' + art for h in hits):
                    hits.append([law + '|' + art] + ds); used.add(law + '|' + art)
            if hits: out[str(r[0])] = [exam_label(key)] + hits
        if out: mods[n] = out
        stat[n] = len(out)
    arts = {k: {'t': law_arts[k.split('|')[0]][k.split('|')[1]]['t'], 'x': law_arts[k.split('|')[0]][k.split('|')[1]]['x']} for k in sorted(used)}
    res = {'meta': {'made': datetime.date.today().isoformat(), 'src': 'legalize-kr (법제처 국가법령정보 공개 자료)',
                    'laws': {k: law_meta[k] for k in LAWS if any(u.startswith(k + '|') for u in used)}},
           'arts': arts, 'mods': mods}
    json.dump(res, open(os.path.join(DATA, 'lawrev.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('제목이 달라 뺀 인용', len(skipped)); [print('  ', x) for x in skipped[:12]]
    print('문항', {k: v for k, v in stat.items() if v}, '· 조문', len(arts), '· 크기', os.path.getsize(os.path.join(DATA, 'lawrev.json')))

if __name__ == '__main__':
    main()
