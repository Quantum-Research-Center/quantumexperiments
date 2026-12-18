"""Draw the definition figures of the ancilla page and write them into index.html.

Each figure sits between <!-- fig:NAME:start --> and <!-- fig:NAME:end --> markers.
Run:  python3 notes/ancilla/figures.py
"""
import math
import pathlib
import re

PAGE = pathlib.Path(__file__).with_name("index.html")

R_SYS = 14  # system vertex radius
A_HALF = 12  # half side of an ancilla square


# ---------- primitives ----------

def vertex(x, y, label, kind="sys", cls=""):
    if kind == "sys":
        shape = f'<circle cx="{x}" cy="{y}" r="{R_SYS}" class="fv-sys {cls}"/>'
    else:
        shape = (f'<rect x="{x - A_HALF}" y="{y - A_HALF}" width="{2 * A_HALF}" height="{2 * A_HALF}" '
                 f'rx="4" class="fv-anc {cls}"/>')
    return shape + f'<text x="{x}" y="{y + 4.5}" class="fv-lab">{label}</text>'


def _bez(p0, p1, p2):
    """Split a quadratic Bezier at t = 1/2; return the two halves as path strings."""
    m01 = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    m12 = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    mid = ((m01[0] + m12[0]) / 2, (m01[1] + m12[1]) / 2)
    f = lambda p: f"{p[0]:.1f},{p[1]:.1f}"
    return (f"M{f(p0)} Q{f(m01)} {f(mid)}", f"M{f(mid)} Q{f(m12)} {f(p2)}", mid)


def edge(p, q, cu, cv, offset=0.0, cls=""):
    """Edge from p (colour cu at p) to q (colour cv at q), bent sideways by `offset`.
    Each half is drawn in the colour of the vertex it touches."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    ctrl = ((p[0] + q[0]) / 2 + 2 * offset * nx, (p[1] + q[1]) / 2 + 2 * offset * ny)
    a, b, _ = _bez(p, ctrl, q)
    return (f'<path d="{a}" class="fe c{cu} {cls}"/>'
            f'<path d="{b}" class="fe c{cv} {cls}"/>')


def line(p, q, cls):
    return f'<line x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}" class="{cls}"/>'


def text(x, y, s, cls="ft", anchor="middle"):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{s}</text>'


def sub(base, s, rest=""):
    """base with subscript s, then rest (SVG has no reliable baseline-shift)."""
    return f'{base}<tspan dy="4" font-size="9">{s}</tspan><tspan dy="-4">{rest}</tspan>'


def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" '
            f'style="max-width:{w}px">{body}</svg>')


def legend(items):
    out = []
    for kind, label in items:
        if kind in ("c0", "c1"):
            sw = f'<svg width="26" height="10"><line x1="1" y1="5" x2="25" y2="5" class="fe {kind}"/></svg>'
        elif kind == "sys":
            sw = f'<svg width="18" height="18"><circle cx="9" cy="9" r="7" class="fv-sys"/></svg>'
        else:
            sw = f'<svg width="18" height="18"><rect x="2" y="2" width="14" height="14" rx="3" class="fv-anc"/></svg>'
        out.append(f'<span>{sw}{label}</span>')
    return '<div class="fig-legend">' + "".join(out) + "</div>"


# ---------- Figure 1: Definition 1 ----------

def fig_def1():
    P = {"1": (160, 62), "2": (420, 62), "a": (160, 222), "b": (420, 222)}
    b = []
    # system-system: all four colour pairs
    for i, (cu, cv) in enumerate([(0, 0), (0, 1), (1, 0), (1, 1)]):
        b.append(edge(P["1"], P["2"], cu, cv, offset=(i - 1.5) * 17))
    # system-ancilla: colour 0 or 1 at the system end, always 0 at the ancilla
    b.append(edge(P["1"], P["a"], 0, 0, offset=-9))
    b.append(edge(P["1"], P["a"], 1, 0, offset=9))
    b.append(edge(P["2"], P["b"], 0, 0, offset=9))
    b.append(edge(P["2"], P["b"], 1, 0, offset=-9))
    b.append(edge(P["1"], P["b"], 1, 0))
    b.append(edge(P["2"], P["a"], 0, 0))
    # ancilla-ancilla
    b.append(edge(P["a"], P["b"], 0, 0))
    for k, (x, y) in P.items():
        b.append(vertex(x, y, k, "sys" if k in "12" else "anc"))
    # annotations
    b.append(text(290, 18, sub("τ", "12", " ∈ ℂ²⊗ℂ²: one edge per colour pair"), "ft-note"))
    b.append(text(138, 140, sub("τ", "1a", " ∈ ℂ²"), "ft-note", "end"))
    b.append(text(138, 156, "two edges", "ft-note", "end"))
    b.append(text(442, 140, sub("τ", "2b", " ∈ ℂ²"), "ft-note", "start"))
    b.append(text(442, 156, "two edges", "ft-note", "start"))
    b.append(text(290, 254, sub("τ", "ab", " ∈ ℂ: one weight"), "ft-note"))
    body = "".join(b)
    return (
        '<figure class="fig">'
        + svg(580, 264, body, "Example quantum graph with two system vertices and two ancillas")
        + legend([("sys", "system vertex (colours 0, 1)"), ("anc", "ancilla (detected in colour 0)"),
                  ("c0", "colour 0 at that end"), ("c1", "colour 1 at that end")])
        + '<figcaption>Definition 1 for \\(n = 2\\), \\(k = 2\\). An edge is drawn in two halves, each in the '
          'colour it carries at the vertex it touches, so an edge with two different halves is bichromatic. '
          'Between two system vertices there can be one edge per colour pair; these four weights form '
          '\\(\\tau_{12}\\). An ancilla end is always colour 0, so a system–ancilla pair has at most two '
          'edges and an ancilla–ancilla pair at most one.</figcaption></figure>'
    )


# ---------- Figure 2: Definition 2 ----------

SQ = {"1": (32, 30), "2": (128, 30), "3": (32, 120), "a": (128, 120)}
PAIRS = [("1", "2"), ("1", "3"), ("1", "a"), ("2", "3"), ("2", "a"), ("3", "a")]


def mini_graph(bold):
    b = []
    for u, v in PAIRS:
        on = (u, v) in bold
        b.append(line(SQ[u], SQ[v], "fm-on" if on else "fm-off"))
    for k, (x, y) in SQ.items():
        b.append(vertex(x, y, k, "anc" if k == "a" else "sys"))
    return svg(160, 150, "".join(b), "matching")


def fig_def2():
    panels = [
        ([("1", "2"), ("3", "a")], "\\(\\tau_{12}\\otimes\\tau_{3a}\\)"),
        ([("1", "3"), ("2", "a")], "\\(\\tau_{13}\\otimes\\tau_{2a}\\)"),
        ([("2", "3"), ("1", "a")], "\\(\\tau_{23}\\otimes\\tau_{1a}\\)"),
    ]
    items = ['<div class="fig-cell">' + mini_graph(PAIRS) + '<div class="fig-cap">\\(G\\)</div></div>',
             '<div class="fig-op">\\(\\leadsto\\)</div>']
    for i, (bold, cap) in enumerate(panels):
        if i:
            items.append('<div class="fig-op">+</div>')
        items.append('<div class="fig-cell">' + mini_graph(bold) + f'<div class="fig-cap">{cap}</div></div>')
    return (
        '<figure class="fig"><div class="fig-row">' + "".join(items) + '</div>'
        '<figcaption>Definition 2 for \\(n = 3\\), \\(k = 1\\). The four vertices \\(\\{1,2,3,a\\}\\) have '
        'three perfect matchings (bold). Each contributes the tensor product of its edge tensors, and '
        '\\(\\psi_G\\) is their sum. This is the formula used in Proposition 3. Contracting the ancilla '
        'leg against colour 0 is already built into \\(\\tau_{3a}, \\tau_{2a}, \\tau_{1a} \\in '
        '\\mathbb C^2\\).</figcaption></figure>'
    )


# ---------- Figure 3: the selector construction ----------

def fig_selector():
    sys_x = [210, 300, 390, 480]
    sy, hy = 50, 236
    blocks = [([60, 125, 190, 255], "B₁: term j = 1"), ([435, 500, 565, 630], "B₂: term j = 2")]
    b = []
    for j, (xs, lab) in enumerate(blocks):
        x0, x1 = xs[0] - 34, xs[-1] + 34
        b.append(f'<rect x="{x0}" y="{hy - 32}" width="{x1 - x0}" height="70" rx="10" class="fblock"/>')
        b.append(text((x0 + x1) / 2, hy + 60, lab, "ft-note"))
    # system -> helper edges (each line stands for the edges carrying a_v^(j))
    for j, (xs, _) in enumerate(blocks):
        for vi, x in enumerate(sys_x):
            for hx in xs:
                hl = (j == 0 and vi == 0)
                b.append(line((x, sy + R_SYS), (hx, hy - A_HALF), f"fsel fsel{j}" + (" fsel-hl" if hl else "")))
    # pair edges with weights -omega^t; n = 4 so m = 2, omega = -1: weights -1, +1
    for xs, _ in blocks:
        for t, w in enumerate(["−1", "+1"]):
            p, q = (xs[2 * t], hy), (xs[2 * t + 1], hy)
            b.append(line(p, q, "fpair"))
            b.append(text((p[0] + q[0]) / 2, hy + 30, w, "ft-w"))
    for vi, x in enumerate(sys_x):
        b.append(vertex(x, sy, str(vi + 1)))
    for j, (xs, _) in enumerate(blocks):
        for i, hx in enumerate(xs):
            b.append(vertex(hx, hy, "", "anc"))
    b.append(text(150, 118, 'edges carrying a<tspan dy="-6" font-size="9">(1)</tspan><tspan dy="10" font-size="9">1</tspan>', "ft-note ft-hl", "end"))
    body = "".join(b)
    return (
        '<figure class="fig">'
        + svg(690, 304, body, "Selector graph for four qubits and two product terms")
        + '<figcaption>The selector graph for \\(n = 4\\) and \\(r = 2\\) terms, '
          '\\(\\psi = a^{(1)}_1\\otimes\\cdots\\otimes a^{(1)}_4 + a^{(2)}_1\\otimes\\cdots\\otimes a^{(2)}_4\\). '
          'Each term has a block of \\(n = 4\\) ancillas joined in \\(m = 2\\) pairs. Here \\(\\omega = -1\\), so '
          'the pair weights are \\(-\\omega^0 = -1\\) and \\(-\\omega^1 = +1\\); for \\(n \\ge 6\\) they are '
          'complex. Each grey line stands for the edges (colour 0 and 1 at \\(v\\)) carrying \\(a^{(j)}_v\\); '
          'the lines from vertex 1 into block \\(B_1\\) are highlighted. There are no system–system edges and '
          'no edges between blocks, so \\(k = nr = 8\\).</figcaption></figure>'
    )


# ---------- Figure 4: mu_i(B) and Lemma 5 ----------

def mini_block(bold, label_w=True):
    xs = [18, 52, 92, 126]
    y = 66
    b = []
    for t, w in enumerate(["−1", "+1"]):
        p, q = (xs[2 * t], y), (xs[2 * t + 1], y)
        b.append(line(p, q, "fpair-on" if t in bold else "fpair-off"))
        if label_w:
            b.append(text((p[0] + q[0]) / 2, y + 28, w, "ft-w"))
    covered = {i for t in bold for i in (2 * t, 2 * t + 1)}
    for i, x in enumerate(xs):
        if i not in covered:  # taken by a system vertex
            b.append(line((x, y - A_HALF), (x, 18), "fstub"))
            b.append(f'<circle cx="{x}" cy="14" r="4" class="fstub-dot"/>')
        b.append(vertex(x, y, "", "anc"))
    return svg(144, 100, "".join(b), "block matching")


def fig_mu():
    cells = [
        ((), "\\(s=4\\): \\(\\mu_0 = 1\\)"),
        ((0,), "\\(s=2\\): \\(-1\\)"),
        ((1,), "\\(s=2\\): \\(+1\\)"),
        ((0, 1), "\\(s=0\\): \\(\\mu_2 = -1\\)"),
    ]
    items = []
    for bold, cap in cells:
        items.append('<div class="fig-cell">' + mini_block(set(bold)) + f'<div class="fig-cap">{cap}</div></div>')
    return (
        '<figure class="fig fig-mu"><div class="fig-row">' + "".join(items) + '</div>'
        '<figcaption>\\(\\mu_i(B)\\) for a block with \\(n = 4\\). Bold pair edges form the matching inside the '
        'block. The ancillas it leaves uncovered (stubs) are the ones taken by the \\(s\\) system vertices '
        'assigned to the block. The two middle panels are the only ways to cover the block when \\(s = 2\\), '
        'and they cancel: \\(\\mu_1 = -1 + 1 = 0\\). So a block is used by all of the system vertices or by '
        'none, which is Lemma 5.</figcaption></figure>'
    )


FIGS = {"def1": fig_def1, "def2": fig_def2, "selector": fig_selector, "mu": fig_mu}


def main():
    s = PAGE.read_text()
    for name, fn in FIGS.items():
        pat = re.compile(rf"(<!-- fig:{name}:start -->).*?(<!-- fig:{name}:end -->)", re.S)
        if not pat.search(s):
            raise SystemExit(f"marker fig:{name} missing in {PAGE}")
        s = pat.sub(lambda m: m.group(1) + "\n" + fn() + "\n" + m.group(2), s)
    PAGE.write_text(s)
    print("figures:", ", ".join(FIGS))


if __name__ == "__main__":
    main()
