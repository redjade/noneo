"""용례 검색: uv run --no-project scripts/concordance.py 時 朋友 [--n 12] [--only noneo|zuozhuan|shijing]
주석을 뺀 본문에서만 찾는다."""
import argparse, pathlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
RAW = pathlib.Path(__file__).resolve().parent.parent / "source" / "raw"

def clean(s):
    s = re.sub(r"<ref[^>/]*>.*?</ref>|<ref[^>]*/>|<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\{\{另2?\|([^|{}]*)\|[^{}]*\}\}", r"\1", s)
    s = re.sub(r"\{\{\*\|[^{}]*\}\}", "", s)
    for _ in range(4): s = re.sub(r"\{\{[^{}]*\}\}", "", s, flags=re.S)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    return re.sub(r"<[^>]+>|'''?", "", s)

def noneo():
    for f in sorted((RAW / "tongxing").glob("*第*.txt")):
        if "知道" in f.stem: continue
        s = f.read_text("utf-8").split("===校勘記")[0]
        name = f.stem.split("__")[1].split("第")[0]
        for i, m in enumerate(re.finditer(r'<div id="[^"_]+之[^"]+"[^>]*>.*?</div>(.*?)(?=<div id=|\Z)', s, re.S), 1):
            yield f"{name}{i}", re.sub(r"\s+", "", clean(m[1]))

def other(key):
    for f in sorted((RAW / key).glob("*.txt")):
        for line in clean(f.read_text("utf-8")).splitlines():
            if len(line.strip()) > 3 and not line.startswith(("|", "{", "=")):
                yield f.stem.split("__")[-1], line.strip()

def corpus(k): return noneo() if k == "noneo" else other(k)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("q", nargs="+"); a.add_argument("--n", type=int, default=12)
    a.add_argument("--only"); a.add_argument("--w", type=int, default=12); o = a.parse_args()
    docs = {k: list(corpus(k)) for k in ([o.only] if o.only else ["noneo", "zuozhuan", "shijing"])}
    for q in o.q:
        for k, ds in docs.items():
            hits = [(r, t[max(0, m.start()-o.w):m.end()+o.w]) for r, t in ds for m in re.finditer(q, t)]
            print(f"\n## {q} · {k}: {len(hits)}회")
            for r, t in hits[:o.n]: print(f"  {r}: {t}")
