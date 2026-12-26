"""GenRank 답변(raw/*.json)에서 향 설명 문장을 찾고, 겹치는 향이 가장 많은 향수를 잇는다. 결과는 data/pairs.json."""
import itertools, json, math, pathlib, re

from catalog import HOME, MORE, PERFUME, SCENTS

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLEAN = [(r"\(?\[[^\]]*\]\(https?[^)]*\)\)?|\(https?[^)]*\)|\[\d+(?:, ?\d+)*\]", ""), (r"\*\*|`|#+ ", ""), (r"\s+", " ")]
CITRUS = {"레몬", "유자", "베르가못"}
NOT_SCENT = re.compile("불호|가격|최저가|원이에요")


def clean(s):
    for a, b in CLEAN:
        s = re.sub(a, b, s)
    return s.strip(" -*•|>")


def scents(s):
    got = [k for k, r in SCENTS.items() if r.search(s)]
    if "시트러스" not in got and CITRUS & set(got):
        got.append("시트러스")  # 레몬·유자·베르가못은 시트러스에 속한다
    return got


def lines(files):
    for f in files:
        for y in json.loads(f.read_text(encoding="utf-8"))["results"]:
            names = {m["model_id"]: m["name"] for m in y["models"]}
            for x in y["responses"]:
                if x["status"] == "ok":
                    yield y["question"], y["week_start"], names.get(x["model_id"], x["model_id"]), x["response_text"].splitlines()


def candidates(pattern, files, others):
    """이름이 나온 줄의 문장들. 이름만 있는 줄이면 바로 아래 '특징' 줄까지 본다."""
    name = re.compile(pattern)
    for q, week, model, ls in lines(files):
        for i, l in enumerate(ls):
            m = name.search(l)
            if not m or sum(1 for o in others if o != pattern and re.search(o, l)) > 0:
                continue
            head = l[: m.start()]
            block = [l if re.search(r"향\**:\s*\**\s*$", head) else l[m.start():]]  # "파우더·비누향: 제품 이름" 꼴은 앞부분이 설명이다
            depth = len(l) - len(l.lstrip())
            if not scents(l[m.end():]):
                for n in ls[i + 1:i + 4]:
                    if n.strip() and len(n) - len(n.lstrip()) <= depth and not re.search("특징|향", n[:14]):
                        break
                    if re.match(r"\s*(#|\d+\.|\* \*\*추천 제품|\|)", n) or name.search(n) or any(re.search(o, n) for o in others):
                        break
                    block.append(n)
            for b in block:
                b = clean(b)
                b = re.sub(rf"^(?:{pattern})[^:]{{0,40}}: ?", "", b)
                cells = [c.strip() for c in b.split("|")] if "|" in b else re.split(r"(?<=[.!?다요])(?<!보다)(?:\.|!)? (?=[가-힣A-Z\"'])", b)
                for s in cells:
                    s = re.sub(r"^(특징|설명|추천 이유|추천 포인트|향의 특징) ?: ?", "", s.strip())
                    s = re.sub(r"\(향 노트[^)]*\)\.?$", "", s)  # 바로 앞 문장을 되풀이하는 괄호
                    if 6 <= len(s) <= 150 and not NOT_SCENT.search(s) and scents(s):
                        yield dict(text=s, scents=scents(s), model=model, slug=q["slug"], question=q["text"], week=week)


TEA = {"black-tea": "홍차", "green-tea": "녹차"}


def pick(cands, want):
    """미리 확인한 문장이 있으면 그것, 없으면 향이 가장 많이 적힌 문장."""
    best = [c for c in cands if re.search(want, c["text"])] or cands
    return max(best, key=lambda c: (len(c["scents"]), -len(c["text"])), default=None)


def score(home, perfume, idf):
    """드문 향이 겹칠수록 높다. 향수에만 있는 향은 조금 깎는다."""
    a, b = set(home), set(perfume)
    extra = b - a - (CITRUS if "시트러스" in a & b else set())
    return sum(idf[x] for x in a & b) - 0.15 * sum(idf[x] for x in extra)


def mentions(pattern, files):
    """그 이름이 나온 답변 수. 향수 카드의 순서를 정한다."""
    return sum(1 for *_, ls in lines(files) if re.search(pattern, "\n".join(ls)))


HOMELY = re.compile("비누|세탁|빨래|이불|침구|셔츠")


def facts(per, found, goods):
    """질문 하나로는 보이지 않고, 향수 답변과 집 제품 답변을 겹쳐 봐야 나오는 숫자. 새 주마다 다시 센다."""
    # 화면에 보여 주는 근거 문장만으로 센다. 다른 답변에는 향이 더 적혀 있을 수 있어 "이만큼은 겹친다"까지만 말한다
    near = {g["id"]: {f["id"] for f in found if set(mine) & set(f["quote"]["scents"])} for g, mine in goods}
    names_ = {g["id"]: g["name"] for g, _ in goods}
    few = max(itertools.combinations(near, 3), key=lambda c: len(set().union(*(near[i] for i in c))))
    few = sorted(few, key=lambda i: -len(near[i]))
    # 비누향을 물은 질문은 비누를 말하는 것이 당연해서 뺀다
    asked = [(q, "\n".join(ls)) for q, _, _, ls in lines(per) if "비누" not in q["text"]]
    homely = [(q, t) for q, t in asked if HOMELY.search(t)]
    say = [f for f in found if HOMELY.search(f["quote"]["text"]) and "비누" not in f["quote"]["question"]]
    return dict(perfumes=len(found), goods=len(goods), few=[dict(id=i, name=names_[i], n=len(near[i])) for i in few], reach=len(set().union(*(near[i] for i in few))),
                answers=sum(1 for _ in lines(per)), asked=len(asked), homely=len(homely), say=min(say, key=lambda f: len(f["quote"]["text"]), default=None))


def build(raw):
    per, home = sorted(raw.glob("r_*.json")), sorted(raw.glob("h_*.json"))
    everyone = [x[3] for x in PERFUME + MORE]

    def found(table):
        for i, name, brand, pat, want in table:
            q = pick(candidates(pat, per, everyone), want)
            if q:
                yield i, dict(id=i, name=name, brand=brand, quote=q)

    P, extra = dict(found(PERFUME)), dict(found(MORE))
    weigh = lambda table: {s: math.log((len(table) + 1) / (1 + sum(s in p["quote"]["scents"] for p in table.values()))) + 0.1 for s in SCENTS}
    idf, goods, pairs = weigh(P), [], []
    for i, name, kind, pat, want in HOME:
        q = None if pat is None else pick(candidates(pat, home, [x[3] for x in HOME if x[3]]), want)
        if pat and not q:
            continue  # 이번 주 답변에 향 설명이 없는 제품은 화면에서 뺀다
        mine = [TEA[i]] if pat is None else q["scents"]
        goods.append((dict(id=i, name=name, kind=kind, quote=q), mine))
        best = max(P.values(), key=lambda p: score(mine, p["quote"]["scents"], idf))
        shared = [s for s in mine if s in best["quote"]["scents"]]
        if shared:
            pairs.append(dict(goods[-1][0], shared=shared, perfume=best))
    # 거꾸로: 향수마다 집 제품 하나. 앞에서 이어진 향수는 그 짝을 그대로 쓴다(둘이면 겹치는 향이 많은 쪽).
    back = {}
    for p in pairs:
        k = p["perfume"]["id"]
        if k not in back or len(p["shared"]) > len(back[k]["shared"]):
            back[k] = p
    idf = weigh({**P, **extra})
    for k, f in extra.items():
        has = f["quote"]["scents"]
        good, mine = max(goods, key=lambda g: score(g[1], has, idf) - 0.15 * sum(idf[x] for x in set(g[1]) - set(has)))
        shared = [s for s in mine if s in has]
        if shared:
            back[k] = dict(good, shared=shared, perfume=f)
    often = {x[0]: mentions(x[3], per) for x in PERFUME + MORE}
    week = max(p["perfume"]["quote"]["week"] for p in pairs)
    questions = {q["slug"]: q["text"] for q, *_ in lines(home + per)}
    missing = [n for i, n, *_ in HOME if i not in {g["id"] for g, _ in goods}]
    return dict(source="GenRank.com", week=week, answers=sum(1 for _ in lines(home + per)), questions=questions, missing=missing,
                facts=facts(per, [*P.values(), *extra.values()], goods), pairs=pairs, perfumes=sorted((dict(p, often=often[p["perfume"]["id"]]) for p in back.values()), key=lambda p: -often[p["perfume"]["id"]]))


if __name__ == "__main__":
    d = build(ROOT / "raw/weekly")
    (ROOT / "data" / "pairs.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
    for p in d["pairs"]:
        print(p["name"], "|", p["quote"] and p["quote"]["text"], "=>", p["perfume"]["name"], p["shared"], "|", p["perfume"]["quote"]["text"])
    print()
    for p in d["perfumes"]:
        print(p["perfume"]["name"], "=>", p["name"], p["shared"], "|", p["perfume"]["quote"]["text"])
