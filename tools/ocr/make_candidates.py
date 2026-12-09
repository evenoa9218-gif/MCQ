import json,glob,re,collections
allt=[]
for f in glob.glob('data/*.json'):
    try: d=json.load(open(f))
    except: continue
    if isinstance(d,list):
        for q in d:
            if isinstance(q,list): allt.append(' '.join(x for x in q if isinstance(x,str)))
freq=collections.Counter(ch for t in allt for ch in t if '가'<=ch<='힣')
files=['data/상법5지.json','data/상법전체5지.json','data/상법전체OX.json','data/상법기말OX.json','data/상법.json']
pats={
 'latin_in_hangul':r'[가-힣][A-Za-z]{1,4}[가-힣]',
 'kana_latin1':r'[぀-ヿÀ-ÿ]',
 'odd_punct':r'[~^`|\\]|[，．、]|\.\.(?!\.)|[가-힣][\'"][가-힣]',
 'rare_hanja':r'[一-鿿]{2,}',
}
out={}
for f in files:
    d=json.load(open(f))
    for q in d:
        t=q[3]; hits=[]
        for w in re.findall(r'\S+',t):
            rs=[ch for ch in w if '가'<=ch<='힣' and freq[ch]<=3]
            if rs: hits.append(('rare',w))
        for k,p in pats.items():
            for m in re.finditer(p,t):
                s=t[max(0,m.start()-8):m.end()+8]
                if k=='rare_hanja' and re.fullmatch(r'[甲乙丙丁戊己庚]+',m.group(0)): continue
                hits.append((k,s))
        if hits:
            out.setdefault(q[0],{'files':set(),'hits':set()})
            out[q[0]]['files'].add(f.split('/')[1]); out[q[0]]['hits'].update(hits)
res=[{'id':k,'files':sorted(v['files']),'hits':[list(h) for h in sorted(v['hits'])]} for k,v in sorted(out.items())]
c=collections.Counter(h[0] for r in res for h in r['hits'])
print(len(res),'questions',c)
json.dump(res,open('/tmp/w/cand.json','w'),ensure_ascii=False,indent=1)
import random; random.seed(2)
for r in random.sample(res,8): print(r['id'],r['hits'][:4])
