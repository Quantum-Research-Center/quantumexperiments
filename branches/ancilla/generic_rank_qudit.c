/* Exact generic dimension of the set of n-qudit states (d levels) made with k ancillas.
 *
 * Same method as generic_rank_exact.c, for any number of levels d: rank of the Jacobian of the
 * matching sum at a random point modulo the prime 2^31-1. The rank mod p is a lower bound for
 * the generic rank over C. The upper bound is the smaller of
 *   count = p - (n+k) + 1 - e,  p = d^2 C(n,2) + d n k + C(k,2)   (qudit.html, sections 4 and 5)
 *           e = 3d-1 for n = 3,  e = 3 for n = 4 and k >= 2,  e = 0 otherwise
 *   d^n
 * and when it equals the rank the value is exact. With "joint" the ancillas also have d levels,
 * all pairs have d^2 weights, and the ancillas are projected onto one fixed random joint state.
 *
 * gcc -O2 -o /tmp/generic_rank_qudit generic_rank_qudit.c
 * /tmp/generic_rank_qudit d n k [seed] [joint]
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define P 2147483647ULL
#define MAXN 26
#define MAXD 8
typedef uint64_t u64;
static u64 w[MAXN][MAXN][MAXD][MAXD]; static int id[MAXN][MAXN][MAXD][MAXD];
static u64 pw(u64 a,u64 e){u64 r=1;for(;e;e>>=1,a=a*a%P)if(e&1)r=r*a%P;return r;}
static long ip(long a,int e){long r=1;while(e--)r*=a;return r;}
static u64 rnd(void){return (((u64)rand()<<20)^rand())%P;}
int main(int c,char**v){
  int d=atoi(v[1]),n=atoi(v[2]),k=atoi(v[3]),N=n+k,np=0,joint=c>5;
  if(N>=MAXN||d>MAXD||N%2)return puts("need d<=8, n+k even and < 26"),1;
  srand(c>4?atoi(v[4]):1);
  for(int a=0;a<N;a++)for(int b=a+1;b<N;b++)
    for(int i=0;i<(a<n||joint?d:1);i++)for(int j=0;j<(b<n||joint?d:1);j++){w[a][b][i][j]=rnd();id[a][b][i][j]=np++;}
  long R=ip(d,n),cc=joint?ip(d,k):1; uint32_t full=(1u<<N)-1;
  u64*J=calloc((size_t)R*np,8),*H=calloc((size_t)1<<N,8),*chi=malloc(8*cc); int col[MAXN]={0};
  for(long e=0;e<cc;e++)chi[e]=joint?rnd():1;
  for(long x=0;x<R;x++)for(long e=0;e<cc;e++){
    long t=x; for(int q=0;q<n;q++){col[q]=t%d;t/=d;}
    t=e; for(int q=n;q<N;q++){col[q]=t%d;t/=d;}
    H[0]=1;                       /* H[S] = matching sum of the vertex set S */
    for(uint32_t S=1;S<=full;S++){ if(__builtin_popcount(S)&1)continue;
      /* sets of ancillas only do not depend on x; bits 0..n-1 are the qudits */
      if(!joint&&x&&!(S&((1u<<n)-1)))continue;
      int a=__builtin_ctz(S); uint32_t T=S&(S-1); u64 s=0;
      for(uint32_t q=T;q;q&=q-1){int b=__builtin_ctz(q); s=(s+w[a][b][col[a]][col[b]]*H[T&~(1u<<b)])%P;}
      H[S]=s;}
    for(int a=0;a<N;a++)for(int b=a+1;b<N;b++){
      u64*q=&J[(size_t)x*np+id[a][b][col[a]][col[b]]]; *q=(*q+chi[e]*H[full&~(1u<<a)&~(1u<<b)])%P;}
  }
  long r=0;
  for(int q=0;q<np&&r<R;q++){long p=r;while(p<R&&!J[p*np+q])p++; if(p==R)continue;
    if(p!=r)for(int j=0;j<np;j++){u64 t=J[p*np+j];J[p*np+j]=J[r*np+j];J[r*np+j]=t;}
    u64 inv=pw(J[r*np+q],P-2);
    for(long i=r+1;i<R;i++){u64 f=J[i*np+q]*inv%P; if(f)for(int j=q;j<np;j++)J[i*np+j]=(J[i*np+j]+(P-f)*J[r*np+j])%P;}
    r++;}
  long cnt=np-N+1-(joint?0:n==3?3*d-1:n==4&&k>=2?3:0),ub=cnt<R?cnt:R;
  printf("%sd=%d n=%d k=%d weights=%d count=%ld rank=%ld d^n=%ld %s%s\n",joint?"joint ":"",d,n,k,np,cnt,r,R,
    r==ub?"exact":"below upper bound",r==R?" FULL":"");
}
