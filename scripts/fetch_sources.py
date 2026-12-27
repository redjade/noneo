"""원문 자료를 source/raw/ 아래에 받고, 판(revision) 정보를 manifest.json에 남긴다."""
import json, sys, pathlib, datetime
sys.stdout.reconfigure(encoding="utf-8")
from wiki import fetch, prefix
ROOT = pathlib.Path(__file__).resolve().parent.parent / "source" / "raw"
SETS = {
    "tongxing": ("論語/", lambda t: "知道" not in t or t.endswith("第二十二")),
    "ruanyuan": ("論語注疏 (阮元校刻本)", lambda t: True),
    "jijie_yishu": ("論語集解義疏 (四庫全書本)/", lambda t: True),
    "jizhu": ("四書章句集註 (維基文庫點校本)/論語", lambda t: True),
    "zuozhuan": ("春秋左氏傳/", lambda t: True),
    "shijing": ("詩經/", lambda t: True),
}
want = sys.argv[1:] or list(SETS)
mf = ROOT / "manifest.json"
man = json.loads(mf.read_text("utf-8")) if mf.exists() else {}
for name in want:
    p, ok = SETS[name]
    titles = [t for t in prefix(p) if ok(t)]
    d = ROOT / name; d.mkdir(parents=True, exist_ok=True)
    n = 0
    for t, v in fetch(titles).items():
        if not v: continue
        fn = t.replace("/", "__").replace(" ", "_") + ".txt"
        (d / fn).write_text(v[2], "utf-8", newline="\n"); n += 1
        man[f"{name}/{fn}"] = {"title": t, "revid": v[0], "timestamp": v[1],
            "url": f"https://zh.wikisource.org/w/index.php?oldid={v[0]}", "chars": len(v[2]),
            "retrieved": datetime.date.today().isoformat()}
    print(name, "listed", len(titles), "saved", n)
    mf.write_text(json.dumps(man, ensure_ascii=False, indent=1), "utf-8")
