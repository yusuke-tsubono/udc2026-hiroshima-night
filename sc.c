#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct{int d,a,u,v,k;}C;
int S,T,N,O,F,A;C*c,*q;int*oi;double*ow;int*fs,*fj;double*fw;double*arr;char*on;int*pop,*fx,*as,*al;int*last;
static inline void relax(int i,double t){for(int e=fs[i];e<fs[i+1];e++){double x=t+fw[e];if(x<arr[fj[e]])arr[fj[e]]=x;}}
static void run(C*q,int n,int*al_){for(int i=0;i<S;i++)last[i]=-1;int p=0;
 for(int dep=68400;dep<=97200;dep+=60){for(int i=0;i<S;i++)arr[i]=1e9;memset(on,0,T+1);
  while(p<n&&q[p].d<dep)p++;
  for(int i=0;i<O;i++){double x=dep+ow[i];if(x<arr[oi[i]])arr[oi[i]]=x;}
  for(int i=0;i<O;i++)relax(oi[i],arr[oi[i]]);
  for(int e=p;e<n;e++){C*x=q+e;if(on[x->k]||arr[x->u]<=x->d){on[x->k]=1;if(x->a<arr[x->v]){arr[x->v]=x->a;relax(x->v,x->a);}}}
  for(int i=0;i<S;i++)if(arr[i]<1e9)last[i]=dep;}
 for(int a=0;a<A;a++){int m=fx[a];for(int e=as[a];e<as[a+1];e++)if(last[al[e]]>m)m=last[al[e]];al_[a]=m;}}
int main(int ac,char**av){char fn[99];sprintf(fn,"calc/%s.txt",av[1]);FILE*f=fopen(fn,"r");fscanf(f,"%d%d%d%d%d",&S,&T,&N,&O,&F);
 c=malloc(N*sizeof(C));q=malloc(3*N*sizeof(C));for(int i=0;i<N;i++)fscanf(f,"%d%d%d%d%d",&c[i].d,&c[i].a,&c[i].u,&c[i].v,&c[i].k);
 oi=malloc(O*4);ow=malloc(O*8);for(int i=0;i<O;i++)fscanf(f,"%d%lf",oi+i,ow+i);
 fs=calloc(S+2,4);fj=malloc(F*4);fw=malloc(F*8);for(int i=0;i<F;i++){int a;fscanf(f,"%d%d%lf",&a,fj+i,fw+i);fs[a+1]++;}for(int i=0;i<S;i++)fs[i+1]+=fs[i];
 sprintf(fn,"calc/%s_area.txt",av[1]);f=fopen(fn,"r");fscanf(f,"%d",&A);pop=malloc(A*4);fx=malloc(A*4);as=calloc(A+1,4);al=malloc(40000000);int z=0;
 for(int a=0;a<A;a++){int n;fscanf(f,"%d%d%d",pop+a,fx+a,&n);while(n--)fscanf(f,"%d",al+z++);as[a+1]=z;}
 arr=malloc(S*8);on=malloc(T+1);last=malloc(S*4);int*b=malloc(A*4),*r=malloc(A*4);run(c,N,b);
 printf("base");for(int a=0;a<A;a++)printf(" %d",b[a]);puts("");
 char*u=calloc(T,1);for(int i=0;i<N;i++)u[c[i].k]=1;
 for(int k=0;k<T;k++)if(u[k])for(int m=0;m<3;m++){/*0 remove 1 shift 2 add*/
  int n=0;C ex[400];int ne=0;if(m)for(int i=0;i<N;i++)if(c[i].k==k){ex[ne]=c[i];ex[ne].d+=1800;ex[ne].a+=1800;if(m==2)ex[ne].k=T;ne++;}
  int p=0;if(m==2)on=realloc(on,T+2);
  for(int i=0;i<N;i++){while(p<ne&&ex[p].d<c[i].d)q[n++]=ex[p++];if(m==2||c[i].k!=k)q[n++]=c[i];}while(p<ne)q[n++]=ex[p++];
  run(q,n,r);int any=0;for(int a=0;a<A;a++)any|=r[a]!=b[a];
  printf("%d %d",k,m);if(any)for(int a=0;a<A;a++)if(r[a]!=b[a])printf(" %d:%d",a,r[a]);puts("");}
}
