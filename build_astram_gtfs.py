# アストラムラインのGTFSを作る（広電電車のGTFSと同じ形：使える期限・注意書きつき）
# 使い方：python3 build_astram_gtfs.py <astram_raw.csv> <stations_hiroshima.json> <出力フォルダ>
import csv, json, sys, os, collections, datetime
RAW, SJ, OUT = sys.argv[1:4]
ORDER = ["本通","県庁前","城北","新白島","白島","牛田","不動院前","祇園新橋北","西原","中筋","古市","大町",
         "毘沙門台","安東","上安","高取","長楽寺","伴","大原","伴中央","大塚","広域公園前"]
START, END = "20260314", "20270331"   # 令和8年3月14日改正。期限は広電電車と同じ2027年3月31日（次の改正が決まったら早める）
# 祝日（土・休日ダイヤで走る日）。2026/3/14〜2027/3/31。振替休日・国民の休日を含む（公開前に内閣府の一覧と見比べる）
HOLI = ["20260320","20260429","20260503","20260504","20260505","20260506","20260720","20260811","20260921","20260922",
        "20260923","20261012","20261103","20261123","20270101","20270111","20270211","20270223","20270321","20270322"]
os.makedirs(OUT, exist_ok=True)
def write(fn, rows, cols):
    with open(f"{OUT}/{fn}", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
# 駅の位置：国土数値情報（鉄道、2025年度版）の駅の線の点の平均（stations_hiroshima.json の lat/lon）
pos = {s["name"]: (s["lat"], s["lon"]) for s in json.load(open(SJ, encoding="utf-8")) if s["op"] == "広島高速交通"}
sid = {n: f"AS{i+1:03d}" for i, n in enumerate(ORDER)}
write("agency.txt", [dict(agency_id="AS", agency_name="広島高速交通", agency_url="https://www.astramline.co.jp/",
                          agency_timezone="Asia/Tokyo", agency_lang="ja")],
      ["agency_id","agency_name","agency_url","agency_timezone","agency_lang"])
write("stops.txt", [dict(stop_id=sid[n], stop_name=n, stop_lat=f"{pos[n][0]:.6f}", stop_lon=f"{pos[n][1]:.6f}", location_type=0) for n in ORDER],
      ["stop_id","stop_name","stop_lat","stop_lon","location_type"])
write("routes.txt", [dict(route_id="AS_1", agency_id="AS", route_short_name="アストラムライン", route_long_name="本通－広域公園前", route_type=1)],
      ["route_id","agency_id","route_short_name","route_long_name","route_type"])
T = collections.defaultdict(dict)
for r in csv.DictReader(open(RAW, encoding="utf-8")): T[(r["day"], r["dir"], int(r["page"]), int(r["col"]))][r["station"]] = r["time"]
trips, st = [], []
num = collections.Counter()
for k in sorted(T, key=lambda k: (k[0] != "平日", k[1] != "下り", min(T[k].values()))):
    day, dr, _, _ = k; v = T[k]
    seq = [s for s in (ORDER if dr == "下り" else ORDER[::-1]) if s in v]
    num[(day, dr)] += 1
    tid = f"AS_{day}_{dr}_{num[(day, dr)]:03d}"
    trips.append(dict(route_id="AS_1", service_id=day, trip_id=tid, trip_headsign=seq[-1], direction_id=0 if dr == "下り" else 1))
    for i, s in enumerate(seq, 1):
        st.append(dict(trip_id=tid, arrival_time=v[s], departure_time=v[s], stop_id=sid[s], stop_sequence=i))
write("trips.txt", trips, ["route_id","service_id","trip_id","trip_headsign","direction_id"])
write("stop_times.txt", st, ["trip_id","arrival_time","departure_time","stop_id","stop_sequence"])
write("calendar.txt", [dict(service_id="平日", monday=1, tuesday=1, wednesday=1, thursday=1, friday=1, saturday=0, sunday=0, start_date=START, end_date=END),
                       dict(service_id="土休日", monday=0, tuesday=0, wednesday=0, thursday=0, friday=0, saturday=1, sunday=1, start_date=START, end_date=END)],
      ["service_id","monday","tuesday","wednesday","thursday","friday","saturday","sunday","start_date","end_date"])
cd = []
for d in HOLI:
    if START <= d <= END and datetime.date(int(d[:4]), int(d[4:6]), int(d[6:])).weekday() < 5:
        cd += [dict(service_id="平日", date=d, exception_type=2), dict(service_id="土休日", date=d, exception_type=1)]
write("calendar_dates.txt", cd, ["service_id","date","exception_type"])
write("feed_info.txt", [dict(feed_publisher_name="坪野祐介", feed_publisher_url="", feed_lang="ja", feed_start_date=START, feed_end_date=END,
                             feed_version="広島高速交通 2026年3月14日改正ダイヤ（公式ホームページ掲載の時刻表PDFから作成、2026年12月4日作成）")],
      ["feed_publisher_name","feed_publisher_url","feed_lang","feed_start_date","feed_end_date","feed_version"])
print("駅", len(ORDER), "便", len(trips), dict(num), "時刻", len(st), "祝日の入れ替え", len(cd) // 2, "日")
