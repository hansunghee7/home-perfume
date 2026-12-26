# 집에서 고르는 향수

집에 있는 섬유유연제, 샴푸, 차 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 웹 서비스입니다. 거꾸로 향수를 고르면 집에 있는 무엇과 닮았는지 알려 줍니다.

- 쓰는 사람: 향수를 사고 싶은데 '우디'나 '머스크'가 어떤 냄새인지 몰라 온라인에서 고르지 못하는 사람
- 쓰는 순간: 집에서 빨래나 차 향이 좋다고 느낀 때
- 결과: 닮은 향수 하나, 닮은 이유, 쿠팡에서 찾아보기

- 써 보기: https://simplifier.co.kr/home-perfume/
- 시연 영상: https://www.youtube.com/watch?v=DtIHoLhTYTI

출처: [GenRank.com](https://www.genrank.com/ko-kr)

![휴대폰 화면: 고르기, 향수에서 거꾸로 찾기, 인터넷이 끊겼을 때, 사진을 못 불러왔을 때](docs/phone.jpg)

![PC 첫 화면](docs/pc.jpg)

## 데이터에서 찾은 사실

GenRank는 향수와 집 제품을 서로 다른 질문으로 묻습니다. 질문 하나만 보면 나오지 않고, 두 쪽 답변을 향으로 이어야 나오는 숫자입니다. 2026년 12월 20일 주 자료이고, `scripts/match.py`의 `facts()`가 새 주마다 다시 셉니다.

- **향이 설명된 향수 33개 중 32개는 집 제품 11개 가운데 하나와 향이 겹칩니다.** 남은 하나는 조 말론 런던 우드 세이지 앤 씨 솔트로, 바다와 세이지 향입니다([근거 질문](https://www.genrank.com/ko-kr/q/beauty-fragrance-best-seasonal-fragrance))
- **AI는 향수를 비누와 빨래로 설명합니다.** 비누향을 물은 질문을 빼도 향수를 물은 답변 42개 중 16개에 비누, 빨래, 이불 같은 말이 나옵니다([근거 질문](https://www.genrank.com/ko-kr/q/perfumes-someone-buying-first-fragrance-ko))
- **가장 자주 나온 향수 블랑쉬의 비누향은 샴푸 설명에도 있습니다.** 블랑쉬는 답변 48개 중 9개에 나왔습니다([향수 질문](https://www.genrank.com/ko-kr/q/beauty-fragrance-best-scent-family), [샴푸 질문](https://www.genrank.com/ko-kr/q/beauty-haircare-best-general))

첫 화면 아래 '향수 답변과 집 제품 답변을 겹쳐 보니 보였어요'에서 답변 원문과 함께 볼 수 있습니다.

![찾은 사실 화면](docs/found.jpg)

## 쓴 GenRank.com API 경로

모두 `https://www.genrank.com/api/v2` 아래이고 `language=ko`로 부릅니다.

- `GET /runs`: 측정이 끝난 가장 새 주를 확인합니다
- `GET /questions/results?slugs=...`: 제품 질문 6개와 향수 질문 8개의 AI 답변을 읽습니다(질문 목록은 `scripts/fetch.py`)

## 짝을 찾는 방법

1. 답변에서 제품과 향수를 설명한 문장을 찾습니다. 문장은 고치지 않고 그대로 씁니다
2. 문장에 적힌 향 낱말을 뽑습니다. 홍차와 녹차는 이름이 곧 향입니다
3. 두 문장에 함께 적힌 향이 드물수록 높은 점수를 주고, 가장 높은 향수 하나를 고릅니다

어떤 제품과 향수를 찾을지는 `scripts/catalog.py`에 적혀 있고, 향 설명과 짝은 답변에서만 나옵니다. AI가 말한 내용이라 실제 향과 다를 수 있습니다.

향이 얼마나 드문지는 향 설명이 있는 향수 전체에서 세어 함께 보여 줍니다. 새 주가 되면 지난주에 없던 향수에 '새로 들어옴'을 붙입니다.

`.github/workflows/weekly.yml`이 화요일부터 목요일까지 하루 한 번 새 주가 나왔는지 확인하고, 나왔을 때만 자료와 화면을 바꿉니다.

## GenRank로 가는 링크와 측정 주

답변 문장, 향수 카드, 찾은 사실마다 그 답변이 나온 GenRank 질문 화면으로 가는 링크가 있습니다. 첫 화면 끝에는 이번 주에 읽은 질문 14개를 모두 링크로 적었습니다. 모든 화면에 출처와 측정 주가 있습니다.

## 뜻대로 안 될 때

| 상황 | 화면에 보이는 것 | 코드 |
|---|---|---|
| 새 답변을 못 받아 자료가 오래됨 | 몇 월 며칠 주 자료인지 맨 위에 알림 | `site/app.js` |
| GenRank 응답 오류, 새 짝이 6개 미만 | 지난주 자료로 화면을 만들고 새 답변을 못 받았다고 맨 위에 알림 | `scripts/fetch.py` `run()` |
| 이번 주 답변에 향 설명이 없는 제품 | 쉬는 제품으로 이름을 알림 | `scripts/build.py` `rest()` |
| 이어진 다른 향수가 없음 | 하나뿐이라고 알리고 전체 향수로 안내 | `scripts/build.py` `also()` |
| 인터넷이 끊김 | 맨 위에 알리고 화면을 떠나지 않음 | `site/app.js` |
| 화면이 1초 넘게 안 열림 | 여는 중이라고 알림 | `site/app.js` |
| 사진을 못 불러옴 | 그 자리에 이유를 적음 | `site/app.js` |
| 없는 주소 | 이유와 다시 고르기 버튼 | `404.html` |

GenRank가 429나 503을 보내면 `Retry-After`만큼 기다렸다가 세 번까지 다시 부릅니다.

## 디자인

스타일은 `site/style.css` 한 파일에 있습니다.

- 흰 바탕에 검은 글자. 색은 사진 속 재료에서만 나옵니다
- 제목은 Noto Serif KR, 본문은 Noto Sans KR. 화면에 쓰인 글자만 담아 가볍게 만듭니다
- 화면마다 버튼은 하나이고, 스크롤하기 전에 보입니다
- 휴대폰은 사진 두 칸과 아래에 붙은 버튼, 900px부터는 왼쪽 큰 사진과 오른쪽 목록으로 바뀝니다
- 390×844, 360×640, 1280×800에서 버튼 위치와 가로 넘침을 시험합니다

## 쿠팡 링크

'쿠팡에서 찾아보기'는 쿠팡 파트너스 링크입니다. 주소는 `data/shop.json`에 있고, 버튼 위에 수수료 안내를 함께 보여 줍니다. 새로 들어와 링크가 아직 없는 향수는 일반 검색 주소로 이어집니다. 짝을 고르는 점수에는 수수료가 들어가지 않습니다.

## 실행 방법

Python 3.10 이상이면 되고 따로 설치할 것은 없습니다.

```
GENRANK_API_KEY=내_키 python scripts/fetch.py
python scripts/build.py
python -m http.server -d dist
```

키 없이도 저장된 `data/pairs.json`으로 두 번째 줄부터 실행할 수 있습니다. 키는 자료를 읽을 때만 쓰고 화면과 저장소에는 넣지 않습니다.

## 시험

```
python -m unittest discover tests
```

`tests/shot.py`는 휴대폰 두 크기와 PC에서 제품과 향수를 모두 눌러 보고, 인터넷 끊김과 사진 실패 안내도 확인합니다(playwright 필요).

## 쓴 도구

사진은 FLUX.2 klein으로 만들었고 실제 제품 사진이 아닙니다. 코드, 화면, 문장은 Claude가 만들었고, 처음 구상과 시안 검토에는 Meta AI와 피클이 참여했습니다. 글꼴은 Noto Serif KR과 Noto Sans KR(OFL)입니다.
