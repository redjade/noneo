"""draft/NN.txt(번역·해설) + 저본 원문 + 자동 독음 → text/NN_편명.md

uv run --no-project scripts/compose.py 2 [3 ...]        원고 합치기
uv run --no-project scripts/compose.py --show 2 [시작 끝]  원문 보기

원고 형식:  @장번호 / g 글자 뜻 · 글자 뜻 / t 번역(줄마다 한 단락, [1]은 주석 자리) / n 주석(순서대로) / c 해설
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from concordance import noneo
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOKS = "學而학이 爲政위정 八佾팔일 里仁이인 公冶長공야장 雍也옹야 述而술이 泰伯태백 子罕자한 鄉黨향당 先進선진 顏淵안연 子路자로 憲問헌문 衞靈公위령공 季氏계씨 陽貨양화 微子미자 子張자장 堯曰요왈".split()
BOOKS = [(b[:len(b)//2], b[len(b)//2:]) for b in BOOKS]

# 통행본 입력 오류와 저본(완원본)과의 실제 차이를 바로잡는다.
FIX = {
    ("里仁", 14): [("未爲可知", "求爲可知")],
    ("述而", 17): [("藝禮", "執禮")],
    ("述而", 6): [("狎於德", "據於德"), ("『", "「"), ("』", "」")],
    ("述而", 34): [("神祇。』", "神祇。』」")],
    ("述而", 35): [("甯固", "寧固")],
    ("泰伯", 20): [("事殷、周", "事殷。周")],
    ("鄉黨", 18): [("疑斯擧", "色斯擧")],
    ("顏淵", 5): [("富貴在天』君子", "富貴在天。』君子")],
    ("子路", 22): [("不可以作巫醫』。「善夫！『不恆其德，或承之羞』」", "不可以作巫醫。』善夫！」「不恆其德，或承之羞。」")],
    ("憲問", 36): [("以德報怨，以德報德", "以直報怨，以德報德")],
    ("陽貨", 11): [("樂云樂云！鐘鼓", "樂云樂云，鐘鼓")],
    ("堯曰", 2): [("出納之吝，謂之貪", "出納之吝，謂之有司")],
    ("里仁", 3): [("惟仁者", "唯仁者")],
    ("里仁", 18): [("又敬而不違", "又敬不違")],
    ("述而", 10): [("惟我與爾", "唯我與爾")],
    ("子罕", 8): [("我扣其", "我叩其")],
    ("憲問", 42): [("斯己而已矣", "斯已而已矣")],
    ("陽貨", 3): [("不移也", "不移")],
    ("子路", 18): [("德躬", "直躬")],
    ("季氏", 2): [("十世希不失；", "十世希不失矣；")],
    ("季氏", 12): [("（『誠不以富，亦祇以異。』）", "")],
    ("顏淵", 15): [("博學以文", "博學於文"), ("君子博學以文", "博學於文"), ("君子博學於文", "博學於文")],
    ("微子", 8): [("廢中權。」我則", "廢中權。我則"), ("行中虞", "行中慮")],
}
GLYPH = str.maketrans("吿眾尙间颠敎鄕旣絶衛隣", "告衆尚間顛教鄉既絕衞鄰")

CHAR = dict(re.findall(r"(\S)([가-힣])", """
據거 彫조 叩고 亟기 亢강 仰앙 任임 伐벌 伯백 似사 佞녕 佾일 侃간 侗통 便편 俎조 俟사 倦권 倩천 偃언 偲시 僎선 儺나 儼엄 兕시 兢긍 冢총 冉염 冶야 切절 則즉
匏포 匿닉 卓탁 參참 咎구 哂신 喟위 喻유 嗅후 嗚오 圃포 坫점 塞색 墜추 壞괴 奚해 奡오 夭요 女여 宿숙 寑침 屢루 崔최 幾기 廄구 廋수 弈혁 弋익 弔조 徼요 忮기 怍작
恂순 悱비 悾공 惰타 愆건 愬소 慍온 慝특 慟통 憮무 戚척 戮륙 戾려 扣고 抑억 拖타 揖읍 揭게 摯지 撤철 播파 撰찬 擯빈 擾요 攘양 斐비 斗두 施시 易이 朽후 杇오 杞기 枉왕
柙합 栖서 栗률 桀걸 桓환 桴부 梲절 棖정 棘극 棣체 槨곽 樂락 櫝독 殆태 殷은 沂기 沛패 沮저 洒쇄 洫혁 涅날 淺천 湯탕 溝구 溺닉 滔도 滕등 濫람 瀆독 煥환 燧수 牖유 牡모
狎압 狐호 狷견 瑚호 瑟슬 璉련 甯녕 畏외 疏소 疚구 皙석 皦교 盍합 盪탕 眾중 衆중 瞻첨 瞽고 矜긍 硜갱 磬경 磷린 祇기 禘체 禦어 稷직 窒질 窬유 竈조 筲소 箕기 簣궤 籩변
紂주 紅홍 紺감 絏설 絞교 絢현 絺치 綌격 綏수 綽작 緅추 緇치 縕온 縲루 繚료 繪회 繹역 羹갱 羿예 翔상 翕흡 耦우 耰우 肱굉 肸힐 脛경 臧장 臾유 荊형 莒거 莞완 葸시 蒞리
蓧조 蕢궤 蕩탕 薑강 薨훙 藻조 蘧거 衽임 袂몌 袍포 袗진 裨비 褻설 襁강 襜첨 覿적 觚고 訐알 訒인 訕산 訥눌 誄뢰 誨회 說설 誾은 諂첨 諒량 諫간 諶심 諸저 諾낙 謗방 譎휼
譖참 識식 貉학 貊맥 賈가 賚뢰 踖적 踧축 踰유 蹜축 躁조 躩곽 車거 軏월 輅로 輗예 輟철 輿여 辟피 适괄 逝서 郁욱 鄹추 醯혜 釜부 錯조 鏗갱 鐸탁 鑽찬 閒간 閔민 閾역 闕궐
闚규 阼조 陋루 隅우 雉치 雌자 雍옹 雎저 雕조 雩우 鞹곽 韞온 韶소 飪임 餒뇌 餲애 餼희 饉근 饋궤 饌찬 饐의 馮풍 駟사 騂성 騈병 騧와 騫건 魋퇴 鮀타 麑예 黜출 黻불 鼗도
齊제 龜귀 丘구 乞걸 予여 啟계 啓계 內내 卽즉 見견 食식 惡악 射사 暴폭 殺살 植치 衞위 躬궁 甫보 直직 執집 慮려 求구 矣의 於어 告고 尚상 間간 顛전 匡광
廉렴 恥치 帛백 寮료 徹철 契설 咏영 詠영 雖수 遂수 羔고 蓋개 沽고 塗도 墻장 牆장 糞분 躍약 彫조 冰빙 孺유 悲비 晝주 寢침 拱공 柴시 校교 稼가 穆목 縱종 膾회
"""))
PHRASE = dict(re.findall(r"(\S+?)=([가-힣]+)", """
能信子說=능신자열 足恭=주공 無所不說=무소불열 公則說=공즉열 無說乎=무열호 說而不繹=열이불역 近者說=근자열 難說也=난열야 說之不以=열지불이 不說也=불열야 易說也=이열야 說之雖=열지수 道說也=도열야 子路不說=자로불열 非不說=비불열
禮樂=례악 師樂=사악 樂其可=악기가 樂正=악정 成於樂=성어악 樂則韶=악즉소 爲樂=위악 樂必崩=악필붕 聞樂=문악 樂云=악운 雅樂=아악 女樂=여악 如樂何=여악하
者三樂=자삼요 樂節=요절 樂道人=요도인 樂多賢=요다현 樂驕樂=요교락 樂佚遊=요일유 樂宴樂=요연락 樂水=요수 樂山=요산
惡夫=오부 皆惡之=개오지 者惡之=자오지 衆惡之=중오지 所惡=소오 惡乎=오호 惡不仁=오불인 能惡=능오 惡紫=오자 惡鄭=오정 惡利口=오리구 有惡=유오 惡稱=오칭 惡居下=오거하 惡勇=오용 惡果=오과 惡徼=오요 惡不孫=오불손 惡訐=오알 見惡=견오 惡之欲=오지욕
易之=역지 與易=여역 學易=학역
請見=청현 得見也=득현야 見之出=현지출 見於=현어 童子見=동자현 師冕見=사면현 見其二子=현기이자 道則見=도즉현 欲見孔子=욕현공자 退見子夏=퇴현자하 慍見=온현
疏食=소사 酒食=주사 簞食=단사 食不厭精=사불염정 食饐=사의 食氣=사기 黍而食之=서이사지
則亡=즉무 爲亡=위무 亡而爲=무이위 所亡=소무 獨亡=독무 今亡矣夫=금무의부 是之亡=시지무 諸夏之亡=제하지무 時其亡=시기무
齊衰=재최 齊必=재필 必齊如=필재여 愼齊=신재 攝齊=섭자
師也辟=사야벽 辟公=벽공 便辟=편벽 不復夢=불부몽 不復也=불부야 有復我=유부아
識其大=지기대 識其小=지기소 學而識=학이지 默而識=묵이지 見而識=견이지 君數=군삭 友數=우삭 射宿=석숙
謂之暴=위지포 暴慢=포만 暴虎=포호 馮河=빙하 堯則之=요칙지 施其親=이기친 必殺之=필쇄지 必畜之=필휵지 參也魯=삼야로 參乎=삼호 祇以異=지이이
葉公=섭공 告朔=곡삭 行行如=항항여 佛肸=필힐 莫春=모춘 便便=변변 大師=태사 大廟=태묘 大宰=태재 諸侯=제후 諸夏=제하 女畫=여획 皋陶=고요 諒陰=량암 中行=중행
"""))
DUEUM = str.maketrans(dict(zip("녕념녁뉵녀뇨뉴니랴려례료류리량력련렬렴령륙률륭린림립라래로뢰루르락란람랑략렵록론롱륜릉늠량료룡",
                               "영염역육여요유이야여예요유이양역연열염영육율융인임입나내노뇌누느낙난남낭약엽녹논농윤능늠양요용")))
HAN = r"[\u3400-\u9fff\U00020000-\U0003ffff]"

def base():
    out = {}
    for ref, t in noneo():
        z, n = re.match(r"(\D+)(\d+)$", ref).groups(); n = int(n)
        t = re.sub(r"-\{(?:[^{}]*zh-hant:)?([^;{}]*)[^{}]*\}-", r"\1", t)
        t = re.sub(r"\{\{另2\|(.*?)\|.*?\}\}", r"\1", t)
        if z == "爲政" and n == 21: t = re.sub(r"《書》云：.*?奚其", "《書》云：『孝乎惟孝，友于兄弟，施於有政。』是亦爲政，奚其", t, flags=re.S)
        for a, b in FIX.get((z, n), []): t = t.replace(a, b)
        t = re.sub(r"[（）]", "", t).translate(GLYPH)
        out[(z, n)] = t
    return out

def load_readings():
    f = ROOT / "source/readings.json"
    d = json.loads(f.read_text("utf-8")); d.update(CHAR); return d

def reading(t, rd=load_readings()):
    idx = [i for i, c in enumerate(t) if re.match(HAN, c)]
    s = "".join(t[i] for i in idx); r = [rd.get(c, "?") for c in s]
    for p, v in PHRASE.items():
        assert len(p) == len(v), p
        for m in re.finditer(p, s):
            for k in range(len(p)):
                if v[k] != rd.get(p[k]) and not (v[k] == "불"): r[m.start()+k] = v[k]
    out, prev = {}, -2
    for j, i in enumerate(idx):
        nxt = r[j+1] if j+1 < len(idx) and idx[j+1] == i+1 else None
        x = r[j]
        if s[j] == "不": x = "부" if nxt and (ord(nxt)-0xAC00)//588 in (3, 12) else "불"
        if i != prev+1: x = x.translate(DUEUM)
        out[i] = x; prev = i
    P = {"，": ", ", "。": ". ", "、": "·", "：": " ", "；": "; ", "？": "? ", "！": "! "}
    y = "".join(out.get(i, P.get(c, "")) for i, c in enumerate(t))
    return re.sub(r"\s+", " ", y).strip(), {s[j]: out[i] for j, i in reversed(list(enumerate(idx)))}

def compose(no, B):
    z, ko = BOOKS[no-1]; raw = (ROOT / f"draft/{no:02}.txt").read_text("utf-8")
    head, *chs = re.split(r"^@(?=\d)", raw, flags=re.M)
    md = [f"# {no}. {ko} {z}", head.strip()]
    for ch in chs:
        n, *ls = ch.strip().split("\n"); n = int(n); k = f"{no}.{n}"
        src = B[(z, n)]; rd, one = reading(src)
        t, notes, com, gl = [], [], "", ""
        for l in ls:
            if not l.strip(): continue
            tag, v = l[0], l[2:].strip()
            if tag == "g":
                gs = []
                for g in v.split(" · "):
                    c, m = g.strip().split(" ", 1); c = c.translate(GLYPH)
                    if c not in one: sys.exit(f"{k}: 글자 '{c}' 원문에 없음")
                    gs.append(f"{c} {one[c]}: {m}")
                gl = " · ".join(gs)
            elif tag == "t": t.append(re.sub(r"\[(\d)\]", rf"[^{k}-\1]", v))
            elif tag == "n": notes.append(f"[^{k}-{len(notes)+1}]: {v}")
            elif tag == "c": com = v
            else: sys.exit(f"{k}: 알 수 없는 줄 {l[:20]}")
        md += [f"## {k}", f"> {src}", f"*{rd}*", f"**글자** {gl}", *t] + (["\n".join(notes)] if notes else []) + [f"**해설** {com}"]
    p = ROOT / f"text/{no:02}_{z}.md"; p.write_text("\n\n".join(md) + "\n", "utf-8", newline="\n")
    print(p.name, len(chs), "장")

if __name__ == "__main__":
    B = base(); a = sys.argv[1:]
    if a[0] == "--show":
        z = BOOKS[int(a[1])-1][0]; lo, hi = (int(a[2]), int(a[3])) if len(a) > 2 else (1, 999)
        for (b, n), t in B.items():
            if b == z and lo <= n <= hi: print(n, t)
    elif a[0] == "--read":
        for no in map(int, a[1:]):
            for (b, n), t in B.items():
                if b == BOOKS[no-1][0]: print(f"{no}.{n}", reading(t)[0])
    else:
        for no in map(int, a): compose(no, B)
