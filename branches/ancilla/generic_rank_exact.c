/* Exact generic dimension of R_{n,k} (states of n qubits made with k ancillas).
 *
 * Rank of the Jacobian of the matching sum at a random point modulo the prime 2^31-1.
 * A rank mod p at any point is a lower bound for the generic rank over C, and
 * min(2^n, p(n,k)-(n+k)+1) is an upper bound (Proposition 4). When the two agree the
 * value is exact, not just numerical.
 *
 * d psi_x / d w(u,v,cu,cv) = sum over matchings of V\{u,v}, if x shows cu at u and cv at v.
 *
 * With a fourth argument "joint", all pairs get four weights and the ancillas are projected
 * onto one fixed random state Phi of all k ancillas (lower.html, section 11). The upper bound
 * is then min(2^n, (2N-1)(N-1)) with N = n+k; it need not be reached.
 *
 * gcc -O2 -o /tmp/generic_rank generic_rank_exact.c && /tmp/generic_rank 8 10
 * /tmp/generic_rank 8 6 1 joint
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define P 2147483647ULL
typedef uint64_t u64;
static u64 pw(u64 a, u64 e){u64 r=1;for(;e;e>>=1,a=a*a%P)if(e&1)r=r*a%P;return r;}
int main(int c,char**v){
  int n=atoi(v[1]),k=atoi(v[2]),N=n+k,np=0; static u64 w[26][26][2][2]; static int id[26][26][2][2];
  srand(c>3?atoi(v[3]):1); int joint=c>4, cc=joint?1<<k:1;
  for(int a=0;a<N;a++)for(int b=a+1;b<N;b++)for(int i=0;i<(a<n||joint?2:1);i++)for(int j=0;j<(b<n||joint?2:1);j++){
    w[a][b][i][j]=(((u64)rand()<<20)^rand())%P; id[a][b][i][j]=np++;}
  int R=1<<n; u64*J=calloc((size_t)R*np,8),*H=calloc((size_t)1<<N,8); uint32_t full=(1u<<N)-1;
  u64*phi=malloc(8*cc); for(int e=0;e<cc;e++)phi[e]=joint?(((u64)rand()<<20)^rand())%P:1;
  for(int x=0;x<R;x++)for(int e=0;e<cc;e++){
    #define C(q) ((q)<n?(x>>(q))&1:(e>>((q)-n))&1)
    H[0]=1;
    for(uint32_t S=1;S<=full;S++){ if(__builtin_popcount(S)&1)continue;
      int a=__builtin_ctz(S); u64 s=0; uint32_t T=S&(S-1);
      for(uint32_t t=T;t;t&=t-1){int b=__builtin_ctz(t); s=(s+w[a][b][C(a)][C(b)]*H[T&~(1u<<b)])%P;}
      H[S]=s;}
    for(int a=0;a<N;a++)for(int b=a+1;b<N;b++) {u64*t=&J[(size_t)x*np+id[a][b][C(a)][C(b)]]; *t=(*t+phi[e]*H[full&~(1u<<a)&~(1u<<b)])%P;}
  }
  int r=0;
  for(int q=0;q<np&&r<R;q++){int p=r;while(p<R&&!J[(size_t)p*np+q])p++; if(p==R)continue;
    if(p!=r)for(int j=0;j<np;j++){u64 t=J[(size_t)p*np+j];J[(size_t)p*np+j]=J[(size_t)r*np+j];J[(size_t)r*np+j]=t;}
    u64 inv=pw(J[(size_t)r*np+q],P-2);
    for(int i=r+1;i<R;i++){u64 f=J[(size_t)i*np+q]*inv%P; if(f)for(int j=q;j<np;j++)J[(size_t)i*np+j]=(J[(size_t)i*np+j]+(P-f)*J[(size_t)r*np+j])%P;}
    r++;}
  int ub=np-N+1; if(ub>R)ub=R;
  printf("%sn=%d k=%d params=%d upper=%d rank=%d 2^n=%d %s\n",joint?"joint ":"",n,k,np,ub,r,R,r==ub?"exact":"below upper bound");
}
