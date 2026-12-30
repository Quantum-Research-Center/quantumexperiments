"""Write branches/index.html, the page that lists the active git branches and their pages, with the
roadmap in a side pane, and branches/roadmap.html, the roadmap in full. The roadmap is read from roadmap.json.

Every branch on origin except main is listed. The pages of branch X are the HTML files in
branches/X/ (a "/" in the branch name becomes "-"), named by their <title>. Only pages present
in the working tree are listed, since the site is published from main. To retire a branch,
delete it on origin and run this script again.

Run from the repository root:  python3 build_branches.py
"""
import html
import json
import re
import subprocess
import textwrap
from pathlib import Path
from urllib.parse import quote

from build_problems import HEAD, LOGO, esc, page_path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "branches"
REPO = "https://github.com/Quantum-Research-Center/quantumexperiments"


def branches():
    out = subprocess.run(["git", "ls-remote", "--heads", "origin"], cwd=ROOT,
                         check=True, capture_output=True, text=True, timeout=60).stdout
    names = [line.split("refs/heads/", 1)[1] for line in out.splitlines()]
    return sorted(n for n in names if n != "main")


def pages(folder):
    """(file name, title) of each page: index first, then in the order index.html lists them."""
    files = {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.html"))}
    listed = re.findall(r'<li><a href="([^"#]+\.html)"', files.get("index.html", ""))
    order = dict.fromkeys(["index.html", *listed, *files])
    result = []
    for name in order:
        if name in files:
            m = re.search(r"<title>(.*?)</title>", files[name], re.S)
            title = html.unescape(m.group(1)).split(" · ")[0].strip() if m else name
            result.append((name, title))
    return result


def render(branch):
    slug = branch.replace("/", "-")
    items = "\n".join(
        f'<li><a href="{quote(slug)}/{quote(name)}">{html.escape(title)}</a></li>'
        for name, title in pages(OUT / slug))
    body = f'<ul>\n{items}\n</ul>' if items else "<p>No pages on the site yet.</p>"
    return (f"<section><h2>{html.escape(branch)}</h2>\n{body}\n"
            f'<p class="hint"><a href="{REPO}/tree/{quote(branch)}">Branch on GitHub</a></p></section>')


def questions(road):
    """(number, stage index, question) in reading order."""
    flat = [(i, q) for i, stage in enumerate(road["stages"]) for q in stage["questions"]]
    return [(n, i, q) for n, (i, q) in enumerate(flat, 1)]


def badge(q):
    """Answered questions have the fields "answer" and "left" in place of "have", "first" and "done"."""
    return "Answered" if "answer" in q else "Start here" if q.get("start") else ""


def pane(road):
    """The roadmap as a side pane: the titles only, linked to the full page."""
    out = ['<aside class="pane" aria-labelledby="roadmap"><h2 id="roadmap"><a href="roadmap.html">Roadmap</a></h2>',
           '<p class="hint" style="margin:0">Questions to work on next, based on our results so far.</p>']
    for i, stage in enumerate(road["stages"]):
        out.append(f'<p class="stage">{esc(stage["title"])}</p><ol>')
        for n, _, q in (x for x in questions(road) if x[1] == i):
            start = f' <b class="start">{mark}</b>' if (mark := badge(q)) else ""
            out.append(f'<li><a href="roadmap.html#{q["id"]}"><b class="num">{n}</b>'
                       f'<span>{esc(q["title"])}{start}</span></a></li>')
        out.append("</ol>")
    out.append('<p style="margin:16px 0 0"><a href="roadmap.html">Read the roadmap</a></p></aside>')
    return "\n".join(out)


def flow(road):
    """Diagram: one column per stage, one box per question, an arrow from each question to those that need it."""
    w, h, gx, gy, top = 186, 74, 38, 20, 34
    at, boxes, arrows = {}, [], []
    for n, i, q in questions(road):
        row = sum(1 for c, _ in at.values() if c == i)
        at[q["id"]] = (i, row)
        x, y = i * (w + gx) + 1, top + row * (h + gy)
        lines = textwrap.wrap(q["title"], 21)
        y0 = y + h / 2 + 4.5 - 8.5 * (len(lines) - 1)
        text = "".join(f'<tspan x="{x + 32}" y="{y0 + 17 * k:g}">{esc(t)}</tspan>' for k, t in enumerate(lines))
        state = ' class="answered"' if "answer" in q else ' class="first"' if q.get("start") else ""
        boxes.append(f'<a href="#{q["id"]}"{state}>'
                     f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>'
                     f'<text class="n" x="{x + 11}" y="{y0:g}">{n}</text><text>{text}</text></a>')
    for _, _, q in questions(road):
        for need in q.get("needs", []):
            (c1, r1), (c2, r2) = at[need], at[q["id"]]
            y1, y2 = (top + r * (h + gy) + h / 2 for r in (r1, r2))
            if c1 == c2:        # next box down in the same column
                x = c1 * (w + gx) + w / 2
                d = f"M{x},{y1 + h / 2}V{y2 - h / 2 - 2}"
            else:               # along the row, then up or down in the gap before the target
                x1, x2 = c1 * (w + gx) + w + 1, c2 * (w + gx) - 1
                d = f"M{x1},{y1}H{x2 - gx / 2}V{y2}H{x2}"
            arrows.append(f'<path d="{d}" marker-end="url(#tip)"/>')
    heads = "".join(f'<text class="head" x="{i * (w + gx) + 1}" y="16">{esc(s["title"])}</text>'
                    for i, s in enumerate(road["stages"]))
    cols, rows = len(road["stages"]), 1 + max(r for _, r in at.values())
    return (f'<svg class="flow" viewBox="0 0 {cols * (w + gx) - gx + 2} {top + rows * (h + gy) - gy + 2}" role="group" '
            'aria-label="The questions by stage, with arrows from a question to those that build on it">'
            '<defs><marker id="tip" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0,0L8,4L0,8Z"/></marker></defs>{heads}{"".join(arrows)}{"".join(boxes)}</svg>')


MATHJAX = r"""<script>
window.MathJax = {tex: {inlineMath: [["\\(", "\\)"]], displayMath: [["\\[", "\\]"]]}};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
</head>"""


def roadmap_page(road):
    claims = {c["id"]: c for c in json.loads((ROOT / "claims.json").read_text(encoding="utf-8"))["claims"]}
    number = {q["id"]: (n, q) for n, _, q in questions(road)}
    out = [HEAD.format(title="Roadmap · Quantum experiments", css="../problems/style.css", root="../")
           .replace("</head>", MATHJAX),
           '<nav class="crumbs wrap">' + LOGO + '<a href="index.html">← Active branches</a><a href="../index.html">The map</a></nav>',
           '<header class="mast wrap"><div class="eyebrow">Quantum experiments</div><h1>Roadmap</h1>'
           f'<p class="claim">{esc(road["goal"])}</p>'
           f'<div class="meta-row"><span class="hint">{len(number)} questions in {len(road["stages"])} stages. '
           f'{sum("answer" in q for _, q in number.values())} answered. Updated {esc(road["updated"])}.</span></div></header>',
           '<main class="wrap page">',
           '<section><h2>The order of work</h2><p>Questions marked “Start here” come first. Faded questions are answered. '
           'An arrow means that a question builds on an earlier one. The others can be taken in any order.</p>'
           + flow(road) + '</section>']
    for i, stage in enumerate(road["stages"]):
        out.append(f'<section><h2>{esc(stage["title"])}</h2><p style="margin:0">{esc(stage["text"])}</p>')
        for n, _, q in (x for x in questions(road) if x[1] == i):
            tags = [f'<span class="kind">{esc(q["kind"])}</span>']
            if badge(q):
                tags.insert(0, f'<b class="start">{badge(q)}</b>')
            for need in q.get("needs", []):
                m, other = number[need]
                tags.append(f'<span class="hint">Builds on <a href="#{need}">question {m}</a></span>')
            facts = "".join(f"<div><dt>{name}</dt><dd>{esc(q[key])}</dd></div>" for name, key in (
                ("Why it matters", "why"), ("Answer", "answer"), ("What is left", "left"),
                ("What we have", "have"), ("First step", "first"), ("Answered when", "done")) if key in q)
            links = [f'<a href="../problems/{page_path(claims[c])}">{esc(claims[c]["label"])}</a>' for c in q["nodes"]]
            links += [f'<a href="ancilla/{u}">{esc(t)}</a>' for u, t in q["notes"]]
            out.append(f'<article class="q" id="{q["id"]}"><h3><span class="num">{n}</span>&ensp;{esc(q["title"])}</h3>'
                       f'<p class="tags">{"".join(tags)}</p><dl class="facts">{facts}</dl>'
                       f'<p class="hint">Read more: {" · ".join(links)}</p></article>')
        out.append("</section>")
    out.append("</main></body>\n</html>\n")
    return "\n".join(out)


def main():
    road = json.loads((ROOT / "roadmap.json").read_text(encoding="utf-8"))
    (OUT / "roadmap.html").write_text(roadmap_page(road), encoding="utf-8")
    names = branches()
    out = [HEAD.format(title="Active branches · Quantum experiments", css="../problems/style.css", root="../").replace("<body>", '<body class="two">'),
           '<nav class="crumbs wrap">' + LOGO + '<a href="../index.html">← Back to the map</a></nav>',
           '<header class="mast wrap"><div class="eyebrow">Frontier map · Quantum state construction</div>'
           '<h1>Active branches</h1><p class="claim">Work in progress in the repository. Each branch is a '
           'line of research of its own, listed here with its pages.</p></header>',
           '<main class="wrap page"><div class="branches">',
           *(map(render, names) if names else ["<p>No active branches.</p>"]),
           "</div>", pane(road),
           "</main></body>\n</html>\n"]
    (OUT / "index.html").write_text("\n".join(out), encoding="utf-8")
    print("Active branches:", ", ".join(names) or "none")


if __name__ == "__main__":
    main()
