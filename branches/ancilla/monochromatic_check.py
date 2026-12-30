"""Block graph with one-colour edges only, d-level ancillas each projected on sum_t |t>. Literal sum over coloured matchings."""
import itertools, math, numpy as np
rng=np.random.default_rng(3)
def pms(v,E):
    if not v: yield []; return
    a=v[0]
    for i in range(1,len(v)):
        if (a,v[i]) in E:
            for r in pms(v[1:i]+v[i+1:],E): yield [(a,v[i])]+r
def state(n,N,d,E,proj):
    psi=np.zeros((d,)*n,complex)
    for M in pms(list(range(N)),E):
        for ch in itertools.product(*[E[e] for e in M]):
            col=[0]*N; w=1
            for (u,v),(c,x) in zip(M,ch): col[u]=col[v]=c; w=w*x
            for h in range(n,N): w=w*proj[h-n][col[h]]
            psi[tuple(col[:n])]+=w
    return psi
for n,d,r in((2,3,3),(2,5,4),(4,3,2),(4,2,2)):
    m=n//2; om=np.exp(2j*np.pi/m); a=rng.normal(size=(r,n,d))+1j*rng.normal(size=(r,n,d)); E={}
    for j in range(r):
        B=[n+j*n+i for i in range(n)]
        for v in range(n):
            for h in B: E[(v,h)]=[(s,a[j,v,s]) for s in range(d)]
        for t in range(m): E[(B[2*t],B[2*t+1])]=[(0,-om**t)]
    psi=state(n,n+n*r,d,E,np.ones((n*r,d)))
    tgt=0
    for j in range(r):
        x=a[j,0]
        for v in range(1,n): x=np.multiply.outer(x,a[j,v])
        tgt=tgt+x
    tgt=tgt*(-1)**(r-1)*math.factorial(n); print(n,d,r,abs(psi-tgt).max()/abs(tgt).max())
# fixed levels: the count of each level has fixed parity on the support
for n,k,d in((3,3,3),(4,2,3)):
    N=n+k; E={e:[(c,rng.normal()) for c in range(d)] for e in itertools.combinations(range(N),2)}
    c=rng.integers(0,d,k); psi=state(n,N,d,E,np.eye(d)[c])
    print('fixed',n,k,d,{tuple(x.count(s)%2 for s in range(d)) for x in itertools.product(range(d),repeat=n) if abs(psi[x])>1e-12},[int((c==s).sum()%2) for s in range(d)])
