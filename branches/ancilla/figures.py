"""Draw the figures of the ancilla notes and write them into index.html, reference.html, proof.html, lower.html, qudit.html and sharp.html.

Each figure sits between <!-- fig:NAME:start --> and <!-- fig:NAME:end --> markers.
Run:  python3 branches/ancilla/figures.py
"""
import math
import pathlib
import re
import subprocess
import tempfile

HERE = pathlib.Path(__file__).parent

R_SYS = 14  # system vertex radius
A_HALF = 12  # half side of an ancilla square


# ---------- LaTeX labels ----------
# tex() leaves a placeholder; render_tex() compiles every label with latex + dvisvgm
# (one run for all pages) and replaces the placeholders by glyph <use> groups.
# The glyph outlines go once per page into a hidden <svg> between fig:glyphs markers.

TEX = {}  # LaTeX source -> key
TEX_PREAMBLE = r"""\documentclass{article}
\usepackage{amsmath,amssymb}
\usepackage[active,tightpage]{preview}
\begin{document}
"""


def tex(x, y, src, cls="ft-tex", anchor="middle", size=12, vc=False):
    """LaTeX label `src` (text mode; math in $...$) with its baseline at y,
    or vertically centred on y if vc. size is the font size in px."""
    key = TEX.setdefault(src, f"t{len(TEX)}")
    return f"@@TEX|{key}|{x}|{y}|{cls}|{anchor}|{size}|{int(vc)}@@"


def compile_tex():
    """Return ({key: (x0, y0, w, h, body)}, {glyph_id: path_d})."""
    srcs = list(TEX)
    doc = TEX_PREAMBLE + "".join(f"\\begin{{preview}}{s}\\end{{preview}}\n" for s in srcs) + "\\end{document}\n"
    boxes, glyphs = {}, {}
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        (p / "l.tex").write_text(doc)
        r = subprocess.run(["latex", "-interaction=nonstopmode", "-halt-on-error", "l.tex"],
                           cwd=d, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("latex failed:\n" + r.stdout[-2000:])
        subprocess.run(["dvisvgm", "--no-fonts", "--bbox=preview", "-p1-", "-o", "p%p.svg", "l.dvi"],
                       cwd=d, capture_output=True, check=True)
        width = len(str(len(srcs)))
        for i, s in enumerate(srcs, 1):
            f = p / f"p{i:0{width}d}.svg"
            if not f.exists():
                f = p / f"p{i}.svg"
            svg_s = f.read_text()
            x0, y0, w, h = map(float, re.search(r"viewBox='([^']*)'", svg_s).group(1).split())
            for gid, dd in re.findall(r"<path id='([^']*)' d='([^']*)'/>", svg_s):
                glyphs[gid] = dd
            body = re.search(r"<g id='page\d+'>(.*?)</g>\s*</svg>", svg_s, re.S).group(1)
            body = body.replace("xlink:href", "href").replace("'", '"').strip()
            boxes[TEX[s]] = (x0, y0, w, h, body)
    return boxes, glyphs


def render_tex(page_text, boxes):
    def sub_(mt):
        key, x, y, cls, anchor, size, vc = mt.group(1).split("|")
        x0, y0, w, h, body = boxes[key]
        s = float(size) / 10.0
        dx = {"start": 0, "middle": w / 2, "end": w}[anchor]
        ty = float(y) - (s * (y0 + h / 2) if vc == "1" else 0)
        tx = float(x) - s * (x0 + dx)
        return (f'<g class="{cls}" transform="translate({tx:.2f},{ty:.2f}) scale({s:.3f})">'
                f'{body}</g>')
    return re.sub(r"@@TEX\|([^@]*)@@", sub_, page_text)


def glyph_defs(glyphs):
    paths = "".join(f'<path id="{g}" d="{d}"/>' for g, d in sorted(glyphs.items()))
    return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
            f'<defs>{paths}</defs></svg>')


# ---------- primitives ----------

def vertex(x, y, label, kind="sys", cls=""):
    if kind == "sys":
        shape = f'<circle cx="{x}" cy="{y}" r="{R_SYS}" class="fv-sys {cls}"/>'
    else:
        shape = (f'<rect x="{x - A_HALF}" y="{y - A_HALF}" width="{2 * A_HALF}" height="{2 * A_HALF}" '
                 f'rx="4" class="fv-anc {cls}"/>')
    if not label:
        return shape
    return shape + tex(x, y, f"${label}$", "fv-tex", size=13.5, vc=True)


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


SIZES = {"ft-note": 13.5, "ft-w": 13.5, "ft-ket": 15, "ft-bad": 14}


def text(x, y, s, cls="ft-note", anchor="middle"):
    """A LaTeX label (text mode, math in $...$) with baseline at y."""
    return tex(x, y, s, cls, anchor, SIZES.get(cls.split()[0], 12))


def sub(base, s, rest=""):
    """base with subscript s, then rest (SVG has no reliable baseline-shift)."""
    return f'{base}<tspan dy="4" font-size="9">{s}</tspan><tspan dy="-4">{rest}</tspan>'


def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" '
            f'style="max-width:{w * 1.18:.0f}px">{body}</svg>')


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
    b.append(text(290, 18, r"$|\tau_{12}\rangle$: one edge per $|cc'\rangle$, up to four"))
    b.append(text(140, 136, r"$|\tau_{1a}\rangle = \alpha|00\rangle + \beta|10\rangle$", anchor="end"))
    b.append(text(140, 154, "two edges", anchor="end"))
    b.append(text(440, 136, r"$|\tau_{2b}\rangle = \gamma|00\rangle + \delta|10\rangle$", anchor="start"))
    b.append(text(440, 154, "two edges", anchor="start"))
    b.append(text(290, 254, r"$|\tau_{ab}\rangle = w\,|00\rangle$: a single edge"))
    body = "".join(b)
    return (
        '<figure class="fig">'
        + svg(580, 264, body, "Example quantum graph with two system vertices and two ancillas")
        + legend([("sys", "system vertex (colours 0, 1)"), ("anc", "ancilla (detected in colour 0)"),
                  ("c0", "colour 0 at that end"), ("c1", "colour 1 at that end")])
        + '<figcaption>Definition 1 for \\(n = 2\\), \\(k = 2\\). An edge is drawn in two halves, each in the '
          'colour it carries at the vertex it touches, so an edge with two different halves is bichromatic. '
          'The edges between two vertices together give a two-qubit ket, one amplitude per colour pair. '
          'Between two system vertices there can be four edges. An ancilla end is always colour 0, so a '
          'system–ancilla pair has at most two edges, with kets \\(|00\\rangle\\) and \\(|10\\rangle\\) '
          '(system vertex first), and an ancilla–ancilla pair at most one, with ket \\(|00\\rangle\\).'
          '</figcaption></figure>'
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
        ([("1", "2"), ("3", "a")], "\\(|\\tau_{12}\\rangle|\\tau_{3a}\\rangle\\)"),
        ([("1", "3"), ("2", "a")], "\\(|\\tau_{13}\\rangle|\\tau_{2a}\\rangle\\)"),
        ([("2", "3"), ("1", "a")], "\\(|\\tau_{23}\\rangle|\\tau_{1a}\\rangle\\)"),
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
        'three pairings (bold). Each contributes the product of the two-qubit kets of its two pairs, a state of '
        'all four vertices, and the sum is \\(|\\psi_G\\rangle|0\\rangle_a\\) (rule (1′)). The ancilla factor '
        'is \\(|0\\rangle_a\\) in every term, because \\(a\\) is detected in colour 0: for example '
        '\\(|\\tau_{3a}\\rangle = |t\\rangle_3|0\\rangle_a\\) for some one-qubit ket \\(|t\\rangle\\). '
        'This is the formula used in Proposition 3.</figcaption></figure>'
    )


# =====================================================================
# Chapter figures (proof.html)
# =====================================================================

def dots(x, y):
    return "".join(f'<circle cx="{x + d}" cy="{y}" r="2" fill="currentColor" opacity=".6"/>' for d in (-8, 0, 8))


def cell(svg_html, cap):
    return f'<div class="fig-cell">{svg_html}<div class="fig-cap">{cap}</div></div>'


def op(sym):
    return f'<div class="fig-op">{sym}</div>'


def figure(inner, caption, cls="fig"):
    return f'<figure class="{cls}">{inner}<figcaption>{caption}</figcaption></figure>'


def ch_bundle():
    v, h = (130, 36), (130, 156)
    b = [edge(v, h, 0, 0, offset=14), edge(v, h, 1, 0, offset=-14),
         text(110, 100, r"$\alpha\,|0\rangle_v|0\rangle_h$", "ft-ket", "end"),
         text(150, 100, r"$\beta\,|1\rangle_v|0\rangle_h$", "ft-ket", "start"),
         vertex(*v, "v"), vertex(*h, "h", "anc"),
         tex(285, 96, "$=$", "ft-ket", size=20, vc=True)]
    v2, h2 = (340, 36), (340, 156)
    b += [line((v2[0], v2[1] + R_SYS), (h2[0], h2[1] - A_HALF), "fk"),
          text(356, 80, r"$|\tau_{vh}\rangle = \alpha|0\rangle_v|0\rangle_h + \beta|1\rangle_v|0\rangle_h$", "ft-ket", "start"),
          text(356, 104, r"$\phantom{|\tau_{vh}\rangle} = |a\rangle_v\,|0\rangle_h$", "ft-ket", "start"),
          text(356, 128, r"with $|a\rangle = \alpha|0\rangle + \beta|1\rangle$", "ft-note", "start"),
          vertex(*v2, "v"), vertex(*h2, "h", "anc")]
    return figure(svg(600, 190, "".join(b), "Two edges to an ancilla act as one line carrying a two-qubit ket")
                  + legend([("sys", "system vertex (a qubit)"), ("anc", "ancilla (always colour 0)"),
                            ("c0", "colour 0"), ("c1", "colour 1")]),
                  "Two edges from a qubit \\(v\\) to an ancilla \\(h\\): one with colour 0 at \\(v\\) and weight "
                  "\\(\\alpha\\), one with colour 1 at \\(v\\) and weight \\(\\beta\\), both with colour 0 at \\(h\\). "
                  "Together they carry the two-qubit ket \\(|\\tau_{vh}\\rangle\\) on \\(v\\) and \\(h\\). "
                  "Its ancilla part is always \\(|0\\rangle_h\\), so it is a product \\(|a\\rangle_v|0\\rangle_h\\). "
                  "From here on, a grey line between a qubit and an ancilla means such a pair of edges, "
                  "labelled by its ket.")


def ch_product():
    xs = [60, 180, 300, 420]
    b = []
    for i, x in enumerate(xs):
        b.append(line((x, 36 + R_SYS), (x, 150 - A_HALF), "fm-on"))
        b.append(text(x + 8, 98, rf"$|a_{i + 1}\rangle|0\rangle$", "ft-ket", "start"))
    for i, x in enumerate(xs):
        b += [vertex(x, 36, str(i + 1)), vertex(x, 150, "", "anc")]
    return figure(svg(500, 180, "".join(b), "One product state: each qubit joined to its own ancilla"),
                  "One ancilla per qubit. The only way to pair up everyone is each qubit with the ancilla below it, "
                  "so the graph makes \\(|a_1\\rangle|a_2\\rangle|a_3\\rangle|a_4\\rangle\\) on the qubits, "
                  "with every ancilla in \\(|0\\rangle\\).")


def _blocks2(b, A, B, y, labels, pad=30):
    for xs, lab in ((A, labels[0]), (B, labels[1])):
        x0, x1 = xs[0] - pad, xs[-1] + pad
        b.append(f'<rect x="{x0}" y="{y - 28}" width="{x1 - x0}" height="56" rx="10" class="fblock"/>')
        b.append(text((x0 + x1) / 2, y + 48, lab))


def ch_strand():
    S = [(200, 36), (320, 36)]
    A, B, y = [70, 150], [370, 450], 180
    b = []
    _blocks2(b, A, B, y, [r"block A: lines carry $|a_v\rangle|0\rangle$", r"block B: lines carry $|b_v\rangle|0\rangle$"])
    for sx, sy in S:
        for hx in A + B:
            b.append(line((sx, sy + R_SYS), (hx, y - A_HALF), "fk-faint"))
    b += [line((200, 50), (70, y - A_HALF), "fm-on"), line((320, 50), (150, y - A_HALF), "fm-on")]
    b += [vertex(200, 36, "1"), vertex(320, 36, "2")]
    b += [vertex(x, y, "", "anc") for x in A] + [vertex(x, y, "", "anc", "fv-bad") for x in B]
    b.append(text(410, 140, r"left alone $\times$", "ft-bad"))
    return figure(svg(520, 240, "".join(b), "Two blocks without pair edges: unused ancillas are stranded"),
                  "First try for \\(|a_1\\rangle|a_2\\rangle + |b_1\\rangle|b_2\\rangle\\): one block of ancillas per "
                  "term. If both qubits pick block A (bold), the ancillas of block B have no partner, so this is not a "
                  "perfect matching, and the same happens for every choice. The graph makes nothing.")


def _n2_panel(sel, pair_on, bad=()):
    S = {"1": (85, 30), "2": (155, 30)}
    A, B, y = [22, 98], [142, 218], 140
    b = []
    for xs, lab in ((A, "A"), (B, "B")):
        b.append(f'<rect x="{xs[0] - 22}" y="{y - 24}" width="{xs[1] - xs[0] + 44}" height="50" rx="9" class="fblock"/>')
        b.append(text((xs[0] + xs[1]) / 2, y + 44, lab))
    for s_ in S.values():
        for hx in A + B:
            b.append(line((s_[0], s_[1] + R_SYS), (hx, y - A_HALF), "fk-faint"))
    for xs, key in ((A, "A"), (B, "B")):
        b.append(line((xs[0] + A_HALF, y), (xs[1] - A_HALF, y), "fpair-on" if key in pair_on else "fpair-off"))
        b.append(text((xs[0] + xs[1]) / 2, y + 18, "$w$", "ft-w"))
    for k, hx in sel:
        b.append(line((S[k][0], S[k][1] + R_SYS), (hx, y - A_HALF), "fm-on"))
    for k, p in S.items():
        b.append(vertex(*p, k))
    for hx in A + B:
        b.append(vertex(hx, y, "", "anc", "fv-bad" if hx in bad else ""))
    return svg(240, 196, "".join(b), "two-qubit selector matching").replace('viewBox="0 0 240 196"', 'viewBox="0 0 240 196" style="overflow:visible"')


def ch_n2():
    cells = [
        cell(_n2_panel([("1", 22), ("2", 98)], "B"), "both pick A, B pairs itself:<br>\\(2w\\,|a_1\\rangle|a_2\\rangle\\)"),
        op("+"),
        cell(_n2_panel([("1", 142), ("2", 218)], "A"), "both pick B, A pairs itself:<br>\\(2w\\,|b_1\\rangle|b_2\\rangle\\)"),
        op("+"),
        cell(_n2_panel([("1", 98), ("2", 142)], "", bad=(22, 218)), "one each:<br><span class=\"bad\">an ancilla is left alone, 0</span>"),
    ]
    return figure('<div class="fig-row">' + "".join(cells) + '</div>',
                  "Add one <em>pair edge</em> inside each block, with ket \\(w\\,|0\\rangle|0\\rangle\\) on its two "
                  "ancillas, so an unused block can pair itself off. Each panel shows one perfect matching; the factor "
                  "2 counts the two ways to put qubits 1, 2 on the two ancillas of the chosen block. Splitting the "
                  "qubits between the blocks leaves one ancilla in each block with no partner. (The ancilla factor "
                  "\\(|0000\\rangle\\) is the same in every term and is not written.)", "fig fig-wide")


def ch_mix():
    S = [230, 310, 390, 470]
    A, B, y = [60, 120, 190, 250], [450, 510, 580, 640], 200
    b = []
    _blocks2(b, A, B, y, [r"block A (term $a$)", r"block B (term $b$)"], pad=26)
    for sx in S:
        for hx in A + B:
            b.append(line((sx, 36 + R_SYS), (hx, y - A_HALF), "fk-faint"))
    for xs, on in ((A, 1), (B, 0)):
        for t in range(2):
            p, q = xs[2 * t], xs[2 * t + 1]
            b.append(line((p + A_HALF, y), (q - A_HALF, y), "fpair-on" if t == on else "fpair-off"))
    for sx, hx in ((230, 60), (310, 120), (390, 580), (470, 640)):
        b.append(line((sx, 36 + R_SYS), (hx, y - A_HALF), "fm-on"))
    for i, sx in enumerate(S):
        b.append(vertex(sx, 36, str(i + 1)))
    b += [vertex(x, y, "", "anc") for x in A + B]
    b.append(text(206, 41, r"writes $|a_1\rangle|a_2\rangle$", "ft-ket", "end"))
    b.append(text(494, 41, r"writes $|b_3\rangle|b_4\rangle$", "ft-ket", "start"))
    return figure(svg(700, 260, "".join(b), "Four qubits: a split choice produces a mixed product"),
                  "With four qubits, blocks of four ancillas and two pair edges each, a split choice <em>does</em> "
                  "complete: qubits 1, 2 pick block A, qubits 3, 4 pick block B, and each block pairs off its other "
                  "two ancillas. This matching writes the mixed product \\(|a_1\\rangle|a_2\\rangle|b_3\\rangle|b_4\\rangle\\), "
                  "which is not part of the target.")


def _block4(bold, lab=True, ws=("$-1$", "$+1$")):
    xs, y = [18, 52, 92, 126], 66
    b = []
    for t, w in enumerate(ws):
        p, q = xs[2 * t], xs[2 * t + 1]
        b.append(line((p, y), (q, y), "fpair-on" if t in bold else "fpair-off"))
        if lab:
            b.append(text((p + q) / 2, y + 30, w, "ft-w"))
    covered = {i for t in bold for i in (2 * t, 2 * t + 1)}
    for i, x in enumerate(xs):
        if i not in covered:
            b.append(line((x, y - A_HALF), (x, 18), "fstub"))
            b.append(f'<circle cx="{x}" cy="14" r="4" class="fstub-dot"/>')
        b.append(vertex(x, y, "", "anc"))
    return svg(144, 100, "".join(b), "block of four ancillas")


def ch_cancel():
    cells = [cell(_block4({0}, ws=("$w_0$", "$w_1$")), "first pair left over:<br>weight \\(w_0\\)"), op("+"),
             cell(_block4({1}, ws=("$w_0$", "$w_1$")), "second pair left over:<br>weight \\(w_1\\)")]
    return figure('<div class="fig-row">' + "".join(cells) + '</div>',
                  "Zoom into block A of the previous figure. Two qubits come in (dots); they can land on either pair, "
                  "and the other pair is closed by its pair edge (bold). Both options give the <em>same</em> ket, "
                  "because the ket only records which block each qubit picked. So their weights add: "
                  "\\(w_0 + w_1\\).", "fig fig-mu")


def ch_rule4():
    cells = [
        ((), "all four in:<br>\\(1\\)"), ((0,), "two in:<br>\\(-1\\)"),
        ((1,), "two in:<br>\\(+1\\)"), ((0, 1), "none in:<br>\\((-1)(+1) = -1\\)"),
    ]
    items = [cell(_block4(set(bold)), cap) for bold, cap in cells]
    return figure('<div class="fig-row">' + "".join(items) + '</div>',
                  "The whole story of a four-ancilla block with pair weights \\(-1\\) and \\(+1\\). "
                  "Used by all four qubits: nothing to pair off, factor 1. Used by two: the two middle panels "
                  "cancel. Used by none: both pair edges, factor \\(-1\\). (Used by one or three: an odd number "
                  "of ancillas is left over and cannot be paired, factor 0.)", "fig fig-mu")


def _seat_panel(seats, stage):
    """One block of four ancillas, two qubits. seats = ancilla index of qubits 1, 2.
    stage: "seat" shows the seating, "close" the closing of the empty ancillas."""
    qx, ax, qy, y = [90, 150], [30, 90, 150, 210], 24, 124
    empty = [i for i in range(4) if i not in seats]
    ok = empty[0] // 2 == empty[1] // 2
    b = [f'<rect x="6" y="{y - 24}" width="228" height="48" rx="9" class="fblock"/>']
    if stage == "seat":
        for x in qx:
            for hx in ax:
                b.append(line((x, qy + R_SYS), (hx, y - A_HALF), "fk-faint"))
    for x, i in zip(qx, seats):
        b.append(line((x, qy + R_SYS), (ax[i], y - A_HALF), "fm-on" if stage == "seat" else "fk"))
    for t in range(2):
        on = stage == "close" and ok and empty[0] // 2 == t
        b.append(line((ax[2 * t] + A_HALF, y), (ax[2 * t + 1] - A_HALF, y), "fpair-on" if on else "fpair-off"))
        b.append(text((ax[2 * t] + ax[2 * t + 1]) / 2, y + 40, f"$w_{t}$", "ft-w"))
    b += [vertex(x, qy, str(i + 1)) for i, x in enumerate(qx)]
    for i, x in enumerate(ax):
        bad = stage == "close" and not ok and i in empty
        b.append(vertex(x, y, f"h_{i + 1}", "anc", "fv-bad" if bad else ""))
    what = "seating" if stage == "seat" else ("closing" if ok else "no closing possible")
    return svg(240, 172, "".join(b), f"{what}: qubits 1, 2 on ancillas {seats[0] + 1}, {seats[1] + 1}")


def ch_seatclose():
    def row(seats, c1, c2):
        return ('<div class="fig-row">' + cell(_seat_panel(seats, "seat"), c1) + op("→")
                + cell(_seat_panel(seats, "close"), c2) + "</div>")
    return figure(
        row((0, 1), "<b>seating:</b> 1 on \\(h_1\\), 2 on \\(h_2\\)",
            "<b>closing:</b> \\(h_3, h_4\\) pair up, weight \\(w_1\\)")
        + row((0, 2), "<b>seating:</b> 1 on \\(h_1\\), 2 on \\(h_3\\)",
              '<span class="bad"><b>no closing:</b> \\(h_2, h_4\\) are not joined</span>'),
        "One block with four ancillas, entered by qubits 1 and 2. Left: a seating picks one line (bold) for each "
        "qubit. Right: the closing pairs up the ancillas nobody sat on, using pair edges only. "
        "Top: the empty ancillas form a whole pair, so the closing exists and there is only one. Bottom: the empty "
        "ancillas (red) belong to different pairs, no edge joins them, and this seating is not part of any perfect "
        "matching.", "fig fig-wide fig-seat")


def _two_blocks(closeA, closeB):
    """Blocks A and B (four ancillas each) side by side; qubits 1, 2 sit in A and 3, 4 in B.
    close* = index of the pair that is left empty and closed by its pair edge."""
    xs, y = [18, 52, 92, 126], 66
    b = []
    for dx, closed, name, qs in ((0, closeA, "A", "12"), (176, closeB, "B", "34")):
        b.append(f'<rect x="{dx + 2}" y="{y - 22}" width="140" height="44" rx="8" class="fblock"/>')
        b.append(text(dx + 72, y + 50, f"block {name}"))
        for t, w in enumerate(("$-1$", "$+1$")):
            p_, q_ = dx + xs[2 * t], dx + xs[2 * t + 1]
            b.append(line((p_, y), (q_, y), "fpair-on" if t == closed else "fpair-off"))
            b.append(text((p_ + q_) / 2, y + 32, w, "ft-w"))
        seated = [i for i in range(4) if i // 2 != closed]
        for k, i in enumerate(seated):
            x = dx + xs[i]
            b.append(line((x, y - A_HALF), (x, 22), "fstub"))
            b.append(vertex(x, 12, qs[k]).replace(f'r="{R_SYS}"', 'r="10"'))
        b += [vertex(dx + x, y, "", "anc") for x in xs]
    return svg(320, 124, "".join(b), f"block A closes pair {closeA + 1}, block B closes pair {closeB + 1}").replace(
        'viewBox="0 0 320 124"', 'viewBox="0 -4 320 128"')


def ch_grid():
    w = ("-1", "+1")
    head = ['<div></div>'] + [f'<div class="fg-h">block B closes its {o} pair: \\({w[t]}\\)</div>'
                              for t, o in enumerate(("first", "second"))]
    rows = []
    for a, oa in enumerate(("first", "second")):
        rows.append(f'<div class="fg-h">block A closes its {oa} pair: \\({w[a]}\\)</div>')
        for c in range(2):
            prod = int(w[a]) * int(w[c])
            rows.append(cell(_two_blocks(a, c), f"weight \\(({w[a]})({w[c]}) = {prod:+d}\\)"))
    return figure('<div class="fig-grid">' + "".join(head + rows) + '</div>',
                  "Step 2 for the mixed assignment of section 4: qubits 1, 2 go to block A and qubits 3, 4 to "
                  "block B. Each block independently chooses which of its pairs to close (bold); the qubits sit on "
                  "the other pair, in \\(2!\\) ways per block (one shown). The four combinations are four families "
                  "of perfect matchings, all writing the same ket \\(|a_1\\rangle|a_2\\rangle|b_3\\rangle|b_4\\rangle\\). "
                  "Their total weight is a product of one factor per block: "
                  "\\(W(f) = 2!\\,(-1 + 1)\\cdot 2!\\,(-1 + 1) = N(2)\\,N(2) = 0\\). "
                  "The four weights \\(+1, -1, -1, +1\\) cancel.", "fig fig-gridwrap")


def _roots_panel(m, labels, mid):
    c, R = (100, 100), 62
    b = [f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
         f'orient="auto"><path d="M0,0L10,5L0,10z" class="farr-head"/></marker></defs>',
         line((20, 100), (180, 100), "fax"), line((100, 20), (100, 180), "fax"),
         f'<circle cx="100" cy="100" r="{R}" class="fcirc"/>']
    for t in range(m):
        ang = math.pi + 2 * math.pi * t / m  # w_t = -omega^t
        x, y = c[0] + R * math.cos(ang), c[1] - R * math.sin(ang)
        b.append(f'<line x1="100" y1="100" x2="{x:.1f}" y2="{y:.1f}" class="farr" marker-end="url(#{mid})"/>')
        lx, ly = c[0] + (R + 20) * math.cos(ang), c[1] - (R + 20) * math.sin(ang)
        b.append(tex(round(lx, 1), round(ly, 1), labels[t], "ft-w", size=14, vc=True))
    b.append(f'<circle cx="100" cy="100" r="2.5" fill="currentColor"/>')
    return svg(200, 200, "".join(b), f"pair weights for m = {m}")


def ch_roots():
    cells = [cell(_roots_panel(2, ["$-1$", "$+1$"], "ar2"), "4 qubits, 2 pairs"),
             cell(_roots_panel(3, ["$-1$", r"$-\omega$", r"$-\omega^2$"], "ar3"), "6 qubits, 3 pairs"),
             cell(_roots_panel(4, ["$-1$", "$-i$", "$+1$", "$+i$"], "ar4"), "8 qubits, 4 pairs")]
    return figure('<div class="fig-row">' + "".join(cells) + '</div>',
                  "The pair weights \\(w_t = -\\omega^t\\) drawn in the complex plane, with "
                  "\\(\\omega = e^{2\\pi i/m}\\). They sit symmetrically on the unit circle, so they add up to zero, "
                  "and so do all their products two at a time, three at a time, and so on, except the product of all "
                  "of them. With 2 pairs they are real; from 3 pairs on they must be complex.", "fig fig-wide")


def ch_onefull():
    sys_ = [(250, "1"), (330, "2"), (470, "n")]
    blocks = [([40, 85, 135, 180], r"block 1: pairs itself off, $-1$", False),
              ([270, 315, 385, 430], r"block $j$: takes all $n$ qubits, $n!$ ways", True),
              ([520, 565, 615, 660], r"block $r$: pairs itself off, $-1$", False)]
    y = 210
    b = []
    for xs, lab, hl in blocks:
        x0, x1 = xs[0] - 22, xs[-1] + 22
        b.append(f'<rect x="{x0}" y="{y - 28}" width="{x1 - x0}" height="56" rx="10" class="{"fblock-hl" if hl else "fblock"}"/>')
        b.append(text((x0 + x1) / 2, y + 48, lab))
        for t in range(2):
            p, q = xs[2 * t], xs[2 * t + 1]
            b.append(line((p + A_HALF, y), (q - A_HALF, y), "fpair-off" if hl else "fpair-on"))
    for (sx, _), hx in zip(sys_, [270, 315, 430]):
        b.append(line((sx, 36 + R_SYS), (hx, y - A_HALF), "fm-on"))
    b.append(line((400, 46), (385, y - A_HALF), "fm-on"))
    b.append(dots(400, 36))
    b.append(dots(225, y))
    b.append(dots(475, y))
    for sx, lab in sys_:
        b.append(vertex(sx, 36, lab))
    for xs, _, _ in blocks:
        b += [vertex(x, y, "", "anc") for x in xs]
    return figure(svg(700, 270, "".join(b), "Only matchings where one block takes every qubit survive"),
                  "What survives in general: one block \\(j\\) receives all \\(n\\) qubits and writes term \\(j\\); "
                  "every other block pairs itself off completely. Any matching that splits the qubits between "
                  "blocks has been cancelled.")


def _odd_panel(after):
    b = [f'<rect x="20" y="128" width="220" height="50" rx="10" class="fblock"/>',
         text(130, 157, "rest of the graph")]
    for x in (40, 140):
        b.append(line((x, 36 + R_SYS), (x - 10 + (0 if x == 40 else 20), 128), "fk-faint"))
    p = (210, 36)
    b.append(edge(p, (180, 128), 0, 0, offset=0))
    b.append(edge(p, (232, 128), 0, 0, offset=0))
    if not after:
        b.append(edge(p, (206, 128), 1, 0, offset=0))
    b += [vertex(40, 36, "1"), dots(90, 36), vertex(140, 36, "n")]
    b.append(vertex(*p, "", "anc" if after else "sys"))
    b.append(text(210, 14, "extra qubit" if not after else "now an ancilla"))
    return svg(260, 190, "".join(b), "extra qubit")


def ch_odd():
    cells = [cell(_odd_panel(False), "a graph for \\(|\\psi\\rangle|0\\rangle\\)"), op("→"),
             cell(_odd_panel(True), "delete its colour-1 edges:<br>a graph for \\(|\\psi\\rangle\\)")]
    return figure('<div class="fig-row">' + "".join(cells) + '</div>',
                  "Odd \\(n\\). Build the graph for \\(|\\psi\\rangle|0\\rangle\\), which has an even number of qubits. "
                  "Then delete every edge with colour 1 (orange) at the extra qubit. What remains are exactly the "
                  "matchings in which the extra qubit shows 0, and those make \\(|\\psi\\rangle\\). The extra vertex "
                  "now only ever shows colour 0, which is what an ancilla is.", "fig fig-wide")


def selector_svg(labels, hl_label):
    sys_x = [210, 300, 390, 480]
    sy, hy = 50, 236
    blocks = [([60, 125, 190, 255], labels[0]), ([435, 500, 565, 630], labels[1])]
    b = []
    for j, (xs, lab) in enumerate(blocks):
        x0, x1 = xs[0] - 34, xs[-1] + 34
        b.append(f'<rect x="{x0}" y="{hy - 32}" width="{x1 - x0}" height="70" rx="10" class="fblock"/>')
        b.append(text((x0 + x1) / 2, hy + 60, lab))
    for j, (xs, _) in enumerate(blocks):
        for vi, x in enumerate(sys_x):
            for hx in xs:
                on = (j == 0 and vi == 0)
                b.append(line((x, sy + R_SYS), (hx, hy - A_HALF), f"fsel fsel{j}" + (" fsel-hl" if on else "")))
    # pair edges with weights -omega^t; n = 4 so m = 2, omega = -1: weights -1, +1
    for xs, _ in blocks:
        for t, w in enumerate(["$-1$", "$+1$"]):
            p, q = (xs[2 * t], hy), (xs[2 * t + 1], hy)
            b.append(line(p, q, "fpair"))
            b.append(text((p[0] + q[0]) / 2, hy + 30, w, "ft-w"))
    for vi, x in enumerate(sys_x):
        b.append(vertex(x, sy, str(vi + 1)))
    for j, (xs, _) in enumerate(blocks):
        for hx in xs:
            b.append(vertex(hx, hy, "", "anc"))
    b.append(text(150, 118, hl_label, "ft-note ft-hl", "end"))
    return svg(690, 304, "".join(b), "Selector graph for four qubits and two product terms")


def ch_selector():
    return figure(selector_svg((r"block A: lines carry $|a_v\rangle|0\rangle$",
                                r"block B: lines carry $|b_v\rangle|0\rangle$"),
                               r"lines carrying $|a_1\rangle|0\rangle$"),
                  "The complete graph for \\(|a_1 a_2 a_3 a_4\\rangle + |b_1 b_2 b_3 b_4\\rangle\\): every qubit "
                  "\\(v\\) is joined to every ancilla \\(h\\) of block A by edges with ket "
                  "\\(|a_v\\rangle_v|0\\rangle_h\\), and to every ancilla of block B by edges with ket "
                  "\\(|b_v\\rangle_v|0\\rangle_h\\) (grey; the ones from qubit 1 to block A are highlighted). "
                  "Each block has two pair edges, with weights \\(-1\\) and \\(+1\\). Eight ancillas in total.")


# =====================================================================
# Lower-bound chapter figures (lower.html)
# =====================================================================

def lb_reduce():
    b = []
    pal = [(0, 0), (0, 1), (1, 0), (1, 1)]
    for y, kind, name in ((50, "sys", "v"), (170, "anc", "h'")):
        p, q = (50, y), (220, y)
        for i, (cu, cv) in enumerate(pal):
            b.append(edge(p, q, cu, cv, offset=(i - 1.5) * 11))
        ends = [(q, r"$\langle\phi_h|$")] + ([(p, r"$\langle\phi_{h'}|$")] if kind == "anc" else [])
        for (x, yy), lab in ends:
            b.append(line((x, yy + 12), (x, yy + 30), "fstub"))
            b.append(text(x, yy + 46, lab, "ft-ket"))
        b += [vertex(*p, name, kind), vertex(*q, "h", "anc")]
        b.append(tex(290, y, r"$\longrightarrow$", "ft-ket", size=20, vc=True))
        p2, q2 = (360, y), (500, y)
        if kind == "sys":
            b += [edge(p2, q2, 0, 0, offset=9), edge(p2, q2, 1, 0, offset=-9)]
            b.append(text(430, y - 22, r"$\alpha|0\rangle_v + \beta|1\rangle_v$", "ft-ket"))
        else:
            b.append(edge(p2, q2, 0, 0))
            b.append(text(430, y - 12, "$w$", "ft-ket"))
        b += [vertex(*p2, name, kind), vertex(*q2, "h", "anc")]
    return figure(svg(530, 226, "".join(b), "Detecting an ancilla turns four edges into two, or into one"),
                  "Four edges on each pair (left). Detecting the ancillas one at a time leaves two numbers "
                  "\\(\\alpha, \\beta\\) for a qubit and an ancilla, and one number \\(w\\) for two ancillas "
                  "(right).")


def lb_gauge():
    v, U = (70, 90), [(250, 30), (250, 90), (250, 150)]
    b = []
    for i, u in enumerate(U):
        b.append(line(v, u, "fm-on" if i == 1 else "fk"))
        b.append(text(262 + 14, u[1] + 5, rf"weight $\lambda\, w_{i + 1}$", "ft-ket", "start"))
        b.append(vertex(*u, ""))
    b.append(vertex(*v, "v"))
    return figure(svg(400, 180, "".join(b), "Scaling every edge at one vertex"),
                  "Multiply the weight of every edge at \\(v\\) by \\(\\lambda\\). A perfect matching uses exactly one "
                  "edge at \\(v\\) (bold), so every matching, and hence the whole state, is multiplied by "
                  "\\(\\lambda\\).")


def _gate_panel(used):
    kx, ky, iy = [40, 100, 160, 220], 160, 40
    b = [f'<rect x="14" y="{ky - 26}" width="232" height="52" rx="9" class="fblock"/>']
    for x in kx:
        for h in kx:
            b.append(line((x, iy + 14), (h, ky - A_HALF), "fk-faint"))
    for t, w in enumerate(["$-1$", "$+1$"]):
        p, q = kx[2 * t] + A_HALF, kx[2 * t + 1] - A_HALF
        b.append(line((p, ky), (q, ky), "fpair-off" if used else "fpair-on"))
        b.append(text((p + q) / 2, ky + 46, w, "ft-w"))
    b.append(line((220 + A_HALF, iy), (300 - A_HALF, iy), "fpair-off" if used else "fpair-on"))
    if used:
        for x in kx:
            b.append(line((x, iy + 14), (x, ky - A_HALF), "fm-on"))
        b.append(line((300, iy + A_HALF), (300, iy + 52), "fstub"))
        b.append(text(300, iy + 70, "free", "ft-note"))
    for x, l in zip(kx, ["t_1", "t_2", "z", "a"]):
        b.append(vertex(x, iy, l, "anc"))
    b.append(vertex(300, iy, "c", "anc"))
    for x in kx:
        b.append(vertex(x, ky, "", "anc"))
    b.append(text(130, 14, "all four seated" if used else "nobody seated", "ft-note"))
    return svg(330, 214, "".join(b), "gate used" if used else "gate idle")


def lb_gate():
    return figure('<div class="fig-row">' + cell(_gate_panel(False), "<b>idle</b>: factor \\(-1\\), output \\(c\\) is taken")
                  + cell(_gate_panel(True), "<b>used</b>: factor \\(4! = 24\\), output \\(c\\) is free") + "</div>",
                  "One gate: a box of four ancillas (shaded) and two more ancillas \\(a\\), \\(c\\). By the block rule only "
                  "two cases survive. If nobody sits in the box, \\(a\\) can only pair with \\(c\\). If "
                  "\\(t_1, t_2, z\\) and \\(a\\) all sit in the box, \\(c\\) is left free to pair with something further on.",
                  "fig fig-wide fig-gate")


def lb_decoder():
    labels = ["00", "01", "10", "11"]
    X = [90, 240, 390, 540]
    b = []
    on = 2
    src = {"1": (190, 36), "2": (315, 36), "z": (440, 36)}
    for i, x in enumerate(X):
        for s in src.values():
            b.append(line((s[0], s[1] + 14), (x, 126), "fm-on" if i == on else "fk-faint"))
    for i, x in enumerate(X):
        hl = " fblock-hl" if i == on else ""
        b.append(f'<rect x="{x - 55}" y="126" width="110" height="46" rx="9" class="fblock{hl}"/>')
        b.append(text(x, 154, f"gate {labels[i]}"))
        b.append(line((x, 172), (x, 208), "fk" if i != on else "fm-on"))
        b.append(vertex(x, 220, "", "anc"))
        b.append(text(x, 254, rf"$c_{{{labels[i]}}}$ " + ("free" if i == on else "taken"), "ft-note ft-hl" if i == on else "ft-note"))
    for k, p in src.items():
        b.append(vertex(*p, k, "anc" if k == "z" else "sys"))
    return figure(svg(630, 266, "".join(b), "Decoder for two qubits; the qubits show 10"),
                  "A decoder for two qubits, drawn for the case where they show \\(|1\\rangle|0\\rangle\\). Qubit 1 is joined "
                  "to the gates \\(00, 01\\) by edges of colour 0 and to the gates \\(10, 11\\) by edges of colour 1; "
                  "qubit 2 likewise with the second bit. Only gate \\(10\\) can be used, so only \\(c_{10}\\) is free.")


def lb_root():
    X = [80, 160, 240, 320]
    labs = ["00", "01", "10", "11"]
    b = [f'<rect x="40" y="14" width="320" height="40" rx="9" class="fblock"/>',
         text(200, 39, "decoder for the first half"),
         f'<rect x="40" y="262" width="320" height="40" rx="9" class="fblock"/>',
         text(200, 287, "decoder for the second half, last layer removed")]
    for i, x in enumerate(X):
        for j, y in enumerate(X):
            b.append(line((x, 96), (y, 196), "fm-on" if (i, j) == (1, 2) else "fk-faint"))
    for i, x in enumerate(X):
        b.append(line((x, 54), (x, 84), "fk"))
        b.append(vertex(x, 96, "", "anc"))
        b.append(f'<rect x="{x - 30}" y="190" width="60" height="34" rx="8" class="fblock{" fblock-hl" if i == 2 else ""}"/>')
        b.append(text(x, 212, rf"$K_{{{labs[i]}}}$", "ft-note"))
        b.append(line((x, 224), (x, 262), "fm-on" if i == 2 else "fk-faint"))
    b.append(text(376, 100, r"$c_x$: one per $x$", "ft-note", "start"))
    b.append(text(376, 150, r"weight $\psi_{xy}$ on the line $c_x$ to $K_y$", "ft-ket", "start"))
    b.append(text(376, 212, r"$K_y$: one box per $y$", "ft-note", "start"))
    return figure(svg(640, 316, "".join(b), "The whole decoder graph for four qubits"),
                  "The whole graph, for \\(n = 4\\). The \\(2^n\\) amplitudes sit on the lines between the two layers in the "
                  "middle, each of which has only \\(2^{n/2}\\) members. Bold: the first half shows \\(x = 01\\), the second "
                  "\\(y = 10\\), and the only line that can be used is the one carrying \\(\\psi_{01,10}\\).")


# =====================================================================
# Qudit chapter figures (qudit.html)
# =====================================================================

def qd_edges():
    b = []
    p, q = (50, 74), (230, 74)
    for i, (cu, cv) in enumerate([(a, c) for a in range(3) for c in range(3)]):
        b.append(edge(p, q, cu, cv, offset=(i - 4) * 6.5))
    b += [vertex(*p, "u"), vertex(*q, "v")]
    b.append(text(140, 152, "two qutrits: $3^2 = 9$ weights"))
    p, q = (320, 74), (470, 74)
    for i in range(3):
        b.append(edge(p, q, i, 0, offset=(i - 1) * 12))
    b += [vertex(*p, "v"), vertex(*q, "h", "anc")]
    b.append(text(395, 152, "qutrit and ancilla: 3"))
    p, q = (550, 74), (640, 74)
    b += [edge(p, q, 0, 0), vertex(*p, "h", "anc"), vertex(*q, "h'", "anc")]
    b.append(text(595, 152, "ancillas: 1"))
    return figure(svg(690, 164, "".join(b), "Edges in a reduced graph for three levels"),
                  "A reduced graph for \\(d = 3\\). Each half of an edge has the colour its vertex shows: "
                  "blue 0, orange 1, green 2. Ancilla ends are always 0.")


def qd_table():
    d, n, k, c = 3, 3, 5, 19
    S, x0, y0 = d * n + k, 96, 30
    own = lambda r: r // d if r < d * n else None
    b = []
    for r in range(S):
        for s in range(r + 1, S):
            a, e = own(r), own(s)
            cls = "no" if a is not None and a == e else "aa" if a is None else "qa" if e is None else "qq"
            b.append(f'<rect x="{x0 + s * c}" y="{y0 + r * c}" width="{c}" height="{c}" class="fq fq-{cls}"/>')
    for v in range(n):
        b.append(text(x0 + (v * d + 1.5) * c, y0 - 10, f"qutrit {v + 1}"))
        b.append(text(x0 + v * d * c - 6, y0 + (v * d + 1.5) * c + 9, f"qutrit {v + 1}", "ft-note", "end"))
    b.append(text(x0 + (d * n + k / 2) * c, y0 - 10, "ancillas"))
    b.append(text(x0 + d * n * c - 6, y0 + (d * n + k / 2) * c + 9, "ancillas", "ft-note", "end"))
    lx = x0 + S * c + 24
    for i, (cls, t) in enumerate([("qq", "qudit and qudit"), ("qa", "qudit and ancilla"),
                                  ("aa", "ancilla and ancilla"), ("no", "same qudit: no weight")]):
        b.append(f'<rect x="{lx}" y="{y0 + 14 + 30 * i}" width="16" height="16" class="fq fq-{cls}"/>')
        b.append(text(lx + 25, y0 + 27 + 30 * i, t, "ft-note", "start"))
    return figure(svg(lx + 180, y0 + S * c + 8, "".join(b), "All weights of a graph as a triangular table"),
                  "All weights in one triangular table, for \\(n = 3\\), \\(d = 3\\), \\(k = 5\\). A qudit owns "
                  "\\(d\\) rows, one per level. An ancilla owns one. Every coloured cell is one weight.")


def qd_split():
    b, L = [], [70, 210, 350, 490]
    on = 2
    for s, x in ((("v"), 220), ("z", 340)):
        for i, X in enumerate(L):
            b.append(line((x, 44), (X, 112), "fm-on" if i == on else "fk-faint"))
        b.append(vertex(x, 30, s, "sys" if s == "v" else "anc"))
    for i, X in enumerate(L):
        hl = " fblock-hl" if i == on else ""
        b.append(f'<rect x="{X - 46}" y="112" width="92" height="42" rx="9" class="fblock{hl}"/>')
        b.append(text(X, 138, f"level {i}"))
        for dx, l, val in ((-28, "c", i % 2), (28, "e", i // 2)):
            b.append(line((X + dx, 154), (X + dx, 188), "fm-on" if i == on else "fk"))
            b.append(vertex(X + dx, 200, rf"{l}_{i}", "anc"))
            b.append(text(X + dx, 234, rf"$s_{1 if l == 'c' else 2}={val}$", "ft-note ft-hl" if i == on else "ft-note"))
    return figure(svg(560, 246, "".join(b), "Splitting one four-level qudit into two tokens"),
                  "Splitting a qudit with \\(d = 4\\) levels, \\(s = s_1 + 2s_2\\), drawn for \\(s = 2\\) (bold). "
                  "Exactly one box is used, and it leaves <em>two</em> ancillas free: \\(c_2\\), which carries "
                  "\\(s_1 = 0\\), and \\(e_2\\), which carries \\(s_2 = 1\\). The ancillas \\(a_s\\) and \\(b_s\\), "
                  "between the box and \\(c_s\\), \\(e_s\\), are not drawn.")


def qd_decoder():
    labels = [f"{a}{b}" for a in range(3) for b in range(3)]
    X = [46 + 70 * i for i in range(9)]
    b, on = [], 5
    src = {"1": (200, 34), "2": (326, 34), "z": (452, 34)}
    for i, x in enumerate(X):
        for q in src.values():
            b.append(line((q[0], q[1] + 14), (x, 126), "fm-on" if i == on else "fk-faint"))
    for i, x in enumerate(X):
        b.append(f'<rect x="{x - 28}" y="126" width="56" height="44" rx="9" class="fblock{" fblock-hl" if i == on else ""}"/>')
        b.append(text(x, 153, labels[i]))
        b.append(line((x, 170), (x, 206), "fm-on" if i == on else "fk"))
        b.append(vertex(x, 218, "", "anc"))
        b.append(text(x, 252, "free" if i == on else "taken", "ft-note ft-hl" if i == on else "ft-note"))
    for k, p in src.items():
        b.append(vertex(*p, k, "anc" if k == "z" else "sys"))
    return figure(svg(652, 262, "".join(b), "Gate layer for two qutrits; the qutrits show 12"),
                  "A gate layer for two qutrits, drawn for the case where they show \\(|1\\rangle|2\\rangle\\). There is one gate "
                  "for each of the \\(3^2\\) strings. Qutrit 1 is joined to the gates \\(s0, s1, s2\\) by its colour \\(s\\), "
                  "qutrit 2 to the gates \\(0s, 1s, 2s\\). Only gate \\(12\\) can be used, so only the output \\(c_{12}\\) is free.")


def qd_root():
    X = [56 + 42 * i for i in range(9)]
    labs = [f"{a}{b}" for a in range(3) for b in range(3)]
    b = ['<rect x="24" y="14" width="400" height="38" rx="9" class="fblock"/>', text(224, 38, "decoder for the first half"),
         '<rect x="24" y="262" width="400" height="38" rx="9" class="fblock"/>', text(224, 286, "decoder for the second half, last layer removed")]
    for i, x in enumerate(X):
        for j, y in enumerate(X):
            b.append(line((x, 94), (y, 192), "fm-on" if (i, j) == (1, 6) else "fk-faint"))
    for i, x in enumerate(X):
        b.append(line((x, 52), (x, 82), "fk"))
        b.append(vertex(x, 94, "", "anc"))
        b.append(f'<rect x="{x - 18}" y="190" width="36" height="32" rx="7" class="fblock{" fblock-hl" if i == 6 else ""}"/>')
        b.append(text(x, 211, labs[i]))
        b.append(line((x, 222), (x, 262), "fm-on" if i == 6 else "fk-faint"))
    b.append(text(442, 98, r"$c_x$: one per string $x$", "ft-note", "start"))
    b.append(text(442, 148, r"$c_x$ to $K_y$: weight $\psi_{xy}$", "ft-ket", "start"))
    b.append(text(442, 211, r"$K_y$: one box per string $y$", "ft-note", "start"))
    return figure(svg(640, 312, "".join(b), "The whole decoder graph for four qutrits"),
                  "The whole graph for four qutrits. The \\(3^4\\) amplitudes sit on the lines between two layers of only "
                  "\\(3^2\\) members each. Bold: the first half shows \\(x = 01\\), the second \\(y = 20\\), and the only "
                  "line that can be used carries \\(\\psi_{01,20}\\).")


# =====================================================================
# Heroes and story strips (all pages)
# =====================================================================

def _icon(kind):
    q = lambda x, y: f'<circle cx="{x}" cy="{y}" r="8" class="ic-q"/>'
    a = lambda x, y: f'<rect x="{x - 7}" y="{y - 7}" width="14" height="14" rx="3" class="ic-n"/>'
    t = lambda x, y, s, c="": f'<text x="{x}" y="{y}" class="ic-t {c}">{s}</text>'
    X, b = [55, 90, 125, 160], []
    if kind == "product":
        b = [line((x, 22), (x, 68), "ic-on") for x in X] + [q(x, 22) + a(x, 68) for x in X]
    elif kind in ("blocks", "mixed"):
        A, B, S_ = [28, 58], [157, 187], [80, 135]
        b = [f'<rect x="{x}" y="54" width="62" height="28" rx="7" class="ic-box"/>' for x in (12, 141)]
        b += [line((s, 22), (h, 68), "ic-l") for s in S_ for h in A + B]
        ends = zip(S_, A) if kind == "blocks" else zip(S_, (A[0], B[1]))
        b += [line((s, 22), (h, 68), "ic-a" if h < 100 else "ic-b") for s, h in ends]
        if kind == "blocks":
            b.append(line((B[0], 68), (B[1], 68), "ic-on"))
        b += [q(s, 22) for s in S_] + [a(h, 68) for h in A + B]
    elif kind == "cancel":
        b = [a(30, 32), a(62, 32), line((37, 32), (55, 32), "ic-on"), t(46, 66, "\u22121"), t(86, 51, "+"),
             a(110, 32), a(142, 32), line((117, 32), (135, 32), "ic-on"), t(126, 66, "+1"), t(166, 51, "="), t(190, 51, "0", "ic-bad")]
    elif kind == "edge":
        b = [line((60, h), (150, 46), "ic-l") for h in (18, 74)] + [line((60, 46), (150, 46), "ic-on")]
        b += [q(60, h) for h in (18, 46, 74)] + [a(150, 46), '<path d="M170 34l16 12l-16 12" class="ic-b"/>']
    elif kind == "table":
        b = [f'<rect x="{68 + 10 * j}" y="{7 + 10 * i}" width="8.6" height="8.6" rx="1.5" class="{"ic-hl" if i > 3 else "ic-c"}"/>'
             for i in range(8) for j in range(i, 8)]
    elif kind == "square":
        b = [f'<rect x="{78 + 11 * j}" y="{22 + 11 * i}" width="9.6" height="9.6" rx="1.5" class="{"ic-c2" if (i, j) == (2, 4) else "ic-c"}"/>'
             for i in range(6) for j in range(6)]
        b += [f'<rect x="{78 + 11 * j}" y="8" width="9" height="9" rx="2" class="ic-n"/>' for j in range(6)]
        b += [f'<rect x="64" y="{22 + 11 * j}" width="9" height="9" rx="2" class="ic-n"/>' for j in range(6)]
    elif kind == "decoder":
        b = [line((s, 20), (30 + 31 * i, 66), "ic-on" if i == 3 else "ic-l") for s in (80, 135) for i in range(6)]
        b += [q(s, 20) for s in (80, 135)]
        b += [f'<rect x="{21 + 31 * i}" y="58" width="18" height="18" rx="4" class="{"ic-hl" if i == 3 else "ic-box"}"/>' for i in range(6)]
    elif kind == "split":
        b = [line((107, 22), (62, 68), "ic-a"), line((107, 22), (152, 68), "ic-b"), q(107, 22), a(62, 68), a(152, 68)]
    elif kind == "band":
        b = ['<path d="M20 80C90 74 150 52 195 14" class="ic-b"/>', '<path d="M20 84C100 82 165 70 195 40" class="ic-a"/>']
    return f'<svg viewBox="0 0 215 92" aria-hidden="true">{"".join(b)}</svg>'


def sh_core():
    """Core graph for M = 2: three groups of pairs around their hubs."""
    b = []
    hubs = [(110, 150), (330, 150), (550, 150), (680, 150)]
    for i, p in enumerate(hubs):
        for q in hubs[i + 1:]:
            sag = 26 + 0.09 * (q[0] - p[0])
            b.append(f'<path d="M{p[0]},{p[1] + 12} Q{(p[0] + q[0]) / 2},{p[1] + 12 + 2 * sag:.0f} {q[0]},{q[1] + 12}" class="fk" fill="none"/>')
    for g, (x, y) in enumerate(hubs[:3]):
        n = [2, 2, 3][g]
        w = 66
        x0 = x - w * (n - 1) / 2
        b.append(f'<rect x="{x0 - 36}" y="26" width="{w * (n - 1) + 72}" height="74" rx="9" class="fblock{" fblock-hl" if g == 2 else ""}"/>')
        for i in range(n):
            cx = x0 + w * i
            b.append(line((cx - 14, 76), (x, y - 12), "fk"))
            b.append(line((cx - 14, 76), (cx + 14, 50), "fpair"))
            b.append(vertex(cx - 14, 76, "c", "anc"))
            b.append(vertex(cx + 14, 50, "a", "anc"))
        b.append(text(x, 18, [r"group $0$", r"group $1$", r"group $M=2$"][g]))
    for i, p in enumerate(hubs):
        b.append(vertex(*p, f"y_{i}", "anc"))
    return figure(svg(730, 252, "".join(b), "Core graph: pairs of ancillas in groups, joined to hubs"),
                  "The ancillas of the core graph for \\(M = 2\\). Each group consists of pairs \\(c, a\\), and the last pair of each group is "
                  "the spare one. Every \\(c\\) is joined to the hub of its group. The hubs are all joined to each other. "
                  "The edges to the four qudits are not drawn.")


def sh_cells():
    M, c, x0, y0 = 6, 36, 66, 22
    b = []
    for x in range(M):
        for y in range(M):
            b.append(f'<rect x="{x0 + x * c}" y="{y0 + (M - 1 - y) * c}" width="{c}" height="{c}" class="fq fq-{"qa" if x >= y else "qq"}"/>')
    for i in range(M):
        b.append(text(x0 + (i + .5) * c, y0 + M * c + 18, f"${i}$"))
        b.append(text(x0 - 12, y0 + (M - i - .5) * c + 5, f"${i}$"))
    b.append(text(x0 + M * c / 2, y0 + M * c + 40, "$z_1$", "ft-ket"))
    b.append(text(x0 - 40, y0 + M * c / 2 + 5, "$z_3$", "ft-ket"))
    lx = 30
    for i, (cls, t, u) in enumerate([("qq", r"$z_1<z_3$", r"group $p=z_1$ times group $p'=z_3$"),
                                     ("qa", r"$z_1\ge z_3$", r"$|z_1\rangle_1|z_3\rangle_3$ of group $M$ times group $p<M$")]):
        yy = y0 + M * c + 78 + 56 * i
        b.append(f'<rect x="{lx}" y="{yy - 13}" width="16" height="16" class="fq fq-{cls}"/>')
        b.append(text(lx + 26, yy, t, "ft-ket", "start"))
        b.append(text(lx + 26, yy + 24, u, "ft-note", "start"))
    return figure(svg(350, y0 + M * c + 172, "".join(b), "Cells for the values of z1 and z3"),
                  "The cells for \\(M = 6\\), and the products that fill them. The groups \\(p < M\\) have \\(M^2\\) ancillas together. "
                  "Group \\(M\\) needs one element for each cell with \\(z_1 \\ge z_3\\), which is about half of the \\(M^2\\) cells. "
                  "This is where \\(1 + \\tfrac12 = \\tfrac32\\) comes from.")


def outline(items):
    """Plain numbered outline of a chapter's argument; each entry links to its section."""
    li = "".join(f'<li><a href="{href}">{t}.</a> {s}</li>' for _, t, s, href in items)
    return f'<div class="outline"><h2>Outline of the argument</h2><ol>{li}</ol></div>'


def _drawings(items, caption):
    return figure('<div class="fig-row">' + "".join(cell(_icon(ic), cap) for ic, cap in items) + '</div>', caption, "fig fig-ic")


def idx_yes():
    return _drawings([("blocks", "(a) one block used"), ("mixed", "(b) two blocks used"), ("cancel", "(c) cancellation")],
        "Two qubits (circles) and two blocks of ancillas (squares). (a) All qubits use the same block, which writes one term of the state. "
        "(b) The qubits use different blocks, which writes a mixed term that is not in the state. "
        "(c) The weights inside a block are chosen so that the mixed terms add up to zero.")


def idx_count():
    return _drawings([("table", "(a) weights of a graph"), ("square", "(b) amplitudes on pairs")],
        "(a) One cell per pair of vertices; the pairs of ancillas (dark) are about \\(k^2/2\\) of them. "
        "(b) Ancillas along two sides of a square. Each cell is a pair of ancillas, and its weight holds one amplitude.")


def story_proof():
    return outline([
        ("product", "One product state is easy", "Give each qubit its own ancilla. There is one perfect matching.", "#product"),
        ("blocks", "One block per term", "For a sum of products, each term gets its own block of ancillas.", "#two"),
        ("mixed", "The qubits can split up", "Some qubits go to one block, some to another. This writes terms nobody wants.", "#four"),
        ("cancel", "Make the split cases cancel", "Choose the weights inside a block so that partly filled blocks add up to zero.", "#cancel"),
        ("square", "Every state is such a sum", "So a graph with enough ancillas makes every state.", "#count")])


def story_lower():
    return outline([
        ("edge", "Detecting an ancilla touches one edge", "So the most general graph can do no more than a very simple one.", "#reduce"),
        ("table", "Count the weights", "With \\(k\\) ancillas a graph has about \\(k^2/2\\) weights.", "#count"),
        ("band", "Too few weights, too few states", "A state has \\(2^n\\) amplitudes, so \\(k\\) must be at least about \\(\\sqrt2\\cdot2^{n/2}.\\)", "#bound"),
        ("decoder", "Find the right ancilla", "A decoder leaves free the one ancilla that belongs to what the qubits show.", "#tight"),
        ("square", "Store amplitudes between ancillas", "Two layers of about \\(2^{n/2}\\) members hold all \\(2^n\\) amplitudes.", "#size")])


def story_qudit():
    return outline([
        ("blocks", "Every state can be made", "One block of ancillas per product term. Wrong terms cancel.", "#exist"),
        ("table", "One row per level", "A graph has fewer than \\((dn+k)^2/2\\) weights, and needs \\(d^n\\).", "#bound"),
        ("decoder", "The decoder still works", "It gets one gate per string, now \\(d^m\\) of them for \\(m\\) qudits.", "#decoder"),
        ("split", "Odd \\(n\\): split a qudit", "One qudit becomes two tokens, one for each half.", "#split"),
        ("square", "Square root of the amplitudes", "About \\(d^{n/2}\\) ancillas are needed, and about that many are enough.", "#result")])


def story_sharp():
    return outline([
        ("zero", "Look for a graph that makes nothing", "If its state is zero and can be moved in every direction, then every state can be made.", "#idea"),
        ("edge", "Directions come from pairs of ancillas", "Changing the weight between two ancillas adds the state of the graph without them.", "#delete"),
        ("core", "Build the core graph", "Pairs of ancillas around a few hubs, for four qudits.", "#core"),
        ("hubs", "The hubs cancel", "This makes the state zero. After deleting two ancillas it leaves one simple product.", "#zero"),
        ("cells", "The products fill everything", "Sort the basis states into cells and fill them one by one.", "#all"),
        ("tokens", "Four tokens instead of four qudits", "The gates of the earlier chapters extend the result to any number of qudits.", "#general")])


FIGS = {
    "story-sharp": ("sharp.html", story_sharp), "sh-core": ("sharp.html", sh_core), "sh-cells": ("sharp.html", sh_cells),
    "story-proof": ("proof.html", story_proof), "story-lower": ("lower.html", story_lower),
    "story-qudit": ("qudit.html", story_qudit),
    "idx-yes": ("index.html", idx_yes), "idx-count": ("index.html", idx_count),
    "def1": ("reference.html", fig_def1), "def2": ("reference.html", fig_def2),
    "ch-bundle": ("proof.html", ch_bundle), "ch-product": ("proof.html", ch_product),
    "ch-strand": ("proof.html", ch_strand), "ch-n2": ("proof.html", ch_n2),
    "ch-mix": ("proof.html", ch_mix), "ch-cancel": ("proof.html", ch_cancel),
    "ch-rule4": ("proof.html", ch_rule4), "ch-selector": ("proof.html", ch_selector),
    "ch-roots": ("proof.html", ch_roots), "ch-grid": ("proof.html", ch_grid), "ch-seatclose": ("proof.html", ch_seatclose), "ch-onefull": ("proof.html", ch_onefull),
    "ch-odd": ("proof.html", ch_odd),
    "lb-reduce": ("lower.html", lb_reduce), "lb-gauge": ("lower.html", lb_gauge), "lb-gate": ("lower.html", lb_gate),
    "lb-decoder": ("lower.html", lb_decoder), "lb-root": ("lower.html", lb_root),
    "qd-edges": ("qudit.html", qd_edges), "qd-table": ("qudit.html", qd_table), "qd-split": ("qudit.html", qd_split),
    "qd-decoder": ("qudit.html", qd_decoder), "qd-root": ("qudit.html", qd_root),
    "qd-seat": ("qudit.html", lambda: ch_seatclose().replace("qubit", "qudit")), "qd-gauge": ("qudit.html", lb_gauge), "qd-gate": ("qudit.html", lb_gate),
}


def main():
    pages = {}
    out = {name: fn() for name, (page, fn) in FIGS.items()}  # fills TEX
    boxes, glyphs = compile_tex()
    defs = glyph_defs(glyphs)
    for name, (page, _) in FIGS.items():
        s = pages.get(page) or (HERE / page).read_text()
        pat = re.compile(rf"(<!-- fig:{name}:start -->).*?(<!-- fig:{name}:end -->)", re.S)
        if not pat.search(s):
            raise SystemExit(f"marker fig:{name} missing in {page}")
        html = render_tex(out[name], boxes)
        pages[page] = pat.sub(lambda mt: mt.group(1) + "\n" + html + "\n" + mt.group(2), s)
    for page, s in pages.items():
        pat = re.compile(r"(<!-- fig:glyphs:start -->).*?(<!-- fig:glyphs:end -->)", re.S)
        if not pat.search(s):
            s = s.replace("<body>\n", "<body>\n<!-- fig:glyphs:start -->\n<!-- fig:glyphs:end -->\n", 1)
        s = pat.sub(lambda mt: mt.group(1) + "\n" + defs + "\n" + mt.group(2), s)
        (HERE / page).write_text(s)
    print("figures:", ", ".join(FIGS), f"| {len(TEX)} LaTeX labels, {len(glyphs)} glyphs")


if __name__ == "__main__":
    main()
