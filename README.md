# 집에서 고르는 향수

집에 있는 섬유유연제, 샴푸, 차 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 웹 서비스입니다. 거꾸로 향수를 고르면 집에 있는 무엇과 닮았는지 알려 줍니다.

- 쓰는 사람: 향수를 사고 싶은데 '우디'나 '머스크'가 어떤 냄새인지 몰라 온라인에서 고르지 못하는 사람
- 쓰는 순간: 집에서 빨래나 차 향이 좋다고 느낀 때
- 결과: 닮은 향수 하나, 닮은 이유, 쿠팡에서 찾아보기

출처: [GenRank.com](https://www.genrank.com/ko-kr)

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

`tests/shot.py`는 휴대폰 두 크기와 PC에서 제품과 향수를 모두 눌러 봅니다(playwright 필요).

## 쓴 도구

사진은 FLUX.2 klein으로 만들었고 실제 제품 사진이 아닙니다. 코드, 화면, 문장은 Claude가 만들었고, 처음 구상과 시안 검토에는 Meta AI와 피클이 참여했습니다. 글꼴은 Noto Serif KR과 Noto Sans KR(OFL)입니다.
