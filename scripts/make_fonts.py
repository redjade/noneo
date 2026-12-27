"""『논어』에 쓰인 한자만 추려 웹용 글꼴(woff2)을 만든다. 글꼴을 바꿀 때만 한 번 실행한다.

uv run --no-project --with fonttools --with brotli scripts/make_fonts.py <이름> <원본 글꼴 파일>
"""
import pathlib, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from concordance import noneo
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
# 글꼴에 없는 글자는 같은 글자의 다른 꼴로 대신한다.
ALT = dict(zip("德寬擊雞俱偷內卽吳吿啟喻寑尙屛廄弒徵戶戾揭曆歲每溫產簞絕虛說鄉间颠騈黃躩", "徳寛撃鶏倶偸内即呉告啓喩寝尚屏廏弑徴戸戻掲暦歳毎温産箪絶虚説郷間顛駢黄躩"))
HAN = r"[\u3400-\u9fff\U00020000-\U0003ffff]"

name, src = sys.argv[1:3]
text = "".join(t for _, t in noneo()) + "".join(p.read_text("utf-8") for p in (ROOT / "text").glob("*.md"))
chars = set(re.findall(HAN, text)) | set("，。、；：？！「」『』《》")
f = TTFont(src, fontNumber=0)
for t in ("gasp", "mort", "DSIG", "EBDT", "EBLC", "EBSC"):  # 글자 모양과 무관하고 손상된 경우가 있는 표
    if t in f: del f[t]
cmap = dict(f.getBestCmap())
alt, miss = [], []
# 자리는 있는데 속이 빈 글자는 빈칸으로 보이므로 없는 글자로 친다.
glyf = f["glyf"] if "glyf" in f else None
empty = {u for u, g in cmap.items() if glyf and chr(u) in chars and glyf[g].numberOfContours == 0}
for u in empty:
    for t in f["cmap"].tables:
        if t.isUnicode(): t.cmap.pop(u, None)
    del cmap[u]
for c in sorted(chars):
    if ord(c) in cmap: continue
    a = ALT.get(c)
    if a and ord(a) in cmap:
        for t in f["cmap"].tables:
            if t.isUnicode() and ord(a) in t.cmap and (ord(c) < 0x10000 or t.format == 12): t.cmap[ord(c)] = t.cmap[ord(a)]
        alt.append(c + a)
    else: miss.append(c)
o = subset.Options(); o.flavor = "woff2"; o.hinting = False; o.layout_features = []; o.name_IDs = ["*"]
s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f)
out = ROOT / "assets/fonts" / f"{name}.woff2"; f.flavor = "woff2"; f.save(out)
print(name, f"{len(chars)}자 · {out.stat().st_size//1024}KB · 다른 꼴로 대신 {len(alt)}: {' '.join(alt)} · 없음 {len(miss)}: {''.join(miss)}")
