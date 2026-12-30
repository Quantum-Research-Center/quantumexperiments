"""Rigorous certificate for a regular zero (Newton-Kantorovich in exact arithmetic).

w is a rational point near a zero of Phi, J = dPhi(w), and B a rational p x D matrix close to a right inverse of J.
Consider g(u) = Phi(w+Bu) for u in C^D with the maximum norm (all row sums below are the induced norms).
If  a = |g(0)|,  b = ||I - J B||,  and K bounds the second derivative of g for |u|<=r, then
        b + K r < 1   and   a <= r (1 - b - K r)
imply that u -> u - g(u) is a contraction of the ball |u|<=r. So Phi has an exact zero there, with a surjective derivative.

Usage: python3 regular_zero_certificates.py [d_n_k ...]    (approximate zeros are read from regular_zeros.json)
"""
import json, os, sys, itertools, numpy as np
from fractions import Fraction as F

def pms(v):
    if not v: yield []; return
    a=v[0]
    for i in range(1,len(v)):
        for r in pms(v[1:i]+v[i+1:]): yield [(a,v[i])]+r
def setup(n,k,d):
    N=n+k; idx={}; c=0; lev=[d]*n+[1]*k
    for e in itertools.combinations(range(N),2): idx[e]=c; c+=lev[e[0]]*lev[e[1]]
    X=np.array(list(itertools.product(range(d),repeat=n))).reshape(-1,n); X=np.hstack([X,np.zeros((len(X),k),int)])
    M=[np.stack([idx[e]+X[:,e[0]]*lev[e[1]]+X[:,e[1]] for e in m],1) for m in pms(list(range(N)))]
    return c,M,len(X)
def PhiJ(w,M,D,J=True):
    f=np.zeros(D,complex); Jm=np.zeros((D,len(w)),complex) if J else None; r=np.arange(D)
    for I in M:
        W=w[I]; f+=W.prod(1)
        if J:
            q=I.shape[1]; pre=np.ones((D,q+1),complex); suf=np.ones((D,q+1),complex)
            for a in range(q): pre[:,a+1]=pre[:,a]*W[:,a]
            for a in range(q-1,-1,-1): suf[:,a]=suf[:,a+1]*W[:,a]
            for a in range(q): Jm[r,I[:,a]]+=pre[:,a]*suf[:,a+1]
    return f,Jm
S=1<<160
def certify(d,n,k,w):
    p,M,D=setup(n,k,d); Ml=[m.tolist() for m in M]; q=(n+k)//2
    def exact(re,im,jac=False):
        f=[[0,0] for _ in range(D)]; J=[{} for _ in range(D)] if jac else None
        for m in Ml:
            for x in range(D):
                I=m[x]; pre=[(1,0)]
                for i in I:
                    a,b=pre[-1]; pre.append((a*re[i]-b*im[i],a*im[i]+b*re[i]))
                f[x][0]+=pre[-1][0]; f[x][1]+=pre[-1][1]
                if jac:
                    s=(1,0)
                    for j in range(q-1,-1,-1):
                        a,b=pre[j]; c=J[x].get(I[j],(0,0)); J[x][I[j]]=(c[0]+a*s[0]-b*s[1],c[1]+a*s[1]+b*s[0])
                        a,b=s; i=I[j]; s=(a*re[i]-b*im[i],a*im[i]+b*re[i])
        return f,J
    Jf=PhiJ(w,M,D)[1]; Bf=np.linalg.pinv(Jf)
    re=[int(F(float(z.real))*S) for z in w]; im=[int(F(float(z.imag))*S) for z in w]
    T=1<<40; Br=[[round(float(z.real)*T) for z in r] for r in Bf]; Bi=[[round(float(z.imag)*T) for z in r] for r in Bf]
    for it in range(6):
        f,_=exact(re,im); fr=[a[0]//S**(q-1) for a in f]; fi=[a[1]//S**(q-1) for a in f]
        if max(map(abs,fr+fi))<S>>120: break
        for i in range(p):
            re[i]-=sum(a*x-b*y for a,b,x,y in zip(Br[i],Bi[i],fr,fi))//T
            im[i]-=sum(a*y+b*x for a,b,x,y in zip(Br[i],Bi[i],fr,fi))//T
    f,J=exact(re,im,True)
    a=max(F(abs(x)+abs(y),S**q) for x,y in f)
    b=F(0)
    for x in range(D):
        tot=0
        for y in range(D):
            r=sum(c[0]*Br[i][y]-c[1]*Bi[i][y] for i,c in J[x].items()); s=sum(c[0]*Bi[i][y]+c[1]*Br[i][y] for i,c in J[x].items())
            tot+=abs(r-(S**(q-1)*T if x==y else 0))+abs(s)
        b=max(b,F(tot,S**(q-1)*T))
    nB=max(F(sum(abs(x)+abs(y) for x,y in zip(Br[i],Bi[i])),T) for i in range(p))
    mw=max(F(abs(x)+abs(y),S) for x,y in zip(re,im))
    r=F(1,10**20); K=len(M)*q*(q-1)*(mw+nB*r)**(q-2)*nB**2
    ok= b+K*r<1 and a<=r*(1-b-K*r)
    print(f'd={d} n={n} k={k}: residual {float(a):.1e}, |I-JB| {float(b):.1e}, K {float(K):.1e}  ->  every state is produced: {ok}',flush=True)
    return ok

if __name__=='__main__':
    data=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'regular_zeros.json')))
    for a in sys.argv[1:] or data:
        d,n,k=map(int,a.split('_')); certify(d,n,k,np.array([complex(*z) for z in data[a]]))
