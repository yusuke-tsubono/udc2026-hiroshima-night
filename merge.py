# バス7社＋広電電車（自作GTFS）＋JR（計算用・非公開）＋アストラム（自作GTFS）を1つにまとめる。
# IDの重複を避けるため、すべてのIDに「会社名:」の接頭辞を付ける。
# 12/4版：feedsに tram（広電電車）と jr（JR）を追加。agency_id にも接頭辞を付ける。12/4夜：astram（アストラムライン）を追加。
import csv, os, sys
src = sys.argv[1]; out = sys.argv[2]
feeds = ["hiroden","hirobus","hirokotsu","geiyo","jrbus","bonbus","forble","tram","jr","astram"]
idcols = {"stop_id","parent_station","route_id","trip_id","service_id","shape_id","fare_id","block_id","agency_id"}
files = ["agency.txt","stops.txt","routes.txt","trips.txt","stop_times.txt","calendar.txt","calendar_dates.txt"]
os.makedirs(out, exist_ok=True)
for fn in files:
    header=None; rows=[]; per={}
    for p in feeds:
        path=f"{src}/{p}/{fn}"
        if not os.path.exists(path): per[p]=0; continue
        n=0
        with open(path, encoding="utf-8-sig", newline="") as f:
            r=csv.DictReader(f)
            for row in r:
                for c in idcols & set(row):
                    if row[c]: row[c]=f"{p}:{row[c]}"
                rows.append(row); n+=1
            header = header or list(r.fieldnames)
            for c in r.fieldnames:
                if c not in header: header.append(c)
        per[p]=n
    with open(f"{out}/{fn}","w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f, fieldnames=header, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(f"{fn:20s} 合計{len(rows):>8,}  "+" ".join(f"{p}:{n}" for p,n in per.items()))
