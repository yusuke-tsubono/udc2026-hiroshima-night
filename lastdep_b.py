# 流川の起点から、各停留所・駅に「何時に出発すれば帰れるか（最終出発時刻）」を計算する
# 方法：出発時刻を1分刻みでずらし、毎回「乗り継ぎ込みでどこまで行けるか」を調べる（CSAという探索法）
# 12/4版：起点から乗れる範囲を道のり1km（800m→1000m）に変更。
# 試算B：JRの駅は「点」ではなく、国土数値情報のホームの線のいちばん近い点までの距離で歩く時間を測る（4つ目の引数に stations_hiroshima.json）
import csv, math, sys, collections, datetime, json
D = sys.argv[1]; DATE = sys.argv[2]; OUT = sys.argv[3]; SJ = sys.argv[4] if len(sys.argv)>4 else None
LAT0, LON0 = 34.391972, 132.464333
DETOUR, SPEED = 1.3, 80.0          # 道のり=直線×1.3、分速80m
ORIGIN_MAX, XFER_MAX = 1000, 300   # 起点からの徒歩上限、乗り継ぎ時の徒歩上限（道のりm）
def rd(n):
    with open(f"{D}/{n}", encoding="utf-8", newline="") as f: return list(csv.DictReader(f))
def dist(a,b,c,e):
    p1,p2=math.radians(a),math.radians(c)
    x=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(e-b)/2)**2
    return 2*6371000*math.asin(math.sqrt(x))
def sec(t): h,m,s=map(int,t.split(":")); return h*3600+m*60+s
d = datetime.date(int(DATE[:4]),int(DATE[4:6]),int(DATE[6:]))
wd = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"][d.weekday()]
active=set()
for c in rd("calendar.txt"):
    if c["start_date"]<=DATE<=c["end_date"] and c[wd]=="1": active.add(c["service_id"])
for c in rd("calendar_dates.txt"):
    if c["date"]==DATE:
        (active.add if c["exception_type"]=="1" else active.discard)(c["service_id"])
trips={t["trip_id"] for t in rd("trips.txt") if t["service_id"] in active}
stops={s["stop_id"]:s for s in rd("stops.txt")}
ids=list(stops); idx={k:i for i,k in enumerate(ids)}
ll=[(float(stops[k]["stop_lat"]),float(stops[k]["stop_lon"])) for k in ids]
origin=[]
for i,(a,b) in enumerate(ll):
    m=dist(LAT0,LON0,a,b)*DETOUR
    if m<=ORIGIN_MAX: origin.append((i, m/SPEED*60))
# JRの駅のホームの線（新幹線を除く）を10m程度の間隔の点に分ける
shape={}
if SJ:
    norm=lambda n:n.replace("祗","祇")
    for s in json.load(open(SJ,encoding="utf-8")):
        if s["op"]!="西日本旅客鉄道" or "新幹線" in s["line"]: continue
        k="jr:JR_"+norm(s["name"])
        if k not in idx: continue
        c=s["geom"]["coordinates"]
        for (x1,y1),(x2,y2) in zip(c,c[1:]):
            n=max(1,int(dist(y1,x1,y2,x2)//10))
            shape.setdefault(idx[k],[]).extend((y1+(y2-y1)*t/n, x1+(x2-x1)*t/n) for t in range(n+1))
def d2(i,a,b):  # 停留所iと点(a,b)の直線距離。JRの駅はホームの線のいちばん近い点まで
    if i in shape: return min(dist(a,b,*p) for p in shape[i])
    return dist(a,b,*ll[i])
if shape:
    origin=[]
    for i,(a,b) in enumerate(ll):
        m=d2(i,LAT0,LON0)*DETOUR
        if m<=ORIGIN_MAX: origin.append((i, m/SPEED*60))
grid=collections.defaultdict(list)
for i,(a,b) in enumerate(ll): grid[(round(a*200),round(b*200))].append(i)
foot=[[] for _ in ids]
for i,(a,b) in enumerate(ll):
    ga,gb=round(a*200),round(b*200)
    for x in (-2,-1,0,1,2):
        for y in (-2,-1,0,1,2):
            for j in grid[(ga+x,gb+y)]:
                if j!=i:
                    m=(d2(j,a,b) if j in shape else d2(i,*ll[j]))*DETOUR
                    if m<=XFER_MAX: foot[i].append((j, m/SPEED*60+60))  # +1分の乗り継ぎ余裕
st=collections.defaultdict(list)
with open(f"{D}/stop_times.txt",encoding="utf-8",newline="") as f:
    for r in csv.DictReader(f):
        if r["trip_id"] in trips: st[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"],sec(r["arrival_time"]),sec(r["departure_time"])))
T0=sec("19:00:00")
conns=[]; tnum={}
for t,v in st.items():
    v.sort(); k=tnum.setdefault(t,len(tnum))
    for a,b in zip(v,v[1:]):
        if a[3]>=T0: conns.append((a[3],b[2],idx[a[1]],idx[b[1]],k))
conns.sort()
INF=10**9; last=[None]*len(ids)
for dep in range(sec("19:00:00"), sec("27:00:00")+1, 60):
    arr=[INF]*len(ids); ontrip=[False]*len(tnum)
    def relax(i,t):
        for j,w in foot[i]:
            if t+w<arr[j]: arr[j]=t+w
    for i,w in origin:
        arr[i]=min(arr[i],dep+w)
    for i,w in origin: relax(i,arr[i])
    for cd,ca,u,v,k in conns:
        if cd<dep: continue
        if ontrip[k] or arr[u]<=cd:
            ontrip[k]=True
            if ca<arr[v]:
                arr[v]=ca; relax(v,ca)
    for i in range(len(ids)):
        if arr[i]<INF: last[i]=dep
res=[{"stop_id":ids[i],"name":stops[ids[i]]["stop_name"],"lat":ll[i][0],"lon":ll[i][1],"last":last[i]} for i in range(len(ids))]
json.dump(res,open(OUT,"w"),ensure_ascii=False)
print(DATE, wd, "ホームの線を使ったJR駅", len(shape), "運行便", len(trips), "区間", len(conns), "起点から乗れる停留所", len(origin), "最終出発が求まった停留所", sum(1 for x in last if x))
