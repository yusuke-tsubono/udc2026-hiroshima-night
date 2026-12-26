"""
広電電車の系統別時刻表PDF（r01〜r09）から、全便の各電停の時刻を取り出す。

考え方（非エンジニア向けの説明）：
- PDFの1ページは「1つの系統・1つの方向・1つの曜日区分」の表。
- 表の見出し行（「行先＼電停」の行）に電停名が横に並ぶ。電停名の横位置（x座標）を覚えておく。
- その下の各行が1本の電車。行の中の「HH:MM」の文字を、横位置がいちばん近い電停の列に割り当てる。
  → 空欄（途中から出る便・途中止まり・快速の通過）があっても、位置で判定するので列がずれない。
- 行の左端にある文字（廿日市・西広島・快速など）は、その便の行き先や種別の印として残す。

使い方：python3 -I extract_hiroden.py <PDFのフォルダ> <出力CSV>
"""
import sys, re, csv, glob, os
import pdfplumber

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def page_meta(text):
    """ページ上部の文字から、系統・曜日区分・方向（○○⇒○○）を読む。"""
    t = re.sub(r"\s+", " ", text)
    route = None
    m = re.search(r"([０-９0-9]+)号線", t)
    if m:
        route = m.group(1).translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    if "循環線" in t:
        route = "L外" if "外回り" in t else ("L内" if "内回り" in t else "L")
    if "土・休日" in t or "土休日" in t:
        day = "土休日"
    elif re.search(r"平\s?日", t):
        day = "平日"
    else:
        day = None
    m = re.search(r"([^\s]+(?:\s?⇒\s?[^\s]+)+)", t)
    direction = m.group(1).replace(" ", "") if m else None
    return route, day, direction


def group_rows(words, tol=2.5):
    rows = []
    for w in sorted(words, key=lambda w: (round(w["top"], 1), w["x0"])):
        for r in rows:
            if abs(r["top"] - w["top"]) <= tol:
                r["words"].append(w)
                break
        else:
            rows.append({"top": w["top"], "words": [w]})
    for r in rows:
        r["words"].sort(key=lambda w: w["x0"])
    return sorted(rows, key=lambda r: r["top"])


def parse_page(page, fname, pno):
    text = page.extract_text() or ""
    route, day, direction = page_meta(text)
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False, x_tolerance=1.5)
    rows = group_rows(words)
    # 見出し行を探す
    hdr = None
    for r in rows:
        if any("行先" in w["text"] for w in r["words"]):
            hdr = r
            break
    if hdr is None:
        return [], {"file": fname, "page": pno, "error": "見出し行なし"}
    # 見出しの電停名。「白 島」「土 橋」のように1文字ずつ離して書かれた名前は1つにつなぐ
    hw = []
    for w in hdr["words"]:
        if "行先" in w["text"]:
            continue
        if hw and len(hw[-1]["text"]) == 1 and len(w["text"]) == 1 and w["x0"] - hw[-1]["x1"] < 8:
            hw[-1] = {"text": hw[-1]["text"] + w["text"], "x0": hw[-1]["x0"], "x1": w["x1"]}
        else:
            hw.append({"text": w["text"], "x0": w["x0"], "x1": w["x1"]})
    stops = [{"name": w["text"], "xc": (w["x0"] + w["x1"]) / 2} for w in hw]
    # 列の幅の目安（電停の間隔の半分）
    gaps = [b["xc"] - a["xc"] for a, b in zip(stops, stops[1:])]
    half = min(gaps) / 2 if gaps else 10
    first_x = stops[0]["xc"] - half

    trips = []
    problems = []
    for r in rows:
        if r["top"] <= hdr["top"] + 1:
            continue
        times = [w for w in r["words"] if TIME_RE.match(w["text"])]
        if not times:
            continue
        label = " ".join(w["text"] for w in r["words"] if w["x1"] < first_x and not TIME_RE.match(w["text"]))
        cells = {}
        for w in times:
            xc = (w["x0"] + w["x1"]) / 2
            j = min(range(len(stops)), key=lambda k: abs(stops[k]["xc"] - xc))
            if abs(stops[j]["xc"] - xc) > half * 1.05:
                problems.append(f"列に合わない時刻 {w['text']} x={xc:.0f}")
                continue
            if j in cells:
                problems.append(f"同じ列に2つの時刻 {stops[j]['name']} {cells[j]} {w['text']}")
            cells[j] = w["text"]
        trips.append({"label": label, "cells": cells, "top": r["top"]})
    info = {"file": fname, "page": pno, "route": route, "day": day, "direction": direction,
            "n_stops": len(stops), "n_trips": len(trips), "problems": problems,
            "stops": [s["name"] for s in stops]}
    out = []
    for i, t in enumerate(trips, 1):
        for j in sorted(t["cells"]):
            out.append({"file": fname, "page": pno, "route": route, "day": day,
                        "direction": direction, "trip_no": i, "label": t["label"],
                        "seq": j + 1, "stop": stops[j]["name"], "time": t["cells"][j]})
    return out, info


def to_min(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def main(pdf_dir, out_csv):
    allrows, infos = [], []
    for path in sorted(glob.glob(os.path.join(pdf_dir, "r0*.pdf"))):
        fname = os.path.basename(path)
        with pdfplumber.open(path) as pdf:
            for pno, page in enumerate(pdf.pages, 1):
                rows, info = parse_page(page, fname, pno)
                allrows += rows
                infos.append(info)
    # 確認：各便で時刻が前の電停より戻っていないか
    from collections import defaultdict
    byt = defaultdict(list)
    for r in allrows:
        byt[(r["file"], r["page"], r["trip_no"])].append(r)
    back = []
    for k, rs in byt.items():
        rs.sort(key=lambda r: r["seq"])
        for a, b in zip(rs, rs[1:]):
            if to_min(b["time"]) < to_min(a["time"]):
                back.append((k, a["stop"], a["time"], b["stop"], b["time"]))
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys()))
        w.writeheader()
        w.writerows(allrows)
    for i in infos:
        print(i.get("file"), "p", i.get("page"), i.get("route"), i.get("day"), i.get("direction"),
              "電停", i.get("n_stops"), "便", i.get("n_trips"),
              ("問題 %d件" % len(i["problems"])) if i.get("problems") else "", i.get("error", ""))
        for p in (i.get("problems") or [])[:5]:
            print("   ", p)
    print("時刻が戻っている箇所:", len(back))
    for b in back[:10]:
        print("   ", b)
    print("合計 行数", len(allrows), "便数", len(byt))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
