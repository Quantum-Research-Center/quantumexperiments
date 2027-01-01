"""Build one page per map node, grouped in a folder per branch, from claims.json,
trajectories.json and directions.json, and refresh the data inside the map (index.html).

  problems/index.html                  all branches
  problems/<branch>/index.html         the nodes of one branch
  problems/<branch>/<node-id>.html     problem, what is known, what is open, research directions
  problems/<node-id>.html              redirect from the old flat address

Maths in the JSON files is TeX between \\( and \\), set by MathJax on every page; plain() gives its text form for
<title>. The build stops at maths outside TeX.

Run from the repository root:  python3 build_problems.py
"""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "problems"

STATUS = {
    "established": ("Established", "Proved, derived or demonstrated, with a source."),
    "partial": ("Partial", "Settled in some cases only."),
    "conjectured": ("Conjectured", "Stated as a conjecture, not proved in general."),
    "open": ("Open", "Posed as an unresolved question."),
    "claimed": ("Claimed", "A proposal or recent result, not yet independently confirmed."),
    "refuted": ("No-go", "Shown impossible, or the naive statement is false."),
}
CATS = {
    "representation": "Representations",
    "states": "Target states",
    "limits": "Limits & complexity",
    "design": "Design algorithms",
    "understanding": "Extracted concepts",
    "ancilla": "Ancilla project",
}
# Folder for each branch; index.html keeps the same table to build links from the map.
FOLDERS = {
    "representation": "representations",
    "states": "target-states",
    "limits": "limits-and-complexity",
    "design": "design-algorithms",
    "understanding": "extracted-concepts",
    "ancilla": "ancilla-project",
}
KINDS = {
    "theory": "Theory",
    "computation": "Computation",
    "experiment": "Experiment",
    "synthesis": "Synthesis",
}


def page_path(c):
    """Path of a node's page, relative to problems/."""
    return f"{FOLDERS[c['category']]}/{c['id']}.html"


STAGES = {
    "precursor": "Precursor",
    "origin": "Origin",
    "development": "Development",
    "evidence": "Evidence",
    "setback": "Setback",
    "current": "Where it stands",
}


SIGNS = {"eta": "η", "pi": "π", "varepsilon": "ε", "psi": "ψ", "Psi": "Ψ", "phi": "φ", "Phi": "Φ", "rho": "ρ",
         "sigma": "σ", "tau": "τ", "mu": "μ", "kappa": "κ", "alpha": "α", "beta": "β", "hbar": "ℏ", "ell": "ℓ",
         "le": "≤", "ge": "≥", "ne": "≠", "approx": "≈", "sim": "~", "times": "×", "cdot": "·", "pm": "±",
         "otimes": "⊗", "to": "→", "langle": "⟨", "rangle": "⟩", "dagger": "†", "infty": "∞", "lambda": "λ",
         "gamma": "γ", "Gamma": "Γ", "delta": "δ", "Delta": "Δ", "epsilon": "ε", "theta": "θ", "Theta": "Θ",
         "Lambda": "Λ", "nu": "ν", "xi": "ξ", "Sigma": "Σ", "chi": "χ", "omega": "ω", "Omega": "Ω", "Pi": "Π",
         "varphi": "φ", "leq": "≤", "geq": "≥", "neq": "≠", "ll": "≪", "gg": "≫", "equiv": "≡", "cong": "≅",
         "propto": "∝", "mapsto": "↦", "oplus": "⊕", "circ": "°", "partial": "∂", "nabla": "∇", "sum": "∑",
         "prod": "∏", "int": "∫", "subset": "⊂", "subseteq": "⊆", "cap": "∩", "cup": "∪", "dots": "…", "ldots": "…",
         "cdots": "…", "left": "", "right": "", "quad": " ", "displaystyle": "", "in": "∈", "notin": "∉",
         "sqrt": "√", "vee": "∨", "wedge": "∧", "perp": "⊥", "bigoplus": "⊕", "bigotimes": "⊗", "ce": "", "vec": "", "hat": "",
         "bar": "", "tilde": "", "big": "", "mathbf": "", "mathfrak": "", "mathcal": "", "mathbb": "", "mathrm": ""}
TEX = re.compile(r"\\\(.*?\\\)")
# What must not stand outside TeX: mathematical symbols, Greek letters, raised and lowered digits, fractions, single-letter variables.
BARE = re.compile(r"[√∑∏∫∇⊗⊕≤≥≠≈∈∞∂†±×°ℏħΑ-ω²³¹⁰-₟⟨⟩‖^]|[<>]=|->|\$|\b\d/\d|(?<![\w’'.-])[b-gj-ln-rt-z](?!\.?[\w’'-])")
# The maths setting of quantumresearch.center.
MATHJAX = ('<script defer src="https://quantumresearch.center/assets/mathjax-config.js"></script>'
           '<script defer src="https://quantumresearch.center/assets/vendor/mathjax/tex-svg.js"></script>')


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def plain(s):
    """Text form of a string with TeX in it, where HTML cannot go: \\(1/\\sqrt2\\) -> 1/√2. index.html has the same function."""
    def math(m):
        t = re.sub(r"(\\[A-Za-z]+)(?=\\)", r"\1 ", m[1])  # \in\mathcal H: a macro ends where the next begins
        t = re.sub(r"\\[td]?frac ?(\d)(\w)", r"\1/\2", t)
        t = re.sub(r"\\[td]?frac ?\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", t)
        t = re.sub(r"\\sqrt ?\{?(\w+)\}?", r"√\1", t)
        t = re.sub(r"\\(?:ce|text|mathrm|mathbb|mathbf|mathcal|mathsf|operatorname) ?\{?([\w*]+)\}?", r"\1", t)
        t = re.sub(r"\\([A-Za-z]+) ?", lambda n: SIGNS.get(n[1], n[1]), t).replace("^*", "*")
        return re.sub(r"[\\{}_$]", "", re.sub(r"\\[,;]", " ", t))
    return re.sub(r"\\\((.*?)\\\)", math, str(s))


def bare_maths(data, place=""):
    """(where, the words around it) for each text with maths that MathJax would not set."""
    if isinstance(data, str):
        found = BARE.search(TEX.sub(lambda m: " " * len(m[0]), data))
        if found:
            yield place, data[max(0, found.start() - 25):found.end() + 25]
    elif isinstance(data, (dict, list)):
        for k, v in data.items() if isinstance(data, dict) else enumerate(data):
            if k not in ("url", "venue", "authors", "key", "id", "paper"):
                name = v.get("id") or v.get("key") or k if isinstance(v, dict) else k
                yield from bare_maths(v, f"{place}/{name}")


def mark(status, r=5):
    """Inline SVG status mark, matching the map's legend."""
    s, c = r, "var(--ink)"
    shapes = {
        "established": f'<circle r="{s}" style="fill:{c}"/>',
        "partial": f'<circle r="{s}" style="fill:var(--bg);stroke:{c}" stroke-width="1.4"/>'
                   f'<path d="M0,-{s} A{s},{s} 0 0 1 0,{s} Z" style="fill:{c}"/>',
        "conjectured": f'<circle r="{s}" style="fill:var(--bg);stroke:var(--accent)" stroke-width="1.6" stroke-dasharray="2 2"/>',
        "open": f'<circle r="{s}" style="fill:var(--bg);stroke:var(--accent)" stroke-width="2.2"/>',
        "claimed": f'<rect x="-{s*.8}" y="-{s*.8}" width="{s*1.6}" height="{s*1.6}" transform="rotate(45)" '
                   f'style="fill:var(--bg);stroke:var(--accent)" stroke-width="1.6"/>',
        "refuted": f'<path d="M-{s*.8},-{s*.8}L{s*.8},{s*.8}M{s*.8},-{s*.8}L-{s*.8},{s*.8}" '
                   f'style="stroke:{c};fill:none" stroke-width="1.8"/>',
    }
    w = 2 * r + 6
    return (f'<svg width="{w}" height="{w}" viewBox="{-r-3} {-r-3} {w} {w}" aria-hidden="true">'
            f'{shapes.get(status, "")}</svg>')


def status_pill(status):
    name = STATUS[status][0]
    return f'<span class="st st-{status}">{mark(status)} {name}</span>'


def href(p):
    """Link of a source as seen from a node page; the project's own notes are stored relative to the root."""
    return "../../" + p["url"] if p.get("own") else p["url"]


def cite(p, link=True):
    title = f"<i>{esc(p['title'])}</i>"
    if link and p.get("url"):
        title = f'<a href="{esc(href(p))}" target="_blank" rel="noopener">{title}</a>'
    venue = f" {esc(p['venue'])}" if p.get("venue") else ""
    return f"{esc(p['authors'])} ({esc(p['year'])}). {title}.{venue}"


# The center's logo, a link to its home page; the first item in the navigation of every page.
LOGO = ('<a class="site-logo" href="https://quantumresearch.center/">'
        '<svg class="logo-mark" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><rect x="10" y="41" width="2.4" height="18" rx="1.2" opacity=".35"/><rect x="19.5" y="35" width="4" height="30" rx="2" opacity=".6"/><rect x="31" y="28" width="6.5" height="44" rx="3.25"/>'
        '<rect x="45" y="20" width="10" height="60" rx="5" class="logo-peak"/><rect x="62.5" y="28" width="6.5" height="44" rx="3.25"/><rect x="76.5" y="35" width="4" height="30" rx="2" opacity=".6"/><rect x="87.6" y="41" width="2.4" height="18" rx="1.2" opacity=".35"/></svg>'
        '<span class="logo-word"><span class="logo-name">Quantum</span> <span class="logo-sub">Research Center</span></span></a>')

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="{css}">
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/logo.css">
""" + MATHJAX + """
</head>
<body>
"""


def node_page(c, traj, dirs, papers, by_id):
    t = traj.get(c["id"]) or {}
    d = dirs.get(c["id"]) or {}
    folder = FOLDERS[c["category"]]
    cat = CATS.get(c["category"], c["category"])
    out = [HEAD.format(title=esc(plain(c["label"])) + " · Quantum experiments", css="../style.css", root="../../")]
    out.append('<nav class="crumbs wrap">' + LOGO +
               f'<a href="../../index.html?node={esc(c["id"])}">← Show on the map</a>'
               '<a href="../index.html">All problems</a>'
               f'<a href="index.html">{esc(cat)}</a></nav>')
    out.append('<header class="mast wrap">')
    out.append(f'<div class="eyebrow">{esc(cat)}</div>')
    out.append(f'<h1>{esc(c["label"])}</h1>')
    out.append(f'<p class="claim">{esc(c["title"])}</p>')
    out.append(f'<div class="meta-row">{status_pill(c["status"])}'
               f'<span class="hint">{esc(STATUS[c["status"]][1])}</span></div>')
    if c.get("notes"):
        out.append(f'<p class="claim" style="margin-top:12px">In the project notes: '
                   f'<a href="../../{esc(c["notes"])}">{esc(c["notes_title"])}</a></p>')
    toc = [("problem", "The problem"), ("known", "What is known"), ("open", "What is open"),
           ("directions", "Research directions")]
    out.append('<nav class="toc" aria-label="On this page">' +
               "".join(f'<a href="#{k}">{v}</a>' for k, v in toc) + '</nav>')
    out.append('</header><main class="wrap page">')

    # 1. The problem
    out.append('<section id="problem"><h2>The problem</h2>')
    out.append(f'<p class="lede">{esc(t.get("overview") or c["title"])}</p></section>')

    # 2. What is known
    out.append('<section id="known"><h2>What is known</h2>')
    if c.get("known"):
        out.append(f'<p>{esc(c["known"])}</p>')
    if c.get("evidence"):
        out.append(f'<blockquote>{esc(c["evidence"])}</blockquote>')
    if t.get("steps"):
        out.append('<h3>How it got here</h3>')
        path = []
        for s_ in t["steps"]:
            st = None if s_.get("stage") == "precursor" else s_.get("status")
            if st in STATUS and (not path or path[-1] != st):
                path.append(st)
        if len(path) > 1:
            out.append('<p class="path">' + ' <span class="arr">→</span> '.join(status_pill(p) for p in path) + '</p>')
        out.append('<ol class="traj">')
        shown = set()
        for s_ in t["steps"]:
            src = ""
            if s_.get("paper") and s_["paper"] in papers:
                if s_["paper"] not in shown:
                    src = cite(papers[s_["paper"]])
                shown.add(s_["paper"])
            elif s_.get("ref"):
                src = cite(s_["ref"])
            st = None if s_.get("stage") == "precursor" else s_.get("status")
            out.append('<li>')
            out.append(f'<div class="yr">{esc(s_.get("year", ""))}</div>')
            out.append(f'<div class="dot">{mark(st, 5) if st in STATUS else ""}</div>')
            out.append('<div class="body">')
            out.append(f'<div class="stage">{esc(STAGES.get(s_.get("stage"), s_.get("stage", "")))}'
                       f'{" · " + esc(STATUS[st][0]) if st in STATUS else ""}</div>')
            out.append(f'<p>{esc(s_.get("text", ""))}</p>')
            if src:
                out.append(f'<div class="src">{src}</div>')
            out.append('</div></li>')
        out.append('</ol>')
    out.append('</section>')

    # 3. What is open
    out.append('<section id="open"><h2>What is open</h2>')
    if c.get("unknown"):
        out.append(f'<p>{esc(c["unknown"])}</p>')
    if t.get("outlook"):
        out.append(f'<p class="note"><span class="lbl">What would move it</span> {esc(t["outlook"])}</p>')
    if not c.get("unknown") and not t.get("outlook"):
        out.append('<p class="hint">No open question is recorded for this node.</p>')
    out.append('</section>')

    # 4. Research directions
    out.append('<section id="directions"><h2>Research directions</h2>')
    if d.get("summary"):
        out.append(f'<p class="lede">{esc(d["summary"])}</p>')
    if d.get("directions"):
        out.append('<ol class="dirs">')
        for x in d["directions"]:
            kind = KINDS.get(x.get("kind"), "")
            out.append('<li>')
            out.append(f'<div class="dhead"><h3>{esc(x["title"])}</h3>'
                       f'{f"<span class=kind>{esc(kind)}</span>" if kind else ""}</div>')
            out.append(f'<p>{esc(x["text"])}</p>')
            b = [papers[k] for k in x.get("builds_on", []) if k in papers]
            if b:
                out.append('<div class="src">Start from: ' + "; ".join(
                    f'<a href="{esc(href(p))}" target="_blank" rel="noopener">{esc(p.get("short") or p["title"])}</a>'
                    f' ({esc(p["year"])})' for p in b) + '</div>')
            out.append('</li>')
        out.append('</ol>')
    else:
        out.append('<p class="hint">No research directions written yet.</p>')
    out.append('</section>')

    rel = [r for r in c.get("related", []) if r in by_id and r != c["id"]]
    if rel:
        out.append('<section><h2>Connected problems</h2><ul class="rel">')
        for r in rel:
            rc = by_id[r]
            out.append(f'<li><a href="../{page_path(rc)}">{mark(rc["status"], 4)}<span>{esc(rc["label"])}</span>'
                       f'<small>{esc(CATS[rc["category"]])}</small></a></li>')
        out.append('</ul></section>')

    srcs = [papers[k] for k in c.get("papers", []) if k in papers]
    if srcs:
        out.append('<section><h2>Sources on the map</h2><ul class="srcs">')
        for p in sorted(srcs, key=lambda p: p["year"]):
            out.append(f'<li>{cite(p)}</li>')
        out.append('</ul></section>')

    if c["category"] == "ancilla":
        out.append('</main><footer class="wrap">Our own work, written from the project notes. It has not been peer '
                   'reviewed or compared with the literature.</footer>')
    else:
        out.append('</main><footer class="wrap">Written from each source\'s abstract, results and outlook, and from later '
                   'work found up to December 2026. Research directions are suggestions drawn from those sources, not '
                   'results. Nothing here re-derives proofs or re-runs simulations.</footer>')
    out.append('</body>\n</html>\n')
    return "\n".join(out)


def node_list(lst, prefix):
    out = ['<ul class="list">']
    for c in lst:
        out.append(f'<li><a href="{prefix}{esc(c["id"])}.html">{mark(c["status"], 4)}'
                   f'<span><b>{esc(c["label"])}</b>{esc(c["title"])}</span></a></li>')
    out.append('</ul>')
    return out


def redirect_page(c):
    """Stub at the old flat address problems/<id>.html, so existing links reach the page in its folder."""
    url = esc(page_path(c))
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<title>{esc(plain(c["label"]))} · Quantum experiments</title>'
            f'<link rel="icon" href="../assets/icon.svg" type="image/svg+xml">'
            f'<link rel="canonical" href="{url}"><meta http-equiv="refresh" content="0; url={url}">'
            f'<script>location.replace("{url}" + location.hash)</script></head>'
            f'<body><p>This page moved to <a href="{url}">{url}</a>.</p></body></html>\n')


def branch_page(cat, lst):
    name = CATS[cat]
    out = [HEAD.format(title=f"{esc(name)} · Quantum experiments", css="../style.css", root="../../")]
    out.append('<nav class="crumbs wrap">' + LOGO + '<a href="../../index.html">← Back to the map</a>'
               '<a href="../index.html">All problems</a></nav>')
    out.append(f'<header class="mast wrap"><div class="eyebrow">Branch</div><h1>{esc(name)}</h1>'
               f'<div class="meta-row"><span class="hint">{len(lst)} problems</span></div></header>')
    out.append('<main class="wrap page"><section>')
    out += node_list(lst, "")
    out.append('</section></main></body>\n</html>\n')
    return "\n".join(out)


def index_page(claims):
    out = [HEAD.format(title="Problems · Quantum experiments", css="style.css", root="../")]
    out.append('<nav class="crumbs wrap">' + LOGO + '<a href="../index.html">← Back to the map</a></nav>')
    out.append('<header class="mast wrap"><div class="eyebrow">Frontier map · Quantum state construction</div>'
               '<h1>Problems</h1><p class="claim">One page per node on the map: the problem, what is known, '
               'what is open, and research directions to take next.</p>'
               f'<div class="meta-row"><span class="hint">{len(claims)} pages in {len(CATS)} branches</span></div></header>')
    out.append('<main class="wrap page">')
    for k, name in CATS.items():
        lst = [c for c in claims if c["category"] == k]
        if not lst:
            continue
        out.append(f'<section><h2><a href="{FOLDERS[k]}/index.html">{esc(name)}</a> '
                   f'<span class="hint">{len(lst)}</span></h2>')
        out += node_list(lst, f"{FOLDERS[k]}/")
        out.append('</section>')
    out.append('</main></body>\n</html>\n')
    return "\n".join(out)


CSS = """:root{
  --bg:#f5f6f8; --panel:#ffffff; --ink:#191b24; --muted:#5d6273; --line:#d9dce4;
  --accent:#4338ca; --accent-soft:#e7e6fb;
  --f-display:"Literata", Georgia, "Times New Roman", serif;
  --f-body:"Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --f-mono:"JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, monospace;
}
@media (prefers-color-scheme: dark){:root{
  --bg:#12131a; --panel:#1a1c25; --ink:#e7e8ef; --muted:#9aa0b3; --line:#2c2f3c;
  --accent:#a5a0ff; --accent-soft:#2a2850; color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--f-body);font-size:15px;line-height:1.6}
a{color:var(--accent)}
a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:860px;margin:0 auto;padding-inline:max(18px,env(safe-area-inset-left,0px))}
.crumbs{display:flex;gap:18px;padding-top:18px;font-size:13px}
.crumbs a{text-decoration:none}
header.mast{padding-block:18px 20px;border-bottom:1px solid var(--line)}
.eyebrow{font-family:var(--f-mono);font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
h1{font-family:var(--f-display);font-weight:600;font-size:clamp(26px,4vw,36px);margin:4px 0 6px;line-height:1.2;text-wrap:balance;letter-spacing:-.01em}
.claim{color:var(--muted);margin:0;max-width:68ch;font-size:16px}
.meta-row{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-top:12px}
.hint{font-size:13px;color:var(--muted)}
.st{display:inline-flex;align-items:center;gap:6px;font-family:var(--f-mono);font-size:11px;text-transform:uppercase;letter-spacing:.08em;border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:2px 10px 2px 6px}
.page section{padding-block:22px;border-bottom:1px solid var(--line)}
.page h2{font-family:var(--f-display);font-weight:600;font-size:20px;margin:0 0 10px}
.lede{font-size:16px;margin:0;max-width:70ch}
.path{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 14px}
.arr{color:var(--muted)}
.traj{list-style:none;margin:0;padding:0}
.traj li{display:grid;grid-template-columns:52px 20px minmax(0,1fr);gap:10px;position:relative;padding-bottom:18px}
.traj li::before{content:"";position:absolute;left:71px;top:22px;bottom:0;border-left:1px solid var(--line)}
.traj li:last-child::before{display:none}
.traj .yr{font-family:var(--f-mono);font-size:13px;color:var(--accent);font-variant-numeric:tabular-nums;padding-top:1px}
.traj .dot{display:flex;justify-content:center;padding-top:3px}
.traj .stage{font-family:var(--f-mono);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.traj p{margin:2px 0 4px}
.traj .src{font-size:13px;color:var(--muted)}
.facts{margin:0;display:grid;gap:12px}
.facts dt{font-size:11px;font-family:var(--f-mono);text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.facts dd{margin:2px 0 0}
blockquote{margin:0;padding-left:12px;border-left:2px solid var(--line);color:var(--muted);font-size:14px}
.rel,.srcs{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.rel a{display:inline-grid;grid-template-columns:14px auto auto;gap:8px;align-items:center;text-decoration:none;color:var(--ink)}
.rel a:hover span{color:var(--accent)}
.srcs li{font-size:14px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:24px;padding-block:24px}
.cols h4{font-size:12px;font-family:var(--f-mono);text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:0 0 8px;font-weight:500}
.cols ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.cols a{display:grid;grid-template-columns:14px 1fr;gap:8px;align-items:start;text-decoration:none;color:var(--ink);font-size:14px;line-height:1.4}
.cols a svg{margin-top:2px}
.cols a:hover span{color:var(--accent)}
footer{padding-block:20px 36px;color:var(--muted);font-size:12px}
.toc{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:14px;font-size:13px}
.toc a{text-decoration:none}
.page h3{font-family:var(--f-body);font-weight:600;font-size:15px;margin:18px 0 8px}
.page section p{max-width:72ch}
.page h2 a{color:inherit;text-decoration:none}
.page h2 a:hover{color:var(--accent)}
.note{border-left:2px solid var(--accent);padding-left:12px}
.lbl{display:block;font-family:var(--f-mono);font-size:11px;text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.dirs{list-style:none;margin:14px 0 0;padding:0;display:grid;gap:12px;counter-reset:d}
.dirs li{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px 12px 48px;position:relative;counter-increment:d}
.dirs li::before{content:counter(d);position:absolute;left:16px;top:12px;font-family:var(--f-mono);font-size:13px;color:var(--accent)}
.dhead{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 12px}
.dirs h3{margin:0;font-size:15px}
.dirs p{margin:4px 0}
.kind{font-family:var(--f-mono);font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:0 8px}
.rel small{color:var(--muted);font-size:12px;margin-left:6px}
.list{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.list a{display:grid;grid-template-columns:14px 1fr;gap:10px;align-items:start;text-decoration:none;color:var(--ink);font-size:14px;line-height:1.45}
.list a svg{margin-top:3px}
.list b{display:block;font-weight:600}
.list a span{color:var(--muted)}
.list a b{color:var(--ink)}
.list a:hover b{color:var(--accent)}
@media (max-width:600px){.traj li{grid-template-columns:44px 18px minmax(0,1fr)}.traj li::before{left:61px}}

/* Active branches with the roadmap in a side pane, and the roadmap page (build_branches.py) */
.two .wrap{max-width:1100px}
.pane{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px 20px 20px;margin-block:22px}
.pane h2{margin:0 0 4px}
.pane .stage{font-size:13px;font-weight:600;margin:16px 0 4px}
.pane ol{list-style:none;margin:0;padding:0}
.pane li a{display:grid;grid-template-columns:22px 1fr;gap:6px;padding:5px 0;color:var(--ink);text-decoration:none;font-size:14px;line-height:1.4}
.pane li a:hover span{color:var(--accent)}
.num{font-family:var(--f-mono);font-size:13px;color:var(--accent)}
.start{display:inline-block;font-size:11.5px;font-weight:600;line-height:1.5;color:var(--accent);background:var(--accent-soft);border-radius:999px;padding:0 8px;white-space:nowrap}
@media (min-width:900px){
  .two main.page{display:grid;grid-template-columns:minmax(0,1fr) 380px;column-gap:44px;align-items:start}
  .two main.page>.branches section:last-child{border-bottom:0}
}
.flow{display:block;width:100%;height:auto;margin-top:6px}
.flow rect{fill:var(--panel);stroke:var(--line)}
.flow .first rect{stroke:var(--accent);stroke-width:1.8}
.flow .answered{opacity:.5}
.flow a:hover rect{stroke:var(--accent)}
.flow a:focus-visible{outline:none}.flow a:focus-visible rect{stroke:var(--accent);stroke-width:3}
.flow text{font:13px var(--f-body);fill:var(--ink)}
.flow .head{font-weight:600}
.flow .n{font-family:var(--f-mono);fill:var(--accent)}
.flow path{fill:none;stroke:var(--muted);stroke-width:1.4}
.flow marker path{fill:var(--muted);stroke:none}
@media (max-width:700px){.flow{display:none}}
.q{padding-top:20px;margin-top:20px;border-top:1px solid var(--line);scroll-margin-top:12px}
.page .q h3{font-family:var(--f-display);font-size:18px;line-height:1.35;margin:0 0 4px}
.q .tags{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;margin:0 0 14px}
.q .facts dt{font:600 13px/1.5 var(--f-body);text-transform:none;letter-spacing:0;color:var(--ink)}
.q .facts dd{max-width:72ch}
.q>.hint{margin:14px 0 0}
/* A formula wider than a narrow screen scrolls in its own line (the class is set by the site's MathJax configuration) */
.wide-inline{display:inline-block;max-width:100%;overflow-x:auto;overflow-y:hidden}
"""


def refresh_map(d):
    """Put claims.json into index.html, which holds its own copy so that it opens without a server."""
    page = ROOT / "index.html"
    line = "const DATA = " + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + ";"
    text, n = re.subn(r"^const DATA = .*$", lambda m: line, page.read_text(), flags=re.M)
    if n != 1:
        raise SystemExit("could not find the data line in index.html")
    page.write_text(text)


def main():
    d = json.loads((ROOT / "claims.json").read_text())
    traj = json.loads((ROOT / "trajectories.json").read_text())
    dp = ROOT / "directions.json"
    dirs = json.loads(dp.read_text()) if dp.exists() else {}
    road = json.loads((ROOT / "roadmap.json").read_text())
    bad = [f"{name}{where}: maths outside \\( \\): {text!r}" for name, data in (("claims", d), ("trajectories", traj), ("directions", dirs), ("roadmap", road)) for where, text in bare_maths(data)]
    if bad:
        raise SystemExit("\n".join(bad))
    refresh_map(d)
    papers = {p["key"]: p for p in d["papers"]}
    by_id = {c["id"]: c for c in d["claims"]}

    # Rebuild problems/ from scratch so renamed or removed nodes leave no stale pages.
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "style.css").write_text(CSS)
    for cat, folder in FOLDERS.items():
        lst = [c for c in d["claims"] if c["category"] == cat]
        (OUT / folder).mkdir()
        (OUT / folder / "index.html").write_text(branch_page(cat, lst))
        for c in lst:
            (OUT / page_path(c)).write_text(node_page(c, traj, dirs, papers, by_id))
            (OUT / f"{c['id']}.html").write_text(redirect_page(c))
    (OUT / "index.html").write_text(index_page(d["claims"]))

    unplaced = [c["id"] for c in d["claims"] if c["category"] not in FOLDERS]
    no_traj = [c["id"] for c in d["claims"] if c["id"] not in traj]
    no_dirs = [c["id"] for c in d["claims"] if c["id"] not in dirs]
    print(f"wrote {len(d['claims'])} pages in {len(FOLDERS)} folders; "
          f"missing trajectories: {len(no_traj)}, missing directions: {len(no_dirs)}")
    if unplaced:
        raise SystemExit(f"nodes with unknown category: {unplaced}")


if __name__ == "__main__":
    main()
