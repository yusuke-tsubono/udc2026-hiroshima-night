# アストラムラインの列車ごとの時刻表PDF（令和8年3月14日改正）から全便を取り出す
# 1列＝1本の列車、1行＝1駅。列は数字の右端の位置で決める（途中止まり・途中始発の空欄があっても列がずれない）
# 使い方：python3 extract_astram.py <PDFのフォルダ> <出力CSV>
import pdfplumber, csv, sys, re, collections
SRC, OUT = sys.argv[1], sys.argv[2]
ORDER = ["本通","県庁前","城北","新白島","白島","牛田","不動院前","祇園新橋北","西原","中筋","古市","大町",
         "毘沙門台","安東","上安","高取","長楽寺","伴","大原","伴中央","大塚","広域公園前"]
FILES = [("平日","下り","heijitu_kudari.pdf"),("平日","上り","heijitu_nobori.pdf"),
         ("土休日","下り","kyujitu_kudari.pdf"),("土休日","上り","kyujitu_nobori.pdf")]
X1_0, PITCH = 167.4, 31.07   # 1列目の数字の右端と、列の間隔（どのページも同じ）
rows_out=[]; marks=collections.Counter()
for day, dr, fn in FILES:
    with pdfplumber.open(f"{SRC}/{fn}") as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            ws = page.extract_words()
            lines = collections.defaultdict(list)
            for w in ws:
                if w["top"] > 110: lines[round(w["top"])].append(w)
            for top, L in sorted(lines.items()):
                name = "".join(w["text"] for w in L if w["x1"] <= 122)
                if name not in ORDER: continue
                for w in L:
                    if w["x0"] < 140: continue
                    col = round((w["x1"] - X1_0) / PITCH)
                    assert abs(w["x1"] - (X1_0 + col * PITCH)) < 3, (fn, pno, name, w["text"], w["x1"])
                    t = w["text"]
                    if re.fullmatch(r"\d{3,4}", t):
                        h, m = int(t[:-2]), int(t[-2:])
                        if h < 4: h += 24          # 0時台は24時台として書く（GTFSの決まり）
                        rows_out.append(dict(day=day, dir=dr, page=pno, col=col + 1, station=name, time=f"{h:02d}:{m:02d}:00"))
                    else:
                        marks[(t, name)] += 1      # ++++（ここで止まる印）や ･･･（列車なし）
with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["day","dir","page","col","station","time"]); w.writeheader(); w.writerows(rows_out)
print("時刻の数", len(rows_out))
print("時刻以外の印:", dict(marks))
