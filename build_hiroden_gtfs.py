"""
広電電車（路面電車・宮島線）のGTFSを作る。

入力：
- hiroden_stop_times_raw.csv（extract_hiroden.py で系統別PDFから取り出した全便）
- hiroden_stop_map.csv（map_stops.py で作った電停名の対応表）
出力：GTFSの各ファイル（agency・stops・routes・trips・stop_times・calendar・calendar_dates・feed_info）

GTFSとは（補足）：時刻表を「電停の一覧」「系統の一覧」「便の一覧」「便ごとの各電停の時刻」
「どの日にどのダイヤが走るか」などのファイルに分けて書く、世界共通の書き方。

決めごと（11/26）：
- 使える期限：2026年3月28日（改正日）〜2027年3月31日。次の改正が決まったら終了日を早める
- 曜日区分：広電は「平日」と「土・休日」の2つ。祝日は土・休日ダイヤとして扱う（calendar_dates で指定）
- 24時を過ぎる時刻は、PDFのとおり「24:06」のように書く（GTFSの書き方と同じ）
- 八丁堀：9号線の白島〜八丁堀の折り返し便は「八丁堀（白島線）」、それ以外は「八丁堀（本線）」
- 循環線（r04）は今回は入れない（取り出しの修正が残っているため）
- 電停の座標は map_stops.py の対応表から（廿日市市内の7電停は12/2に国土数値情報から補った）

使い方：python3 -I build_gtfs.py <raw_csv> <stop_map_csv> <出力フォルダ>
"""
import sys, os, csv, collections, datetime

START, END = "20260328", "20270331"

# 系統の名前（広電の時刻検索ページ「路線で選ぶ」の表記）
ROUTES = {
    "1": "広島駅－広島港", "2": "広島駅－宮島口", "3": "西広島－広電本社前", "5": "広島駅－比治山下－広島港",
    "6": "広島駅－江波", "7": "横川駅－広島港", "8": "横川駅－江波", "9": "江波－八丁堀－白島",
}

# 祝日（土・休日ダイヤで走る日）。2026/3/28〜2027/3/31。振替休日・国民の休日を含む
HOLIDAYS = [
    "20260429", "20260503", "20260504", "20260505", "20260506", "20260720", "20260811",
    "20260921", "20260922", "20260923", "20261012", "20261103", "20261123",
    "20270101", "20270111", "20270211", "20270223", "20270321", "20270322",
]


def hhmmss(t):
    h, m = t.split(":")
    return f"{int(h):02d}:{m}:00"


def main(raw_csv, map_csv, outdir):
    os.makedirs(outdir, exist_ok=True)
    smap = list(csv.DictReader(open(map_csv, encoding="utf-8-sig")))
    rows = [r for r in csv.DictReader(open(raw_csv, encoding="utf-8-sig")) if r["file"] != "r04.pdf"]

    # 電停（正式名ごとに1つ。八丁堀は2つ）
    stop_id = {}
    stops = []
    for i, s in enumerate(smap, 1):
        sid = f"HD{i:03d}"
        stop_id[s["正式名"]] = sid
        stops.append({"stop_id": sid, "stop_name": s["正式名"], "stop_lat": s["緯度"], "stop_lon": s["経度"],
                      "location_type": "0"})
    abbr2name = {s["PDFの表記"]: s["正式名"] for s in smap if s["PDFの表記"] != "八丁堀"}

    # 便ごとにまとめる
    trips = collections.defaultdict(list)
    for r in rows:
        trips[(r["file"], r["page"], r["trip_no"])].append(r)
    # 方向：各系統で、PDFの1・3ページ目を direction_id=0、2・4ページ目を 1 とする
    out_trips, out_st = [], []
    for (f, p, n), rs in sorted(trips.items(), key=lambda kv: (kv[0][0], int(kv[0][1]), int(kv[0][2]))):
        rs.sort(key=lambda r: int(r["seq"]))
        route = rs[0]["route"]
        day = rs[0]["day"]
        svc = "平日" if day == "平日" else "土休日"
        names = [r["stop"] for r in rs]
        shuttle9 = route == "9" and "立町" not in names  # 9号線の白島〜八丁堀の折り返し便
        tid = f"HD_{route}_{svc}_{'0' if int(p) % 2 == 1 else '1'}_{int(n):03d}"
        seq_names = []
        for r in rs:
            if r["stop"] == "八丁堀":
                nm = "八丁堀（白島線）" if shuttle9 else "八丁堀（本線）"
            else:
                nm = abbr2name[r["stop"]]
            seq_names.append(nm)
        label = rs[0]["label"].strip()
        out_trips.append({"route_id": f"HD_{route}", "service_id": svc, "trip_id": tid,
                          "trip_headsign": seq_names[-1],
                          "trip_short_name": "快速" if label == "快速" else "",
                          "direction_id": "0" if int(p) % 2 == 1 else "1"})
        for k, (r, nm) in enumerate(zip(rs, seq_names), 1):
            t = hhmmss(r["time"])
            out_st.append({"trip_id": tid, "arrival_time": t, "departure_time": t,
                           "stop_id": stop_id[nm], "stop_sequence": k})

    def write(name, recs, fields):
        with open(os.path.join(outdir, name), "w", newline="", encoding="utf-8") as fp:
            w = csv.DictWriter(fp, fieldnames=fields)
            w.writeheader()
            for x in recs:
                w.writerow(x)

    write("agency.txt", [{"agency_id": "HD", "agency_name": "広島電鉄", "agency_url": "https://www.hiroden.co.jp/",
                          "agency_timezone": "Asia/Tokyo", "agency_lang": "ja"}],
          ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"])
    write("stops.txt", stops, ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type"])
    write("routes.txt", [{"route_id": f"HD_{k}", "agency_id": "HD", "route_short_name": f"{k}号線",
                          "route_long_name": v, "route_type": "0"} for k, v in ROUTES.items()],
          ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"])
    write("trips.txt", out_trips, ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id"])
    write("stop_times.txt", out_st, ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"])
    write("calendar.txt", [
        {"service_id": "平日", "monday": 1, "tuesday": 1, "wednesday": 1, "thursday": 1, "friday": 1,
         "saturday": 0, "sunday": 0, "start_date": START, "end_date": END},
        {"service_id": "土休日", "monday": 0, "tuesday": 0, "wednesday": 0, "thursday": 0, "friday": 0,
         "saturday": 1, "sunday": 1, "start_date": START, "end_date": END}],
        ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"])
    cd = []
    for d in HOLIDAYS:
        wd = datetime.date(int(d[:4]), int(d[4:6]), int(d[6:])).weekday()
        if wd < 5:  # 平日に当たる祝日だけ、平日ダイヤを止めて土・休日ダイヤを走らせる
            cd.append({"service_id": "平日", "date": d, "exception_type": 2})
            cd.append({"service_id": "土休日", "date": d, "exception_type": 1})
    write("calendar_dates.txt", cd, ["service_id", "date", "exception_type"])
    write("feed_info.txt", [{"feed_publisher_name": "坪野祐介", "feed_publisher_url": "",
                             "feed_lang": "ja", "feed_start_date": START, "feed_end_date": END,
                             "feed_version": "広島電鉄 2026年3月28日改正ダイヤ（系統別時刻表PDFから作成、2026年11月26日作成・12月2日更新）"}],
          ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version"])
    print("電停", len(stops), "系統", len(ROUTES), "便", len(out_trips), "時刻の行", len(out_st),
          "祝日の入れ替え", len(cd) // 2, "日")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
