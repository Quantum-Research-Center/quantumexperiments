"""Check the reduction of lower.html section 2, exactly, on random graphs.

General setting: every pair of vertices has four weights. Detecting each ancilla h in its own
state phi_h must give the same qubit state as the reduced graph, with 2 weights per
qubit-ancilla pair and 1 per ancilla pair. Also checks that n ancillas and a joint
projection make every state (section 11). Integer arithmetic, so equality is exact.

Run:  python3 branches/ancilla/general_setting.py
"""
import itertools
import random


def matchings(vs):
    if not vs:
        yield []
        return
    for i in range(1, len(vs)):
        for m in matchings(vs[1:i] + vs[i + 1:]):
            yield [(vs[0], vs[i])] + m


def amplitude(tau, colours, ms):
    total = 0
    for m in ms:
        t = 1
        for u, v in m:
            t *= tau[u, v][colours[u]][colours[v]]
        total += t
    return total


def reduction(n, k):
    N, rnd = n + k, lambda: random.randint(-5, 5)
    ms = list(matchings(list(range(N))))
    tau = {e: [[rnd(), rnd()], [rnd(), rnd()]] for e in itertools.combinations(range(N), 2)}
    phi = {h: [rnd(), rnd()] for h in range(n, N)}   # components of the bra <phi_h|
    red = {}
    for (u, v), t in tau.items():
        red[u, v] = [[0, 0], [0, 0]]
        for a, b in itertools.product((0, 1), repeat=2):
            # an ancilla end is contracted with phi and put in colour 0
            red[u, v][a if u < n else 0][b if v < n else 0] += (
                t[a][b] * (1 if u < n else phi[u][a]) * (1 if v < n else phi[v][b]))
    for x in itertools.product((0, 1), repeat=n):
        direct = 0
        for c in itertools.product((0, 1), repeat=k):
            w = 1
            for h, ch in enumerate(c):
                w *= phi[n + h][ch]
            direct += w * amplitude(tau, x + c, ms)
        assert direct == amplitude(red, x + (0,) * k, ms)


def bell_pairs(n):
    N = 2 * n
    ms = list(matchings(list(range(N))))
    tau = {(u, v): [[1, 0], [0, 1]] if v == u + n else [[0, 0], [0, 0]]
           for u, v in itertools.combinations(range(N), 2)}
    bits = list(itertools.product((0, 1), repeat=n))
    psi = {x: random.randint(-9, 9) for x in bits}
    for x in bits:
        assert sum(psi[c] * amplitude(tau, x + c, ms) for c in bits) == psi[x]


if __name__ == "__main__":
    random.seed(1)
    for n, k in [(1, 1), (2, 2), (3, 1), (3, 3), (4, 2), (2, 4), (4, 4)]:
        for _ in range(3):
            reduction(n, k)
        print(f"reduction n={n} k={k}: exact")
    for n in (1, 2, 3):
        bell_pairs(n)
        print(f"joint projection, n={n}, k={n}: exact")
