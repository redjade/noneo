# 논어 번역

**[읽으러 가기 → redjade.github.io/noneo](https://redjade.github.io/noneo/)**

『논어』 20편 501장을 원문과 독음, 글자 풀이, 우리말 번역으로 읽는다. 해설의 장 번호를 누르면 다른 자리에서 오간 말을 이어 읽을 수 있다. 이름이 헷갈릴 때는 번역 아래 **이름 짚어 보기**를 펼치거나 차례의 **이름으로 찾기**를 이용한다.

> **개정 원고 · 2027-01-02**　20편에 걸쳐 221장의 해설을 고쳤다. 그중 26장은 대사와 주석으로 충분해 해설을 두지 않았다. 19장의 우리말 번역을 손보고, 인물의 이름과 호칭을 찾는 표와 핵심어 11편을 정리했다.
>
> 초고와 개정에 AI를 사용했다. [원문 대조표](./검증/원문대조.md)에서 판본별 차이와 채택 근거를, [주석 대조표](./검증/주석대조.md)에서 주석 803개의 자료 위치를 볼 수 있다. 주석마다 한 곳 이상, 모두 1,249개 구절을 녹취와 대조했다. [판면 색인](./검증/판면색인.md)에서 완원본 176쪽과 사고전서본 121개 판면을 찾아볼 수 있다. [영인 대조](./검증/영인대조.md)와 [개정 기록](./개정기록.md)에 판독 범위와 번역을 고른 근거를 적었다.

- **내려받아 읽기**: `docs/index.html` 한 파일만 있으면 인터넷 없이도 열린다. 교육부 예서 원본과 웹용 해서도 파일 안에 들어 있다.
- **한자 서체**: 해서, 예서, 명조를 화면에서 바꾼다.
- **번역문**: `text/` (Markdown. 웹은 여기서 만들어진다). [인물 안내](./text/인물.md)와 [핵심어 해설편](./text/핵심어.md)도 함께 실린다.
- **고칠 때**: 1편과 인물 안내, 핵심어는 `text/`를 바로 고친다. 2~20편은 `draft/NN.txt`를 고치고 `compose.py`를 돌린다(`text/`를 직접 고치면 다음에 덮어써진다). 그다음 `build.py`를 돌리고 push하면 사이트에 반영된다.
- **번역 방향과 규칙**: [번역원칙.md](./번역원칙.md)

## 작업 방법

```
uv run --no-project scripts/compose.py 9              # draft/09.txt + 원문 + 독음 → text/09_子罕.md
uv run --no-project scripts/build.py                  # 검사 후 웹 파일 생성
uv run --no-project --with fonttools --with brotli scripts/check_fonts.py  # 서체마다 빈칸으로 보이는 글자가 없는지 검사
uv run --no-project scripts/audit.py                  # 501장과 인용 위치, 대조표와 판면 색인을 검사
uv run --no-project scripts/collate.py                # 원문을 완원본·주희 집주와 구절 단위로 대조
uv run --no-project scripts/concordance.py 時 朋友     # 논어·좌전·시경 용례 검색
```

`build.py`는 장 번호, 한자 수와 독음 수, 첫머리 호칭, 주석 짝, 인물 안내의 장 번호, 해설과 핵심어의 장 번호 및 번호 바로 앞 큰따옴표 인용을 검사하고, 저본·통행본과 다른 글자를 알려 준다. 완원본과 다르다는 알림 가운데 상당수는 녹취 오자와 쪽 경계 때문이다. 통행본과 저본의 차이는 `compose.py`의 `FIX`와 장별 처리에서 반영한다.

`audit.py`는 [교감표](./source/교감.tsv)의 각 장을 녹취에서 다시 찾는다. 주석과 본문의 경계가 어긋난 행은 [구획표](./source/구획.tsv)에 따로 적었다. 띄어 쓴 경문 조각을 그 순서대로 이어 읽고, `-`인 행은 제외한다. 교감표의 ‘통행’은 비교할 때 섞여 들어온 편집 문구까지 보존한 값이다. 판본을 바꾸거나 인용을 고치면 [판정](./source/판정.tsv), [인용](./source/인용.tsv), [영인](./source/영인.tsv)에서 해당 줄을 확인하고 `uv run --no-project scripts/audit.py --write`로 대조표를 다시 만든다.

독음은 `source/readings.json`([suminb/hanja](https://github.com/suminb/hanja)의 한자 음 표에서 추림, WTFPL)을 바탕으로 `compose.py`에서 문맥에 맞게 바로잡았다.

## 원문 자료 (`source/raw/`)

| 폴더 | 내용 |
|---|---|
| `ruanyuan`, `ruanyuan_pages` | 완원 교각 『논어주소』와 교감기 (저본. 기계 입력본이라 오자가 있음) |
| `tongxing` | 통행본 20편 501장 (「지도」편 단편은 별도) |
| `jijie_yishu` | 황간 『논어집해의소』 (권별 문서의 틀) |
| `yishu_pages` | 황간 『논어집해의소』 10권, 문연각 사고전서 0195책 344–528쪽 |
| `shiwen_pages` | 육덕명 『경전석문』 권24 「논어음의」, 같은 판 0182책 810–823쪽 |
| `jizhu` | 주희 『논어집주』 |
| `zuozhuan`, `shijing` | 용례 대조용 『좌전』, 『시경』 |

모두 [중문 위키문헌](https://zh.wikisource.org/)에서 받았다. [문서별 판 번호와 주소](./source/raw/manifest.json)로 원자료와 기여 이력을 찾을 수 있다. 사고전서본의 쪽은 위키문헌 판면 번호다. 인접 작품이 같은 면에 걸친 경우도 있다. 대조에 쓴 완원본 PDF와 사고전서본 영인은 링크로 제공한다.

## 라이선스

| 대상 | 조건 |
|---|---|
| 번역, 해설, 원문 자료 (`text/`, `draft/`, `source/raw/`, `source/*.tsv`, `검증/`, `개정기록.md`, `번역원칙.md`, `docs/index.html`의 글) | [CC BY-SA 4.0](./LICENSE). 출처를 밝히면 상업적 이용과 수정이 가능하고, 고쳐서 나눌 때는 같은 조건으로 나눈다 |
| 프로그램 (`scripts/`) | [MIT](./LICENSE-CODE) |
| 한자 글꼴 (`assets/fonts/`, `docs/fonts/`, `docs/index.html`에 내장된 글꼴) | 위 두 라이선스에 들어가지 않는다. 글꼴마다 조건이 다르다: [assets/fonts/README.md](./assets/fonts/README.md) |
| 한자 음 표 (`source/readings.json`) | [WTFPL v2](https://github.com/suminb/hanja/blob/develop/LICENSE.txt), © Sumin Byeon |

『논어』와 옛 주석의 원저작은 보호 기간이 지났다. 위키문헌 기여자의 입력·표점 등 저작권이 있는 부분은 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ko)을 따른다. 이 책은 녹취에서 경문과 주석을 나누고 글자와 구두점 일부를 고쳤다. 위키문헌의 [이용 약관 제7조](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)에 따라 사용한 문서의 판과 기여 이력을 확인할 수 있는 링크를 남겼다. 원문 자료의 줄 끝 공백과 줄바꿈은 저장 과정에서 달라질 수 있다.

다시 나눌 때는 해당 부분의 출처와 라이선스 링크, 변경 내역을 함께 남긴다. 위키문헌 자료가 들어간 경우 해당 판의 링크도 유지한다. 웹 파일을 그대로 나누면 하단의 출처 목록과 글꼴별 안내가 함께 전달된다.

> 『논어』 번역·해설 © redjade · https://github.com/redjade/noneo · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ko) · 원문 입력과 표점은 중문 위키문헌 기여자. [사용한 판 목록](./source/raw/manifest.json)
