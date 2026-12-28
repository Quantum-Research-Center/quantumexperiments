"""Check the selector construction (Theorem 5 on the ancilla page) by brute force.

For even n and a decomposition psi = sum_{j=1}^r a_1^(j) x ... x a_n^(j), the graph has
  * system vertices 1..n,
  * for each term j a block H_j of n ancillas, paired by n/2 edges with weights
    -omega^t (t = 0..n/2-1, omega a primitive (n/2)-th root of unity),
  * an edge from every system vertex v to every ancilla of H_j carrying a_v^(j).
The claim is psi_G = n! * c^(r-1) * psi with c = prod_t (-omega^t).
For odd n, the target psi x |0> on n+1 qubits is built and vertex n+1 is projected
onto colour 0, which turns it into an ancilla.

The state is computed directly from definition (1): a sum over all perfect
matchings of the graph, with no use of the selector argument.
"""
import itertools
import math
import numpy as np


def build(decomp):
    """decomp: list of r terms, each a list of n vectors in C^2 (n even).
    Returns (n, k, edges) with edges as (u, v, tensor); system vertices are 0..n-1."""
    r, n = len(decomp), len(decomp[0])
    assert n % 2 == 0
    m = n // 2
    omega = np.exp(2j * np.pi / m)
    edges = []
    for j, term in enumerate(decomp):
        H = [n + j * n + i for i in range(n)]
        for t in range(m):  # helper pairs
            edges.append((H[2 * t], H[2 * t + 1], -omega ** t))
        for v in range(n):  # system v -> every helper of block j
            for h in H:
                edges.append((v, h, np.asarray(term[v], dtype=complex)))
    return n, n * r, edges


def state(n, k, edges):
    """psi_G from (1): sum over perfect matchings of tensor products of edge tensors."""
    N = n + k
    adj = [[] for _ in range(N)]
    for idx, (u, v, _) in enumerate(edges):
        adj[u].append(idx)
        adj[v].append(idx)
    psi = np.zeros((2,) * n, dtype=complex)

    def amp(edge, v, b):  # factor contributed at vertex v (system, colour b)
        return edge[2][b] if np.ndim(edge[2]) else edge[2]

    def rec(matched, chosen):
        free = next((x for x in range(N) if not matched >> x & 1), None)
        if free is None:
            for bits in itertools.product((0, 1), repeat=n):
                w = 1
                for e in chosen:
                    u, v, ten = edges[e]
                    if np.ndim(ten) == 0:
                        w *= ten
                    else:  # system-ancilla edge, system end is u
                        w *= ten[bits[u]]
                psi[bits] += w
            return
        for e in adj[free]:
            u, v, _ = edges[e]
            other = v if u == free else u
            if not matched >> other & 1:
                rec(matched | 1 << free | 1 << other, chosen + [e])

    rec(0, [])
    return psi


def target(decomp):
    psi = 0
    for term in decomp:
        t = np.array(1, dtype=complex)
        for a in term:
            t = np.multiply.outer(t, np.asarray(a, dtype=complex))
        psi = psi + t
    return psi


def check(n, r, rng):
    decomp = [[rng.normal(size=2) + 1j * rng.normal(size=2) for _ in range(n)] for _ in range(r)]
    odd = n % 2 == 1
    built = [term + [np.array([1, 0])] for term in decomp] if odd else decomp
    nn, k, edges = build(built)
    psi_G = state(nn, k, edges)
    if odd:  # project the extra vertex onto colour 0: it becomes an ancilla
        psi_G = psi_G[..., 0]
        k += 1
    m = nn // 2
    c = np.prod([-np.exp(2j * np.pi * t / m) for t in range(m)])
    expected = math.factorial(nn) * c ** (r - 1) * target(decomp)
    err = np.max(np.abs(psi_G - expected)) / np.max(np.abs(expected))
    return k, err


def general_state(n, k, edges):
    """psi_G from (1) for any graph: edges (u, v, t) with t a 2x2 array (both system),
    a length-2 array (u system, v ancilla) or a scalar (both ancillas)."""
    N = n + k
    psi = np.zeros((2,) * n, dtype=complex)

    def rec(matched, chosen):
        free = next((x for x in range(N) if not matched >> x & 1), None)
        if free is None:
            for bits in itertools.product((0, 1), repeat=n):
                w = 1
                for u, v, t in chosen:
                    t = np.asarray(t)
                    w *= t[bits[u], bits[v]] if t.ndim == 2 else (t[bits[u]] if t.ndim == 1 else t)
                psi[bits] += w
            return
        for u, v, t in edges:
            if free in (u, v):
                other = v if u == free else u
                if not matched >> other & 1:
                    rec(matched | 1 << free | 1 << other, chosen + [(u, v, t)])

    rec(0, [])
    return psi


def page_examples():
    """The worked examples under Definitions 1-2 and the construction on the page."""
    k0, k1 = np.array([1, 0]), np.array([0, 1])

    def ket(*bits):
        t = np.array(1.0)
        for b in bits:
            t = np.multiply.outer(t, (k0, k1)[b])
        return t

    P00, P11 = np.outer(k0, k0), np.outer(k1, k1)
    ghz4 = general_state(4, 0, [(0, 1, P00), (2, 3, P00), (0, 2, P11), (1, 3, P11)])
    w3 = general_state(3, 1, [(0, 1, P00), (0, 2, P00), (1, 2, P00), (0, 3, k1), (1, 3, k1), (2, 3, k1)])
    cancel = general_state(2, 2, [(0, 1, P00), (2, 3, 1.0), (0, 2, k0), (1, 3, -k0)])
    bell = state(*build([[k0, k0], [k1, k1]]))
    ghz_sel = state(*build([[k0] * 4, [k1] * 4]))
    checks = {
        "GHZ4 with no ancillas": np.allclose(ghz4, ket(0, 0, 0, 0) + ket(1, 1, 1, 1)),
        "W3 with one ancilla": np.allclose(w3, ket(0, 0, 1) + ket(0, 1, 0) + ket(1, 0, 0)),
        "cancelling matchings": np.allclose(cancel, 0),
        "selector, Bell pair": np.allclose(bell, -2 * (ket(0, 0) + ket(1, 1))),
        "selector, GHZ4": np.allclose(ghz_sel, -24 * (ket(0, 0, 0, 0) + ket(1, 1, 1, 1))),
    }
    for name, ok in checks.items():
        print(f"  {'ok ' if ok else 'FAIL'} {name}")


if __name__ == "__main__":
    print("page examples:")
    page_examples()
    rng = np.random.default_rng(0)
    print(" n  r   k   rel. error")
    for n, r in [(2, 1), (2, 3), (3, 2), (3, 4), (4, 2), (4, 3), (5, 2), (6, 2)]:
        k, err = check(n, r, rng)
        print(f"{n:2d} {r:2d} {k:3d}   {err:.1e}", flush=True)
