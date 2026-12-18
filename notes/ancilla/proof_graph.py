"""Draw the proof map (dependency graph) of notes/ancilla/index.html.

Edit NODES and EDGES as the proof develops, then run from the repository root:
    python3 notes/ancilla/proof_graph.py
The SVG is written into index.html between the proof-graph markers.

Columns run left to right: inputs -> lemmas and steps -> results and routes -> goals.
Statuses:
  definition  part of the model
  proved      complete argument on the page
  sketch      argument written, details still to fill in
  verify      relies on an outside result that has not been checked in graph form yet
  evidence    numerical, not a proof
  open        question or route not yet worked out
  target      statement we expect once its inputs are proved
  goal        the hypotheses H and H'
  external    published result used as an input
"""
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "index.html"

# id: (column, title, subtitle, status, anchor on the page)
NODES = {
    "def":   (0, "Definitions 1–2", "graph model, matching sum (1)", "definition", "def1"),
    "dvc":   (0, "3-qubit SLOCC classes", "Dür, Vidal, Cirac 2000", "external", "refs"),
    "ver":   (0, "4-qubit SLOCC families", "Verstraete et al. 2002", "external", "refs"),

    "l1":    (1, "Lemma 1", "parity, k → k+2 monotone", "proved", "lemma1"),
    "l2":    (1, "Lemma 2", "local linear maps preserve R", "proved", "lemma2"),
    "l5":    (1, "Lemma 5", "selector block: split terms cancel", "proved", "lemma5"),
    "l7":    (1, "Lemma 7", "project a system vertex → ancilla", "proved", "lemma7"),
    "gauge": (1, "Vertex-scaling gauge", "fibres have dim ≥ n+k−1", "proved", "prop4"),
    "num":   (1, "Generic-dimension numerics", "all n+k ≤ 10", "evidence", "numtable"),

    "p3":    (2, "Proposition 3", "κ(1)=1, κ(2)=0, κ(3)=1", "proved", "prop3"),
    "n4":    (2, "Is κ(4) = 0?", "every 4-qubit state, no ancilla", "open", "small"),
    "th6":   (2, "Theorem 6", "ψ ∈ R(n, n·rank ψ), n even", "proved", "theorem6"),
    "c8":    (2, "Corollary 8", "κ(n) ≤ n·2ⁿ⁻¹ (n even)", "proved", "cor8"),
    "p4":    (2, "Proposition 4", "κ(n) ≳ 2^((n+1)/2)", "proved", "prop4"),
    "conj":  (2, "Gauge-only conjecture", "generic dim = min(2ⁿ, p−n−k+1)", "open", "numtable"),
    "imp":   (2, "Sharper upper bound", "share helpers, use system edges", "open", "gap"),

    "H":     (3, "H: existence", "proved for all n (Cor. 8)", "proved", "hypothesis"),
    "Hp":    (3, "H′: growth of κ(n)", "2^((n+1)/2) ≲ κ(n) ≤ n·2ⁿ⁻¹", "goal", "hypothesis"),
}

# (source, target, kind, label); kind 'uses' = used in a proof, 'alt' = alternative route / suggests
EDGES = [
    ("def", "l1", "uses", ""), ("def", "l2", "uses", ""), ("def", "l5", "uses", ""), ("def", "l7", "uses", ""),
    ("def", "gauge", "uses", ""),
    ("l1", "p3", "uses", ""), ("l2", "p3", "uses", ""), ("dvc", "p3", "uses", ""),
    ("l2", "n4", "uses", ""), ("ver", "n4", "uses", ""), ("num", "n4", "alt", "generic case"),
    ("l5", "th6", "uses", ""),
    ("th6", "c8", "uses", ""), ("l7", "c8", "uses", "odd n"), ("l1", "c8", "uses", ""),
    ("gauge", "p4", "uses", ""), ("gauge", "conj", "uses", ""), ("num", "conj", "alt", "suggests"),
    ("th6", "imp", "alt", "baseline"),
    ("c8", "H", "uses", "all n"), ("p3", "H", "uses", "exact for n ≤ 3"),
    ("c8", "Hp", "uses", "upper"), ("p4", "Hp", "uses", "lower"), ("conj", "Hp", "alt", "generic"),
    ("n4", "Hp", "alt", "κ(4)"), ("imp", "Hp", "alt", "close the gap"),
]

STATUS_LABEL = {
    "definition": "Definition", "proved": "Proved", "sketch": "Sketch", "verify": "To verify",
    "evidence": "Numerical evidence", "open": "Open", "target": "Target", "goal": "Goal", "external": "Published input",
}

COL_X = [4, 262, 528, 818]
COL_W = [190, 196, 206, 178]
BOX_H = 44
GAP = 14
TOP = 30


def layout():
    pos = {}
    cols = {}
    for nid, (c, *_rest) in NODES.items():
        cols.setdefault(c, []).append(nid)
    height = max(len(v) for v in cols.values()) * (BOX_H + GAP) - GAP
    for c in (0, 1, 2):
        ids = cols[c]
        h = len(ids) * (BOX_H + GAP) - GAP
        y0 = TOP + (height - h) / 2
        for i, nid in enumerate(ids):
            pos[nid] = (COL_X[c], y0 + i * (BOX_H + GAP))
    # goals: barycentre of their sources, then push apart
    goal_y = {}
    for nid in cols[3]:
        ys = [pos[s][1] for s, t, *_ in EDGES if t == nid]
        goal_y[nid] = sum(ys) / len(ys)
    order = sorted(cols[3], key=lambda n: goal_y[n])
    last = -1e9
    for nid in order:
        y = max(goal_y[nid], last + BOX_H + 3 * GAP)
        pos[nid] = (COL_X[3], y)
        last = y
    total = max(y for _, y in pos.values()) + BOX_H + 12
    return pos, max(total, TOP + height + 12)


def svg():
    pos, H = layout()
    W = COL_X[3] + COL_W[3] + 8
    out = [f'<svg class="pg" viewBox="0 0 {W} {H:.0f}" role="img" aria-labelledby="pg-title pg-desc">',
           '<title id="pg-title">Proof map</title>',
           '<desc id="pg-desc">Dependency graph of the definitions, lemmas, steps and results on this page, '
           'from published inputs on the left to the hypotheses H and H prime on the right.</desc>',
           '<defs><marker id="pg-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" class="pg-arrhead"/></marker></defs>']
    for c, name in enumerate(["Inputs", "Lemmas", "Results and open questions", "Goals"]):
        out.append(f'<text class="pg-col" x="{COL_X[c]}" y="14">{name}</text>')
    # ports: spread each node's incoming / outgoing edges along its side, ordered by the other end's height
    def ports(key_self, key_other):
        out = {}
        for nid in NODES:
            es = [e for e in EDGES if e[key_self] == nid and NODES[e[0]][0] != NODES[e[1]][0]]
            es.sort(key=lambda e: pos[e[key_other]][1])
            n = len(es)
            for i, e in enumerate(es):
                out[(e[0], e[1])] = pos[nid][1] + BOX_H / 2 + (0 if n == 1 else (i - (n - 1) / 2) * min(7, (BOX_H - 12) / (n - 1)))
        return out
    p_out, p_in = ports(0, 1), ports(1, 0)
    # edges first, so boxes sit on top; edge labels live in the tooltip
    for s, t, kind, label in EDGES:
        cs = NODES[s][0]
        x1 = pos[s][0] + COL_W[cs]
        y1 = p_out.get((s, t), 0)
        x2 = pos[t][0] - 2
        y2 = p_in.get((s, t), 0)
        if NODES[t][0] == cs:
            # same column: short arc on the left side, from the bottom-left of s to the left edge of t
            xl = pos[s][0]
            y1 = pos[s][1] + BOX_H - 8
            y2 = pos[t][1] + 14
            d = f"M{xl:.1f},{y1:.1f} C{xl - 22:.1f},{y1:.1f} {xl - 22:.1f},{y2:.1f} {xl - 2:.1f},{y2:.1f}"
        else:
            dx = max(40, (x2 - x1) * 0.5)
            d = f"M{x1:.1f},{y1:.1f} C{x1 + dx:.1f},{y1:.1f} {x2 - dx:.1f},{y2:.1f} {x2:.1f},{y2:.1f}"
        tip = f"{NODES[s][1]} → {NODES[t][1]}" + (f" ({label})" if label else "")
        out.append(f'<path class="pg-e pg-{kind}" data-s="{s}" data-t="{t}" d="{d}" marker-end="url(#pg-arr)">'
                   f'<title>{html.escape(tip)}</title></path>')
    for nid, (c, title, sub, st, anchor) in NODES.items():
        x, y = pos[nid]
        w = COL_W[c]
        out.append(f'<a href="#{anchor}" class="pg-n pg-{st}" data-id="{nid}">'
                   f'<title>{html.escape(title)}: {html.escape(sub)} ({STATUS_LABEL[st]})</title>'
                   f'<rect x="{x}" y="{y:.1f}" width="{w}" height="{BOX_H}" rx="7"/>'
                   f'<text x="{x + 10}" y="{y + 18:.1f}" class="pg-t">{html.escape(title)}</text>'
                   f'<text x="{x + 10}" y="{y + 34:.1f}" class="pg-s">{html.escape(sub)}</text></a>')
    out.append('</svg>')
    return "\n".join(out)


def legend():
    used = {v[3] for v in NODES.values()}
    items = [k for k in STATUS_LABEL if k in used]
    parts = [f'<span class="pg-key pg-{k}"><i></i>{STATUS_LABEL[k]}</span>' for k in items]
    parts.append('<span class="pg-key"><svg width="26" height="8"><path d="M1,4H25" class="pg-e pg-uses"/></svg>used in proof</span>')
    parts.append('<span class="pg-key"><svg width="26" height="8"><path d="M1,4H25" class="pg-e pg-alt"/></svg>suggests or would sharpen</span>')
    return '<div class="pg-legend">' + "".join(parts) + '</div>'


def main():
    block = ("<!-- proof-graph:start (generated by proof_graph.py; edit NODES/EDGES there) -->\n"
             f'<div class="pg-wrap">{svg()}</div>\n{legend()}\n'
             "<!-- proof-graph:end -->")
    s = PAGE.read_text()
    pat = re.compile(r"<!-- proof-graph:start.*?<!-- proof-graph:end -->", re.S)
    if not pat.search(s):
        raise SystemExit("proof-graph markers not found in index.html")
    PAGE.write_text(pat.sub(lambda m: block, s))
    print(f"proof map: {len(NODES)} nodes, {len(EDGES)} edges")


if __name__ == "__main__":
    main()
