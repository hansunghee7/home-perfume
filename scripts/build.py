"""data/pairs.json으로 정적 화면을 만든다. 결과 dist/. 새 자료가 비면 만들지 않는다."""
import html, json, os, pathlib, shutil, subprocess, sys, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = os.environ.get("SITE_URL", "").rstrip("/")
GR = "https://www.genrank.com/ko-kr"
SHOP = "https://www.coupang.com/np/search?q={q}"
PAID = ROOT / "data/shop.json"  # 향수 주소(id): 쿠팡 파트너스 화면에서 만든 제휴 링크. 없는 향수는 일반 검색으로 간다
PAID = json.loads(PAID.read_text("utf-8")) if PAID.exists() else {}
NOTICE = "이 화면은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
NAME = "집에서 고르는 향수"
WEEK = json.loads((ROOT / "data/pairs.json").read_text("utf-8"))["week"]
CHIP = {"꽃": "꽃향", "차": "차 향"}
e = html.escape
ARROW = '<svg class="arrow" viewBox="0 0 20 12" aria-hidden="true"><path d="M1 6h17M13 1l5 5-5 5"/></svg>'
BACK = '<svg class="arrow" viewBox="0 0 20 12" aria-hidden="true"><path d="M19 6H2M7 1 2 6l5 5"/></svg>'


MARK = '<svg class="mark" viewBox="0 0 100 100" aria-hidden="true"><path fill-rule="evenodd" d="M50 3 93 38V97H7V38ZM41 34H59V46H41ZM30 51H70V83H30Z"/></svg>'  # 집 안에 놓인 향수병


STUCK = (ROOT / "data/status.json").exists()  # fetch.py가 새 답변을 받지 못하고 남긴 표시


def week_ko(w):
    y, m, d = w.split("-")
    return f"{y}년 {int(m)}월 {int(d)}일 주"


def particle(word):
    """받침이 있으면 과, 없으면 와."""
    c = ord(word[-1]) - 0xAC00
    return "과" if 0 <= c < 11172 and c % 28 else "와"


def ld(*items):
    """검색 엔진과 AI가 읽는 설명표. 화면에 보이는 내용만 적는다."""
    return "".join(f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **x}, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>' for x in items)


def faq_ld(qa):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}


def faq(qa):
    return "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in qa)


def names(scents):
    return ", ".join(CHIP.get(s, s) for s in scents)


def answer(p):
    """질문에 바로 답하는 한 문단. 검색과 AI 답변이 그대로 옮겨도 뜻이 통하게 이름과 이유를 다 적는다."""
    f = p["perfume"]
    full = full_name(f)
    return f"{p['name']}{particle(p['name'])} 닮은 향수는 {full}{is_(full)}. {why(p)}"


def why(p):
    """왜 닮았다고 하는지. 차는 이름이 곧 향이라 향수 쪽 답변만 근거로 든다."""
    s, (k, n) = names(p["shared"]), p["rare"]
    said = f"AI 답변의 두 제품 설명에서 겹치는 향은 {s}{is_(s)}." if p["quote"] else f"AI가 이 향수를 설명하며 {s} 향을 말했어요."
    return f"{said} AI가 향을 설명한 향수 {n}개 중 {f'{k}개에만 있는' if k * 5 <= n else f'{k}개에 있는'} 향이에요."


def is_(word):
    return "이에요" if particle(word) == "과" else "예요"


def full_name(f):
    return f["name"] if f["brand"] in f["name"] else f"{f['brand']} {f['name']}"


def page(title, desc, path, root, body, image, extra=""):
    head = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:locale" content="ko_KR">
"""
    if SITE:
        head += f'<link rel="canonical" href="{SITE}/{path}"><meta property="og:url" content="{SITE}/{path}"><meta property="og:image" content="{SITE}/img/{image}.jpg">\n'
    return head + f'<link rel="icon" href="{root}img/logo.svg"><link rel="stylesheet" href="{root}style.css"><script src="{root}app.js" defer></script>{extra}</head>\n<body data-week="{WEEK}"{' data-stuck' if STUCK else ''}><p class="status" role="status" hidden></p>{body}</body></html>\n'


def home(d):
    rows = "".join(f"""<li><label class="row"><input type="radio" name="p" value="{p['id']}"{' checked' if i == 0 else ''}>
<img src="img/{p['id']}.jpg" alt="" width="480" height="600"{' loading="lazy"' if i > 5 else ''}><span>{e(p['name'])}</span></label></li>""" for i, p in enumerate(d["pairs"]))
    new = [p["perfume"]["id"] for p in d["perfumes"] if p["perfume"]["id"] in d.get("new", [])]
    cards = "".join(f"""<li><a href="perfume/{p['perfume']['id']}/index.html"><img src="img/perfume-{p['perfume']['id']}.jpg" alt="" width="480" height="600" loading="lazy"><small>{e(p['perfume']['brand'])}{' · 새로 들어옴' if p['perfume']['id'] in new else ''}</small><b>{e(p['perfume']['name'])}</b><span>{e(names(p['shared']))}</span></a>{ask(p["perfume"]["quote"], "GenRank 질문")}</li>""" for p in d["perfumes"])
    qa = about(d)
    fresh = f"이번 주에 {len(new)}개가 새로 들어왔어요" if new else "매주 새 AI 답변으로 바뀌어요"
    body = f"""<main class="home"><div class="show" aria-hidden="true"><img id="show" src="img/{d['pairs'][0]['id']}.jpg" alt=""></div>
<section class="pick"><h1>{MARK}<span>{NAME}</span></h1>
<div class="ask"><h2>집에 있는 것 중<br>좋아하는 향을 골라 주세요</h2><p>{headline(d)} <a href="#found">무엇을 찾았나요?</a></p></div>
<ul class="rows" role="radiogroup" aria-label="집에 있는 제품">{rows}<li class="turn"><a href="#perfume">궁금한 향수가<br>따로 있다면<svg class="arrow" viewBox="0 0 12 20" aria-hidden="true"><path d="M6 1v17M1 13l5 5 5-5"/></svg></a></li></ul>
<div class="act"><a class="btn" id="go" href="p/{d['pairs'][0]['id']}/index.html">닮은 향수 보기 {ARROW}</a>
<p class="src">출처: <a href="{GR}">GenRank.com</a> · {week_ko(d['week'])}</p></div>
{rest(d)}</section></main>
{discovered(d)}
<section class="more" id="perfume"><h2>이 향수, 집에 있는<br>무엇과 닮았을까요?</h2><p class="lead">궁금한 향수를 고르면 집에서 맡아 볼 수 있는 닮은 향을 알려 드려요. AI 답변에 자주 나온 순서이고, {fresh}</p><ul class="cards">{cards}</ul><p class="note">사진은 향을 떠올리도록 만든 이미지예요. 실제 병 모양과 달라요</p><h2>궁금한 점</h2><div class="faq">{faq(qa)}</div>{read(d)}</section>
<script>const go=document.getElementById('go'),K='home-perfume';function set(v){{go.href='p/'+v+'/index.html';document.getElementById('show').src='img/'+v+'.jpg';try{{sessionStorage[K]=v}}catch{{}}}}
let old;try{{old=sessionStorage[K]}}catch{{}}const o=old&&document.querySelector('input[value="'+old+'"]');if(o){{o.checked=true;set(old);o.closest('li').scrollIntoView({{block:'nearest'}})}}
document.querySelector('.rows').addEventListener('change',x=>set(x.target.value));</script>"""
    return page(f"{NAME} | 섬유유연제, 샴푸, 차에서 찾는 닮은 향수", "집에 있는 섬유유연제, 샴푸, 차 중에서 좋아하는 향을 고르면 닮은 향수를 찾아 드려요.", "", "", body, d["pairs"][0]["id"],
                ld({"@type": "WebApplication", "name": NAME, "url": f"{SITE}/", "applicationCategory": "LifestyleApplication", "operatingSystem": "Web", "inLanguage": "ko", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                    "description": "집에 있는 제품 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 서비스", "isBasedOn": "https://www.genrank.com"},
                   {"@type": "ItemList", "name": "집 제품과 닮은 향수", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f"{p['name']}{particle(p['name'])} 닮은 향수: {full_name(p['perfume'])}", "url": f"{SITE}/p/{p['id']}/"} for i, p in enumerate(d["pairs"])]},
                   faq_ld(qa)) if SITE else "")


def ask(q, label):
    """그 문장이 나온 GenRank 질문 화면으로 가는 링크."""
    return f'<a class="q" href="{GR}/q/{q["slug"]}" aria-label="GenRank 질문: {e(q["question"])}">{label}</a>'


def headline(d):
    f = d["facts"]
    return f"AI가 향을 설명한 향수 {f['perfumes']}개 중 {f['overlap']}개는 집에 있는 향과 겹쳤어요."


def rest(d):
    """이번 주 답변에 향 설명이 없는 제품은 조용히 빼지 않고 이름을 알린다."""
    return f'<p class="rest">이번 주 AI 답변에 향 설명이 없어 쉬는 제품: {e(", ".join(d["missing"]))}</p>' if d["missing"] else ""


def discovered(d):
    """향수 답변과 집 제품 답변을 겹쳐 봐야 나오는 사실 세 가지. 숫자는 match.facts가 새 주마다 센다."""
    f, top = d["facts"], d["perfumes"][0]
    items = []
    if f["alone"]:
        a = f["alone"][0]
        who = "집에 닮은 향이 없는 향수는 하나예요" if len(f["alone"]) == 1 else f"집에 닮은 향이 없는 향수는 {len(f['alone'])}개예요"
        items.append((f"{f['overlap']}<i>/{f['perfumes']}개 향수</i>", who, f"집 제품 {f['goods']}개와 향을 맞춰 보니 {full_name(a)}{'만' if len(f['alone']) == 1 else ' 등이'} 남았어요. 나머지 {f['overlap']}개는 집에서 닮은 향을 먼저 맡아 볼 수 있어요.", a["quote"]))
    else:
        items.append((f"{f['overlap']}<i>/{f['perfumes']}개 향수</i>", "모든 향수가 집에 있는 향과 겹쳤어요", f"집 제품 {f['goods']}개와 향을 맞춰 봤어요.", top["perfume"]["quote"]))
    if f["say"]:
        items.append((f"{f['homely']}<i>/{f['asked']}개 답변</i>", "AI도 향수를 비누와 빨래로 설명해요", f"비누향을 물은 질문은 빼고 셌어요. 향수를 물은 답변 {f['asked']}개 중 {f['homely']}개에 비누, 빨래, 이불 같은 말이 나왔어요.", f["say"]["quote"]))
    p = top["perfume"]
    items.append((f"{top['often']}<i>/{f['answers']}개 답변</i>", f"가장 자주 나온 향수는 {top['name']}{particle(top['name'])} 닮았어요", f"여기 있는 향수 중 {full_name(p)}{'이' if particle(full_name(p)) == '과' else '가'} 가장 많은 답변에 나왔어요. 겹치는 향은 {names(top['shared'])}{is_(names(top['shared']))}.", p["quote"]))
    lis = "".join(f"""<li><strong>{n}</strong><h3>{e(h)}</h3><p>{e(t)}</p><blockquote>“{e(q['text'])}”</blockquote><p class="from">{e(q['model'])}의 답변 · {ask(q, 'GenRank에서 질문 보기')}</p></li>""" for n, h, t, q in items)
    return f"""<section class="more finds" id="found"><h2>향수 답변과 집 제품 답변을<br>겹쳐 보니 보였어요</h2><p class="lead">GenRank는 향수와 집 제품을 따로 물어요. 두 답변을 향으로 이어서 찾은 사실이에요. {week_ko(d['week'])}</p><ul>{lis}</ul></section>"""


def read(d):
    return f"""<h2>이번 주에 읽은 질문</h2><p class="lead">질문 {len(d['questions'])}개에 AI가 답한 {d['answers']}개를 읽었어요. 누르면 GenRank의 질문 화면이 열려요. {week_ko(d['week'])}</p><ul class="asked">{''.join(f'<li><a href="{GR}/q/{s}">{e(t)}</a></li>' for s, t in d['questions'].items())}</ul>"""


def steps(p):
    """결과를 보고 바로 할 일. 버튼 하나는 쿠팡이고, 그 앞뒤에 할 일을 순서대로 적는다."""
    f = p["perfume"]
    what = f"{p['name']}{'을' if particle(p['name']) == '과' else '를'} 우려" if p["kind"] == "차" else f"{p['name']}{'을' if particle(p['name']) == '과' else '를'} 꺼내"
    s = names(p["shared"])
    return f"""<h2>이렇게 해 보세요</h2><ol class="steps"><li>집에 있는 {e(what)} {e(s)} 향을 맡아 보세요</li><li>그 향이 좋으면 {e(f['name'])}{'을' if particle(f['name']) == '과' else '를'} 쿠팡에서 찾아보세요</li><li>아니면 아래에서 다른 향수를 골라 보세요</li></ol>"""


def also(p, d):
    """같은 집 제품과 이어진 다른 향수. 없으면 전체 향수로 보낸다."""
    more = [x for x in d["perfumes"] if x["id"] == p["id"] and x["perfume"]["id"] != p["perfume"]["id"]][:3]
    if not more:
        return f'<h2>다른 향수도 볼까요?</h2><p>{e(p["name"])}{particle(p["name"])} 이어진 향수는 이번 주에 하나뿐이에요. <a href="../../index.html#perfume">향수 {len(d["perfumes"])}개 모두 보기</a></p>'
    return f"""<h2>{e(p['name'])}{particle(p['name'])} 닮은 다른 향수</h2><ul class="cards also">{''.join(f'<li><a href="../../perfume/{x["perfume"]["id"]}/index.html"><img src="../../img/perfume-{x["perfume"]["id"]}.jpg" alt="" width="480" height="600" loading="lazy"><small>{e(x["perfume"]["brand"])}</small><b>{e(x["perfume"]["name"])}</b><span>{e(names(x["shared"]))}</span></a>{ask(x["perfume"]["quote"], "GenRank 질문")}</li>' for x in more)}</ul>"""


def about(d):
    n = len(d["pairs"])
    return [
        ("집에 있는 제품으로 향수를 어떻게 고르나요?", "좋아하는 섬유유연제, 샴푸, 차를 하나 고르면 돼요. 그 제품과 향이 겹치는 향수를 하나 보여 드리고, 쿠팡에서 바로 찾아볼 수 있어요."),
        ("궁금한 향수가 있는데, 집에 있는 무엇과 비슷한지 알 수 있나요?", f"네. 향수를 고르면 집에 있는 제품 중 향이 겹치는 것을 보여 드려요. 이번 주에는 AI가 향을 설명한 향수 {d['facts']['perfumes']}개 중 {len(d['perfumes'])}개를 볼 수 있어요."),
        ("닮은 향수는 무엇을 보고 찾나요?", f"GenRank.com이 여러 AI에게 물어 모은 답변을 읽어요. 제품과 향수 설명에서 겹치는 향을 찾고, 드문 향이 겹칠수록 더 닮았다고 봐요. 지금은 {week_ko(d['week'])} 답변으로 제품 {n}개를 이었어요."),
        ("고른 제품과 향이 똑같은가요?", "똑같지는 않아요. 설명에 적힌 향이 겹치는 향수예요. AI가 말한 내용이라 실제 향과 다를 수 있어요."),
    ] + ([("쿠팡에서 사면 수수료를 받나요?", "네. 수수료 안내가 있는 화면에서 쿠팡으로 가서 사면 쿠팡 파트너스 활동으로 수수료를 받아요. 닮은 향수를 고르는 데에는 영향을 주지 않아요.")] if PAID else [])


def said(q):
    return f'<blockquote>“{e(q["text"])}”</blockquote><p class="from">{e(q["model"])}의 답변 · <a href="{GR}/q/{q["slug"]}">GenRank에서 질문 보기</a></p>'


def both(p, first):
    """겹치는 향과 두 제품의 AI 답변을 나란히. 차는 이름이 곧 향이라 답변이 없다."""
    f = p["perfume"]
    mine = f"<dt>{e(p['kind'])}</dt><dd>“{e(p['quote']['text'])}”</dd>" if p["quote"] else ""
    yours = f"<dt>향수</dt><dd>“{e(f['quote']['text'])}”</dd>"
    return f"""<dl><dt>겹치는 향</dt><dd class="shared">{e(names(p['shared']))}<small>향수 {p['rare'][1]}개 중 {p['rare'][0]}개에{'만' if p['rare'][0] * 5 <= p['rare'][1] else ''} 있어요</small></dd>{mine + yours if first == 'home' else yours + mine}</dl>"""


def photos(*two):
    return "".join(f'<figure><img src="../../img/{pic}.jpg" alt=""><figcaption>{e(name)}</figcaption></figure>' for pic, name in two)


def buy(f):
    """쿠팡 버튼. 제휴 링크면 수수료 안내를 버튼보다 먼저 보여 준다."""
    paid = PAID.get(f["id"])
    url = paid or SHOP.format(q=urllib.parse.quote(f"{full_name(f)} 향수"))
    return f"""<div class="act">{f'<p class="paid">{NOTICE}</p>' if paid else ''}<a class="btn" href="{e(url)}" target="_blank" rel="{'sponsored ' if paid else ''}noopener">쿠팡에서 찾아보기 {ARROW}</a>"""


def result(p, d):
    week = d["week"]
    f = p["perfume"]
    full = full_name(f)
    pic = f"perfume-{f['id']}"
    mine = f"<h3>{e(p['name'])}</h3>{said(p['quote'])}" if p["quote"] else ""
    q, a = f"{p['name']}{particle(p['name'])} 비슷한 향의 향수는?", answer(p)
    body = f"""<main class="result"><div class="top">{photos((p['id'], p['name']), (pic, f['name']))}<a class="back" href="../../index.html">{BACK} 다시 고르기</a></div>
<section class="found"><h1><small>{e(p['name'])}{particle(p['name'])} 닮은 향수</small>{e(f['brand']) + '<br>' if full != f['name'] else ''}{e(f['name'])}</h1>
{buy(f)}
<p class="src"><span>AI 답변에서 찾았어요. 향이 똑같지는 않아요</span> 출처: <a href="{GR}/q/{f['quote']['slug']}">GenRank.com</a> · {week_ko(week)}</p></div>
{both(p, 'home')}</section>
<section class="basis">{steps(p)}{also(p, d)}<h2>{e(q)}</h2><p>{e(a)}</p><h2>AI가 이렇게 말했어요</h2>{mine}<h3>{e(full)}</h3>{said(f['quote'])}
<p class="from">GenRank가 여러 AI에게 물어 모은 답변에서 두 제품에서 겹치는 향을 찾았어요. AI가 말한 내용이라 실제 향과 다를 수 있어요.</p></section></main>"""
    return page(f"{p['name']}{particle(p['name'])} 닮은 향수, {full} | {NAME}",
                f"{p['name']}의 {', '.join(p['shared'])} 향을 좋아한다면 {full}. AI 답변에 적힌 향을 근거로 찾았어요.", f"p/{p['id']}/", "../../", body, pic,
                ld(faq_ld([(q, a)]), {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": f"{p['name']}{particle(p['name'])} 닮은 향수", "item": f"{SITE}/p/{p['id']}/"}]}) if SITE else "")


def reverse(p, d):
    """향수에서 시작하는 화면: 집에 있는 무엇과 닮았는지 알고 사러 간다."""
    week = d["week"]
    f = p["perfume"]
    full, like = full_name(f), f"{p['name']}{particle(p['name'])}"
    q, a = f"{full} 향은 집에 있는 무엇과 비슷한가요?", f"{full}{'은' if particle(full) == '과' else '는'} {like} 닮았어요. {why(p)}"
    mine = f"<h3>{e(p['name'])}</h3>{said(p['quote'])}" if p["quote"] else ""
    body = f"""<main class="result"><div class="top">{photos((f"perfume-{f['id']}", f['name']), (p['id'], p['name']))}<a class="back" href="../../index.html#perfume">{BACK} 다른 향수 보기</a></div>
<section class="found"><h1><small>{e(full)}, 집에 있는 것 중에는</small>{e(p['name'])}{particle(p['name'])} 닮았어요</h1>
{buy(f)}
<p class="src"><span>AI 답변에서 찾았어요. 향이 똑같지는 않아요</span> 출처: <a href="{GR}/q/{f['quote']['slug']}">GenRank.com</a> · {week_ko(week)}</p></div>
{both(p, 'perfume')}</section>
<section class="basis">{steps(p)}{also(p, d)}<h2>{e(q)}</h2><p>{e(a)}</p><h2>AI가 이렇게 말했어요</h2><h3>{e(full)}</h3>{said(f['quote'])}{mine}
<p class="from">GenRank가 여러 AI에게 물어 모은 답변에서 두 제품에서 겹치는 향을 찾았어요. AI가 말한 내용이라 실제 향과 다를 수 있어요.</p></section></main>"""
    return page(f"{full} 향, 집에 있는 {like} 닮았어요 | {NAME}", f"{full}, 어떤 향일까요? 집에 있는 {like} {names(p['shared'])} 향이 겹쳐요.", f"perfume/{f['id']}/", "../../", body, f"perfume-{f['id']}",
                ld(faq_ld([(q, a)]), {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": full, "item": f"{SITE}/perfume/{f['id']}/"}]}) if SITE else "")


def main():
    d = json.loads((ROOT / "data/pairs.json").read_text("utf-8"))
    # 사진이 없는 새 짝은 빈 그림으로 내보내지 않고 뺀다
    has = lambda n: (ROOT / "site/img" / f"{n}.jpg").exists()
    for p in d["pairs"] + d["perfumes"]:
        if not (has(p["id"]) and has(f"perfume-{p['perfume']['id']}")):
            print("사진이 없어 뺌:", p["name"], "/", p["perfume"]["name"])
    for k in ("pairs", "perfumes"):
        d[k] = [p for p in d[k] if has(p["id"]) and has(f"perfume-{p['perfume']['id']}")]
    if not d["pairs"]:
        sys.exit("짝이 없어 화면을 만들지 않는다")
    out = ROOT / "dist"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "site", out)
    (out / "index.html").write_text(home(d), "utf-8")
    for p in d["pairs"]:
        t = out / "p" / p["id"]
        t.mkdir(parents=True)
        (t / "index.html").write_text(result(p, d), "utf-8")
    for p in d["perfumes"]:
        t = out / "perfume" / p["perfume"]["id"]
        t.mkdir(parents=True)
        (t / "index.html").write_text(reverse(p, d), "utf-8")
    root = f"{SITE}/" if SITE else ""
    (out / "404.html").write_text(page(f"찾는 화면이 없어요 | {NAME}", "주소가 바뀌었거나 이번 주 자료에 없는 제품이에요.", "404.html", root,
        f'<main class="lost"><h1>찾는 화면이 없어요</h1><p>주소가 바뀌었거나 이번 주 AI 답변에 향 설명이 없는 제품이에요.</p><a class="btn" href="{root}index.html">다시 고르기 {ARROW}</a></main>', d["pairs"][0]["id"]), "utf-8")
    if SITE:
        urls = [f"{SITE}/"] + [f"{SITE}/p/{p['id']}/" for p in d["pairs"]] + [f"{SITE}/perfume/{p['perfume']['id']}/" for p in d["perfumes"]]
        (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{d['week']}</lastmod></url>" for u in urls) + "</urlset>", "utf-8")
        (out / "llms.txt").write_text(f"# {NAME}\n\n> 집에 있는 섬유유연제, 샴푸, 차 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 무료 서비스. 자료 출처: GenRank.com, {week_ko(d['week'])}\n\n## 닮은 향수\n\n"
            + "".join(f"- [{p['name']}]({SITE}/p/{p['id']}/): {answer(p)}\n" for p in d["pairs"]) + "\n## 향수에서 찾기\n\n" + "".join(f"- [{full_name(p['perfume'])}]({SITE}/perfume/{p['perfume']['id']}/): 집에 있는 {p['name']}{particle(p['name'])} 닮았어요. 겹치는 향은 {names(p['shared'])}\n" for p in d["perfumes"]) + "\n## 궁금한 점\n\n" + "".join(f"- {q} {a}\n" for q, a in about(d)), "utf-8")
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", "utf-8")
    print("화면", 2 + len(d["pairs"]) + len(d["perfumes"]))


if __name__ == "__main__":
    main()
