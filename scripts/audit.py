"""교감표와 인용 위치를 검산한다. --write로 대조표와 판면 색인을 갱신한다."""
import argparse
import csv
import difflib
import json
import re
from collections import defaultdict
from functools import cache
from urllib.parse import quote

from build import ROOT, han, norm, parse
from concordance import noneo

RAW = ROOT / "source/raw"
MANIFEST = json.loads((RAW / "manifest.json").read_text("utf-8"))
TYPES = ("주소", "집주", "교감기")
PAGES = {int(p.stem): p for p in (RAW / "ruanyuan_pages").glob("*.txt")}
VOLUMES = {
    i: next((RAW / "jizhu").glob(f"*卷{n}.txt"))
    for i, n in enumerate("一二三四五六七八九十", 1)
}


def table(name):
    with (ROOT / "source" / (name + ".tsv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


@cache
def lines(path):
    if RAW in path.parents:
        key = path.relative_to(RAW).as_posix()
        require(key in MANIFEST, f"자료 목록에 없음 {key}")
    return path.read_text("utf-8").splitlines()


def link(label, path, line):
    url = quote(path.relative_to(ROOT).as_posix(), safe="/_-.")
    return f"[{label}](../{url}#L{line})"


def span(row, source):
    if not row[source]:
        return {}
    files = VOLUMES if source == "집주" else PAGES
    (a, i), (b, j) = [map(int, p.split(":")) for p in row[source].split("-")]
    require((a, i) <= (b, j) and i > 0 and j <= len(lines(files[b])), row["장"] + source)
    out = {}
    for n in range(a, b + 1):
        path = files[n]
        for line, s in enumerate(lines(path), 1):
            if (a, i) <= (n, line) <= (b, j) and s.strip():
                out[path, line] = s
    return out


def difference(left, right):
    a, b = norm(left), norm(right)
    changes = []
    for op, i, j, x, y in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            changes.append(f"{a[i:j] or '∅'}→{b[x:y] or '∅'}")
    return " ".join(changes) or "＝"


def first_link(row, spans, source):
    path, line = next(iter(spans[source]))
    return link(source + " " + row[source].split("-")[0], path, line)


def extract(source, entries, cuts):
    parts = []
    for (path, line), raw in entries.items():
        s = re.sub(r"<[^>]+>", "", raw).strip()
        if source == "주소":
            pos = int(path.stem), line
            if pos in cuts:
                rest = han(s)
                for segment in cuts[pos]:
                    _, hit, rest = rest.partition(segment)
                    require(hit, f"{pos} 경문 조각 확인 {segment}")
                    parts.append(hit)
                continue
            if s.startswith(("【疏】", "正義曰")):
                continue
        parts.append(s)
    text = "".join(parts).replace("-{", "").replace("}-", "")
    text = re.sub(r"\{\{ProperNoun\|([^}]+)\}\}", r"\1", text)
    while True:
        cleaned = re.sub(r"\{\{[^{}]*\}\}", "", text)
        if cleaned == text:
            return han(text)
        text = cleaned


def collation(rows, chapters, spans):
    cuts = {(int(r["쪽"]), int(r["행"])): r["경문"].split() if r["경문"] != "-" else []
            for r in table("구획")}
    available = {(int(path.stem), line) for group in spans.values() for path, line in group["주소"]}
    require(cuts.keys() <= available, "어느 장에도 속하지 않는 구획")
    decisions = {(r["장"], r["자료"]): r["판정"] for r in table("판정")}
    out = [
        "# 원문 대조", "",
        "교정 전 완원본 알림 94장과 통행본 알림 24장 중 9장이 겹친다. "
        "109장에 더해 집주와 차이가 있는 장도 실었다. [501장 전체](../source/교감.tsv)에는 대조 전후의 경문과 세 자료의 추출문이 있다.", "",
        "화살표 왼쪽이 대조 전 원고, 오른쪽이 자료의 녹취다. ∅는 해당 자리가 비었다는 뜻이다. "
        "＝는 구두점과 빌드가 통일한 자형 차이(爲·為 등)를 걷어낸 뒤의 일치다. "
        "자료 위치는 주소·교감기의 쪽과 행, 집주의 권과 행이다. 쪽은 녹취 파일 번호를 썼다.", "",
        "R과 M은 각각 교정 전 주소·통행본 알림이다. 집주만 다른 경우에는 J를 붙였다. "
        "주소와 집주는 주석을 갈라 낸 경문을 썼다. 통행본은 기존 알림을 재현하려고 편집 문구까지 섞인 추출값을 보존했다.", "",
        "| 장 | 주소 | 집주 | 통행 | 채택 근거 | 찾아보기 |", "|---|---|---|---|---|---|",
    ]
    for row in rows:
        k = row["장"]
        body = han(chapters[k]["src"])
        require(row["채택"] == body, f"{k} 채택한 경문이 바뀜")
        for source in TYPES[:2]:
            # 합장된 부분은 같은 범위 안에서 각 장을 찾는다. 글자 정규화는 하지 않는다.
            extracted = extract(source, spans[k][source], cuts)
            witness = row[source + "경문"]
            require(witness and witness in extracted, f"{k} {source} 경문 위치 확인")
        r, j, m = [difference(row["대조전"], row[t]) for t in ("주소경문", "집주경문", "통행")]
        require(("M" in row["알림"]) == (m != "＝"), f"{k} 통행본 알림 확인")
        if not row["알림"] and r == j == m == "＝":
            continue
        reasons = []
        if body != row["대조전"]:
            reasons.append("**수정 " + difference(row["대조전"], body) + "**")
        if (k, "R") in decisions:
            reasons.append(decisions[k, "R"])
        elif "R" in row["알림"] and r == "＝":
            reasons.append("경문을 다시 구획하면 일치한다.")
        elif "R" in row["알림"]:
            if any(x in r for x in ("己→已", "毋→毌", "尤→尢")):
                reasons.append("흔히 혼동되는 자형이다. 문맥과 집주를 참조해 원고를 유지했다.")
            else:
                reasons.append("주소 녹취와 표기가 다르다. 원고의 글자를 유지했다.")
        elif not row["알림"]:
            reasons.append("주소를 따랐다.")
        if "M" in row["알림"]:
            reasons.append(decisions[k, "M"])
        if k == "2.21":
            m = "另 및 편집 문구 삽입, 于→於"
        refs = " · ".join(first_link(row, spans[k], t) for t in TYPES if spans[k][t])
        out.append(f"| {k} {row['알림'] or 'J'} | {r} | {j} | {m} | {' '.join(reasons)} | {refs} |")
    return out


# 한 문장 안의 모든 주장이 아니라 지정한 글자열과 그 위치만 확인한다.
def citations(notes, spans, manuscripts):
    anchors = defaultdict(list)
    seen = set()
    for row in table("인용"):
        num, src, phrase = row["주석"], row["위치"], row["대조어"]
        k = num.split("-")[0]
        require(num in notes and phrase, num)
        if re.fullmatch(r"[RJK](?:[0-9]+\.[0-9]+)?", src):
            k = src[1:] or k
            src_type = src[0]
            title = TYPES["RJK".index(src_type)]
            candidates = spans[k][title]
            if src[1:]:
                title += " " + k
        elif re.fullmatch(r"[HL]\d+", src):
            folder, work = ("yishu_pages", "황간") if src[0] == "H" else ("shiwen_pages", "석문")
            title = work + " " + src[1:]
            path = RAW / folder / (src[1:] + ".txt")
            candidates = {(path, i): re.sub(r"<[^>]+>", "", line)
                          for i, line in enumerate(lines(path), 1)}
        elif src.startswith("C"):
            title = "논어 " + src[1:]
            path, start, end = manuscripts[src[1:]]
            candidates = {(path, i): lines(path)[i - 1] for i in range(start, end)
                          if lines(path)[i - 1].startswith(">")}
        else:
            name, n = re.fullmatch(r"(\D+)(\d+)", src).groups()
            n = int(n)
            if name in "僖哀定宣成文昭桓莊襄隱閔廿" and len(name) == 1:
                base = "襄公__廿五年" if name == "廿" else name + "公"
                path = RAW / "zuozhuan" / ("春秋左氏傳__" + base + ".txt")
                heading = [s.strip("=") for s in lines(path)[:n] if s.startswith("==" + name + "公")]
                title = "좌전 " + (heading[-1] if heading else base.replace("__", ""))
            else:
                path = RAW / "shijing" / ("詩經__" + name + ".txt")
                title = "시경 " + name
            candidates = {(path, n): lines(path)[n - 1]}
        hits = [loc for loc, s in candidates.items() if phrase in han(s)]
        if not hits and src[0] in "HL":
            # 사고전서 녹취의 행을 넘는 구절은 시작 행에 연결한다.
            flat = "".join(map(han, candidates.values()))
            offset = flat.find(phrase)
            if offset >= 0:
                for loc, line in candidates.items():
                    offset -= len(han(line))
                    if offset < 0:
                        hits.append(loc)
                        break
        require(hits, f"{num} {src}에 {phrase} 없음")
        require((num, src, phrase) not in seen, f"{num} 인용 중복")
        seen.add((num, src, phrase))
        anchors[num].append(link(title + " " + phrase, *hits[0]))
    return anchors


# 위치를 좁히는 표지다. 필자명이나 책 이름의 출현만으로 해석을 승인하지 않는다.
MARKERS = {
    "공안국": "孔曰|孔安國|孔云|孔注", "마융": "馬曰|馬融|馬云|馬注",
    "포함(?=[은의과(·,)])": "包曰|包咸|包云|包注",
    "정현": "鄭曰|鄭玄|鄭云|鄭本|鄭注|鄭君|康成|鄭氏|鄭元|鄭作|鄭或作|鄭以|鄭讀",
    "왕숙": "王曰|王肅|王云|王注", "진군": "陳曰|陳羣|陳群",
    "주생렬": "周曰|周生烈", "왕필": "王弼", "형병": "正義|【疏】",
    "황간본|황본": "皇本|皇疏|皇侃", "고려본": "高麗本", "당 ?석경": "唐石經",
    "석문": "釋文", "노논어": "魯讀|魯論|古魯", "『사기』": "史記|世家|列傳|本紀|太史公",
    '『예기』': '禮記|曲禮|檀弓|禮運|禮器|王制|玉藻|內則|樂記|表記|大傳|雜記|月令|中庸|學記|祭義|明堂位|深衣|緇衣|少儀|經解|儒行|郊特牲|坊記|文王世子|祭統|喪服|曾子問|問喪|射義|昏義|禮曰',
    '『설문』': '說文',
    '『한서』': '漢書|漢志|漢傳',
    '『주례』': '周禮|周官|地官|大司徒|大行人|考工記|秋官|夏官|春官|冬官|冢宰|樂師|司馬',
    '『주역』': '周易|易經|易曰|易》|易·|易云|乾》卦|艮卦|易所謂',
    '『공자가어』': '家語',
    '『의례』': '儀禮|鄉飲|聘禮|士虞|士冠|士昏|士喪|覲禮|鄉射|喪服|公食|大射',
    '『서경』': '尚書|書曰|書云|書》|書·|周書|舜典',
    '『맹자』': '孟子',
    '『후한서』': '後漢',
    '『문선』': '文選',
    '『논형』': '論衡',
    '『장자』': '莊子|莊周',
    '『염철론』': '鹽鐵',
    '『이아』': '爾雅|釋器',
    '『옥편』': '玉篇',
    '『춘추』': '春秋|左氏|左傳',
    '『공양전』': '公羊',
    '『한간』': '汗簡',
    '『설원』': '說苑',
    '『순자』': '荀子|荀卿',
    '『삼국지』': '三國|魏志|蜀志|吳志',
    '『효경』': '孝經',
    '『모시서』': '詩序|序云|毛序|毛詩',
    '『국어』': '國語|外傳|魯語',
    '『곤학기문』': '困學',
    '『회남자』': '淮南',
    '『풍속통의』': '風俗',
    '『춘추번로』': '春秋繁露',
    '『대학』': '大學',
    '『묵자』': '墨子',
    '『중용』': '中庸',
    '『서』': '書|舜典',
    '『구경고의』': '九經古義',
    '『백호통』': '白虎',
    '『광운』': '廣韻',
    '『모시』': '毛詩|逸',
    '『좌전정의』': '左氏|左傳',
    '『양신록』': '養新|養新錄',
    '『석명』': '釋名',
    '『의소』': '義疏',
    '『구경자양』': '九經字㨾|九經字樣',
    '『필해』': '筆解',
    '『사마법』': '司馬',
    '『시법(?:\\([^)]*\\))?』': '謚法|諡法',
    '『태평어람』': '御覽',
    '『한시설』': '韓詩',
    '『대대례』': '大戴',
    '『경의잡기』': '經義雜記',
    '『곡량전』': '穀梁|榖梁',
    '『고논어』': '古《?論|從《?古|古魯|古本',
    '『춘추전』': '春秋',
    '『단궁』': '檀弓',
    '『우공』': '禹貢',
    '『상복』': '喪服',
    '『동이전』': '東夷',
    '『논어필해』': '筆解',
    '『진서』': '晉書',
    '『자림』': '字林',
    '『광류정속』': '匡謬|匡繆',
    '『시어편』': '示兒編',
    '『박물지』': '博物',
    '『고문』': '古文|古本',
    '『여씨춘추』': '呂氏',
    '『잠부론』': '潛夫',
    '『讀書脞錄』': '讀書脞錄',
    '『노자』': '老子',
    '『열녀전』': '列女',
    '『주서』': '周書',
    '『구당서』': '唐書',
    '『세본』': '世本',
    '『중후(?:\\([^)]*\\))?』': '中候',
    '『군경음변』': '羣經音辨',
    '(?<![가-힣])(?:정이[는의가와(·,)]|정자가|정자는)': '程子|程氏|伊川|程頤',
    '사양좌': '謝氏|謝良佐',
    '소식은': '蘇氏|蘇軾',
    '양시는': '楊氏|楊時',
    '윤돈': '尹氏|尹焞',
    '두예': '杜預|杜注|杜氏|杜元凱|杜云',
    '호씨': '胡氏',
    '범씨': '范氏',
    '황간은|황간의': '皇氏|皇侃|皇別',
}


def markers(note, sources, witnesses):
    found = []
    for label, term, src, mark in [
        ("집주 주해", "주희|집주", "집주", "annotate"),
        ("집해 주", "집해", "주소", "{{*|"),
        ("교감 항목", "완원|교감기", "교감기", ""),
    ]:
        if re.search(term, note):
            hit = next((p for p, line in sources[src].items() if mark in line), None)
            require(hit, f"{label} 범위 없음 {note[:30]}")
            found.append(link(label, *hit))
    for word, pattern in MARKERS.items():
        if not re.search(word, note):
            continue
        # 별도 판본을 직접 연결했으면 교감기의 재인용 표지를 요구하지 않는다.
        if word in ("황간본|황본", "석문") and word in witnesses:
            continue
        locations = [(m[0], path, i) for src in ("주소", "교감기", "집주")
                     for (path, i), s in sources[src].items() if (m := re.search(pattern, s))]
        require(locations, f"검색 표지 점검 {word} {note[:36]}")
        found.append(link(*locations[0]))
    return " · ".join(dict.fromkeys(found))


def note_index(rows, notes, spans, manuscripts):
    anchors = citations(notes, spans, manuscripts)
    require(anchors.keys() == notes.keys(), f"대조 구절 누락 {notes.keys() - anchors.keys()}")
    witnesses = defaultdict(set)
    for row in table("인용"):
        kind = {"H": "황간본|황본", "L": "석문"}.get(row["위치"][0])
        if kind:
            witnesses[row["주석"]].add(kind)
    out = [
        "# 주석 출전 대조", "",
        f"주석 {len(notes)}개에 대응하는 문헌 위치를 모았다. 주석마다 한 곳 이상, 모두 "
        f"{sum(map(len, anchors.values())):,}개 구절을 대조해 마지막 열에 실었다. "
        "주석 번호를 누르면 원고가, 한문을 누르면 그 대목이 있는 자료가 열린다.", "",
        "‘문헌’은 그 장의 참고 범위다. 주소에는 하안의 『논어집해』와 형병의 소가 함께 들어 있다. "
        "여러 장을 한데 풀이한 곳은 범위를 공유한다. 집주는 주희의 설명과 재인용을 함께 담고 있다. "
        "교감기는 장 표제를 중심으로 잡은 범위이므로 인접 항목이 섞일 수 있다.", "",
        "‘검색 표지’는 주석에서 언급한 인명·서명 일부와 주해가 있는 행을 기계로 찾은 결과다. 같은 표지가 여러 곳에 나오면 첫 위치를 가리킨다. "
        "‘대조 구절’은 따로 골라 원자료에서 확인한 글자다. "
        "황간과 석문의 숫자는 사고전서 위키문헌 판면 번호이며, 여러 행에 걸친 구절은 첫 행을 연결했다. "
        "판면에서 확인한 범위는 [영인 대조](영인대조.md)와 [판면 색인](판면색인.md)에 적었다. "
        "같은 글자를 찾은 사실만으로 풀이 전체나 재인용한 책의 원판이 검증되지는 않는다.", "",
    ]
    for row in rows:
        k = row["장"]
        book, chapter = k.split(".")
        if chapter == "1":
            out.extend(["", f"## 제{book}편", "", "| 번호 | 주석 | 문헌 | 검색 표지 | 대조 구절 |",
                        "|---|---|---|---|---|"])
        path, start, end = manuscripts[k]
        refs = " · ".join(first_link(row, spans[k], t) for t in TYPES if spans[k][t])
        for i in range(start, end):
            match = re.match(r"^\[\^([^]]+)\]: ", lines(path)[i - 1])
            if not match:
                continue
            num = match[1]
            note = notes[num]
            title = note.split("**:")[0].strip("*").replace("|", "\\|")
            tags = markers(note, spans[k], witnesses[num])
            quotes = "<br>".join(anchors.get(num, []))
            require(tags or quotes, f"{num} 출전 단서 없음")
            out.append(f"| {link(num, path, i)} | {title} | {refs} | {tags} | {quotes} |")
    require(sum(s.startswith("| [") for s in out) == len(notes), "주석 행 수")
    return out


def image_url(key):
    if key.startswith("H"):
        folder, volume = "a/aa", "0195"
    else:
        folder, volume = "0/00", "0182"
    file = quote(f"文淵閣四庫全書_{volume}冊.djvu")
    return (f"https://thumb.wikimedia.org/wikipedia/commons/thumb/{folder}/{file}/"
            f"page{key[1:]}-1280px-{file}.jpg")


def plate_index():
    url = "https://upload.wikimedia.org/wikipedia/commons/3/30/" + quote(
        "CNTS-00047976696_29_宋本十三經注疏_-_附校勘記.pdf")
    samples = table("영인")
    pages = defaultdict(list)
    for r in samples:
        page, printed = int(r["영인쪽"]), r["판면"]
        n, phrase = int(r["녹취쪽"]), r["대조어"]
        path = PAGES[n]
        parts = list(map(han, lines(path)))
        offset = "".join(parts).find(phrase)
        require(printed and phrase and offset >= 0, f"영인 {page}쪽, 녹취 {n}쪽의 {phrase} 확인")
        for line, part in enumerate(parts, 1):
            offset -= len(part)
            if offset < 0:
                break
        label = link(f"{n}쪽 {phrase}", path, line)
        require((printed, label) not in pages[page], f"영인 {page}쪽 중복")
        pages[page].append((printed, label))
    expected = (set(range(9, 116)) - {40, 80}) | set(range(121, 192))
    require(pages.keys() == expected, "완원본 판면 범위 확인")
    out = [
        "# 영인과 녹취 찾아보기", "",
        "## 완원본 『논어주소』와 교감기", "",
        f"[영인 대조 기록](영인대조.md)과 함께 볼 수 있도록 PDF {len(pages)}쪽에서 "
        f"[{len(samples)}개 구절](../source/영인.tsv)을 골라 녹취와 맞췄다. "
        "9~115쪽에서는 경문과 주석이 있는 105쪽을 훑고, 121~191쪽의 교감기에서는 주로 위쪽의 장 제목을 확인했다. "
        "40·80쪽은 대조할 본문이 없어 뺐다. 두 열은 위에서부터 한 쌍씩 읽는다.", "",
        "PDF 쪽과 녹취 파일 번호가 다를 때는 각각의 위치를 적었다. 판면의 글자는 통용 자형으로 옮겼다. "
        "검사 프로그램은 녹취 열의 구절과 위치를 다시 확인한다. 판면의 모든 획을 대조한 결과는 아니다.", "",
        "| PDF | 판면에서 읽은 구절 | 녹취 파일과 구절 |", "|---|---|---|",
    ]
    for page in sorted(pages):
        left, right = ("<br>".join(col) for col in zip(*pages[page]))
        out.append(f"| [{page}][p{page}] | {left} | {right} |")
    out.append("")
    out.extend(f"[p{p}]: {url}#page={p}" for p in sorted(pages))

    refs = defaultdict(list)
    for r in table("인용"):
        key = r["위치"]
        if key[0] in "HL":
            refs[key].append(r["주석"] + " " + r["대조어"])
    out.extend([
        "", "## 문연각 사고전서본", "",
        "H는 황간 『논어집해의소』(제195책), L은 육덕명 『경전석문』(제182책)이다. "
        f"[주석 대조표](주석대조.md)에서 이 두 책을 직접 연결한 {sum(map(len, refs.values()))}건을 "
        f"판면 {len(refs)}개에 모았다. 왼쪽은 위키미디어 공용의 영인, 오른쪽은 해당 단을 찾는 데 쓴 녹취 구절이다. "
        "작은 글씨가 뭉개지거나 행이 갈린 곳도 있다. 판독한 이문은 [영인 대조 기록](영인대조.md)에 따로 적었다.", "",
        "| 판면 | 주석 번호와 녹취 구절 |", "|---|---|",
    ])
    for key in sorted(refs):
        out.append(f"| [{key}]({image_url(key)}) | {'<br>'.join(refs[key])} |")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    chapters, manuscripts, notes = {}, {}, {}
    rows = table("교감")
    common = dict(noneo())
    for path in sorted((ROOT / "text").glob("[0-9]*.md")):
        book = parse(path)
        starts = [i for i, s in enumerate(lines(path), 1) if s.startswith("## ")]
        ends = starts[1:] + [len(lines(path)) + 1]
        for c, a, b in zip(book["chs"], starts, ends, strict=True):
            k = c["num"]
            chapters[k] = c
            manuscripts[k] = path, a, b
            notes.update(c["notes"])
            witness = common[book["zh"] + k.split(".")[1]]
            require(han(witness) == rows[len(chapters) - 1]["통행"], k + " 통행본 변경")
    require(list(chapters) == [r["장"] for r in rows], "장 순서 또는 누락")
    spans = {row["장"]: {t: span(row, t) for t in TYPES} for row in rows}
    reports = {"원문대조": collation(rows, chapters, spans),
               "주석대조": note_index(rows, notes, spans, manuscripts),
               "판면색인": plate_index()}
    for name, content in reports.items():
        path = ROOT / "검증" / (name + ".md")
        data = "\n".join(content) + "\n"
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_text(data, encoding="utf-8", newline="\n")
        else:
            require(path.read_text("utf-8") == data, f"{name} 변경. 검토 후 --write로 갱신")
    print(f"{len(chapters)}장 · 주석 {len(notes)}개 · 대조 구절 {len(table('인용'))}건")


if __name__ == "__main__":
    main()
