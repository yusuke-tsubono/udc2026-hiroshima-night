# 町丁目ごとの「流川の最終出発時刻」と、時刻別の「帰れない人口」を出す（12/4版：area.py と walk_home.py をまとめた）
# 家側：町丁目の代表点から徒歩10分（道のり800m＝直線約615m）以内の停留所・駅のうち、最も遅い時刻を採用
# JRの駅は、ホームの線のいちばん近い点までで測る（lastdep_b.py と同じルール）
# 流川から歩いて30分（道のり2.4km）以内の町丁目は「歩いて帰れる」
import geopandas as gpd, pandas as pd, glob, json, sys, math
BD, CALC, SJ = sys.argv[1], sys.argv[2], sys.argv[3]
g=pd.concat([gpd.read_file(f, encoding="cp932") for f in sorted(glob.glob(f"{BD}/*.shp"))],ignore_index=True)
g=g[g["HCODE"]==8101].copy()   # 8101＝町丁・字（水面などを除く）
pts=gpd.GeoDataFrame(g[["KEY_CODE"]],geometry=gpd.points_from_xy(g["X_CODE"],g["Y_CODE"]),crs=6668).to_crs(6671)
def dist(a,b,c,e):
    p1,p2=math.radians(a),math.radians(c); x=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(e-b)/2)**2
    return 2*6371000*math.asin(math.sqrt(x))
shape={}
for s in json.load(open(SJ,encoding="utf-8")):
    if s["op"]!="西日本旅客鉄道" or "新幹線" in s["line"]: continue
    k="jr:JR_"+s["name"].replace("祗","祇"); c=s["geom"]["coordinates"]
    for (x1,y1),(x2,y2) in zip(c,c[1:]):
        n=max(1,int(dist(y1,x1,y2,x2)//10))
        shape.setdefault(k,[]).extend((y1+(y2-y1)*t/n, x1+(x2-x1)*t/n) for t in range(n+1))
for day in ["fri","sat"]:
    rows=[]
    for x in json.load(open(f"{CALC}/lastB_{day}.json")):
        if x["stop_id"] in shape: rows+= [dict(x,lat=a,lon=b) for a,b in shape[x["stop_id"]]]
        else: rows.append(x)
    s=pd.DataFrame(rows)
    sg=gpd.GeoDataFrame(s,geometry=gpd.points_from_xy(s["lon"],s["lat"]),crs=6668).to_crs(6671)
    buf=pts.copy(); buf["geometry"]=pts.buffer(800/1.3)
    jj=gpd.sjoin(buf,sg[["stop_id","last","geometry"]],how="left",predicate="contains")
    g[f"last_{day}"]=g["KEY_CODE"].map(jj.groupby("KEY_CODE")["last"].max())
    g[f"near_{day}"]=g["KEY_CODE"].map(jj.groupby("KEY_CODE")["index_right"].apply(lambda x:x.notna().any()))
    g[f"rail_{day}"]=g["KEY_CODE"].map(jj.groupby("KEY_CODE")["stop_id"].apply(lambda x:x.fillna("").str.match("(jr|tram):").any()))
g["JINKO"]=g["JINKO"].astype(int)
o=gpd.GeoSeries(gpd.points_from_xy([132.464333],[34.391972]),crs=6668).to_crs(6671).iloc[0]
g["walk_m"]=pts.distance(o).values*1.3
g["walk"]=g["walk_m"]<=2400
tot=g["JINKO"].sum(); w=g.loc[g["walk"],"JINKO"].sum()
nostop=g.loc[~g["walk"]&~g["near_fri"],"JINKO"].sum()
base=tot-nostop
print(f"広島市の人口 {tot:,}  歩いて帰れる {w:,}  徒歩10分圏に停留所・駅がない（歩いて帰れる範囲を除く）{nostop:,}  対象 {base:,}")
for T in ["21:00","21:30","22:00","22:30","23:00","23:30","24:00","24:30"]:
    h,m=map(int,T.split(":")); t=h*3600+m*60; r=[]
    for d in ["fri","sat"]:
        r.append(g.loc[~g["walk"] & g[f"near_{d}"] & (g[f"last_{d}"].fillna(-1)<t),"JINKO"].sum())
    print(f"{T}  金 {r[0]/1e4:5.1f}万人（{r[0]/base:5.1%}）  土 {r[1]/1e4:5.1f}万人（{r[1]/base:5.1%}）")
for T in [23*3600]:
    ok=g.assign(ok=lambda x:x["walk"]|(x["last_fri"].fillna(-1)>=T)).groupby("CITY_NAME").apply(lambda x:x.loc[x["ok"],"JINKO"].sum()/x["JINKO"].sum(),include_groups=False)
    print("金23時に帰れる割合（区別）"); print(ok.round(3).to_string())
g.to_pickle(f"{CALC}/areas.pkl")
