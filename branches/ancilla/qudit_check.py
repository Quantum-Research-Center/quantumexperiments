"""Exact checks for the qudit chapter (qudit.html). Integer arithmetic throughout.

1. The decoder graph for n qudits with d levels, with and without splitting the middle qudit.
2. The reduction lemma for d levels, where the ancillas may have a different number of levels.
3. The block construction of the proof chapter with d-level qudits (n = 2 and 4).
4. n ancillas and a target-dependent joint projection.
5. The hidden symmetries for n = 3 and n = 4.
Also prints the bounds used in the tables.

Run:  python3 branches/ancilla/qudit_check.py
"""
import itertools
import math
import random
from decoder_construction import Graph, amplitude, box
from general_setting import matchings, amplitude as small_amplitude


# ---------- 1. decoder graph ----------
# A token set is a dict label -> list of (vertex, colour): for every string the qudits can show,
# exactly one vertex of exactly one label is free.

def gates(g, L, R, tag):
    z, out = g.add(("z", tag)), {}
    for x1, x2 in itertools.product(L, R):
        t = (tag, x1 + x2)
        a = g.add(("a", t))
        box(g, [(*u, 1) for u in L[x1] + R[x2]] + [(z, None, 1), (a, None, 1)], t)
        c = g.add(("c", t))
        g.join(a, c, 1)
        out[x1 + x2] = [(c, None)]
    return out


def decoder(g, qudits, d, tag):
    if len(qudits) == 1:
        return {(s,): [(qudits[0], s)] for s in range(d)}
    h = len(qudits) // 2
    return gates(g, decoder(g, qudits[:h], d, tag + "l"), decoder(g, qudits[h:], d, tag + "r"), tag)


def splitter(g, v, d, m):
    """Level s = s1 + m*s2 of qudit v becomes two tokens, one with label s1 and one with s2."""
    z, one, two = g.add(("z", "S")), {}, {}
    for s in range(d):
        a, b = g.add(("a", ("S", s))), g.add(("b", ("S", s)))
        box(g, [(v, s, 1), (z, None, 1), (a, None, 1), (b, None, 1)], ("S", s))
        c, e = g.add(("c", ("S", s))), g.add(("e", ("S", s)))
        g.join(a, c, 1)
        g.join(b, e, 1)
        one.setdefault((s % m,), []).append((c, None))
        two.setdefault((s // m,), []).append((e, None))
    return one, two


def build(n, d, psi, m=1):
    """m = 1: halves as in the qubit chapter. m > 1 (n odd): split the middle qudit."""
    g = Graph()
    Q = [g.add(("q", v), ancilla=False) for v in range(n)]
    p = n // 2
    if m == 1:
        X, q = decoder(g, Q[:p], d, "X"), n - p
        h = q // 2
        L, R = decoder(g, Q[p:p + h], d, "Yl"), decoder(g, Q[p + h:], d, "Yr")
        weight = lambda x, y: psi[x + y]
    else:
        one, L = splitter(g, Q[p], d, m)
        # the split level joins the smaller half on each side, so no extra full-size layer is needed
        h = (p + 1) // 2
        A = one if h == p else gates(g, decoder(g, Q[h:p], d, "Xr"), one, "Xs")
        X = gates(g, decoder(g, Q[:h], d, "Xl"), A, "X")
        L = L if h == p else gates(g, L, decoder(g, Q[p + 1:2 * p + 1 - h], d, "Yl"), "Ys")
        R = decoder(g, Q[2 * p + 1 - h:], d, "Yr")
        # labels s1, s2 with s1 + m*s2 >= d never occur; their weight is irrelevant
        weight = lambda x, y: psi.get(x[:-1] + (x[-1] + m * y[0],) + y[1:], 0)
    z = g.add(("z", "root"))
    for y1, y2 in itertools.product(L, R):
        box(g, [(*u, weight(x, y1 + y2)) for x in X for u in X[x]]
            + [(*u, 1) for u in L[y1] + R[y2]] + [(z, None, 1)], ("Y", y1 + y2))
    return g


def dec_size(m, d):
    return 0 if m == 1 else dec_size(m // 2, d) + dec_size(m - m // 2, d) + 1 + 6 * d ** m


def size(n, d, m=1):
    p = n // 2
    if m == 1:
        q = n - p
        return dec_size(p, d) + dec_size(q // 2, d) + dec_size(q - q // 2, d) + 1 + 4 * d ** q
    m2, h = -(-d // m), (p + 1) // 2
    small = 0 if h == p else sum(dec_size(p - h, d) + 6 * a * d ** (p - h) + 1 for a in (m, m2))
    return 8 * d + 1 + small + 2 * dec_size(h, d) + 6 * m * d ** p + 1 + 1 + 4 * m2 * d ** p


def best(n, d):
    return min((size(n, d, m), m) for m in range(1, d if n % 2 else 2))


def check_decoder(n, d, m):
    keys = list(itertools.product(range(d), repeat=n))
    psi = {x: random.choice([0, random.randint(-9, 9)]) for x in keys}
    psi[keys[-1]] = 5
    g = build(n, d, psi, m)
    assert g.ancillas == size(n, d, m), (g.ancillas, size(n, d, m))
    out = {x: amplitude(g, x) for x in keys}
    c, rem = divmod(out[keys[-1]], 5)
    assert c and not rem and all(out[x] == c * psi[x] for x in keys)
    print(f"decoder n={n} d={d} split={m}: {g.ancillas} ancillas, all {len(keys)} amplitudes exact", flush=True)


# ---------- 2-5. small graphs ----------
rnd = lambda: random.randint(-5, 5)


def reduction(n, k, d, D):
    N, ms = n + k, list(matchings(list(range(n + k))))
    lev = [d] * n + [D] * k
    tau = {(u, v): [[rnd() for _ in range(lev[v])] for _ in range(lev[u])] for u, v in itertools.combinations(range(N), 2)}
    phi = [None] * n + [[rnd() for _ in range(D)] for _ in range(k)]
    red = {}
    for (u, v), t in tau.items():
        r = red[u, v] = [[0] * lev[v] for _ in range(lev[u])]
        for a, b in itertools.product(range(lev[u]), range(lev[v])):
            r[a if u < n else 0][b if v < n else 0] += t[a][b] * (1 if u < n else phi[u][a]) * (1 if v < n else phi[v][b])
    for x in itertools.product(range(d), repeat=n):
        direct = sum(math.prod(phi[n + h][ch] for h, ch in enumerate(c)) * small_amplitude(tau, x + c, ms)
                     for c in itertools.product(range(D), repeat=k))
        assert direct == small_amplitude(red, x + (0,) * k, ms)
    print(f"reduction n={n} k={k}, qudit levels {d}, ancilla levels {D}: exact")


def blocks(n, d, r):
    """Sum of r random product states from r blocks of n ancillas (n = 2 or 4)."""
    terms = [[[rnd() for _ in range(d)] for _ in range(n)] for _ in range(r)]
    g = Graph()
    Q = [g.add(("q", v), ancilla=False) for v in range(n)]
    for j in range(r):
        K = [g.add(("K", j, i)) for i in range(n)]
        for t in range(n // 2):
            g.join(K[2 * t], K[2 * t + 1], (-1, 1)[t])
        for v, s, h in itertools.product(range(n), range(d), K):
            g.join(Q[v], h, terms[j][v][s], s)
    C = math.factorial(n) * (-1) ** (r - 1)
    for x in itertools.product(range(d), repeat=n):
        assert amplitude(g, x) == C * sum(math.prod(t[v][x[v]] for v in range(n)) for t in terms)
    print(f"blocks n={n} d={d} terms={r}: exact")


def bell_pairs(n, d):
    ms = list(matchings(list(range(2 * n))))
    tau = {(u, v): [[int(v == u + n and a == b) for b in range(d)] for a in range(d)]
           for u, v in itertools.combinations(range(2 * n), 2)}
    keys = list(itertools.product(range(d), repeat=n))
    psi = {x: rnd() for x in keys}
    for x in keys:
        assert sum(psi[c] * small_amplitude(tau, x + c, ms) for c in keys) == psi[x]
    print(f"joint projection n={n} d={d}: exact")


def random_reduced(n, k, d):
    return {(u, v): [[rnd() if (u < n or a == 0) and (v < n or b == 0) else 0 for b in range(d)] for a in range(d)]
            for u, v in itertools.combinations(range(n + k), 2)}


def hidden3(k, d):
    """tau_12 += x u_2, tau_13 -= x u_3 changes nothing, with u_v = sum_h a_vh haf(rest)."""
    N, tau = 3 + k, random_reduced(3, k, d)
    H = {h: sum(math.prod(tau[e][0][0] for e in m) for m in matchings([i for i in range(3, N) if i != h])) for h in range(3, N)}
    u = [[sum(tau[v, h][s][0] * H[h] for h in H) for s in range(d)] for v in range(3)]
    new, x = dict(tau), [rnd() for _ in range(d)]
    new[0, 1] = [[tau[0, 1][a][b] + x[a] * u[1][b] for b in range(d)] for a in range(d)]
    new[0, 2] = [[tau[0, 2][a][b] - x[a] * u[2][b] for b in range(d)] for a in range(d)]
    same(3, k, d, tau, new)


def hidden4(k, d):
    """With T_uv = W tau_uv + B_uv, the change T_12 -> 2 T_12, T_34 -> T_34 / 2 changes nothing."""
    from fractions import Fraction as F
    N, tau = 4 + k, random_reduced(4, k, d)
    anc = list(range(4, N))
    haf = lambda vs: sum(math.prod(tau[e][0][0] for e in m) for m in matchings(vs))
    W = haf(anc)
    assert W
    B = lambda u, v: [[sum(tau[u, h][a][0] * tau[v, i][b][0] * haf([j for j in anc if j not in (h, i)])
                           for h, i in itertools.permutations(anc, 2)) for b in range(d)] for a in range(d)]
    new = dict(tau)
    for e, lam in (((0, 1), F(2)), ((2, 3), F(1, 2))):
        b = B(*e)
        new[e] = [[(lam * (W * tau[e][i][j] + b[i][j]) - b[i][j]) / W for j in range(d)] for i in range(d)]
    same(4, k, d, tau, new)


def same(n, k, d, t1, t2):
    ms = list(matchings(list(range(n + k))))
    assert t1 != t2
    for x in itertools.product(range(d), repeat=n):
        c = x + (0,) * k
        assert small_amplitude(t1, c, ms) == small_amplitude(t2, c, ms)
    print(f"hidden symmetry n={n} k={k} d={d}: exact")


# ---------- bounds ----------

def weights(n, k, d):
    return d * d * math.comb(n, 2) + d * n * k + math.comb(k, 2)


def dim_bound(n, k, d):
    b = weights(n, k, d) - (n + k) + 1
    return b - (3 * d - 1 if n == 3 else 3 if n == 4 and k >= 2 else 0)


def lower(n, d):
    k = n % 2
    while dim_bound(n, k, d) < d ** n:
        k += 2
    return k


def joint_lower(n, d):
    k = n % 2
    while (n + k - 1) * (d * d * (n + k) - 2) // 2 < d ** n:
        k += 2
    return k


def target_joint_from(d):
    """Least n0 such that n-2 ancillas are too few for all n0 <= n <= 60 (joint, chosen for the target)."""
    bad = [n for n in range(2, 60) if (2 * n - 3) * (d * d * (n - 1) - 1) + d ** (n - 2) >= d ** n]
    return max(bad) + 1


if __name__ == "__main__":
    random.seed(2)
    for n, d, m in [(3, 2, 1), (3, 3, 1), (3, 3, 2), (3, 4, 1), (3, 4, 2), (3, 5, 2), (4, 3, 1), (4, 4, 1), (5, 3, 1), (5, 3, 2)]:
        check_decoder(n, d, m)
    for a in [(2, 2, 3, 3), (3, 1, 3, 2), (3, 3, 3, 2), (2, 2, 3, 5), (4, 2, 3, 3)]:
        reduction(*a)
    for a in [(2, 3, 3), (2, 5, 4), (4, 3, 2), (4, 4, 3)]:
        blocks(*a)
    for a in [(2, 3), (3, 3), (2, 5)]:
        bell_pairs(*a)
    for k, d in [(1, 3), (3, 3), (5, 3)]:
        hidden3(k, d)
    for k, d in [(2, 3), (4, 3)]:
        hidden4(k, d)
    print("\n n  d  at least  joint, fixed  decoder (split)  ratio to d^(n/2)")
    for d in (2, 3, 4, 5, 8, 10):
        for n in (3, 4, 5, 6, 8, 10):
            b, m = best(n, d)
            print(f"{n:2d} {d:2d} {lower(n, d):9d} {joint_lower(n, d):9d} {b:12d} ({m}) {b / d ** (n / 2):8.2f}")
    print("\njoint, chosen for the target: exactly n ancillas from n =", {d: target_joint_from(d) for d in range(2, 11)})
    c = {d: min((6 * m + 4 * -(-d // m)) / math.sqrt(d) for m in range(1, d + 1)) for d in range(2, 2000)}
    w = max(c, key=c.get)
    print(f"odd n, leading constant min_m (6m + 4 ceil(d/m))/sqrt(d): largest {c[w]:.3f} at d={w}; d=1999: {c[1999]:.3f}")
