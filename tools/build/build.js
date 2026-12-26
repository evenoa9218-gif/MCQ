#!/usr/bin/env node
/* 형사·공법 화면 빌드 (2026-12-27) — criminal.src.html · public-law.src.html (원본) → criminal.html · public-law.html (빌드본)
 *
 * 전에는 이 두 화면이 열 때마다 Babel(약 3MB)을 내려받아 JSX 20만 자를 폰에서 바꿨다. 미리 바꿔 두면 그 일이 없어진다.
 * 민사(index.src.html → index.html)와 같은 방식이다. index 는 손으로 맞춰 온 파일이라 여기서 다시 만들지 않는다.
 *
 *   node tools/build/build.js           빌드본을 다시 쓴다
 *   node tools/build/build.js --check   빌드본이 원본과 맞는지만 본다(어긋나면 1로 끝난다 — CI 「화면 빌드 점검」)
 * typescript 꾸러미가 있어야 한다(npm i --no-save typescript@6.0.3). JSX 만 바꾸고 문법은 낮추지 않는다. 판이 다르면 글이 조금 달라져 --check 가 어긋날 수 있다.
 */
const fs = require('fs'), path = require('path');
const ts = require('typescript');
const ROOT = path.resolve(__dirname, '..', '..');
const PAGES = ['criminal', 'public-law'];
const BABEL_TAG = /<script src="https:\/\/cdnjs\.cloudflare\.com\/ajax\/libs\/babel-standalone\/[^"]+"><\/script>\r?\n/;
const JSX = /<script type="text\/babel" data-presets="react">([\s\S]*?)<\/script>/g;

function build(name) {
  const src = fs.readFileSync(path.join(ROOT, name + '.src.html'), 'utf8');
  if (!BABEL_TAG.test(src)) throw new Error(name + '.src.html 에 Babel 태그가 없다');
  let n = 0;
  const out = src.replace(BABEL_TAG, '').replace(JSX, (m, code) => {
    n++;
    const r = ts.transpileModule(code, { reportDiagnostics: true, fileName: name + '.tsx'.replace('tsx', 'jsx'),
      compilerOptions: { allowJs: true, jsx: ts.JsxEmit.React, target: ts.ScriptTarget.ESNext, module: ts.ModuleKind.ESNext, removeComments: false, newLine: ts.NewLineKind.LineFeed } });
    if (r.diagnostics && r.diagnostics.length) throw new Error(name + ': ' + ts.flattenDiagnosticMessageText(r.diagnostics[0].messageText, '\n'));
    // 전과 같은 느슨한 모드로 돌게, 붙은 "use strict" 와 모듈 표시는 뗀다
    const js = r.outputText.replace(/^\s*"use strict";\s*\n/, '').replace(/\nexport \{\};\s*$/, '\n');
    if (/<\/script/i.test(js)) throw new Error(name + ': 빌드한 글에 </script 가 들어 있다');
    return '<script>\n' + js + '</script>';
  });
  if (n !== 1) throw new Error(`${name}.src.html 의 text/babel 칸이 하나가 아니라 ${n}개다`);
  return out.replace('<!DOCTYPE html>', `<!DOCTYPE html>\n<!-- 빌드본 — 손으로 고치지 않는다. ${name}.src.html 을 고친 뒤 node tools/build/build.js -->`);
}

const check = process.argv.includes('--check');
let bad = 0;
for (const p of PAGES) {
  const html = build(p), f = path.join(ROOT, p + '.html');
  if (check) {
    const same = fs.existsSync(f) && fs.readFileSync(f, 'utf8') === html;
    console.log(`${p}.html ${same ? '원본과 맞음' : '✗ 원본과 다름 — node tools/build/build.js 를 돌려 함께 올린다'}`);
    if (!same) bad = 1;
  } else { fs.writeFileSync(f, html); console.log(`${p}.html ← ${p}.src.html (${(html.length / 1024) | 0}KB)`); }
}
process.exit(bad);
