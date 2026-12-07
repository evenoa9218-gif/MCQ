/**
 * MCQ 서비스워커.
 *
 * 예전에는 모든 요청을 캐시 우선(cache-first)으로 처리했다. 그러면 HTML을
 * 새로 배포해도 캐시에 든 옛 화면이 계속 나온다 — CACHE 이름을 올리지 않는 한
 * 영영 갱신되지 않는다. 실제로 과목선택 화면을 없앤 뒤에도 방문자에게는
 * 옛 화면이 그대로 보였다.
 *
 * 그래서 **문서(navigate) 요청은 네트워크 우선**으로 바꿨다. 오프라인일 때만
 * 캐시가 답한다. 나머지 자산은 캐시 우선을 유지한다 — 잘 바뀌지 않기 때문이다.
 */
const CACHE = 'ox-quiz-v64';  // v64: 박도원 잔오독 손 규칙 추가 · v63: 박도원 행정법 OX 잔오독 528곳 · v62: 대응표 다시 — TRS·박도원 OX와 기출 원본 해설 반영 · v61: 민사 5지 기출 원본 해설(책 914·보완 154) · v60: 형사 5지 기출 원본 해설 다시 쓰기 · v59: 행정법 OX 박도원 테서랙트 3차 대조로 OCR 오독 정리·주제 손 고침 204지문 · v58: 형사 5지 해설 라벨 손 고침(73문) · v57: 헌법 OX TRS 해설 3차 OCR 대조(342어절) · v56: 아이디·비밀번호 로그인(/auth.js) — 기록은 로그인한 사람만 읽고 쓴다 · v55: 민사소송법 5지를 유니온 기출편·모의편으로 · v54: 민법 5지선다 유니온 기출편+모의편 1,143문으로 교체(기출 원본 188 포함) · v53: 행정법 OX에 박도원 핵심지문총정리 1588지문 · v52: 상법 회사소송 3문 해설을 유니온 민소법 기출편으로 · v51: 상법 5지·OX 해설을 유니온 기출편·모의편으로 · 책 3권(유니온 기출편·모의편·기출 원본) · v50: 형사 5지선다 유니온 기출편+모의편 1,194문으로 교체 + 유니온 밖 옛 회차는 「기출 원본」 433문 · v49: 5지선다에서 문제가 없는 책(TRS)은 책 선택에서 뺌 · v48: 오답 노트 PDF 인쇄 문자열 따옴표 오류로 퀴즈가 안 열리던 것 고침 · v47: 헌법 OX에 TRS 핵심지문총정리 1917지문 · v46: 오답 노트 PDF 대체 글꼴 Pretendard(애플 기기 밖) · 글꼴을 다 받은 뒤 인쇄 창 · v45: 오답 노트 PDF — 애플산돌고딕(없으면 Noto Sans KR), 촘촘한 짜임(쪽수 줄임), 1단·2단 고르기, 형사 출처 표시 바로잡음 · v44: 모아 보기 · PDF — 형식(OX·5지선다·둘 다) 고르기, OX PDF·5지 PDF 각각 또는 한 파일(Ⅰ OX · Ⅱ 5지), 해설 위치를 OX·5지 따로(바로 아래·맨 뒤) · v43: 오답 아카이브에 「오답·헷갈림 모아 보기 · PDF」 — 오늘·날짜·전체·단원 × 오답·헷갈림 × 회독 × 최근 50·100 범위로 모아 풀기·목록·PDF 저장(풀 때 날짜 기록 시작) · v42: 전 과목 교재 표시·책별/책 구별 없이 고르기·100문제씩 세트 · v41: 「상법 전체」 카드 — 변시 1~15회 + 법전협 모의 2013~2026 5지선다 1,031문·OX 5,051지문(2013~2023 모의 해설은 〔보완〕) · v40: 형법·형소 오답 — 암기장에 줄이 없으면 단원으로 보냄(759문항) · v39: 줄이 없는 오답은 단원으로 보냄 · v38: 오답→암기장 줄 연결 넓힘(헌법·행정법·민소) · v37: 대응표 갱신(류정모 헌법 줄 정리 반영) · v31: 네 앱 주고받기(bridge.js) — 오답을 암기장 그 줄의 「모름」으로 · 암기장 단원 기출 5지·허브 주간 실전 세트를 시간 재고 풀기 · v30: 다툼 남은 4곳 자체 판단 — 형사 21.06모 문29 정답 ⑤→③ · 민사 25.06모 문68 ③⑤ 복수정답 · OX 지문 2개 정오 정정(24.06모 문24ㄴ·25.06모 문14①), 해설에 「〔자체 판단·오류 가능〕」 표시 · v29: 민사 선택형 공식 정답 15문항 바로잡음(법무부 공고 원문 재대조 — 변01~12 문2~5) · 민사 모17-1 17문 추가 · OX 정오 오류 41지문 정정(형사 13·민사 28, 해설 보완) · 5지선다 ⚠ 표시 정리(판례 변경 5곳은 바뀐 판례 명시, 뒤집어 쓴 OX 지문 오탐 제거) · v28: 형사·민사에도 「푸는 방식」 전환 — OX 지문이 실린 기출을 5지선다로(형법총론 379 · 형법각론 479 · 형사소송법 542 · 민법총칙 163 · 물권법 239 · 채권총론 224 · 채권각론 162 · 민사소송법 401문, 원본 문제지 + 공식 정답) · v27: 공법 헌법·행정법에 「푸는 방식」 전환 — 같은 문항을 5지선다로(헌법 600 · 행정법총론 527 · 행정법각론 74문, 선지·보기별 해설) · OX 출처 둘 바로잡음(헌법 M201 25.06모 · 행정법 M027 24.06모) · v26: 공법 행정법 OX에 법전협 모의 21~25년 301문 더함(총론 2,466지문 · 각론 349지문, 새 주제 8개) · v25: 공법 행정법각론 OX 170지문(변시 12~26회, 행정조직·지방자치·공무원·공물·공용부담) 열림 · v24: 공법 행정법총론 OX 1,229지문(변시 12~26회, 통론~행정구제법) 열림 · 헌법 서두에 섞여 있던 「원본 정답」 메모를 해설로 옮김(답이 미리 보이던 61문) · v23: 헌법 OX — 빠져 있던 13년 변시 재산권 문항(5지문) 채움 · v22: 공법 헌법 OX 2,908지문(변시 12~26회·법전협 모의 21~25년) 열림 · v21: 폰 문제 화면 촘촘히(문제+선지 한 화면) · 선지 표시 아이콘 다듬음 · v20: 선지별 헷갈림 단추를 번호 밑으로(지문 폭 그대로) · v19: 5지선다 선지·보기별 헷갈림 표시 · v18: 본문 글 띄어쓰기를 고르게(왼쪽 정렬), 폰에서는 글자 단위 줄바꿈으로 오른쪽 빈자리 없앰 · v17: 선지·보기·해설 양쪽 맞춤(v18에서 거둠) · v13: 26년 8월 모의 민사·공법 5지선다(스캔본) 추가
const ASSETS = [
  '/MCQ/',
  '/MCQ/index.html',
  '/MCQ/criminal.html',
  '/MCQ/public-law.html',
  '/MCQ/bridge.js?v=2',
  '/MCQ/manifest.json'
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (req.url.includes('.mp4')) return;      // 배경영상은 캐시하지 않는다(용량)

  // 문서는 네트워크 우선 — 배포한 화면이 바로 보여야 한다.
  if (req.mode === 'navigate' || req.destination === 'document') {
    e.respondWith(
      fetch(req).then(res => {
        if (res.ok) {
          const clone = res.clone();
          caches.open(CACHE).then(c => c.put(req, clone));
        }
        return res;
      }).catch(() => caches.match(req).then(c => c || caches.match('/MCQ/')))
    );
    return;
  }

  // 문항 데이터는 캐시를 먼저 내주되 뒤에서 새 판을 받아둔다.
  // 캐시 우선만 쓰면 문제를 고쳐 배포해도 캐시 이름을 올리기 전까지 옛 문제가 남고,
  // 네트워크 우선으로 하면 1MB짜리를 매번 기다려야 한다. 그 사이를 택했다.
  if (req.url.includes('/MCQ/data/')) {
    e.respondWith(
      caches.match(req).then(cached => {
        // no-cache: 브라우저 HTTP 캐시를 믿지 않고 서버에 바뀌었는지 물어본다(안 바뀌었으면 304 로 끝난다).
        // GitHub Pages 가 max-age=600 을 붙여서, 이게 없으면 배포 뒤 10분 동안 옛 문항이 다시 캐시된다.
        const fresh = fetch(req, { cache: 'no-cache' }).then(res => {
          if (res.ok) {
            const clone = res.clone();
            caches.open(CACHE).then(c => c.put(req, clone));
          }
          return res;
        });
        return cached || fresh;
      })
    );
    return;
  }

  // 그 밖의 자산은 캐시 우선.
  e.respondWith(
    caches.match(req).then(cached => {
      if (cached) return cached;
      return fetch(req).then(res => {
        if (res.ok) {
          const clone = res.clone();
          caches.open(CACHE).then(c => c.put(req, clone));
        }
        return res;
      }).catch(() => caches.match('/MCQ/'));
    })
  );
});
