import json, random, re, collections, sys
D='/home/user/MCQ/data/'
five=json.load(open(D+'상법5지.json')); ox=json.load(open(D+'상법기말OX.json'))
GROUP={'회사의기관':'기관','기업재무':'재무','주식과주주':'주식','구조변경':'구조','회사설립':'설립','기타회사':'기타',
 '상행위통칙':'통칙','상행위각칙':'각칙','상호':'총칙','영업양도':'총칙','상인':'총칙2','상업사용인':'총칙2','상업등기':'총칙2',
 '어음수표행위':'어음1','어음수표상권리의발생':'어음2','어음수표상권리의이전':'어음3','어음수표상권리의소멸':'어음3','보험법':'보험'}
Q5={'기관':9,'재무':3,'주식':3,'구조':2,'설립':1,'기타':1,'통칙':2,'각칙':2,'총칙':1,'총칙2':1,'어음1':1,'어음2':1,'어음3':1,'보험':2}
QO={'기관':4,'재무':2,'주식':2,'구조':1,'설립':1,'통칙':1,'각칙':1,'총칙':1,'어음1':0,'어음2':1,'어음3':0,'보험':1,'기타':0,'총칙2':0}
assert sum(Q5.values())==30 and sum(QO.values())==15, (sum(Q5.values()),sum(QO.values()))
def ok5(r):
    if '출제 당시' in r[3]: return False
    ch=r[5]
    return isinstance(ch,list) and len(ch)==5 and r[2] in [c[0] for c in ch]
TRAIL=re.compile(r'\s*(다음|이에 관한|위 사안|위 사례|이와 관련|이에 대한|아래)[^?]*?(\?|옳은 것은|옳지 않은 것은)[^§]*$')
def ctx(q):
    stem,_,stmt=q.partition('§')
    s=TRAIL.sub('',stem).strip()
    return s,stmt
def okox(r):
    if '출제 당시' in r[3] or not isinstance(r[2],bool): return False
    s,st=ctx(r[1]); return len(st)>=12
def wt5(r):  # recent rounds a bit heavier
    t=r[4]; m=re.match(r'변(\d+)',t)
    if m: return 1+int(m.group(1))/15
    return 1.6
c5=[r for r in five if ok5(r)]; co=[r for r in ox if okox(r)]
print(len(c5),len(co))
rng=random.Random(20261209)
used5=set(); usedp=set(); sets=[]
def wpick(pool,k,wf,rng):
    pool=list(pool); out=[]
    for _ in range(min(k,len(pool))):
        ws=[wf(x) for x in pool]; x=rng.choices(pool,ws)[0]; out.append(x); pool.remove(x)
    return out
for si in range(3):
    S5=[]; rc=collections.Counter()
    for g,k in Q5.items():
        pool=[r for r in c5 if GROUP[r[6]]==g and r[0] not in used5]
        pick=wpick(pool,k,lambda r:wt5(r)/(1+2*rc[r[4]]),rng)
        for r in pick: rc[r[4]]+=1
        S5+=pick
    for r in S5: used5.add(r[0])
    parents={r[0] for r in S5}
    SO=[]
    for g,k in QO.items():
        pool=[r for r in co if GROUP[r[5]]==g and r[0].split('.')[0] not in parents and r[0].split('.')[0] not in usedp and r[0].split('.')[0] not in {x[0].split('.')[0] for x in SO}]
        # prefer statements that stand alone (no case facts)
        pick=wpick(pool,k,lambda r:(3 if not ctx(r[1])[0] else 1),rng)
        SO+=pick
    for r in SO: usedp.add(r[0].split('.')[0])
    tf=collections.Counter(r[2] for r in SO)
    print('set',si+1,collections.Counter(GROUP[r[6]] for r in S5), dict(tf), sorted(rc.items()))
    sets.append({'name':f'실전 모의 {si+1}회','five':[r[0] for r in S5],'ox':[r[0] for r in SO]})
json.dump({'sets':sets,'built':'2026-12-09'},open(D+'상법기말모의.json','w'),ensure_ascii=False,indent=0)
