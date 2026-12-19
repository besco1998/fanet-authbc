// Access-rule event model (same rule as dcf_unsaturated), instrumented, plus unequal per-station rates.
// usage: sim N f Tf slot difs W delta src seed0 runs simtime [rates mode] ; src: 0 redrawn each period (ns-3's designated source), 1 fixed phase
// with +-100 us jitter, 2 Poisson, 3 fixed phase (frozen), 4 fixed phase + U(0, 0.1 ms)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64; static u64 S[2];
static inline u64 rx(void){u64 a=S[0],b=S[1];S[0]=b;a^=a<<23;S[1]=a^b^(a>>17)^(b>>26);return S[1]+b;}
static inline double U(void){return (rx()>>11)*(1.0/9007199254740992.0);}
typedef struct{double t;int n;}A; static int cmp(const void*x,const void*y){double a=((A*)x)->t,b=((A*)y)->t;return (a>b)-(a<b);}
#define MX 2048
int main(int c,char**v){
 int N=atoi(v[1]);double f=atof(v[2]),T=atof(v[3]),sl=atof(v[4]),di=atof(v[5]);int W=atoi(v[6]);double d=atof(v[7]);int src=atoi(v[8]);
 int s0=atoi(v[9]),runs=atoi(v[10]);double ST=atof(v[11]); 
 // optional: tagged design: station 0 at rate f, others at rate f*mult (mult=v[12]) ; loss reported for station 0 and all
 double mult=c>12?atof(v[12]):1.0; double m0=c>13?atof(v[13]):1.0;
 double fr=0,lo=0,fr0=0,lo0=0,both=0,one=0,none=0,def=0,met=0; double sq=0,sm=0;
 for(int r=0;r<runs;r++){ S[0]=0x9E3779B97F4A7C15ULL*(u64)(s0+r+1);S[1]=0xD1B54A32D192ED03ULL^(S[0]>>3);for(int i=0;i<20;i++)rx();
  long cap=0;for(int n=0;n<N;n++)cap+=(long)(ST*f*(n?mult:m0)*1.5)+50; A*a=malloc(cap*sizeof(A));long M=0;
  for(int n=0;n<N;n++){double P=1/(f*(n?mult:m0)),ph=U();
   if(src==2){double t=-log(1-U())*P;while(t<ST&&M<cap){a[M].t=t;a[M++].n=n;t+=-log(1-U())*P;}}
   else{double off=U()*P;for(long k=0;k<(long)(ST/P);k++){double x=src==0?U()*P:src==3?off:src==4?off+U()*1e-4:off+(U()-.5)*2e-4;a[M].t=k*P+x+(src==1?2e-4:0);a[M++].n=n;}} (void)ph;}
  qsort(a,M,sizeof(A),cmp);
  int cn[MX];int q[MX];int wt[MX];double metc[MX];for(int i=0;i<N;i++){cn[i]=-1;q[i]=0;wt[i]=0;metc[i]=0;}
  // wt: head-of-queue frame of station waited (deferred) ; metc: deferred others met so far
  double idle=0;long i=0;int left=0;double rf=0,rl=0;
  while(i<M||left){double ready=idle+di,ta=i<M?a[i].t:1e18;
   if(ta<ready){int n=a[i].n;i++;if(cn[n]<0)cn[n]=rx()%W;
     if(q[n]==0){wt[n]=1;metc[n]=0;for(int k=0;k<N;k++)if(k!=n&&q[k]&&wt[k]){metc[n]++;metc[k]++;}}
     q[n]++;left++;continue;}
   int low=1<<30;for(int k=0;k<N;k++)if(cn[k]>=0&&cn[k]<low)low=cn[k];
   double st;int el;int zero=0;
   if(low<(1<<30)&&ready+low*sl<=ta){st=ready+low*sl;el=low;zero=1;}
   else if(ta<1e17){st=ta;el=(int)((st-ready)/sl+1e-9);}else break;
   int sn[MX],w_[MX],ns=0;double last=st;
   for(int k=0;k<N;k++)if(cn[k]>=0){cn[k]-=el;if(zero&&cn[k]==0){cn[k]=-1;if(q[k]){sn[ns]=k;w_[ns++]=wt[k];}}}
   idle=st-di; if(!ns&&zero)continue;
   int first=!zero;
   while(i<M&&(first||a[i].t<st+d)){first=0;int n=a[i].n;double t=a[i].t;i++;
     if(cn[n]>=0){if(q[n]==0){wt[n]=1;metc[n]=0;for(int k=0;k<N;k++)if(k!=n&&q[k]&&wt[k]){metc[n]++;metc[k]++;}}q[n]++;left++;}
     else{int dup=0;for(int k=0;k<ns;k++)if(sn[k]==n)dup=1;if(q[n]==0&&!dup)wt[n]=0;q[n]++;left++;if(!dup){sn[ns]=n;w_[ns++]=0;if(t>last)last=t;}}}
   if(!ns)continue;
   double tb=ready+(el+1)*sl-st;
   if(tb<d){for(int k=0;k<N;k++)if(cn[k]==1&&q[k]){cn[k]=-1;sn[ns]=k;w_[ns++]=wt[k];if(st+tb>last)last=st+tb;}}
   if(st>=1.0){for(int k=0;k<ns;k++){fr++;rf++;if(sn[k]==0)fr0++;if(w_[k]){def++;met+=metc[sn[k]];}
      if(ns>1){lo++;rl++;if(sn[k]==0)lo0++;int ow=0;for(int j=0;j<ns;j++)if(j!=k&&w_[j])ow=1; if(w_[k]&&ow)both++;else if(w_[k]||ow)one++;else none++;}}}
   idle=last+T;
   for(int k=0;k<ns;k++){int n=sn[k];q[n]--;left--;cn[n]=rx()%W;if(q[n]){wt[n]=1;metc[n]=0;for(int j=0;j<N;j++)if(j!=n&&q[j]&&wt[j]){metc[n]++;metc[j]++;}}}
  }
  free(a); if(rf){sm+=rl/rf;sq+=rl/rf*rl/rf;}
 }
 double mean=sm/runs,se=sqrt(fmax(0,sq/runs-mean*mean)/runs);
 printf("%.7f %.7f %.6f %.6f %.6f %.5f %.5f %.7f %.0f\n",lo/fr,se,both/fr,one/fr,none/fr,def/fr,def?met/def:0,fr0?lo0/fr0:0,fr0);
}
