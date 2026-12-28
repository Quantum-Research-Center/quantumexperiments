"""Decoder construction: every n-qubit state with about 10 * 2^(n/2) ancillas.

Builds the graph of branches/ancilla/lower.html section 6 for random integer states and
computes its state by an exact sum over all perfect matchings (integer arithmetic).
Also prints the lower and upper bounds on kappa(n).

Run:  python3 branches/ancilla/decoder_construction.py
"""
import itertools
import math
import random
from collections import defaultdict


class Graph:
    def __init__(self):
        self.order = []              # vertices, in the order the matching sum visits them
        self.edges = defaultdict(list)  # vertex -> [(neighbour, colour at qubit or None, weight)]
        self.ancillas = 0

    def add(self, name, ancilla=True):
        self.order.append(name)
        self.ancillas += ancilla
        return name

    def join(self, u, v, w, colour=None):
        """colour is the colour at u if u is a qubit; ancilla ends are always colour 0."""
        self.edges[u].append((v, colour, w))
        self.edges[v].append((u, colour, w))


def box(g, inputs, tag):
    """Four ancillas, pair edges -1 and +1, every input joined to all four.
    inputs: list of (vertex, colour or None, weight)."""
    K = [g.add(("K", tag, i)) for i in range(4)]
    g.join(K[0], K[1], -1)
    g.join(K[2], K[3], +1)
    for u, colour, w in inputs:
        for h in K:
            g.join(u, h, w, colour)
    return K


def decoder(g, qubits, tag="D"):
    """Return out(x) = (vertex, colour): the token that is free exactly when the qubits show x."""
    if len(qubits) == 1:
        return {(0,): (qubits[0], 0), (1,): (qubits[0], 1)}
    h = len(qubits) // 2
    L, R = decoder(g, qubits[:h], tag + "l"), decoder(g, qubits[h:], tag + "r")
    z = g.add(("z", tag))
    out = {}
    for x1, x2 in itertools.product(L, R):
        t = (tag, x1 + x2)
        a = g.add(("a", t))
        box(g, [(*L[x1], 1), (*R[x2], 1), (z, None, 1), (a, None, 1)], t)
        c = g.add(("c", t))
        g.join(a, c, 1)
        out[x1 + x2] = (c, None)
    return out


def build(n, psi):
    """Graph for psi (dict bitstring tuple -> int), n >= 3."""
    g = Graph()
    Q = [g.add(("q", v), ancilla=False) for v in range(n)]
    p = n // 2
    X = decoder(g, Q[:p], "X")
    h = (n - p) // 2
    L, R = decoder(g, Q[p:p + h], "Yl"), decoder(g, Q[p + h:], "Yr")
    z = g.add(("z", "root"))
    for y1, y2 in itertools.product(L, R):
        y = y1 + y2
        box(g, [(*X[x], psi[x + y]) for x in X] + [(*L[y1], 1), (*R[y2], 1), (z, None, 1)], ("Y", y))
    return g


def amplitude(g, x):
    """Sum over perfect matchings with qubit v showing x[v]; exact."""
    pos = {v: i for i, v in enumerate(g.order)}
    adj, last = [], []
    for v in g.order:
        nb = {}
        for u, colour, w in g.edges[v]:
            q = v if v[0] == "q" else u if u[0] == "q" else None
            if q is not None and colour != x[q[1]]:
                continue
            if w:
                nb[pos[u]] = nb.get(pos[u], 0) + w
        adj.append(nb)
        last.append(max(nb, default=-1))
    expire = defaultdict(list)
    for i, l in enumerate(last):
        expire[max(l, i)].append(i)
    F = {frozenset(): 1}             # set of visited, still unmatched vertices -> weight
    for i in range(len(g.order)):
        G = defaultdict(int)
        for S, w in F.items():
            G[S | {i}] += w
            for u in S:
                if u in adj[i]:
                    G[S - {u}] += w * adj[i][u]
        dead = expire[i]
        F = {S: w for S, w in G.items() if w and not any(u in S for u in dead)}
    return F.get(frozenset(), 0)


def dec_size(m):
    return 0 if m == 1 else dec_size(m // 2) + dec_size(m - m // 2) + 1 + 6 * 2 ** m


def upper(n):
    p = n // 2
    q = n - p
    return dec_size(p) + dec_size(q // 2) + dec_size(q - q // 2) + 1 + 4 * 2 ** q


def selector(n):
    return n * 2 ** (n - 1) if n % 2 == 0 else (n + 1) * 2 ** (n - 1) + 1


def params(n, k):
    return 2 * n * (n - 1) + 2 * n * k + k * (k - 1) // 2


def lower_generic(n):
    k = n % 2
    while params(n, k) - (n + k) + 1 < 2 ** n:
        k += 2
    return k


def lower_support(n):
    """Least k passing the zero-pattern count: C(2^n d + p, p) >= 2^(2^n), d = (n+k)/2."""
    k = n % 2
    while True:
        p, D = params(n, k), 2 ** n * (n + k) // 2
        bits = (math.lgamma(D + p + 1) - math.lgamma(D + 1) - math.lgamma(p + 1)) / math.log(2)
        if bits >= 2 ** n - 1e-6:
            return k
        k += 2


if __name__ == "__main__":
    random.seed(1)
    for n in (3, 4, 5, 6, 7):
        for trial in range(3 if n < 7 else 1):
            keys = list(itertools.product((0, 1), repeat=n))
            psi = {x: random.choice([0, random.randint(-9, 9)]) for x in keys}
            psi[keys[-1]] = 5
            g = build(n, psi)
            assert g.ancillas == upper(n), (g.ancillas, upper(n))
            out = {x: amplitude(g, x) for x in keys}
            c, rem = divmod(out[keys[-1]], 5)
            ok = c != 0 and rem == 0 and all(out[x] == c * psi[x] for x in keys)
            print(f"n={n} trial {trial}: {g.ancillas} ancillas, all {2 ** n} amplitudes = {c} * psi: {ok}", flush=True)
            assert ok
    print("\n n  generic>=  0/1-support>=   decoder  selector   decoder/2^(n/2)")
    for n in list(range(3, 17)) + [20, 24, 30, 40]:
        ls = lower_support(n) if n <= 24 else "-"
        print(f"{n:2d} {lower_generic(n):10d} {ls:>13} {upper(n):9d} {selector(n):9d} {upper(n) / 2 ** (n / 2):10.2f}")
