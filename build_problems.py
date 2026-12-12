"""Build problems/<id>.html (one page per map node) from claims.json and trajectories.json.

Run from the repository root:  python3 build_problems.py
"""
import html
import json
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
}
STAGES = {
    "precursor": "Precursor",
    "origin": "Origin",
    "development": "Development",
    "evidence": "Evidence",
    "setback": "Setback",
    "current": "Where it stands",
}


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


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


def cite(p, link=True):
    title = f"<i>{esc(p['title'])}</i>"
    if link and p.get("url"):
        title = f'<a href="{esc(p["url"])}" target="_blank" rel="noopener">{title}</a>'
    venue = f" {esc(p['venue'])}" if p.get("venue") else ""
    return f"{esc(p['authors'])} ({esc(p['year'])}). {title}.{venue}"


HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="style.css">
</head>
<body>
"""


def node_page(c, traj, papers, by_id):
    t = traj.get(c["id"])
    cat = CATS.get(c["category"], c["category"])
    out = [HEAD.format(title=esc(c["label"]) + " · Quantum experiments")]
    out.append('<nav class="crumbs wrap"><a href="../index.html?node=' + esc(c["id"]) +
               '">← Show on the map</a><a href="index.html">All problems</a></nav>')
    out.append('<header class="mast wrap">')
    out.append(f'<div class="eyebrow">{esc(cat)} · research trajectory</div>')
    out.append(f'<h1>{esc(c["label"])}</h1>')
    out.append(f'<p class="claim">{esc(c["title"])}</p>')
    out.append(f'<div class="meta-row">{status_pill(c["status"])}'
               f'<span class="hint">{esc(STATUS[c["status"]][1])}</span></div>')
    out.append('</header><main class="wrap page">')

    if t and t.get("overview"):
        out.append(f'<section><h2>The question</h2><p class="lede">{esc(t["overview"])}</p></section>')

    if t and t.get("steps"):
        out.append('<section><h2>Trajectory</h2>')
        # status path summary, e.g. Claimed -> Partial
        path = []
        for s in t["steps"]:
            st = None if s.get("stage") == "precursor" else s.get("status")
            if st in STATUS and (not path or path[-1] != st):
                path.append(st)
        if len(path) > 1:
            out.append('<p class="path">' + ' <span class="arr">→</span> '.join(status_pill(p) for p in path) + '</p>')
        out.append('<ol class="traj">')
        shown = set()
        for s in t["steps"]:
            src = ""
            if s.get("paper") and s["paper"] in papers:
                if s["paper"] not in shown:
                    src = cite(papers[s["paper"]])
                shown.add(s["paper"])
            elif s.get("ref"):
                src = cite(s["ref"])
            st = None if s.get("stage") == "precursor" else s.get("status")
            out.append('<li>')
            out.append(f'<div class="yr">{esc(s.get("year", ""))}</div>')
            out.append(f'<div class="dot">{mark(st, 5) if st in STATUS else ""}</div>')
            out.append('<div class="body">')
            out.append(f'<div class="stage">{esc(STAGES.get(s.get("stage"), s.get("stage", "")))}'
                       f'{" · " + esc(STATUS[st][0]) if st in STATUS else ""}</div>')
            out.append(f'<p>{esc(s.get("text", ""))}</p>')
            if src:
                out.append(f'<div class="src">{src}</div>')
            out.append('</div></li>')
        out.append('</ol></section>')

    out.append('<section><h2>Where it stands</h2><dl class="facts">')
    if c.get("known"):
        out.append(f'<div><dt>What is known</dt><dd>{esc(c["known"])}</dd></div>')
    if c.get("unknown"):
        out.append(f'<div><dt>What is not</dt><dd>{esc(c["unknown"])}</dd></div>')
    if c.get("evidence"):
        out.append(f'<div><dt>Evidence</dt><dd><blockquote>{esc(c["evidence"])}</blockquote></dd></div>')
    out.append('</dl></section>')

    if t and t.get("outlook"):
        out.append(f'<section><h2>What would move it next</h2><p>{esc(t["outlook"])}</p></section>')

    rel = [r for r in c.get("related", []) if r in by_id and r != c["id"]]
    if rel:
        out.append('<section><h2>Connected problems</h2><ul class="rel">')
        for r in rel:
            rc = by_id[r]
            out.append(f'<li><a href="{esc(r)}.html">{mark(rc["status"], 4)}<span>{esc(rc["label"])}</span></a></li>')
        out.append('</ul></section>')

    srcs = [papers[k] for k in c.get("papers", []) if k in papers]
    if srcs:
        out.append('<section><h2>Sources on the map</h2><ul class="srcs">')
        for p in sorted(srcs, key=lambda p: p["year"]):
            out.append(f'<li>{cite(p)}</li>')
        out.append('</ul></section>')

    out.append('</main><footer class="wrap">Trajectories are written from each source\'s abstract, results and outlook, '
               'and from later work found in December 2026. They do not re-derive proofs or re-run simulations.</footer>')
    out.append('</body>\n</html>\n')
    return "\n".join(out)


def index_page(claims, traj):
    out = [HEAD.format(title="Problems · Quantum experiments")]
    out.append('<nav class="crumbs wrap"><a href="../index.html">← Back to the map</a></nav>')
    out.append('<header class="mast wrap"><div class="eyebrow">Frontier map · Quantum state construction</div>'
               '<h1>Problems</h1><p class="claim">One page per node on the map, tracing how each claim or question '
               'was posed, developed and where it stands now.</p>'
               f'<div class="meta-row"><span class="hint">{len(claims)} pages</span></div></header>')
    out.append('<main class="wrap page"><div class="cols">')
    for k, name in CATS.items():
        lst = [c for c in claims if c["category"] == k]
        if not lst:
            continue
        out.append(f'<div><h4>{esc(name)} · {len(lst)}</h4><ul>')
        for c in lst:
            out.append(f'<li><a href="{esc(c["id"])}.html">{mark(c["status"], 4)}<span>{esc(c["title"])}</span></a></li>')
        out.append('</ul></div>')
    out.append('</div></main></body>\n</html>\n')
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
.rel a{display:inline-grid;grid-template-columns:14px 1fr;gap:8px;align-items:center;text-decoration:none;color:var(--ink)}
.rel a:hover span{color:var(--accent)}
.srcs li{font-size:14px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:24px;padding-block:24px}
.cols h4{font-size:12px;font-family:var(--f-mono);text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:0 0 8px;font-weight:500}
.cols ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.cols a{display:grid;grid-template-columns:14px 1fr;gap:8px;align-items:start;text-decoration:none;color:var(--ink);font-size:14px;line-height:1.4}
.cols a svg{margin-top:2px}
.cols a:hover span{color:var(--accent)}
footer{padding-block:20px 36px;color:var(--muted);font-size:12px}
@media (max-width:600px){.traj li{grid-template-columns:44px 18px minmax(0,1fr)}.traj li::before{left:61px}}
"""


def main():
    d = json.loads((ROOT / "claims.json").read_text())
    tp = ROOT / "trajectories.json"
    traj = json.loads(tp.read_text()) if tp.exists() else {}
    papers = {p["key"]: p for p in d["papers"]}
    by_id = {c["id"]: c for c in d["claims"]}
    OUT.mkdir(exist_ok=True)
    (OUT / "style.css").write_text(CSS)
    for c in d["claims"]:
        (OUT / f"{c['id']}.html").write_text(node_page(c, traj, papers, by_id))
    (OUT / "index.html").write_text(index_page(d["claims"], traj))
    missing = [c["id"] for c in d["claims"] if c["id"] not in traj]
    print(f"wrote {len(d['claims'])} pages + index; missing trajectories: {len(missing)}")


if __name__ == "__main__":
    main()
