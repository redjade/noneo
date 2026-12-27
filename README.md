# 논어 번역

**[읽으러 가기 → redjade.github.io/noneo](https://redjade.github.io/noneo/)**

『논어』 20편 501장을 한자 원문, 독음, 글자 풀이, 우리말 번역, 짧은 배경 해설과 함께 읽는다. 어른과 아이가 함께 읽을 수 있게 쉬운 말로 옮겼고, 책 뒤에는 인·예·군자 같은 핵심어 해설편이 있다.

> **상태**: 번역·해설과 핵심어 해설편 초고 완성 (2026-12-27). 읽으면서 고치는 중.
>
> **알아 둘 점**: 번역과 해설은 AI(Claude)로 썼다. 원문 글자와 독음, 인용문은 프로그램으로 대조했지만, 해설의 역사 이야기와 후대 학자의 풀이는 출전을 하나하나 확인하지 않았다. 인용하기 전에 확인이 필요하다.

- **내려받아 읽기**: `docs/index.html` 한 파일만 있으면 인터넷 없이도 열린다. 교육부 예서체까지 쓰려면 `docs/` 폴더를 통째로 받는다.
- **한자 서체**: 해서, 예서, 명조를 화면에서 바꾼다.
- **번역문**: `text/` (Markdown. 웹은 여기서 만들어진다). 핵심어 해설편은 `text/핵심어.md`
- **고칠 때**: 1편과 핵심어는 `text/`를 바로 고친다. 2~20편은 `draft/NN.txt`를 고치고 `compose.py`를 돌린다(`text/`를 직접 고치면 다음에 덮어써진다). 그다음 `build.py`를 돌리고 push하면 사이트에 반영된다.
- **번역 방향과 규칙**: [번역원칙.md](./번역원칙.md)

## 작업 방법

```
uv run --no-project scripts/compose.py 9              # draft/09.txt + 원문 + 독음 → text/09_子罕.md
uv run --no-project scripts/build.py                  # 검사 후 웹 파일 생성
uv run --no-project --with fonttools --with brotli scripts/check_fonts.py  # 서체마다 빈칸으로 보이는 글자가 없는지 검사
uv run --no-project scripts/collate.py                # 원문을 완원본·주희 집주와 구절 단위로 대조
uv run --no-project scripts/concordance.py 時 朋友     # 논어·좌전·시경 용례 검색
```

`build.py`는 장 번호, 한자 수와 독음 수, 주석 짝, 핵심어 해설편의 인용문이 번역문과 맞지 않으면 멈추고, 저본·통행본과 다른 글자를 알려 준다. 완원본과 다르다는 알림 가운데 상당수는 녹취 오자와 쪽 경계 때문이다. 통행본의 잘못된 글자는 `compose.py`의 `FIX`에서 고친다.

독음은 `source/readings.json`([suminb/hanja](https://github.com/suminb/hanja)의 한자 음 표에서 추림, WTFPL)을 바탕으로 `compose.py`에서 문맥에 맞게 바로잡았다.

## 원문 자료 (`source/raw/`)

| 폴더 | 내용 |
|---|---|
| `ruanyuan`, `ruanyuan_pages` | 완원 교각 『논어주소』와 교감기 (저본. 기계 입력본이라 오자가 있음) |
| `tongxing` | 통행본 20편 501장 (「지도」편 단편은 별도) |
| `jijie_yishu` | 황간 『논어집해의소』 (위키문헌이 본문을 쪽별 문서로 나누어 두어, 받은 파일에는 틀만 있다. 대조에 쓰지 못함) |
| `jizhu` | 주희 『논어집주』 |
| `zuozhuan`, `shijing` | 용례 대조용 『좌전』, 『시경』 |

모두 중문 위키문헌에서 받았고, 문서별 판 번호와 주소는 `source/raw/manifest.json`에 있다.

## 라이선스

| 대상 | 조건 |
|---|---|
| 번역, 해설, 원문 자료 (`text/`, `draft/`, `source/raw/`, `번역원칙.md`, `docs/index.html`의 글) | [CC BY-SA 4.0](./LICENSE). 출처를 밝히면 상업적 이용과 수정이 가능하고, 고쳐서 나눌 때는 같은 조건으로 나눈다 |
| 프로그램 (`scripts/`) | [MIT](./LICENSE-CODE) |
| 한자 글꼴 (`assets/fonts/`, `docs/fonts/`, `docs/index.html`에 내장된 글꼴) | 위 두 라이선스에 들어가지 않는다. 글꼴마다 조건이 다르다: [assets/fonts/README.md](./assets/fonts/README.md) |
| 한자 음 표 (`source/readings.json`) | WTFPL, © Sumin Byeon |

『논어』 원저작은 저작권이 끝났다. 원문의 입력과 표점은 [중문 위키문헌](https://zh.wikisource.org/) 기여자들의 것으로 CC BY-SA 4.0을 따르며, 이 책에서 글자와 문장부호 일부를 고쳤다(`scripts/compose.py`의 `FIX`).

출처 표시 예: `논어 번역, redjade, https://github.com/redjade/noneo, CC BY-SA 4.0`
