import geopandas as gpd,pandas as pd,glob,json,sys,math,warnings;warnings.filterwarnings("ignore")
R,SJ=sys.argv[1:3]
src=open(f"{R}/コード/area2.py",encoding="utf-8").read().split('for day in')[0].replace('BD, CALC, SJ = sys.argv[1], sys.argv[2], sys.argv[3]','BD="kall"')
exec(src)
g["JINKO"]=g["JINKO"].astype(int)
o=gpd.GeoSeries(gpd.points_from_xy([132.464333],[34.391972]),crs=6668).to_crs(6671).iloc[0]
g["walk"]=pts.distance(o).values*1.3<=2400
for d in("fri","sat"):
    ids={k:i for i,k in enumerate(json.load(open(f"calc/{d}.json"))["ids"])}
    rows=[]
    for x in json.load(open(f"{R}/計算結果/lastB_{d}.json")):
        for a,b in shape.get(x["stop_id"],[(x["lat"],x["lon"])]): rows.append((x["stop_id"],x["last"],a,b))
    s=pd.DataFrame(rows,columns=["sid","last","lat","lon"])
    sg=gpd.GeoDataFrame(s,geometry=gpd.points_from_xy(s.lon,s.lat),crs=6668).to_crs(6671)
    buf=pts.copy();buf["geometry"]=pts.buffer(800/1.3)
    j=gpd.sjoin(buf,sg[["sid","last","geometry"]],predicate="contains").drop_duplicates(["KEY_CODE","sid"])
    by={k:v for k,v in j.groupby("KEY_CODE")}
    m=g[~g.walk&g.KEY_CODE.isin(by)&(g.JINKO>0)]
    meta=[]
    with open(f"calc/{d}_area.txt","w") as f:
        print(len(m),file=f)
        for _,r in m.iterrows():
            v=by[r.KEY_CODE];L=[ids[s] for s in v.sid if s in ids]
            fx=v[~v.sid.isin(ids)]["last"].max();fx=-1 if fx!=fx else int(fx)
            print(r.JINKO,fx,len(L),*L,file=f);meta.append((r.KEY_CODE,r.CITY_NAME,r.S_NAME,int(r.JINKO)))
    json.dump(meta,open(f"calc/{d}_meta.json","w"),ensure_ascii=False)
