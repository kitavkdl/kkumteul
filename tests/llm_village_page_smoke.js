// LLM 마을 보기 페이지의 화면 스크립트를 흉내 문서에서 돌려 본다(브라우저 없이).
//
//     node tests/llm_village_page_smoke.js <view가 쓴 html>
//
// 보는 것: 스크립트가 그리다 죽지 않는가, 틀에 없는 id를 찾지 않는가, 누를 것(단추 · 날 칸 · 미닫이)을
// 하나씩 다 눌러도 죽지 않는가. 눈에 어떻게 보이는지는 재지 않는다 — 흉내 문서는 자식 수와 글만 안다.
// 낸다(JSON): errors, text(id → 글), kids(id → 자식 수), hidden(id → 숨김), clicked(부른 손잡이 수).
"use strict";
const fs = require("fs");

const html = fs.readFileSync(process.argv[2], "utf8");
const scripts = Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g), (m) => m[1]);
if (scripts.length !== 1) throw new Error("화면 스크립트는 하나여야 한다: " + scripts.length);
const dataText = /<script id="data" type="application\/json">([\s\S]*?)<\/script>/.exec(html)[1];

const errors = [];
const handlers = [];

class Node {
  constructor(tag) {
    this.tag = tag; this.children = []; this.attrs = {}; this.style = {};
    this.hidden = false; this.textContent = ""; this.value = "1";
    this.offsetWidth = 100; this.offsetHeight = 40;
  }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "id") byId[v] = this; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  appendChild(c) { this.children.push(c); return c; }
  replaceChildren(...kids) { this.children = kids; }
  addEventListener(type, fn) { handlers.push({ node: this, type, fn }); }
  get firstChild() { return this.children[0] || null; }
}

// 틀에 적힌 id만 찾을 수 있다 — 없는 id를 찾으면 진짜 브라우저에서는 null이라 죽는다
const body = html.replace(/<script[\s\S]*?<\/script>/g, "");
const byId = {};
const declared = new Set();
for (const m of body.matchAll(/<([a-zA-Z0-9]+)\b([^>]*?)\bid="([^"]+)"([^>]*)>/g)) {
  const n = new Node(m[1].toLowerCase());
  n.hidden = /\shidden(\s|=|$)/.test(m[2] + " " + m[4] + " ");
  byId[m[3]] = n;
  declared.add(m[3]);
}
byId.data = new Node("script");
byId.data.textContent = dataText;

const document = {
  getElementById(id) {
    if (!(id in byId)) { errors.push("틀에 없는 id: " + id); return null; }
    return byId[id];
  },
  createElement: (tag) => new Node(tag),
  createElementNS: (_, tag) => new Node(tag),
  createTextNode: (text) => { const n = new Node("#text"); n.textContent = text; return n; },
};
const window = { innerWidth: 1000, innerHeight: 800 };
const timers = [];
const setInterval = (fn) => { timers.push(fn); return timers.length; };
const clearInterval = () => {};

function attempt(what, fn) {
  try { fn(); } catch (e) { errors.push(what + ": " + (e && e.stack ? e.stack.split("\n").slice(0, 3).join(" | ") : e)); }
}

attempt("처음 그리기", () => {
  new Function("document", "window", "setInterval", "clearInterval", scripts[0])(
    document, window, setInterval, clearInterval);
});

// 지금까지 달린 손잡이를 하나씩 부른다(부르는 동안 새로 달린 것은 한 바퀴 더 돈다 — 두 바퀴까지)
let clicked = 0;
for (let pass = 0, from = 0; pass < 2; pass++) {
  const upto = handlers.length;
  for (let i = from; i < upto; i++) {
    const h = handlers[i];
    if (h.node.attrs.disabled != null) continue;       // 못 누르는 단추는 브라우저도 안 부른다
    const ev = { type: h.type, target: h.node, clientX: 200, clientY: 200, pointerType: "mouse" };
    attempt(h.type + " @" + (h.node.attrs.id || h.node.tag), () => h.fn(ev));
    clicked++;
  }
  from = upto;
  timers.splice(0).forEach((fn) => attempt("재생", fn));
}

const out = { errors, text: {}, kids: {}, hidden: {}, clicked };
for (const id of declared) {
  out.text[id] = byId[id].textContent;
  out.kids[id] = byId[id].children.length;
  out.hidden[id] = byId[id].hidden === true;
}
process.stdout.write(JSON.stringify(out));
