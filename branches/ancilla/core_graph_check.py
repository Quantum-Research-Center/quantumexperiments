"""Exact test of the core graph of the paper (Construction "Core graph") for four particles with
M, M', M, M' levels, M >= M'.   Usage: python3 core_graph_check.py M M' [direct]

1. In the algebra of the paper, modulo the prime 2^31-1: the graph produces the zero state, and the states
   obtained by deleting two ancillas of different groups span the whole space (so the derivative is surjective).
2. With "direct": the same graph as a plain weighted graph; its matching sums are computed by brute force over
   vertex subsets and compared with the algebra.  This uses none of the identities of the proof.
"""
import sys, random
from functools import lru_cache
P=2**31-1
E0=(None,)*4; one={(E0,0):1}
def mul(A,B):
    R={}
    for (qa,ya),x in A.items():
        for (qb,yb),z in B.items():
            if ya&yb: continue
            q=[]
            for s,t in zip(qa,qb):
                if s is not None and t is not None: break
                q.append(s if t is None else t)
            else:
                k=(tuple(q),ya|yb); R[k]=(R.get(k,0)+x*z)%P
    return {k:v for k,v in R.items() if v}
def add(A,B,c=1):
    R=dict(A)
    for k,v in B.items(): R[k]=(R.get(k,0)+c*v)%P
    return {k:v for k,v in R.items() if v}
def q(v,s,c=1): t=[None]*4; t[v-1]=s; return {(tuple(t),0):c%P}
def y(g): return {(E0,1<<g):1}
def series(X,f):            # sum_i f(i) X^i, X nilpotent
    R={};T=dict(one);i=0
    while T: R=add(R,T,f(i)); T=mul(T,X); i+=1
    return R
def build(M,N):
    pairs=[]                # (group, L_c, L_a)
    for p in range(M):
        l=lambda r: add(q(2,r,2**p),q(4,(p+r)%N))
        for r in range(0,N,2):
            pairs.append((p,add(l(r+1) if r+1<N else {},y(p)),add(add(q(1,p),q(3,p)),l(r))))
        pairs.append((p,y(p),{}))
    for x in range(M):
        for r in range(0,x+1,2):
            pairs.append((M,add(q(3,r+1) if r+1<=x else {},y(M)),add(q(1,x),q(3,r))))
    pairs.append((M,y(M),{}))
    G=M+1; G+=G%2
    return pairs,G
def count(M,N): c=lambda x:x+x%2; return M*c(N)+sum(c(x) for x in range(1,M+1))+2*(M+1)+c(M+1)
def main(M,N,direct):
    pairs,G=build(M,N); k=2*len(pairs)+G; full=(1<<G)-1
    assert k==count(M,N)
    ce=lambda a,b: -(G-2) if {a,b}=={0,1} else 1
    @lru_cache(None)
    def haf(S):
        if not S: return 1
        L=[i for i in range(G) if S>>i&1]
        return sum(ce(L[0],b)*haf(S^(1<<L[0])^(1<<b)) for b in L[1:])%P
    assert haf(full)==0 and all(haf(full^(1<<a)^(1<<b)) for a in range(G) for b in range(a))
    Q={}
    for g,c,a in pairs: Q=add(Q,mul(c,a),-1)
    fact=lambda i: 1 if i==0 else fact(i-1)*pow(i,-1,P)%P
    W=series(Q,fact)
    for g,c,a in pairs: W=mul(W,add(one,mul(c,a)))
    def top(A):
        R={}
        for (qq,yy),v in A.items():
            if None not in qq: R[qq]=(R.get(qq,0)+v*haf(full^yy))%P
        return {a:b for a,b in R.items() if b}
    D=(M*N)**2
    zero=top(W)=={}
    els=[]
    for g,c,a in pairs:
        I=series(mul(c,a),lambda i:(-1)**i); els+=[(g,mul(a,I)),(g,mul(c,I))]   # vertex c deleted, vertex a deleted
    piv={}
    def reduce(v):
        v=dict(v)
        while v:
            m=min(v)
            if m not in piv:
                i=pow(v[m],-1,P); piv[m]={a:b*i%P for a,b in v.items()}; return
            c=v[m]
            for a,b in piv[m].items():
                n=(v.get(a,0)-c*b)%P
                if n: v[a]=n
                else: v.pop(a,None)
    WE=[mul(W,e) for _,e in els]
    for i in range(len(els)):
        for j in range(i):
            if els[i][0]!=els[j][0]: reduce(top(mul(WE[i],els[j][1])))
        if len(piv)==D: break
    print(f"M={M} M'={N}: k={k}  zero state: {zero}  rank of the derivative: {len(piv)} of {D}",flush=True)
    if not direct: return
    # plain graph: vertices 0..3 particles, then c,a of each pair, then the core
    n=4+k; w={}
    def put(u,v,x): w[u,v]=w[v,u]=x%P
    vert=[(4+2*i,5+2*i) for i in range(len(pairs))]; Y=4+2*len(pairs)
    def matching_sum(z,extra=None):
        w.clear()
        for (g,Lc,La),(c,a) in zip(pairs,vert):
            put(c,a,1)
            for L,h in ((Lc,c),(La,a)):
                for (qq,yy),v in L.items():
                    if yy: put(h,Y+yy.bit_length()-1,v)
                    else:
                        i=next(i for i in range(4) if qq[i] is not None)
                        if qq[i]==z[i]: put(h,i,v)
        for (qq,yy),v in Q.items():
            I=[i for i in range(4) if qq[i] is not None]
            if all(qq[i]==z[i] for i in I):
                if yy: I=I+[Y+yy.bit_length()-1]
                put(I[0],I[1],v)
        for a in range(G):
            for b in range(a): put(Y+a,Y+b,ce(a,b))
        if extra: put(*extra,1)
        nb={u:[v for v in range(n) if (u,v) in w] for u in range(n)}
        order=[v for p in vert for v in p]+list(range(4))+list(range(Y,n)); memo={}
        def rec(S):
            if not S: return 1
            if S in memo: return memo[S]
            u=next(o for o in order if S>>o&1); T=S^(1<<u)
            r=sum(w[u,v]*rec(T^(1<<v)) for v in nb[u] if T>>v&1)%P; memo[S]=r; return r
        return rec((1<<n)-1)
    import itertools
    Z=list(itertools.product(range(M),range(N),range(M),range(N)))
    ok=all(matching_sum(z)==0 for z in Z)
    rng=random.Random(5); ok2=True; seen=0
    while seen<6:
        i,j=rng.sample(range(len(els)),2)
        if els[i][0]==els[j][0]: continue
        t=top(mul(WE[i],els[j][1]))
        if not t: continue
        seen+=1
        # els[2m] belongs to deleting c_m, els[2m+1] to deleting a_m
        e=(vert[i//2][i%2],vert[j//2][j%2])
        ok2&=all(matching_sum(z,e)==t.get(z,0) for z in Z)
    print('   brute-force matching sums: zero state',ok,'; six derivatives agree',ok2,flush=True)
if __name__=='__main__':
    if len(sys.argv)>2: main(int(sys.argv[1]),int(sys.argv[2]),'direct' in sys.argv)
    else:
        for M,Mp in [(2,2),(3,2),(3,3),(4,2),(4,3),(4,4)]: main(M,Mp,M*Mp<=6)
