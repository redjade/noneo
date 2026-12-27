"""완원본 각 권의 <pages> 태그를 읽어 해당 스캔 쪽(Page:)의 녹취문을 받는다."""
import re, json, sys, pathlib, datetime
sys.stdout.reconfigure(encoding="utf-8")
from wiki import fetch
ROOT = pathlib.Path(__file__).resolve().parent.parent / "source" / "raw"
nums, idx = set(), None
for f in (ROOT / "ruanyuan").glob("*.txt"):
    for m in re.finditer(r'<pages index="([^"]+)" from=(\d+) to=(\d+)', f.read_text("utf-8")):
        idx = m[1]; nums |= set(range(int(m[2]), int(m[3]) + 1))
print(idx, len(nums), min(nums), max(nums))
d = ROOT / "ruanyuan_pages"; d.mkdir(exist_ok=True)
todo = [n for n in sorted(nums) if not (d / f"{n:03}.txt").exists()]
mf = ROOT / "manifest.json"; man = json.loads(mf.read_text("utf-8"))
got = fetch([f"Page:{idx}/{n}" for n in todo])
miss = []
for t, v in got.items():
    n = int(t.rsplit("/", 1)[1])
    if not v: miss.append(n); continue
    (d / f"{n:03}.txt").write_text(v[2], "utf-8", newline="\n")
    man[f"ruanyuan_pages/{n:03}.txt"] = {"title": t, "revid": v[0], "timestamp": v[1],
        "url": f"https://zh.wikisource.org/w/index.php?oldid={v[0]}", "chars": len(v[2]),
        "retrieved": datetime.date.today().isoformat()}
mf.write_text(json.dumps(man, ensure_ascii=False, indent=1), "utf-8")
print("saved", len(got) - len(miss), "missing", sorted(miss))
