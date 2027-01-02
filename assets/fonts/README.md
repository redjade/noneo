# 글꼴 출처와 사용 조건

글꼴에는 아래 조건이 각각 적용된다. 번역문의 CC BY-SA 4.0과 프로그램의 MIT 라이선스는 글꼴에 적용되지 않는다.

## 해서

數位發展部，CNS11643中文標準交換碼全字庫網站 https://www.cns11643.gov.tw

[全字庫正楷體 TW-Kai 98.1 이용 안내](https://www.cns11643.gov.tw/pageView.jsp?ID=59)에 따라 政府資料開放授權條款 第1版으로 이용한다. 출처를 밝히고 웹 화면에 필요한 글자를 추려 [haeseo.woff2](./haeseo.woff2)로 변환했다. 원본을 받은 뒤 다음 명령으로 다시 만들 수 있다.

```
uv run --no-project --with fonttools --with brotli scripts/make_fonts.py haeseo source/fonts/twkai/TW-Kai-98_1.ttf
```

## 예서

中華民國教育部 · [教育部隸書 3.00 이용 안내](https://language.moe.gov.tw/001/Upload/Files/site_content/M0001/eduli.pdf) · [CC BY-ND 3.0 TW](https://creativecommons.org/licenses/by-nd/3.0/tw/)

[원본 TTF](../../docs/fonts/MoeLI-3.0.ttf)의 글자를 추리거나 글꼴을 수정하지 않는다. 파일 이름만 바꾸어 담았다. 빌드 때 원본의 SHA-256을 대조하고 그대로 HTML에 넣는다. 화면의 대체 자형 표시는 글꼴 파일을 바꾸지 않는다.

`f0ba5eda31727ad89cc0b1f6b9a7dfda02f061fa101c18548b6f8ea0145c108b`

## 웹 파일

두 글꼴은 `docs/index.html`에 내장된다. 내려받은 한 파일에도 글꼴별 출처와 이용 조건을 표시한다. 이번 판에서는 [青柳隷書しも](https://opentype.jp/aoyagireisho.htm)를 제외했다. 이 글꼴은 무료 재배포 때 설명서 두 개를 함께 제공해야 하고 유료 재배포도 제한된다. 이전 배포본을 다시 나눌 때는 해당 판의 글꼴 조건을 별도로 확인해야 한다.

`scripts/check_fonts.py`로 검사한 경문은 1,355종 15,918자다. 예서 모드에서 교육부 예서로 1,246종 15,760자를 표시하고 나머지 109종 158자는 해서로 표시한다. 주석에서 이문으로 소개한 𢍉(14.9)와 𡦗(17.20)는 기기에 설치된 글꼴에 따라 보이지 않을 수 있다.
