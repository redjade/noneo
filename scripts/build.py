"""text/*.md 를 검사하고 docs/index.html 한 파일로 묶는다.

사용: uv run --no-project scripts/build.py [--hanja] [--check | --read 편.장]
검사: 장 번호 연속, 교감표 채택문, 글자별 독음, 주석 번호 짝, 저본(완원본)·통행본과의 글자 차이,
      괄호 한자 병기 규칙(안 A: --hanja 로 상세 목록 출력),
      해설·핵심어의 장 번호와 번호 바로 앞의 큰따옴표 인용, 인물 안내의 장 번호
"""
import argparse, csv
import base64, hashlib, json, html, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from concordance import noneo
from readings import HAN, preview, reading
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
VAR = str.maketrans("為慎眾温説悦甯吿巳汎羣衞敎", "爲愼衆溫說說寧告已泛群衛教")
han = lambda s: "".join(re.findall(f"[{HAN}]", s))
norm = lambda s: han(s).translate(VAR)

def parse(path):
    s = path.read_text("utf-8")
    head, *parts = re.split(r"^## ", s, flags=re.M)
    title = re.search(r"^# (\d+)\. (\S+) (\S+)", head)
    intro = head.split("\n", 1)[1].strip()
    chs = []
    for p in parts:
        num, body = p.split("\n", 1)
        c = dict(num=num.strip(), notes={}, tr=[], com="", gl=[])
        seen = set()
        for b in filter(None, (x.strip() for x in re.split(r"\n\s*\n", body))):
            if b.startswith("[^"):
                for line in b.splitlines():
                    m = re.fullmatch(r"\[\^([^\]]+)\]: (.+)", line)
                    if not m or m[1] in c["notes"] or not m[1].startswith(c["num"] + "-"):
                        raise ValueError(f"{num} 주석 형식 또는 중복 확인: {line}")
                    c["notes"][m[1]] = m[2]
                continue
            if b.startswith("> "):
                key, value = "src", re.sub(r"^> ?", "", b, flags=re.M).replace("\n", "")
            elif re.fullmatch(r"\*[^*].*\*", b, re.S):
                key, value = "rd", b[1:-1]
            elif b.startswith("**글자** "):
                key, value = "gl", [re.match(r"(\S) (\S): (.+)$", g.strip()) for g in b[7:].split(" · ")]
            elif b.startswith("**해설** "):
                key, value = "com", b[7:].strip()
            else:
                c["tr"].append(b)
                continue
            if key in seen:
                raise ValueError(f"{num} 중복 항목: {key}")
            seen.add(key)
            c[key] = value
        if not c.get("src"):
            raise ValueError(f"{num} 원문 누락")
        chs.append(c)
    return dict(n=int(title[1]), ko=title[2], zh=title[3], intro=intro, chs=chs)

HANJA_1SYL = {
    "인": ("仁", r"(?<![가-힣])인(?=\(仁\)|[은는이가을를의에와과도만야]|하[다고며면지니었였]|한|할|함|해|했|하다|하고|하며|하면|하지|하니|이다|이라|이지|이[고며면니])"),
    "예": ("禮", r"(?<![가-힣])예(?=\(禮\)|[는가을를의에로와과도만]|다\b|이다|이라|이지|이[고며면니])"),
    "도": ("道", r"(?<![가-힣])도(?=\(道\)|[는가을를의에로와과만]|다\b|이다|이라|이지|이[고며면니])"),
    "덕": ("德", r"(?<![가-힣])덕(?=\(德\)|[은는이가을를의에와과도만]|으로|이다|이라|이지|이[고며면니])"),
    "명": ("命", r"(?<![가-힣])명(?=\(命\)|[은는이가을를의에와과만]|으로|이다|이라|이지|이[고며면니])"),
    "충": ("忠", r"(?<![가-힣])충(?=\(忠\)|[은는이가을를의에와과만]|으로|이다|이라|이지|이[고며면니])"),
    "서": ("恕", r"(?<![가-힣])서(?=\(恕\)|['\"”’]|은|는|가|를|의|에|와|로|이다|이라)"),
}
ALLOWED_PAREN = {f"{ko}({zh})" for ko, (zh, _) in HANJA_1SYL.items()}

def check_hanja(books):
    """안 A: 번역문 본문에서 1음절 개념어 7종만 장별 첫 등장 1회 괄호 한자 병기."""
    notes = []
    for b in books:
        for c in b["chs"]:
            k, tr = c["num"], "\n".join(c["tr"])
            for m in re.finditer(r"[가-힣]+\([\u3400-\u9fff]+\)", tr):
                if m[0] not in ALLOWED_PAREN:
                    notes.append(f"{k}: 규칙 외 괄호 한자 {m[0]}")
            for ko, (zh, pat) in HANJA_1SYL.items():
                if zh not in c["src"]:
                    continue
                tag = f"{ko}({zh})"
                cnt = tr.count(tag)
                if cnt > 1:
                    notes.append(f"{k}: {tag} 중복 병기 ({cnt}회)")
                ms = list(re.finditer(pat, tr))
                if not ms:
                    continue
                first = ms[0]
                has_tag_first = tr[first.start():].startswith(tag)
                if cnt == 0:
                    notes.append(f"{k}: {tag} 첫 등장 누락 의심")
                elif not has_tag_first:
                    notes.append(f"{k}: {tag} 첫 등장이 아닌 자리에 병기됨")
    return notes

def check_text(c, accepted):
    """교감표에는 구두점이 없고, 독음의 구두점과 띄어쓰기는 편집자가 정한다."""
    k, src = c["num"], c["src"]
    chars = han(src)
    errors = []
    if chars != accepted:
        errors.append(f"{k}: source/교감.tsv 채택문과 다름\n     원고 {chars}\n     채택 {accepted}")
    if not c.get("rd"):
        return errors + [f"{k}: 독음 누락"]
    syllables = re.findall("[가-힣]", c["rd"])
    if len(chars) != len(syllables):
        errors.append(f"{k}: 한자 {len(chars)} ≠ 독음 {len(syllables)}")
    else:
        try:
            expected = reading(k, src)
        except ValueError as exc:
            return errors + [str(exc)]
        for n, (ch, actual, want) in enumerate(zip(chars, syllables, expected, strict=True), 1):
            if actual != want:
                errors.append(f"{k}: {n}번째 {ch} 독음 확인 (원고 {actual}, 자동 {want})")
    pairs = set(zip(chars, syllables))
    for g in c["gl"]:
        if not g or (g[1], g[2]) not in pairs:
            errors.append(f"{k}: 글자 풀이가 원문·독음과 다름 {g and g[0]}")
    if not c["gl"]:
        errors.append(f"{k}: 글자 풀이 없음")
    return errors


def check(books):
    base = "".join(re.sub(r"<[^>]*>", "", re.sub(r"\{\{\*\|[^{}]*\}\}", "", f.read_text("utf-8")))
                   for f in sorted((ROOT / "source/raw/ruanyuan_pages").glob("*.txt"))[:112])
    base = norm("".join(l for l in base.splitlines() if not l.startswith("【疏】")))
    tong = {}
    for ref, t in noneo():
        m = re.match(r"(\D+)(\d+)$", ref); tong[(m[1], int(m[2]))] = norm(t)
    errs, info = [], []
    with (ROOT / "source/교감.tsv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    accepted = {r["장"]: r["채택"] for r in rows}
    if [c["num"] for b in books for c in b["chs"]] != [r["장"] for r in rows]:
        errs.append("교감표와 장 순서 또는 장 수가 다름")
    for b in books:
        for i, c in enumerate(b["chs"], 1):
            k = c["num"]
            if k != f"{b['n']}.{i}": errs.append(f"{k}: 번호가 {b['n']}.{i} 여야 함")
            errs.extend(check_text(c, accepted.get(k, "")))
            if not c["tr"]: errs.append(f"{k}: 번역 없음")
            for phrase, title in (("子曰", "선생님께서"), ("孔子曰", "공자께서")):
                if c["src"].startswith(phrase) and c["tr"] and not c["tr"][0].startswith(title):
                    errs.append(f"{k}: {phrase}의 호칭 확인 필요 ({title})")
            used = re.findall(r"\[\^([^\]]+)\]", " ".join(c["tr"]))
            if sorted(used) != sorted(c["notes"]): errs.append(f"{k}: 주석 짝 {used} / {list(c['notes'])}")
            if norm(c["src"]) not in base: info.append(f"{k}: 완원본 녹취와 다름(또는 쪽 경계)")
            t = tong.get((b["zh"], i), "")
            if norm(c["src"]) != t: info.append(f"{k}: 통행본과 다름\n     우리 {norm(c['src'])}\n     통행 {t}")
        total = sum(1 for z, _ in tong if z == b["zh"])
        if total != len(b["chs"]): errs.append(f"{b['zh']}: {len(b['chs'])}장 / 통행본 {total}장")
    return errs, info

def inline(s, notes=None):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    if notes:
        ids = list(notes)
        s = re.sub(r"\[\^([^\]]+)\]", lambda m: f'<button class="fn" aria-expanded="false" aria-controls="n{m[1]}" aria-label="주석 {ids.index(m[1])+1}">{ids.index(m[1])+1}</button>', s)
    return s

def ruby(src, rd):
    it = iter(re.findall("[가-힣]", rd))
    return re.sub(f"[{HAN}]", lambda m: f"<ruby>{m[0]}<rt>{next(it)}</rt></ruby>", html.escape(src))

def plain(s):
    """인용 대조용: 주석 번호, 괄호 한자, 문장부호를 뺀 글자만."""
    return re.sub(r"[^가-힣]", "", re.sub(r"\[\^[^\]]+\]|\([^)]*\)", "", s))

def check_refs(label, body, chs):
    errs = []
    for n in re.findall(r"\((\d+\.\d+)\)", body):
        if n not in chs: errs.append(f"{label}: {n} 장이 없음")
    for q in re.finditer(r'((?:"[^"]+"\s*)+)\((\d+\.\d+)\)', body):
        for t in re.findall(r'"([^"]+)"', q[1]):
            if q[2] in chs and plain(t) not in plain(" ".join(chs[q[2]]["tr"])):
                errs.append(f"{label}: 인용이 {q[2]} 번역과 다름: {t}")
    return errs

def link(s):
    return re.sub(r"\((\d+\.\d+)\)", r'<a class="ref" href="#c\1" aria-label="논어 \1로 이동">\1</a>', inline(s))

def people(chs):
    _, intro, table = (ROOT / "text/인물.md").read_text("utf-8").strip().split("\n\n", 2)
    rows, by_chapter = [], {}
    for line in table.splitlines()[2:]:
        name, aliases, numbers = (v.strip() for v in line.strip("|").split("|"))
        refs = numbers.split()
        if not refs or len(set(refs)) != len(refs) or not set(refs) <= chs.keys():
            raise ValueError(f"인물 {name} 장 번호 확인 필요 {numbers}")
        for num in refs:
            by_chapter.setdefault(num, []).append(f"{name} — {aliases}")
        rows.append((name, aliases, " ".join(f"({n})" for n in refs)))
    return intro, rows, by_chapter

def keywords(books):
    """text/핵심어.md → (소개, [(제목, 한자, 한 줄 뜻, 횟수, 문단들)], 오류)"""
    chs = {c["num"]: c for b in books for c in b["chs"]}
    head, *parts = re.split(r"^## ", (ROOT / "text/핵심어.md").read_text("utf-8"), flags=re.M)
    errs, out = [], []
    for p in parts:
        title, body = p.split("\n", 1)
        ko, zh = title.rsplit(" ", 1)
        blocks = [x.strip() for x in re.split(r"\n\s*\n", body) if x.strip()]
        words = next(b for b in blocks if b.startswith("세기: "))[4:].split()
        count = " · ".join(f"{w} {sum(c['src'].count(w) for c in chs.values())}번({sum(w in c['src'] for c in chs.values())}장)" for w in words)
        errs.extend(check_refs(f"핵심어 {ko}", body, chs))
        out.append((ko, zh, blocks[0][2:], count, [b for b in blocks[1:] if not b.startswith("세기: ")]))
    return head.split("\n", 1)[1].strip(), out, errs

def render(books, kw):
    nav, out = [], []
    intro, rows, names = people({c["num"]: c for b in books for c in b["chs"]})
    for b in books:
        nav.append(f'<details><summary>{b["n"]}. {b["ko"]} <span lang="zh-Hant">{b["zh"]}</span></summary><div class="nums">' +
                   "".join(f'<a href="#c{c["num"]}">{c["num"].split(".")[1]}</a>' for c in b["chs"]) + "</div></details>")
        out.append(f'<section><h2>{b["ko"]} <span lang="zh-Hant">{b["zh"]}</span></h2><p class="intro">{inline(b["intro"])}</p>')
        for c in b["chs"]:
            who = names.get(c["num"], [])
            guide = ('<details class="who"><summary>이름 짚어 보기</summary>'
                     + "<br>".join(map(inline, who)) + '</details>') if who else ""
            notes = "".join(f'<li id="n{k}" value="{i}">{inline(v)}</li>' for i, (k, v) in enumerate(c["notes"].items(), 1))
            out.append(f'<article id="c{c["num"]}"><h3><a href="#c{c["num"]}">{c["num"]}</a></h3>'
                f'<p class="src" lang="zh-Hant">{ruby(c["src"], c["rd"])}</p><p class="rd">{html.escape(c["rd"])}</p>'
                + f'<p class="gl">{" ".join(f"<span><b lang=zh-Hant>{g[1]}</b> {g[2]} · {html.escape(g[3])}</span>" for g in c["gl"])}</p>'
                + "".join(f'<p class="tr">{inline(t, c["notes"])}</p>' for t in c["tr"])
                + guide
                + (f'<ol class="notes">{notes}</ol>' if notes else "")
                + (f'<div class="com"><b class="lab">해설</b> {link(c["com"])}</div>' if c["com"] else "") + "</article>")
        out.append("</section>")
    nav.append('<details><summary>이름으로 찾기</summary><div class="nums kw">' +
               "".join(f'<a href="#p{i}">{inline(row[0])}</a>' for i, row in enumerate(rows, 1)) + "</div></details>")
    out.append(f'<section class="people"><h2>이름으로 찾기</h2><p class="intro">{inline(intro)}</p>')
    for i, (name, aliases, refs) in enumerate(rows, 1):
        out.append(f'<article id="p{i}"><b>{inline(name)}</b> · {inline(aliases)}<div>{link(refs)}</div></article>')
    out.append("</section>")
    nav.append('<details open><summary>핵심어 해설</summary><div class="nums kw">' +
               "".join(f'<a href="#k{i}">{k[0]}</a>' for i, k in enumerate(kw[1], 1)) + "</div></details>")
    out.append('<section class="keys"><h2 id="keys">핵심어 해설</h2>')
    out.extend(f'<p class="intro">{inline(p)}</p>' for p in kw[0].split("\n\n"))
    for i, (ko, zh, gist, count, ps) in enumerate(kw[1], 1):
        out.append(f'<article id="k{i}"><h2 class="kt"><a href="#k{i}">{ko}</a> <span class="kz" lang="zh-Hant">{zh}</span></h2>'
                   f'<p class="gist">{inline(gist)}</p><p class="cnt">{count}</p>' + "".join(f"<p>{link(p)}</p>" for p in ps) + "</article>")
    out.append("</section>")
    t = (ROOT / "scripts/template.html").read_text("utf-8")
    # 배포 허가를 확인한 두 글꼴만 넣는다. 교육부 글꼴은 원본 바이트를 보존한다.
    moe = (ROOT / "docs/fonts/MoeLI-3.0.ttf").read_bytes()
    if hashlib.sha256(moe).hexdigest() != "f0ba5eda31727ad89cc0b1f6b9a7dfda02f061fa101c18548b6f8ea0145c108b":
        raise ValueError("교육부 예서 원본을 확인하세요.")
    kai = (ROOT / "assets/fonts/haeseo.woff2").read_bytes()
    fonts = "".join(
        f"@font-face{{font-family:noneo-{name};src:url(data:font/{mime};base64,"
        f"{base64.b64encode(data).decode()}) format('{fmt}');font-display:swap}}"
        for name, data, mime, fmt in (("haeseo", kai, "woff2", "woff2"), ("moeli", moe, "ttf", "truetype"))
    )
    manifest = json.loads((ROOT / "source/raw/manifest.json").read_text("utf-8"))
    links = []
    for key, item in sorted(manifest.items()):
        group, filename = key.split("/", 1)
        if not links or group != previous:
            links.append(f"<br><strong>{html.escape(group)}</strong> ")
        previous = group
        label = filename.removesuffix(".txt").split("__")[-1]
        links.append(f'<a href="https://zh.wikisource.org/w/index.php?oldid={int(item["revid"])}" '
                     f'title="{html.escape(item["title"])}">{html.escape(label)}</a>')
    t = t.replace("<!--WIKI-->", " ".join(links))
    return t.replace("/*FONTS*/", fonts).replace("<!--NAV-->", "".join(nav)).replace("<!--BODY-->", "\n".join(out))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hanja", action="store_true", help="괄호 한자 검사 결과 상세 출력")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="웹 파일을 쓰지 않고 검사")
    mode.add_argument("--read", metavar="편[.장]", help="해당 원문과 독음 후보만 출력")
    args = parser.parse_args()
    books = [parse(p) for p in sorted((ROOT / "text").glob("[0-9]*.md"))]
    if args.read is not None:
        selected = [c for b in books for c in b["chs"] if args.read in (str(b["n"]), c["num"])]
        if not selected:
            parser.error("편 또는 장 번호를 확인하세요. 예: --read 9 또는 --read 9.17")
        for c in selected:
            print(f'## {c["num"]}\n\n> {c["src"]}\n\n*{preview(c["num"], c["src"])}*\n')
        sys.exit(0)
    errs, info = check(books)
    hanja_notes = check_hanja(books)
    chs = {c["num"]: c for b in books for c in b["chs"]}
    for key, c in chs.items():
        errs.extend(check_refs(f"해설 {key}", c["com"], chs))
    *kw, kerrs = keywords(books); errs += kerrs
    out = ["[대조]"] + info
    if args.hanja:
        out += [f"[괄호한자 ({len(hanja_notes)}건)]"] + (hanja_notes or ["없음"])
    else:
        out += [f"[괄호한자] {len(hanja_notes)}건 (상세: --hanja)"]
    out += ["[오류]"] + (errs or ["없음"])
    print("\n".join(out))
    if errs: sys.exit(1)
    if args.check:
        people(chs)
        print(f"{len(books)}편 {len(chs)}장 원고 검사 완료")
        sys.exit(0)
    (ROOT / "docs").mkdir(exist_ok=True)
    p = ROOT / "docs/index.html"; p.write_text(render(books, kw), "utf-8", newline="\n")
    print(f"{p} · {sum(len(b['chs']) for b in books)}장 · {p.stat().st_size//1024}KB")
