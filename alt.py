import json,collections
for d in("fri","sat"):
    J=json.load(open(f"calc/{d}.json"));M=json.load(open(f"calc/{d}_meta.json"));pop=[m[3] for m in M];T=sum(pop)
    L=open(f"calc/{d}.out").read().split("\n");b=[max(68340,int(x)) for x in L[0].split()[1:]]
    loss=[0]*len(b);by=[None]*len(b);tm={}
    for l in L[1:]:
        p=l.split()
        if len(p)>1 and p[1]=="0":
            k=int(p[0]);mx=0
            for x in p[2:]:
                a,v=map(int,x.split(":"));q=b[a]-max(68340,v);mx=max(mx,q)
                if q>loss[a]:loss[a]=q;by[a]=k
            tm[k]=mx
    print("==",d,T,"便",len(tm));B=[(0,600,"10分未満"),(600,1800,"10-30"),(1800,3600,"30-60"),(3600,9e9,"60以上")]
    for lo,hi,n in B:
        s=[a for a in range(len(b)) if lo<=loss[a]<hi];print(n,sum(pop[a] for a in s),f"{sum(pop[a] for a in s)/T:.1%}","町丁目",len(s),"便(最大がこの帯)",sum(lo<=v<hi for v in tm.values()))
    print("便: 影響ゼロ",sum(v==0 for v in tm.values()))
    w=collections.Counter();wt=collections.Counter();tw=collections.Counter()
    for a in range(len(b)):
        wt[M[a][1]]+=pop[a]
        if loss[a]>=1800:w[M[a][1]]+=pop[a];tw[by[a]]+=pop[a]
    for c in wt:print(c,w[c],wt[c],f"{w[c]/wt[c]:.0%}")
    print("30分以上をになう便",len(tw),"上位",[(v,J["trips"][k].split(":")[0]) for k,v in tw.most_common(12)])
    n=[a for a in range(len(b)) if loss[a]>=1800];x=collections.Counter()
    for a in n:x["21時台まで" if b[a]<79200 else "22時台" if b[a]<82800 else "23時台" if b[a]<86400 else "0時以降"]+=pop[a]
    print("いまの最終の時間帯",x)
