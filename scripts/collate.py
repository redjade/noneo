"""본문을 구절 단위로 완원본·주희 집주 녹취와 견주어, 어느 쪽에서도 확인되지 않는 구절을 보여 준다.

사용: uv run --no-project scripts/collate.py        # 두 책 모두에 없는 구절
      uv run --no-project scripts/collate.py --any  # 완원본에 없는 구절까지
"""
import difflib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")

VAR = str.maketrans("飮飲顚騈駢屏屛寑寢蒞涖祇祗惟栢凋吿眾尙间颠敎鄕旣絶衛隣閒説悅爲於黃温寧強恒慎真淸緼鬥群擧强既即卽却並竝修脩毁間弃弟尒介", "飲飲顛駢駢屏屏寢寢涖涖祗祗唯柏彫告衆尚間顛教鄉既絕衞鄰間說說為于黄溫甯彊恆愼眞清縕鬭羣舉彊既即即卻并并脩脩毀間棄弟爾介")
norm = lambda s: re.sub(r"[^㐀-鿿豈-﫿𠀀-𯿿]", "", s.translate(VAR))


def read(pattern):
    return norm("".join(re.sub(r"<[^>]+>|\{\{[^{}|]*\|?|\}\}", "", f.read_text(encoding="utf-8"))
                        for f in sorted((ROOT / "source/raw").glob(pattern)) if "校勘記" not in f.name))


def nearest(q, text):
    best, at = 0, 0
    grams = {q[i:i + 2] for i in range(len(q) - 1)}
    pos = [m.start() for g in grams for m in re.finditer(g, text)]
    for p in {max(0, x - d) for x in pos[:400] for d in range(len(q))}:
        r = difflib.SequenceMatcher(None, q, text[p:p + len(q)], autojunk=False).ratio()
        if r > best:
            best, at = r, p
    return text[at:at + len(q)]


wit = {"완원": read("ruanyuan_pages/*.txt"), "집주": read("jizhu/*.txt")}
n = miss = 0
for f in sorted((ROOT / "text").glob("[0-2][0-9]_*.md")):
    for no, body in re.findall(r"^## (\d+\.\d+)\n\n> (.*?)\n\n", f.read_text(encoding="utf-8"), re.S | re.M):
        for c in re.split(r"[。，；：？！、「」『』《》（）\s>]+", body):
            q = norm(c)
            if len(q) < 3:
                continue
            n += 1
            absent = [k for k, t in wit.items() if q not in t]
            if len(absent) == 2 or ("--any" in sys.argv and "완원" in absent):
                miss += 1
                print(no, c, "|", " · ".join(f"{k} {nearest(q, wit[k])}" for k in absent))
print(f"구절 {n}개 가운데 {miss}개")
