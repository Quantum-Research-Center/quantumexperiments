"""Generic dimension of the graph-realizable set R_{n,k} of n-qubit states with k ancillas.

Model (see branches/ancilla/reference.html):
  system vertices 0..n-1 carry colours {0,1}; ancilla vertices n..n+k-1 are detected in colour 0.
  Edge parameters: system-system 4 weights (one per colour pair), system-ancilla 2, ancilla-ancilla 1.
  psi = sum over perfect matchings M of the product of the edge tensors of M.

psi is multilinear in the weights of each edge (an edge appears at most once in a matching), so
d psi / d w = psi(w=1) - psi(w=0) exactly. The rank of the complex Jacobian at a random point is the
dimension of the Zariski closure of R_{n,k} (as a cone in C^(2^n)) with probability 1.

Run:  python3 branches/ancilla/realizability_rank.py
"""
import itertools
import numpy as np


def perfect_matchings(vs):
    if not vs:
        yield []
        return
    a = vs[0]
    for i in range(1, len(vs)):
        b = vs[i]
        rest = vs[1:i] + vs[i + 1:]
        for m in perfect_matchings(rest):
            yield [(a, b)] + m


def params(n, k):
    """List of (edge, colour_u, colour_v) parameters; ancilla colour is always 0."""
    out = []
    for u, v in itertools.combinations(range(n + k), 2):
        cu = (0, 1) if u < n else (0,)
        cv = (0, 1) if v < n else (0,)
        for a in cu:
            for b in cv:
                out.append(((u, v), a, b))
    return out


def edge_tensors(n, k, P, w):
    """Edge tensor for every vertex pair: shape (2,2), (2,), () by endpoint type."""
    T = {}
    for (e, a, b), x in zip(P, w):
        u, v = e
        if e not in T:
            T[e] = np.zeros((2 if u < n else 1, 2 if v < n else 1), dtype=complex)
        T[e][a, b] += x
    return T


def state(n, k, P, w, pms):
    T = edge_tensors(n, k, P, w)
    letters = "abcdefghijklmnopqrstuvwxyz"
    psi = np.zeros((2,) * n, dtype=complex)
    for m in pms:
        ops, subs = [], []
        for (u, v) in m:
            t = T[(u, v)]
            # ancilla legs have dimension 1: squeeze them away
            sub = ""
            if u < n:
                sub += letters[u]
            if v < n:
                sub += letters[v]
            ops.append(t.reshape([s for s in t.shape if s != 1] or []) if t.size > 1 else t.reshape(()))
            subs.append(sub)
        out = letters[:n]
        psi += np.einsum(",".join(subs) + "->" + out, *ops)
    return psi.reshape(-1)


def generic_rank(n, k, seed=0):
    rng = np.random.default_rng(seed)
    P = params(n, k)
    pms = list(perfect_matchings(list(range(n + k))))
    w = rng.normal(size=len(P)) + 1j * rng.normal(size=len(P))
    J = np.empty((2 ** n, len(P)), dtype=complex)
    for i in range(len(P)):
        w1 = w.copy(); w1[i] = 1
        w0 = w.copy(); w0[i] = 0
        J[:, i] = state(n, k, P, w1, pms) - state(n, k, P, w0, pms)
    s = np.linalg.svd(J, compute_uv=False)
    return int((s > s[0] * 1e-9).sum()), len(P)


if __name__ == "__main__":
    print(" n  k  params  generic-dim  target 2^n  full?")
    for n in range(1, 9):
        for k in range(n % 2, 9, 2):
            if n + k > 10:
                break
            r, p = generic_rank(n, k)
            print(f"{n:2d} {k:2d} {p:7d} {r:12d} {2**n:11d}  {'yes' if r == 2**n else ''}", flush=True)
