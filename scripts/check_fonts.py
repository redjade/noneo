"""웹 화면의 한자가 서체마다 어느 글꼴로 보이는지 세고, 빈칸으로 보이는 글자가 있으면 멈춘다. 글꼴이나 본문을 바꾼 뒤 실행한다.

uv run --no-project --with fonttools --with brotli scripts/check_fonts.py
"""
import base64, collections, html, pathlib, re, sys
from fontTools.ttLib import TTFont
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
page = (ROOT / "docs/index.html").read_text("utf-8")
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]")
strip = lambda s: html.unescape(re.sub(r"<rt>.*?</rt>|<rp>.*?</rp>|<[^>]+>", "", s, flags=re.S))
count = lambda parts: collections.Counter(HAN.findall("".join(map(strip, parts))))
src = count(m[1] for m in re.finditer(r'<(?:p|div)[^>]*class="?src\b[^>]*>(.*?)</(?:p|div)>', page, re.S))
# 한자 서체가 적용되는 곳 모두: 원문, 글자 풀이, 핵심어 제목
every = src + count(m[2] for m in re.finditer(r'<(b|span)(?: class="?kz"?)? lang="?zh-Hant"?>(.*?)</\1>', page, re.S))
V = dict(p for p in re.search(r'fromEntries\("([^"]+)"', page)[1].split())
def load(path):
    """(글자가 있는 코드, 속이 빈 코드)"""
    f = TTFont(ROOT / path); cm = f.getBestCmap()
    void = {chr(u) for u, g in cm.items() if f["glyf"][g].numberOfContours == 0}
    return {chr(u) for u in cm} - void, void
moe_file = "docs/fonts/MoeLI-3.0.ttf"
kai_file = "assets/fonts/haeseo.woff2"
for path in (moe_file, kai_file):
    if base64.b64encode((ROOT / path).read_bytes()).decode() not in page:
        sys.exit(f"내장 글꼴이 파일과 다름 {path}")
if page.count("@font-face") != 2:
    sys.exit("배포하는 글꼴 수를 확인하세요.")
moe, haeseo = map(load, (moe_file, kai_file))
bad = 0
for name, stack, alt in (("예서", {"교육부": moe, "해서체": haeseo}, V),
                         ("해서", {"해서체": haeseo}, {})):
    where, void = collections.defaultdict(set), set()
    for c in every:
        for font, (has, hollow) in stack.items():
            if alt.get(c, c) in hollow: void.add(c); break
            if alt.get(c, c) in has: where[font].add(c); break
        else: void.add(c)
    print(name, "|", " · ".join(f"{k} {len(v & set(src))}종 {sum(src[c] for c in v)}회" for k, v in where.items()), "| 빈칸·없음", len(void), "".join(sorted(void)))
    bad += len(void)
print(f"본문 {len(src)}종 {sum(src.values())}자, 글자 풀이·핵심어까지 {len(every)}종")
sys.exit(bool(bad))
