"""중문 위키문헌에서 문서 원문(wikitext)을 묶음 요청으로 받는다. 429면 Retry-After를 따른다."""
import json, time, urllib.error, urllib.parse, urllib.request

API = "https://zh.wikisource.org/w/api.php"
UA = "generic-text-fetcher/1.0"
GAP = 3.0

def api(**params):
    params |= {"format": "json", "formatversion": "2", "maxlag": "5"}
    data = urllib.parse.urlencode(params).encode()
    for attempt in range(4):
        time.sleep(GAP)
        try:
            req = urllib.request.Request(API, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 3:
                raise
            wait = int(e.headers.get("Retry-After") or 20)
            print(f"  429: {wait}초 대기", flush=True)
            time.sleep(min(wait, 120))

def fetch(titles, size=50):
    """{제목: (revid, timestamp, text)}; 없는 문서는 None."""
    out = {}
    for i in range(0, len(titles), size):
        q = dict(action="query", prop="revisions", rvprop="ids|timestamp|content",
                 rvslots="main", titles="|".join(titles[i:i+size]))
        cont = {}
        while True:
            d = api(**q, **cont)
            for p in d["query"]["pages"]:
                r = p.get("revisions")
                if r:
                    out[p["title"]] = (r[0]["revid"], r[0]["timestamp"], r[0]["slots"]["main"]["content"])
                else:
                    out.setdefault(p["title"], None)
            if "continue" not in d:
                break
            cont = d["continue"]
    return out

def prefix(p, ns=0):
    d = api(action="query", list="allpages", apprefix=p, aplimit="500", apnamespace=str(ns))
    return [x["title"] for x in d["query"]["allpages"]]
