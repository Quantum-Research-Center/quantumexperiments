"""Exact brute-force test of the composition lemma: a random reduced graph H on particles with several levels is attached
to token families (gate layers, splitters); all amplitudes must equal C * <labels| psi_H>, with one constant C."""
import random, itertools
P=2**31-1; R=random.Random(3)
class Net:
    def __init__(s,n): s.n=n; s.N=n; s.e={}          # edge (u,colour|None),(v,colour|None) -> weight
    def new(s): s.N+=1; return s.N-1
    def edge(s,a,b,w=1): s.e[(a,b)]=(s.e.get((a,b),0)+w)%P
    def box(s,guests):
        q=[s.new() for _ in range(4)]; s.edge((q[0],None),(q[1],None),-1); s.edge((q[2],None),(q[3],None),1)
        for g in guests:
            for h in q: s.edge(g,(h,None))
    def pp(s): a,c=s.new(),s.new(); s.edge((a,None),(c,None)); return (a,None),(c,None)
    def layer(s,F1,F2):
        z=(s.new(),None); out=[]
        for l1 in sorted({l for _,l in F1}):
            for l2 in sorted({l for _,l in F2}):
                a,c=s.pp(); s.box([a,z]+[p for p,l in F1 if l==l1]+[p for p,l in F2 if l==l2]); out.append((c,(l1,l2)))
        return out
    def split(s,F,f):
        z=(s.new(),None); A=[];B=[]
        for l in sorted({l for _,l in F}):
            a,c=s.pp(); b,e=s.pp(); s.box([a,b,z]+[p for p,m in F if m==l]); A.append((c,f(l)[0])); B.append((e,f(l)[1]))
        return A,B
    def attach(s,fams,k):
        """random reduced graph H with k ancillas on the token families; returns H as a function of labels"""
        labs=[sorted({l for _,l in F}) for F in fams]; anc=[(s.new(),None) for _ in range(k)]; w={}
        nodes=[('f',i) for i in range(len(fams))]+[('h',i) for i in range(k)]
        opts=lambda t:[(t,l) for l in labs[t[1]]] if t[0]=='f' else [(t,None)]
        ends=lambda t:[p for p,l in fams[t[0][1]] if l==t[1]] if t[0][0]=='f' else [anc[t[0][1]]]
        for a,b in itertools.combinations(nodes,2):
            for u in opts(a):
                for v in opts(b):
                    w[u,v]=R.randrange(1,P)
                    for x in ends(u):
                        for y in ends(v): s.edge(x,y,w[u,v])
        def H(z):
            V=[(('f',i),z[i]) for i in range(len(fams))]+[(('h',i),None) for i in range(k)]
            def r(L): return 1 if not L else sum(w[L[0],L[i]]*r(L[1:i]+L[i+1:]) for i in range(1,len(L)))%P
            return r(V)
        return H
    def amp(s,x):
        w=[{} for _ in range(s.N)]
        for ((u,cu),(v,cv)),c in s.e.items():
            if (cu is None or x[u]==cu) and (cv is None or x[v]==cv): w[u][v]=w[u].get(v,0)+c; w[v][u]=w[v].get(u,0)+c
        # eliminate vertices in order of creation, keep table over subsets of matched later vertices
        T={0:1}; full=(1<<s.N)-1
        for u in reversed(range(s.N)):
            N={}
            for S,c in T.items():
                if S>>u&1: N[S]=(N.get(S,0)+c)%P; continue
                for v,g in w[u].items():
                    if v<u and not S>>v&1: K=S|1<<v|1<<u; N[K]=(N.get(K,0)+c*g)%P
            T={S&((1<<u)-1):0 for S in N}
            for S,c in N.items(): T[S&((1<<u)-1)]=(T[S&((1<<u)-1)]+c)%P
        return T.get(0,0)
def test(name,net,lab,H,xs):
    C=None; ok=True
    for x in xs:
        a=net.amp(x); h=H(lab(x))
        c=a*pow(h,-1,P)%P; C=c if C is None else C; ok&=(c==C)
    print(name,'ancillas',net.N-net.n,'one nonzero constant for all',len(xs),'strings:',ok and C!=0,flush=True)
q=lambda v,d:[((v,s),s) for s in range(d)]
b=Net(3); H=b.attach([b.layer(q(0,2),q(1,2)),q(2,2)],2); test('gate layer + qubit',b,lambda x:((x[0],x[1]),x[2]),H,list(itertools.product(range(2),repeat=3)))
b=Net(2); A,B=b.split(q(0,4),lambda s:(s%2,s//2)); H=b.attach([A,B,q(1,2)],1); test('splitter + qubit',b,lambda x:(x[0]%2,x[0]//2,x[1]),H,list(itertools.product(range(4),range(2))))
b=Net(2); A,B=b.split(b.layer(q(0,2),q(1,2)),lambda l:l); H=b.attach([A,B],2); test('splitter on a gate layer',b,lambda x:(x[0],x[1]),H,list(itertools.product(range(2),repeat=2)))
