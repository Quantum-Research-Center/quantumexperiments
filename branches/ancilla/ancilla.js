/* Reading aids and interactive figures of the ancilla notes. No dependencies.
 * Every page is complete without this file: proofs are open and figures are static. */
{
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

// ---------- chapter rail ----------
const main = $("main.page"), toc = $("nav.toc");
if (main && toc && !main.hasAttribute("data-norail")) {
  const rail = document.createElement("aside"), rows = [];
  rail.className = "rail"; rail.setAttribute("aria-label", "Chapter outline");
  const parts = new Map($$(".part").map(p => [p.nextElementSibling?.id, p.dataset.short]));
  const ol = document.createElement("ol");
  for (const a of $$("a[href^='#']", toc)) {
    const id = a.getAttribute("href").slice(1), sec = document.getElementById(id);
    if (!sec) continue;
    if (parts.has(id)) { const p = document.createElement("li"); p.className = "rp"; p.textContent = parts.get(id); ol.append(p); }
    const li = document.createElement("li"); li.append(a.cloneNode(true)); ol.append(li); rows.push([li, sec]);
  }
  rail.append(ol);
  if ($("details.pf")) {
    const b = document.createElement("button"); b.type = "button"; b.id = "all-proofs"; b.textContent = "Open all proofs";
    b.onclick = () => { const open = !b.dataset.o; b.dataset.o = open ? "1" : ""; $$("details.pf").forEach(d => d.open = open);
      b.textContent = open ? "Close all proofs" : "Open all proofs"; };
    rail.append(b);
  }
  const sym = document.createElement("div"); sym.className = "sym";
  const word = main.dataset.levels === "d" ? "qudit" : "qubit";
  sym.innerHTML = `<b>In the figures</b>
<div><svg width="30" height="22"><circle cx="15" cy="11" r="8" class="fv-sys"/></svg>${word}: we keep it</div>
<div><svg width="30" height="22"><rect x="7" y="3" width="16" height="16" rx="3" class="fv-anc"/></svg>ancilla: detected</div>
<div><svg width="30" height="22"><path d="M3 11H15" class="fe c0"/><path d="M15 11H27" class="fe c1"/></svg>edge: colour at each end</div>
<div><svg width="30" height="22"><path d="M3 11H27" class="fm-on"/></svg>edge in use</div>`;
  rail.append(sym); main.prepend(rail); document.body.classList.add("has-rail");
  const mark = () => {
    let now = 0; rows.forEach(([, s], i) => { if (s.getBoundingClientRect().top < innerHeight * .35) now = i; });
    rows.forEach(([li], i) => { li.className = i === now ? "now" : i < now ? "seen" : "";
      const a = li.firstChild; i === now ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"); });
  };
  let tick = 0;
  addEventListener("scroll", () => { if (!tick) tick = requestAnimationFrame(() => { tick = 0; mark(); }); }, { passive: true });
  mark();
}

// ---------- proofs: closed at first, opened by links into them and for print ----------
const reveal = () => { let t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  for (let e = t; e; e = e.parentElement) if (e.tagName === "DETAILS") e.open = true;
  if (t) t.scrollIntoView(); };
$$("details.pf").forEach(d => d.open = false);
if (location.hash) reveal();
addEventListener("hashchange", reveal);
addEventListener("beforeprint", () => $$("details").forEach(d => d.open = true));

// ---------- helpers for the demos ----------
const T = (x, y, s, c = "", a = "middle") => `<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${s}</text>`;
const L = (x1, y1, x2, y2, c) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${c}"/>`;
const Q = (x, y, s = "", c = "", r = 15) => `<circle cx="${x}" cy="${y}" r="${r}" class="fv-sys ${c}"/>` + (s === "" ? "" : T(x, y + 5, s, c ? "inv" : "i"));
const A = (x, y, s = "", c = "", h = 13) => `<rect x="${x - h}" y="${y - h}" width="${2 * h}" height="${2 * h}" rx="4" class="fv-anc ${c}"/>` + (s === "" ? "" : T(x, y + 5, s, "i"));
const sub = (a, b) => `${a}<tspan dy="4" font-size="11">${b}</tspan>`;
const hot = (k, label, body) => `<g role="button" tabindex="0" class="hot" data-k="${k}" aria-label="${label}">${body}</g>`;
const svg = (w, h, body, label) => `<svg viewBox="0 0 ${w} ${h}" style="max-width:${w * 1.15}px" role="group" aria-label="${label}">${body}</svg>`;
const fmt = x => Math.abs(x) < 1e7 ? Math.round(x).toLocaleString("en-US").replace(/,/g, "\u202f")
  : (([m, e]) => M(`${(+m).toFixed(1)}\\cdot10^{${+e}}`))(x.toExponential(3).split("e"));
/* TeX in the demos is set by the page's MathJax: with the page at first, and again after each redraw */
const M = s => `\\(${s}\\)`;
const KET = s => M(`|${s}\\rangle`);
const set = el => { const J = window.MathJax; if (J?.typeset && el.textContent.includes("\\(")) J.startup.promise.then(() => J.typeset([el])); };
/* a demo redraws itself from its state and keeps keyboard focus on the same control */
function demo(el, title, hint, draw, act) {
  el.className = "demo";
  el.innerHTML = `<div class="dh"><b>${title}</b><span>${hint}</span></div><div class="body"></div>`;
  const body = $(".body", el);
  const go = () => { const f = document.activeElement, k = body.contains(f) && f.dataset.k; window.MathJax?.typesetClear?.([body]); body.innerHTML = draw(); set(body);
    if (k) $(`[data-k="${k}"]`, body)?.focus({ preventScroll: true }); };
  const fire = e => { const t = e.target.closest("[data-k]"); if (t && t.tagName !== "INPUT") { act(t.dataset.k); go(); } };
  body.addEventListener("click", fire);
  body.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.closest("g[data-k]")) { e.preventDefault(); fire(e); } });
  body.addEventListener("input", e => { if (e.target.dataset.k) { act(e.target.dataset.k, +e.target.value); go(); } });
  go();
}
const range = (k, lab, v, lo, hi, step = 1) =>
  `<label>${lab}<input type="range" id="${k}" data-k="${k}" min="${lo}" max="${hi}" step="${step}" value="${v}"><output>${v}</output></label>`;
const seg = (k, lab, opts, v) => `<span class="seg">${lab} ${opts.map(([val, t]) =>
  `<button type="button" class="vbtn" data-k="${k}:${val}" aria-pressed="${String(val) === String(v)}">${t}</button>`).join("")}</span>`;
const uid = (n => () => "v" + ++n)(0);

const VIZ = {
  // a small graph: look at its perfect matchings one at a time, then at their sum (notes page)
  match(el) {
    const G = {
      ghz: { title: "Four qubits, four edges", v: { 1: [70, 50], 2: [250, 50], 3: [70, 190], 4: [250, 190] }, h: 240,
        e: { 12: "00", 34: "00", 13: "11", 24: "11" }, m: [["12", "34"], ["13", "24"]],
        end: `Both matchings together: the graph makes <b>${KET("0000")} + ${KET("1111")}</b>. This is the four-qubit GHZ state.` },
      w: { title: "Three qubits and one ancilla", v: { 1: [50, 200], 2: [170, 38], 3: [290, 200], a: [170, 140] }, h: 240,
        e: { 12: "00", 13: "00", 23: "00", "1a": "10", "2a": "10", "3a": "10" }, m: [["12", "3a"], ["13", "2a"], ["23", "1a"]],
        end: `All three matchings together: <b>${KET("001")} + ${KET("010")} + ${KET("100")}</b>. This is the W state. The ancilla always shows 0, so it is left out.` },
    }[el.dataset.g], s = { i: 0 }, n = G.m.length, qs = Object.keys(G.v).filter(v => v !== "a");
    const shows = m => { const r = {}; for (const k of m) { r[k[0]] = G.e[k][0]; r[k[1]] = G.e[k][1]; } return r; };
    const ket = m => { const r = shows(m); return KET(qs.map(q => r[q]).join("")); };
    demo(el, G.title, "Step through the perfect matchings. The bold edges are the ones chosen.", () => {
      const all = s.i === n, m = all ? [] : G.m[s.i], r = shows(m); let b = "";
      for (const [k, c] of Object.entries(G.e)) { const [x1, y1] = G.v[k[0]], [x2, y2] = G.v[k[1]], mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
        const st = all ? "" : m.includes(k) ? "on" : "off";
        b += L(x1, y1, mx, my, `fe c${c[0]} ${st}`) + L(mx, my, x2, y2, `fe c${c[1]} ${st}`); }
      for (const [v, [x, y]] of Object.entries(G.v)) b += v === "a" ? A(x, y, "a", "", 15) : Q(x, y, v, all ? "" : "sh" + r[v], 17);
      return `<div class="ds matchrow">${svg(340, G.h, b, G.title)}<ul class="ledger">${G.m.map((x, i) =>
        `<li class="${all || i === s.i ? "on" : ""}">matching ${i + 1} writes <b>${ket(x)}</b></li>`).join("")}</ul></div>
<div class="dc">${seg("i", "Show", [...G.m.map((_, i) => [i, `matching ${i + 1}`]), [n, "all together"]], s.i)}</div>
<div class="dr ${all ? "good" : ""}">${all ? G.end : `${qs.map(q => `Qubit ${q} shows ${r[q]}`).join(", ").replace(/, Qubit/g, ", qubit")}. So this matching writes <b>${ket(m)}</b>.`}</div>`;
    }, k => { s.i = +k.split(":")[1]; });
  },
  // which block does each qubit pick? (proof chapter)
  cancel(el) {
    const s = { f: [0, 0, 1, 1], tuned: 0 };
    const word = f => f.map(b => "AB"[b]).join("");
    const N = (c, w) => c === 4 ? 24 : c === 2 ? 2 * (w[0] + w[1]) : c === 0 ? w[0] * w[1] : 0;
    const W = f => { const w = s.tuned ? [-1, 1] : [1, 1], b = f.reduce((a, c) => a + c, 0); return N(4 - b, w) * N(b, w); };
    demo(el, "Send four qubits into two blocks", "Click a qubit to move it to the other block. Then switch the pair weights.", () => {
      const w = s.tuned ? [-1, 1] : [1, 1], ax = [[50, 105, 160, 215], [345, 400, 455, 510]], y = 176;
      let b = "", seats = [0, 0];
      ax.forEach((xs, j) => {
        const c = s.f.filter(v => v === j).length, odd = c % 2;
        b += `<rect x="${xs[0] - 32}" y="${y - 30}" width="229" height="60" rx="11" class="fblock"/>`;
        [0, 1].forEach(t => { const free = c <= 2 * t && !odd;
          b += L(xs[2 * t] + 13, y, xs[2 * t + 1] - 13, y, free ? "fpair-on" : "fpair-off"); });
        xs.forEach((x, i) => b += A(x, y, "", odd && i >= c ? "fv-bad" : ""));
        const n = N(c, w), how = odd ? "an odd number is left over: 0" : c === 4 ? "4! ways to sit: 24"
          : c === 0 ? `both pairs close: ${w[0]}·${w[1]} = ${n}`.replace(/-/g, "−") : `2·(${w[0]} + ${w[1]}) = ${n}`.replace(/-/g, "−");
        b += T(xs[0] + 82, y + 54, `block ${"AB"[j]}`, "b") + T(xs[0] + 82, y + 76, how, n ? "" : "red");
      });
      s.f.forEach((j, i) => { const x = 145 + 90 * i; b += L(x, 48, ax[j][seats[j]++], y - 13, "l" + "AB"[j]);
        b += hot(i, `qubit ${i + 1} is in block ${"AB"[j]}, move it`, Q(x, 32, i + 1, "pick" + "AB"[j], 17)); });
      const v = W(s.f), pure = new Set(s.f).size === 1, ket = M(s.f.map((j, i) => `|${"ab"[j]}_${i + 1}\\rangle`).join(""));
      const all = [...Array(16).keys()].map(m => [0, 1, 2, 3].map(i => m >> (3 - i) & 1));
      return `<div class="ds">${svg(560, 262, b, "four qubits and two blocks")}</div>
<div class="dc">${seg("w", "Pair weights", [[0, "+1, +1"], [1, "−1, +1"]], s.tuned)}</div>
<div class="dr ${pure ? "good" : v ? "badd" : ""}"><b>${M(v)} · ${ket}</b><br>${pure ? "Everyone in the same block: this is a term of the target state."
  : v ? "A mixed term that nobody asked for, and it does not vanish. Try the other pair weights." : "A mixed term, and it contributes nothing."}</div>
<div class="dh" style="padding-top:12px"><span>All 16 ways to choose. Green: wanted. Red: unwanted and alive. Grey: zero.</span></div><div style="height:9px"></div>
<div class="all16">${all.map(f => `<button type="button" data-k="f:${f.join("")}" aria-pressed="${f.join() === s.f.join()}" class="${new Set(f).size === 1 ? "keep" : W(f) ? "leak" : ""}">${word(f)}</button>`).join("")}</div>`;
    }, k => { if (k[0] === "w") s.tuned = +k[2]; else if (k[0] === "f") s.f = [...k.slice(2)].map(Number); else s.f[k] ^= 1; });
  },

  // one gate: who sits in the box?
  gate(el) {
    const s = { t1: 1, t2: 1, z: 1, a: 1 }, G = ["t1", "t2", "z", "a"], X = [60, 125, 190, 255];
    demo(el, "Who sits in the box?", "Click a guest to seat it or send it away.", () => {
      const c = G.filter(g => s[g]).length, y = 170; let b = `<rect x="24" y="${y - 30}" width="267" height="60" rx="11" class="fblock ${c === 4 ? "fblock-hl" : ""}"/>`, seat = 0;
      [0, 1].forEach(t => b += L(X[2 * t] + 13, y, X[2 * t + 1] - 13, y, c % 2 === 0 && c <= 2 * t ? "fpair-on" : "fpair-off") + T((X[2 * t] + X[2 * t + 1]) / 2, y + 50, t ? "+1" : "−1", "m"));
      G.forEach((g, i) => { if (s[g]) b += L(X[i], 52, X[seat++], y - 13, "fm-on"); });
      X.forEach((x, i) => b += A(x, y, "", c % 2 && i >= c ? "fv-bad" : ""));
      b += L(268, 38, 372, 38, s.a ? "fpair-off" : "fpair-on") + A(385, 38, "c") + T(385, 78, s.a ? "free" : "taken", s.a ? "on" : "m");
      G.forEach((g, i) => b += hot(g, `${g} is ${s[g] ? "in the box" : "elsewhere"}`, A(X[i], 38, g.length > 1 ? sub(g[0], g[1]) : g)));
      const f = c === 4 ? 24 : c === 0 ? -1 : 0;
      return `<div class="ds">${svg(440, 232, b, "a gate")}</div><div class="dr ${f ? "good" : ""}"><b>${c} in the box: factor ${String(f).replace("-", "−")}.</b> ${
        c === 4 ? "The gate is used. a sits in the box, so c is free to go on." : c === 0 ? "The gate is idle. a pairs with c, so c is taken."
        : c === 2 ? "One pair is left over, either one: −1 + 1 = 0. These arrangements cancel." : "An odd number of ancillas is left over and cannot be paired up."}</div>`;
    }, k => { s[k] ^= 1; });
  },

  // a gate layer for two qudits
  decoder(el) {
    const d = +el.dataset.d, s = { q1: 1, q2: d - 1 }, n = d * d, w = d === 2 ? 620 : 680, step = (w - 40) / n;
    const word = d === 2 ? "qubit" : "qutrit", lv = [...Array(d).keys()].map(i => [i, i]);
    demo(el, `Which gate fires?`, `Choose what the two ${word}s show.`, () => {
      const on = s.q1 * d + s.q2, xs = [...Array(n).keys()].map(i => 20 + step * (i + .5)), src = [w / 2 - 130, w / 2, w / 2 + 130]; let b = "";
      xs.forEach((x, i) => { const ok = [Math.floor(i / d) === s.q1, i % d === s.q2, true];
        src.forEach((sx, j) => { if (i !== on) b += L(sx, 46, x, 128, ok[j] ? "fk" : "fk-faint"); }); });
      src.forEach(sx => b += L(sx, 46, xs[on], 128, "fm-on"));
      const h = Math.min(step - 8, 100) / 2;
      xs.forEach((x, i) => { const o = i === on; b += `<rect x="${x - h}" y="128" width="${2 * h}" height="44" rx="9" class="fblock ${o ? "fblock-hl" : ""}"/>` + T(x, 155, `${Math.floor(i / d)}${i % d}`, o ? "on" : "")
        + L(x, 172, x, 206, o ? "fm-on" : "fk") + A(x, 219) + T(x, 252, o ? "free" : "taken", o ? "on" : "m"); });
      b += Q(src[0], 31, 1) + Q(src[1], 31, 2) + A(src[2], 31, "z");
      return `<div class="ds">${svg(w, 262, b, "gate layer")}</div><div class="dc">${seg("q1", `${word} 1 shows`, lv, s.q1)}${seg("q2", `${word} 2 shows`, lv, s.q2)}</div>
<div class="dr">Gate <b>${s.q1}${s.q2}</b> is the only one that both ${word}s and z can reach. It is used, and only its output is free. The free ancilla now stands for the string <b>${s.q1}${s.q2}</b>.</div>`;
    }, k => { const [q, v] = k.split(":"); s[q] = +v; });
  },

  // the two layers that hold the amplitudes
  whole(el) {
    const d = +el.dataset.d, n = d * d, lab = i => `${Math.floor(i / d)}${i % d}`, s = { x: 1, y: d === 2 ? 2 : 6 }, w = 660, st = w / n;
    demo(el, "Each pair of strings has its own line", "Click an ancilla in the upper row (\\(x\\)) and a box in the lower row (\\(y\\)).", () => {
      const X = i => st * (i + .5); let b = "";
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (i !== s.x || j !== s.y) b += L(X(i), 59, X(j), 170, "fk-faint");
      b += L(X(s.x), 59, X(s.y), 170, "fm-on");
      for (let i = 0; i < n; i++) b += T(X(i), 22, lab(i), i === s.x ? "on" : "m") + hot("x:" + i, `x = ${lab(i)}`, A(X(i), 46, "", i === s.x ? "fblock-hl" : ""))
        + hot("y:" + i, `y = ${lab(i)}`, `<rect x="${X(i) - 25}" y="170" width="50" height="38" rx="8" class="fblock ${i === s.y ? "fblock-hl" : ""}"/>` + T(X(i), 194, lab(i), i === s.y ? "on" : ""));
      return `<div class="ds">${svg(w, 216, b, "outputs and boxes")}</div><div class="dr">When the first half shows <b>${M("x=" + lab(s.x))}</b> and the second <b>${M("y=" + lab(s.y))}</b>, the only usable line carries the weight <b>${M(`\\psi_{${lab(s.x)},${lab(s.y)}}`)}</b>. Here ${n} ancillas and ${n} boxes hold all ${n * n} amplitudes.</div>`;
    }, k => { const [q, v] = k.split(":"); s[q] = +v; });
  },

  // one qudit becomes two tokens
  split(el) {
    const s = { s: 2 };
    demo(el, "One qudit in, two tokens out", "Choose the level \\(s\\) of a qudit with \\(d=4\\) levels, written as \\(s=s_1+2s_2\\).", () => {
      const X = [85, 245, 405, 565]; let b = "";
      X.forEach((x, i) => [265, 385].forEach(sx => { if (i !== s.s) b += L(sx, 46, x, 122, "fk-faint"); }));
      [265, 385].forEach(sx => b += L(sx, 46, X[s.s], 122, "fm-on"));
      X.forEach((x, i) => { const o = i === s.s; b += `<rect x="${x - 58}" y="122" width="116" height="42" rx="10" class="fblock ${o ? "fblock-hl" : ""}"/>` + T(x, 148, `level ${i}`, o ? "on" : "");
        [[-34, "c", i % 2, 1], [34, "e", i >> 1, 2]].forEach(([dx, l, v, j]) => b += L(x + dx, 164, x + dx, 196, o ? "fm-on" : "fk") + A(x + dx, 209, sub(l, i)) + T(x + dx, 246, `${sub("s", j)}<tspan dy="-4"> = ${v}</tspan>`, o ? "on" : "m")); });
      b += Q(265, 31, "v") + A(385, 31, "z");
      return `<div class="ds">${svg(650, 258, b, "splitter")}</div><div class="dc">${seg("s", "The qudit shows", [0, 1, 2, 3].map(i => [i, i]), s.s)}</div>
<div class="dr">Two ancillas are free: <b>${M("c_" + s.s)}</b> tells the first half that <b>${M("s_1=" + s.s % 2)}</b>, and <b>${M("e_" + s.s)}</b> tells the second half that <b>${M("s_2=" + (s.s >> 1))}</b>.</div>`;
    }, k => { s.s = +k.slice(2); });
  },

  // weights as a table
  table(el) {
    const fix = +el.dataset.d || 0, s = { n: fix ? 6 : 3, d: fix || 3, k: fix ? 0 : 5 }, u = uid();
    const word = fix === 2 ? "qubit" : "qudit";
    demo(el, "Are there enough weights?", "Add ancillas and watch the table grow.", () => {
      const { n, d, k } = s, S = d * n + k, c = Math.min(22, 430 / S), own = r => r < d * n ? Math.floor(r / d) : -1; let b = "";
      for (let r = 0; r < S; r++) for (let q = r + 1; q < S; q++) { const a = own(r), e = own(q);
        b += `<rect x="${q * c}" y="${r * c}" width="${c}" height="${c}" class="fq fq-${a >= 0 && a === e ? "no" : a < 0 ? "aa" : e < 0 ? "qa" : "qq"}"/>`; }
      const p = d * d * n * (n - 1) / 2 + d * n * k + k * (k - 1) / 2, use = p - (n + k) + 1, need = d ** n, m = Math.max(use, need), par = (n + k) % 2;
      return `<div class="dc" style="padding-top:12px">${range(u + "n", word + "s n", n, 3, fix ? 8 : 5)}${fix ? "" : range(u + "d", "levels d", d, 2, 4)}${range(u + "k", "ancillas k", k, n % 2, n % 2 + (fix ? 12 : 14), 2)}</div>
<div class="ds" style="display:flex;flex-wrap:wrap;gap:18px 30px;align-items:center"><div style="flex:1 1 230px;max-width:300px">${svg(S * c, S * c, b, "table of weights")}</div>
<div style="flex:1 1 230px;font-size:15px"><div><svg width="14" height="14" style="display:inline-block;width:14px;margin-right:7px"><rect width="14" height="14" class="fq-qq"/></svg>${word}–${word}</div>
<div><svg width="14" height="14" style="display:inline-block;width:14px;margin-right:7px"><rect width="14" height="14" class="fq-qa"/></svg>${word}–ancilla</div>
<div style="margin-bottom:14px"><svg width="14" height="14" style="display:inline-block;width:14px;margin-right:7px"><rect width="14" height="14" class="fq-aa"/></svg>ancilla–ancilla</div>
Useful weights: <b>${fmt(use)}</b><div class="bar"><i style="width:${100 * use / m}%;background:var(--accent)"></i></div>
Amplitudes to set: <b>${fmt(need)}</b><div class="bar"><i style="width:${100 * need / m}%;background:var(--c1)"></i></div></div></div>
<div class="dr ${use >= need ? "good" : "badd"}">${use >= need ? `<b>Enough weights.</b> The count no longer forbids making every state. It does not prove that every state can be made.${use - (n === 3 ? 3 * d - 1 : n === 4 && k > 1 ? 3 : 0) < need ? " In fact the sharper count for three and four qudits still rules it out." : ""}` : `<b>Too few weights.</b> With ${k} ancilla${k === 1 ? "" : "s"}, almost every state is out of reach.`}</div>`;
    }, (k, v) => { s[k.at(-1)] = v; if (k.at(-1) === "n") s.k += (s.n + s.k) % 2 ? (s.k ? -1 : 1) : 0; });
  },

  // lower bound and constructions against n
  growth(el) {
    const fix = +el.dataset.d || 0, s = { n: fix ? 10 : 6, d: fix || 3 }, u = uid(), hi = 14;
    const D = (m, d) => m === 1 ? 0 : D(m >> 1, d) + D(m - (m >> 1), d) + 1 + 6 * d ** m;
    const size = (n, d, m) => { const p = n >> 1; if (m === 1) { const q = n - p, h = q >> 1; return D(p, d) + D(h, d) + D(q - h, d) + 1 + 4 * d ** q; }
      const m2 = Math.ceil(d / m), h = (p + 1) >> 1, low = h === p ? 0 : [m, m2].reduce((t, a) => t + D(p - h, d) + 6 * a * d ** (p - h) + 1, 0);
      return 8 * d + 1 + low + 2 * D(h, d) + 6 * m * d ** p + 2 + 4 * m2 * d ** p; };
    const dec = (n, d) => { let b = size(n, d, 1); if (n % 2) for (let m = 2; m < d; m++) b = Math.min(b, size(n, d, m)); return b; };
    const even = x => x + x % 2, tri = {}, sumEven = M => { const h = M >> 1; return M % 2 ? (h + 1) * (h + 1) * 2 : 2 * h * (h + 1); };
    const core = (n, d) => { const key = n + "," + d; if (key in tri) return tri[key]; let best = 0;
      for (let a = 1; a < n; a++) for (let b = 1; b <= a && a + b < n; b++) for (let c = 1; c <= a && a + b + c < n; c++) { const e = n - a - b - c; if (e > b) continue;
        const M = d ** a, N = d ** b, t = D(a, d) + D(b, d) + D(c, d) + D(e, d) + M * even(N) + sumEven(M) + 2 * (M + 1) + even(M + 1); if (!best || t < best) best = t; }
      return tri[key] = best; };
    const known = { "4,2": 2, "5,2": 3, "6,2": 4, "3,3": 5, "4,3": 8, "3,4": 9 };
    const low = (n, d) => { const ok = k => d * d * n * (n - 1) / 2 + d * n * k + k * (k - 1) / 2 - n - k + 1 - (n === 3 ? 3 * d - 1 : n === 4 && k > 1 ? 3 : 0) >= d ** n;
      let k = Math.max(0, Math.floor(Math.sqrt(2 * d ** n) - d * n) - 4); if ((n + k) % 2) k++; while (!ok(k)) k += 2; return k; };
    const blk = (n, d) => n % 2 ? (n + 1) * d ** (n - 1) + 1 : n * d ** (n - 1);
    demo(el, "How the number of ancillas grows", "The scale is logarithmic: each grid line is a factor of 100.", () => {
      const { n, d } = s, w = 640, h = 300, x = i => 46 + (i - 3) * 418 / (hi - 3), top = Math.log10(blk(hi, d)) + .3, y = v => 264 - 250 * Math.log10(Math.max(v, 1)) / top; let b = "";
      for (let e = 0; e < top; e += 2) b += L(46, y(10 ** e), 464, y(10 ** e), "fax") + T(38, y(10 ** e) + 5, e ? `10<tspan dy="-6" font-size="11">${e}</tspan>` : "1", "m", "end");
      for (let i = 4; i <= hi; i += 2) b += T(x(i), 288, i, "m");
      b += T(480, 288, fix ? "qubits n" : "qudits n", "m", "start") + `<line x1="${x(n)}" y1="12" x2="${x(n)}" y2="264" stroke="var(--muted)" stroke-dasharray="3 4"/>`;
      const rows = [["first construction", blk, "var(--c1)"], ["amplitudes", (i, e) => e ** i, "var(--muted)"], ["decoder graph", dec, "var(--muted2,#8a63d2)"], ["core graph", core, "var(--accent)"], ["at least", low, "var(--c2)"]];
      const ends = rows.map(r => y(r[1](hi, d))); for (let i = 1; i < rows.length; i++) ends[i] = Math.max(ends[i], ends[i - 1] + 19);
      rows.forEach(([t, f, c], j) => { const pts = []; for (let i = 3; i <= hi; i++) if (f(i, d) > 0) pts.push(`${x(i).toFixed(1)},${y(f(i, d)).toFixed(1)}`);
        b += `<polyline points="${pts.join(" ")}" fill="none" stroke="${c}" stroke-width="2.6" ${j === 1 ? 'stroke-dasharray="6 5"' : ""}/>` + (f(n, d) > 0 ? `<circle cx="${x(n)}" cy="${y(f(n, d))}" r="5" fill="${c}"/>` : "")
          + `<circle cx="480" cy="${ends[j]}" r="5" fill="${c}"/>` + T(491, ends[j] + 5, t, "", "start"); });
      return `<div class="ds">${svg(w, h, b, "growth of the bounds")}</div><div class="dc">${range(u + "n", fix ? "qubits n" : "qudits n", n, 3, hi)}${fix ? "" : range(u + "d", "levels d", d, 2, 8)}</div>
<div class="dr">For ${n} ${fix ? "qubits" : "qudits"}: ${fmt(d ** n)} amplitudes, at least ${fmt(low(n, d))} ancillas needed, ${fmt(known[n + "," + d] || Math.min(dec(n, d), blk(n, d), core(n, d) || Infinity))} are enough.</div>`;
    }, (k, v) => { s[k.at(-1)] = v; });
  },
};
for (const el of $$("[data-viz]")) { const keep = el.innerHTML; try { VIZ[el.dataset.viz](el); } catch (e) { el.innerHTML = keep; el.className = ""; console.error(e); } }
}

/* Inline formulas cannot wrap. Mark the ones wider than their column, so the page itself never scrolls sideways. */
(() => {
  const inline = 'mjx-container:not([display="true"])';
  const mark = () => {
    const all = [...document.querySelectorAll(inline)].filter(e => !e.closest('.tw, table, svg'));
    all.forEach(e => e.classList.remove('wide'));
    const wide = all.filter(e => {
      const box = e.closest('p, li, dd, dt, figcaption, summary, div, section');
      if (!box || !box.clientWidth) return false;
      const c = getComputedStyle(box);
      return e.getBoundingClientRect().width > box.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight);
    });
    wide.forEach(e => e.classList.add('wide'));
  };
  let t;
  const later = () => { clearTimeout(t); t = setTimeout(mark, 150); };
  addEventListener('load', () => {
    const p = window.MathJax && MathJax.startup && MathJax.startup.promise;
    if (p) p.then(mark); else later();
  });
  addEventListener('resize', later);
  document.addEventListener('toggle', later, true);
})();
