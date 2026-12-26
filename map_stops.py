"""
広電電車：系統別PDFの電停名（略称）を、駅の位置データ（国土数値情報「鉄道」から取り出した
stations_hiroshima.json）の正式名と座標に結びつける。

- 名前が同じものはそのまま結びつける
- 略称は下の対応表 ABBR で正式名に直す（PDFの凡例・電停名の並び順から判断したもの）
- 位置データに無い電停（広島市の外の宮島線など）は「座標なし」として一覧に出す
- 確認：各系統の電停の並び順で、となりの電停との距離が離れすぎていないかを見る
  （対応を間違えると、遠くの電停に飛ぶので気づける）

使い方：python3 -I map_stops.py <stations_hiroshima.json> <取り出したCSV> <出力フォルダ> [N02-25_Station.geojson]
  4つ目に国土数値情報の駅データ（N02-25_Station.geojson）を渡すと、stations_hiroshima.json に
  無い電停（廿日市市内の宮島線7電停）の座標を、同じ作り方（駅の線の点の平均）で補う。（12/2追加）
"""
import sys, json, csv, math, collections

ABBR = {
    "日赤前": "日赤病院前", "市役所": "市役所前", "紙屋東": "紙屋町東", "紙屋西": "紙屋町西",
    "広島港": "広島港（宇品）", "元宇品": "元宇品口", "宇品二": "宇品二丁目", "宇品三": "宇品三丁目",
    "宇品四": "宇品四丁目", "宇品五": "宇品五丁目", "県病院": "県病院前", "附属前": "広大附属学校前",
    "皆実二": "皆実町二丁目", "皆実六": "皆実町六丁目", "広電前": "広電本社前", "商工": "商工センター入口",
    "西広島": "広電西広島（己斐）", "西観音": "西観音町", "十日市": "十日市町", "ドーム": "原爆ドーム前",
    "佐伯区": "佐伯区役所前", "五日市": "広電五日市", "修大協": "修大協創中高前", "南役所": "南区役所前",
    "比治橋": "比治山橋", "比治下": "比治山下", "舟入川口": "舟入川口町", "横川一": "横川一丁目",
    "裁判所前": "家庭裁判所前", "山陽": "山陽女学園前", "廿日市": "広電廿日市",
    # 以下は位置データ（広島市内と周辺）に入っていない、廿日市市内の宮島線の電停。
    # 正式名は11/26に本人が広電の公式サイトで確認済み。座標は国土数値情報（N02-25）から後で入れる（★）
    "廿市役": "★廿日市市役所前", "宮内": "★宮内", "ＪＡ": "★JA広島病院前",
    "地御前": "★地御前", "阿品東": "★阿品東", "阿品": "★広電阿品", "宮島口": "★広電宮島口",
}

# 八丁堀は乗り場を2つに分ける（11/26決定、案B）。
#  本線の乗り場（相生通り）：1・2・6号線と、9号線のうち白島〜江波の直通便
#  白島線の乗り場（白島通り、本線の乗り場から北に約180m）：9号線の白島〜八丁堀の折り返し便
# 位置データには白島線の「八丁堀」が2件あり、1件は本線と同じ位置、もう1件が北側の乗り場
HATCHOBORI = {"八丁堀（本線）": "本線", "八丁堀（白島線）": "白島線の北側"}

# 国土数値情報での名前が、広電の公式サイトの名前と違う電停（12/2確認）
N02_NAME = {"廿日市市役所前": "廿日市市役所前（平良）"}


def n02_coords(path):
    """国土数値情報の駅データから、広島電鉄の駅の座標（線の点の平均）を名前ごとに返す。"""
    d = json.load(open(path, encoding="utf-8"))
    out = {}
    for f in d["features"]:
        p = f["properties"]
        if p.get("N02_004") != "広島電鉄":
            continue
        c = f["geometry"]["coordinates"]
        out[p["N02_005"]] = (sum(x[1] for x in c) / len(c), sum(x[0] for x in c) / len(c))
    return out


def dist(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def main(stations_json, raw_csv, outdir, n02_json=None):
    st = [s for s in json.load(open(stations_json, encoding="utf-8")) if s["op"] == "広島電鉄"]
    by = collections.defaultdict(list)
    for s in st:
        by[s["name"]].append(s)
    # 同じ名前が路線ごとに複数ある電停は、ひとまず平均の位置を使う（ずれの大きさも記録）
    coord, spread = {}, {}
    hb = by.pop("八丁堀")
    honsen = [s for s in hb if s["line"] == "本線"][0]
    north = max(hb, key=lambda s: s["lat"])  # 白島線の北側の乗り場
    coord["八丁堀（本線）"] = (honsen["lat"], honsen["lon"]); spread["八丁堀（本線）"] = 0
    coord["八丁堀（白島線）"] = (north["lat"], north["lon"]); spread["八丁堀（白島線）"] = 0
    for n, ss in by.items():
        lat = sum(s["lat"] for s in ss) / len(ss); lon = sum(s["lon"] for s in ss) / len(ss)
        coord[n] = (lat, lon)
        spread[n] = max(dist((lat, lon), (s["lat"], s["lon"])) for s in ss)

    rows = [r for r in csv.DictReader(open(raw_csv, encoding="utf-8-sig")) if r["file"] != "r04.pdf"]
    abbrs = sorted(set(r["stop"] for r in rows) - {"八丁堀"})
    table = []
    for hname, note in HATCHOBORI.items():
        c = coord[hname]
        table.append({"PDFの表記": "八丁堀", "正式名": hname, "結びつけ方": "乗り場を分ける（" + note + "）",
                      "要確認": "", "緯度": f"{c[0]:.6f}", "経度": f"{c[1]:.6f}", "同名の位置のずれ(m)": ""})
    for a in abbrs:
        name = a if a in by else ABBR.get(a, "？")
        how = "同じ名前" if a in by else ("略称から" if a in ABBR else "不明")
        c = coord.get(name)
        src_note = ""
        if c is None and name.startswith("★") and n02_json:
            n02 = n02_coords(n02_json)
            official = name.lstrip("★")
            c = n02.get(N02_NAME.get(official, official))
            if c:
                src_note = "（座標は国土数値情報から補った）"
                name = official
        table.append({"PDFの表記": a, "正式名": name.lstrip("★"), "結びつけ方": how + src_note,
                      "要確認": "★" if name.startswith("★") or name == "？" else "",
                      "緯度": f"{c[0]:.6f}" if c else "", "経度": f"{c[1]:.6f}" if c else "",
                      "同名の位置のずれ(m)": f"{spread[name]:.0f}" if name in spread and spread[name] > 0 else ""})
    with open(f"{outdir}/hiroden_stop_map.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0].keys())); w.writeheader(); w.writerows(table)

    # 確認：系統・方向ごとに電停の並び順を作り、となりとの距離を見る
    seqs = collections.defaultdict(dict)
    for r in rows:
        seqs[(r["route"], r["day"], r["direction"])][int(r["seq"])] = r["stop"]
    tm = {t["PDFの表記"]: t for t in table if t["PDFの表記"] != "八丁堀"}
    tm["八丁堀"] = [t for t in table if t["正式名"] == "八丁堀（本線）"][0]  # 並び順の確認では本線の位置を使う
    warn = []
    maxgap = 0
    for k, sq in sorted(seqs.items()):
        order = [sq[i] for i in sorted(sq)]
        for a, b in zip(order, order[1:]):
            ca, cb = tm[a], tm[b]
            if not ca["緯度"] or not cb["緯度"]:
                continue
            d = dist((float(ca["緯度"]), float(ca["経度"])), (float(cb["緯度"]), float(cb["経度"])))
            maxgap = max(maxgap, d)
            if d > 1500 or d < 30:
                warn.append((k, a, b, round(d)))
    print("PDFの表記", len(table), "種類 / 同じ名前", sum(t["結びつけ方"] == "同じ名前" for t in table),
          "/ 略称から", sum(t["結びつけ方"] == "略称から" for t in table),
          "/ 要確認", sum(t["要確認"] == "★" for t in table))
    print("となりの電停との距離の最大:", round(maxgap), "m")
    print("1,500m超または30m未満の組:", len(warn))
    for x in warn[:20]:
        print("   ", x)
    print("同じ名前で位置が複数ある電停（平均の位置からのずれ）:",
          {n: round(v) for n, v in spread.items() if v > 0})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
