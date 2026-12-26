"""data/pairs.json으로 정적 화면을 만든다. 결과 dist/. 새 자료가 비면 만들지 않는다."""
import html, json, math, os, pathlib, shutil, subprocess, sys, urllib.parse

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


# 본 화면과 쿠팡 버튼 누른 수를 센다. 내 향 화면의 기록은 주소의 # 뒤에 있어 주소에서 떼고 보낸다. 운영자는 ?internal=1로 한 번 열면 빠진다
COUNT = """<script>(()=>{try{const q=new URLSearchParams(location.search).get('internal');if(q==='1')localStorage.setItem('spfr_internal','1');if(q==='0')localStorage.removeItem('spfr_internal');if(localStorage.getItem('spfr_internal')==='1')return}catch(e){}
if(location.hostname!=='simplifier.co.kr')return;const s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-66WXCFGEF3';document.head.append(s);window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());gtag('config','G-66WXCFGEF3',{page_location:location.origin+location.pathname+location.search,allow_google_signals:false});
document.addEventListener('click',x=>{const a=x.target.closest('a[href*="coupang.com"]');if(a)gtag('event','perfume_shop_click',{page_path:location.pathname})},true)})()</script>"""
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
    s = names(p["shared"])
    return f"AI 답변의 두 제품 설명에서 겹치는 향은 {s}{is_(s)}." if p["quote"] else f"AI가 이 향수를 설명하며 {s} 향을 말했어요."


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
        head += f'<link rel="canonical" href="{SITE}/{path}"><meta property="og:url" content="{SITE}/{path}"><meta property="og:image" content="{SITE}/img/{image}.jpg"><meta property="og:image:width" content="480"><meta property="og:image:height" content="600"><meta property="og:image:alt" content="{e(title)}"><meta name="twitter:card" content="summary">\n'
    return head + f'<link rel="icon" href="{root}img/logo.svg"><link rel="stylesheet" href="{root}style.css"><script src="{root}app.js" defer></script>{f'<script src="{root}pick.js" defer></script>' if 'id="data"' in body else ''}{COUNT if SITE else ''}{extra}</head>\n<body data-week="{WEEK}"{' data-stuck' if STUCK else ''}><p class="status" role="status" hidden></p>{body}</body></html>\n'


def home(d):
    rows = "".join(f"""<li><label class="row"><input type="checkbox" value="{p['id']}">
<img src="img/{p['id']}.jpg" alt="" width="480" height="600"{' loading="lazy"' if i > 5 else ''}><span>{e(p['name'])}</span></label></li>""" for i, p in enumerate(d["pairs"]))
    new = [p["perfume"]["id"] for p in d["perfumes"] if p["perfume"]["id"] in d.get("new", [])]
    cards = "".join(f"""<li><a href="perfume/{p['perfume']['id']}/index.html"><img src="img/perfume-{p['perfume']['id']}.jpg" alt="" width="480" height="600" loading="lazy"><small>{e(p['perfume']['brand'])}{' · 새로 들어옴' if p['perfume']['id'] in new else ''}</small><b>{e(p['perfume']['name'])}</b><span>{e(names(p['shared']))}</span></a>{ask(p["perfume"]["quote"], "GenRank 질문")}</li>""" for p in d["perfumes"])
    qa = about(d)
    G = softeners(d)
    soft = f'<h2>섬유유연제 향을 좋아하나요?</h2><p><a href="guide/softener/index.html">섬유유연제 {len(G)}가지와 닮은 향수 한눈에 보기</a></p>' if len(G) > 1 else ""
    fresh = f"이번 주에 {len(new)}개가 새로 들어왔어요" if new else "매주 새 AI 답변으로 바뀌어요"
    body = f"""<main class="home"><div class="show" aria-hidden="true"><img id="show" src="img/{d['pairs'][0]['id']}.jpg" alt=""></div>
<section class="pick"><h1>{MARK}<span>{NAME}</span></h1>
<div class="ask"><h2>집에 있는 것 중<br>좋아하는 향을 골라 주세요</h2><p>닮은 향수를 찾아 드려요. 고를수록 좁혀져요</p><p id="again" hidden>지난번에 고른 향이에요. <a href="mine/index.html">내 향 보기</a></p></div>
<ul class="rows" role="group" aria-label="집에 있는 제품">{rows}<li class="turn"><a href="#perfume">궁금한 향수가<br>따로 있다면<svg class="arrow" viewBox="0 0 12 20" aria-hidden="true"><path d="M6 1v17M1 13l5 5 5-5"/></svg></a></li></ul>
<div class="act"><p id="count" role="status">향수 {len(d['perfumes'])}개 중에서 찾아요</p><a class="btn" id="go" href="p/{d['pairs'][0]['id']}/index.html">닮은 향수 보기 {ARROW}</a>
<p class="src">출처: <a href="{GR}">GenRank.com</a> · {week_ko(d['week'])} · <a href="#found">찾은 사실</a></p></div>
{rest(d)}</section></main>
{discovered(d)}
<section class="more" id="perfume"><h2>이 향수, 집에 있는<br>무엇과 닮았을까요?</h2><p class="lead">궁금한 향수를 고르면 집에서 맡아 볼 수 있는 닮은 향을 알려 드려요. AI 답변에 자주 나온 순서이고, {fresh}</p><ul class="cards">{cards}</ul><p class="note">사진은 향을 떠올리도록 만든 이미지예요. 실제 병 모양과 달라요</p>{soft}<h2>궁금한 점</h2><div class="faq">{faq(qa)}</div>{read(d)}</section>
{picker(d)}"""
    return page(f"{NAME} | 섬유유연제, 샴푸, 차에서 찾는 닮은 향수", "집에 있는 섬유유연제, 샴푸, 차 중에서 좋아하는 향을 고르면 닮은 향수를 찾아 드려요.", "", "", body, d["pairs"][0]["id"],
                ld({"@type": "WebApplication", "name": NAME, "url": f"{SITE}/", "applicationCategory": "LifestyleApplication", "operatingSystem": "Web", "inLanguage": "ko", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                    "description": "집에 있는 제품 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 서비스", "isBasedOn": "https://www.genrank.com"},
                   {"@type": "ItemList", "name": "집 제품과 닮은 향수", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f"{p['name']}{particle(p['name'])} 닮은 향수: {full_name(p['perfume'])}", "url": f"{SITE}/p/{p['id']}/"} for i, p in enumerate(d["pairs"])]},
                   faq_ld(qa)) if SITE else "")


def picker(d, buying=False):
    """향을 고를 때마다 화면에서 바로 좁히는 데 쓰는 자료. 모두 GenRank 답변의 근거 문장에서 뽑은 향이다."""
    q = lambda x: x and dict(text=x["text"], model=x["model"], slug=x["slug"])
    F = {}
    for p in d["perfumes"]:
        f = p["perfume"]
        F[f["id"]] = dict(name=f["name"], brand=f["brand"], full=full_name(f), scents=f["quote"]["scents"], quote=q(f["quote"]), **(dict(paid=f["id"] in PAID, url=shop(f)) if buying else {}))
    H = {p["id"]: dict(name=p["name"], scents=p["quote"]["scents"] if p["quote"] else [p["name"]], quote=q(p["quote"]), pair=p["perfume"]["id"]) for p in d["pairs"]}
    every = {s for x in [*F.values(), *H.values()] for s in x["scents"]}
    rare = {s: round(math.log((len(F) + 1) / (1 + sum(s in f["scents"] for f in F.values()))) + 0.1, 2) for s in sorted(every)}
    data = json.dumps(dict(week=d["week"], gr=GR, chip=CHIP, rare=rare, home=H, perfume=F), ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    return f'<script type="application/json" id="data">{data}</script>'


def mine(d):
    """맡아 본 향을 모은 화면. 내용은 site/pick.js가 이 기기의 기록으로 채운다."""
    body = f"""<main class="mine"><a class="back" href="../index.html">{BACK} 집 제품 더 고르기</a>
<section class="found"><div id="empty"><h1>아직 고른 향이 없어요</h1><p>집에서 맡아 보고 좋았던 것을 두 가지 넘게 고르면, 모두와 닮은 향수로 좁혀 드려요.</p></div>
<div id="mine" hidden><h1><small>내가 좋아한 향</small></h1><ul id="liked"></ul><p id="many"></p><p id="moved" hidden></p>
<figure><img id="photo" src="../img/perfume-{d['perfumes'][0]['perfume']['id']}.jpg" alt=""></figure><p class="big" id="both"></p><h2 id="name"></h2></div>
<div class="act"><p class="paid" hidden>{NOTICE}</p><a class="btn" id="go" href="../index.html">좋아하는 향 고르기 {ARROW}</a>
<p class="src"><span>AI 답변에서 찾았어요. 향이 똑같지는 않아요</span> 출처: <a href="{GR}">GenRank.com</a> · {week_ko(d['week'])}</p></div></section>
<section class="basis"><div id="next" hidden><h2>다음에는 이 향을 맡아 보세요</h2><div class="try"><img src="../img/{d['pairs'][0]['id']}.jpg" alt=""><div><h3></h3><p></p><p class="say"><button type="button" data-say="good">좋아요</button><button type="button" data-say="bad">별로예요</button></p><button type="button" id="ics">토요일 일정에 넣기</button></div></div></div>
<div id="reason"><h2>왜 닮았나요?</h2><dl id="why"></dl></div><div id="others" hidden><h2>함께 남은 향수</h2><ul class="cards also"></ul></div>
<div id="kept"><h2>맡아 본 기록</h2><p class="from">이 기기에만 저장돼요</p><ul id="log"></ul></div>{read(d)}</section></main>{picker(d, True)}"""
    return page(f"내가 좋아한 향으로 좁힌 향수 | {NAME}", "집에서 맡아 보고 좋았던 향을 모으면 닮은 향수가 좁혀져요. 기록은 이 기기에만 저장돼요.", "mine/", "../", body, f"perfume-{d['perfumes'][0]['perfume']['id']}")


def shelf(d, kind):
    """향수 목록과 집 제품 목록. 낱개 화면의 윗주소를 열었을 때 나온다."""
    if kind == "perfume":
        title, lead = f"향수 {len(d['perfumes'])}개, 집에 있는 무엇과 닮았을까요?", "궁금한 향수를 고르면 집에서 맡아 볼 수 있는 닮은 향을 알려 드려요."
        items = [(p["perfume"]["id"], f"perfume-{p['perfume']['id']}", p["perfume"]["brand"], p["perfume"]["name"], f"{p['name']}{particle(p['name'])} 닮았어요", p["perfume"]["quote"]) for p in d["perfumes"]]
    else:
        title, lead = f"집에 있는 {len(d['pairs'])}가지와 닮은 향수", "섬유유연제, 샴푸, 차처럼 집에 있는 것과 향이 겹치는 향수예요."
        items = [(p["id"], p["id"], p["kind"], p["name"], f"{full_name(p['perfume'])}{particle(full_name(p['perfume']))} 닮았어요", p["quote"] or p["perfume"]["quote"]) for p in d["pairs"]]
    lis = "".join(f'<li><a href="{i}/index.html"><img src="../img/{pic}.jpg" alt="" width="480" height="600" loading="lazy"><small>{e(s)}</small><b>{e(n)}</b><span>{e(w)}</span></a>{ask(q, "GenRank 질문")}</li>' for i, pic, s, n, w, q in items)
    body = f"""<main class="more shelf"><a class="back" href="../index.html">{BACK} 처음으로</a><h1>{e(title)}</h1><p class="lead">{lead} 출처: <a href="{GR}">GenRank.com</a> · {week_ko(d['week'])}</p><ul class="cards">{lis}</ul><div class="act"><a class="btn" href="../index.html">좋아하는 향으로 찾기 {ARROW}</a></div></main>"""
    return page(f"{title} | {NAME}", f"{lead} {', '.join(x[3] for x in items[:5])} 등을 볼 수 있어요.", f"{kind}/", "../", body, items[0][1])


def ask(q, label):
    """그 문장이 나온 GenRank 질문 화면으로 가는 링크."""
    return f'<a class="q" href="{GR}/q/{q["slug"]}" aria-label="GenRank 질문: {e(q["question"])}">{label}</a>'


def rest(d):
    """이번 주 답변에 향 설명이 없는 제품은 조용히 빼지 않고 이름을 알린다."""
    return f'<p class="rest">이번 주 AI 답변에 향 설명이 없어 쉬는 제품: {e(", ".join(d["missing"]))}</p>' if d["missing"] else ""


def discovered(d):
    """향수 답변과 집 제품 답변을 겹쳐 봐야 나오는 사실 세 가지. 숫자는 match.facts가 새 주마다 센다."""
    f, top = d["facts"], d["perfumes"][0]
    items = []
    if f["say"]:
        items.append((f"향수를 물었는데 AI 답변 {f['asked']}개 중 {f['homely']}개가 비누와 빨래를 말했어요", "비누, 빨래, 이불 같은 말이 나온 답변을 셌어요. 비누향을 물은 질문은 뺐어요.", f["say"]["quote"]))
    one, *more = f["few"]
    also_ = f"{more[0]['name']}{particle(more[0]['name'])} {more[1]['name']}"
    q = next(p["quote"] for p in d["pairs"] if p["id"] == one["id"])
    items.append((f"집에 있는 {len(f['few'])}가지가 향수 {f['perfumes']}개 중 {f['reach']}개와 겹쳐요", f"{one['name']} 하나만으로 {one['n']}개와 겹치고, {also_}까지 더하면 {f['reach']}개예요.", q))
    p = top["perfume"]
    items.append((f"가장 자주 나온 {p['name']}, 집에서는 {top['name']}{particle(top['name'])} 닮았어요", f"답변 {f['answers']}개 중 {top['often']}개에 나온 향수예요. 겹치는 향은 {names(top['shared'])}{is_(names(top['shared']))}.", p["quote"]))
    lis = "".join(f"""<li><h3>{e(h)}</h3><div><p>{e(t)}</p><blockquote>“{e(q['text'])}”</blockquote><p class="from">{e(q['model'])}의 답변 · {ask(q, 'GenRank에서 질문 보기')}</p></div></li>""" for h, t, q in items)
    return f"""<section class="more finds" id="found"><h2>향수 답변과 집 제품 답변을<br>겹쳐 보니 보였어요</h2><p class="lead">GenRank는 향수와 집 제품을 따로 물어요. 두 답변을 향으로 이어서 찾은 사실이에요. {week_ko(d['week'])}</p><ul>{lis}</ul><p class="note">제품과 향수를 설명한 문장에 같은 향이 하나라도 적혀 있으면 겹친다고 셌어요. 향수 {f['perfumes']}개는 AI가 향을 설명한 향수예요. 답변 {f['answers']}개는 향수를 물은 질문에 AI가 한 답이고, {f['asked']}개는 그중 비누향을 물은 질문을 뺀 수예요. 고를 때는 닮은 짝을 찾은 향수 {len(d["perfumes"])}개 중에서 좁혀요.</p></section>"""


def read(d):
    return f"""<h2>이번 주에 읽은 질문</h2><p class="lead">질문 {len(d['questions'])}개에 AI가 답한 {d['answers']}개를 읽었어요. 누르면 GenRank의 질문 화면이 열려요. {week_ko(d['week'])}</p><ul class="asked">{''.join(f'<li><a href="{GR}/q/{s}">{e(t)}</a></li>' for s, t in d['questions'].items())}</ul>"""


def smell(p):
    """쿠팡 버튼보다 먼저 보이는 한 줄. 사기 전에 집에서 맡아 보는 것이 이 서비스의 약속이다."""
    return f'<p class="first">먼저 집에서 {e(p["name"])}의 {e(names(p["shared"]))} 향을 맡아 보세요</p>' if p["quote"] else f'<p class="first">먼저 집에서 {e(p["name"])}{"을" if particle(p["name"]) == "과" else "를"} 우려 향을 맡아 보세요</p>'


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
        ("집에 있는 제품으로 향수를 어떻게 고르나요?", "좋아하는 섬유유연제, 샴푸, 차를 고르면 돼요. 하나를 고르면 닮은 향수를 보여 드리고, 두 가지 넘게 고르면 가장 많이 겹치는 향수로 좁혀 드려요. 쿠팡에서 바로 찾아볼 수도 있어요."),
        ("궁금한 향수가 있는데, 집에 있는 무엇과 비슷한지 알 수 있나요?", f"네. 향수를 고르면 집에 있는 제품 중 향이 겹치는 것을 보여 드려요. 이번 주에는 AI가 향을 설명한 향수 {d['facts']['perfumes']}개 중 {len(d['perfumes'])}개를 볼 수 있어요."),
        ("맡아 본 기록은 어디에 남나요?", "지금 쓰는 기기에만 저장돼요. 다음에 열면 이어서 고를 수 있고, 내 향 화면에서 지울 수 있어요."),
        ("방문 기록도 모으나요?", "네. 어떤 화면을 봤는지와 쿠팡 버튼을 누른 횟수를 구글 애널리틱스로 세요. 내 향 화면에 남긴 기록은 보내지 않아요."),
        ("닮은 향수는 무엇을 보고 찾나요?", f"GenRank.com이 여러 AI에게 물어 모은 답변을 읽어요. 제품과 향수 설명에서 겹치는 향을 찾고, 드문 향이 겹칠수록 더 닮았다고 봐요. 지금은 {week_ko(d['week'])} 답변으로 제품 {n}개를 이었어요."),
        ("고른 제품과 향이 똑같은가요?", "똑같지는 않아요. 설명에 적힌 향이 겹치는 향수예요. AI가 말한 내용이라 실제 향과 다를 수 있어요."),
    ] + ([("쿠팡에서 사면 수수료를 받나요?", "네. 수수료 안내가 있는 화면에서 쿠팡으로 가서 사면 쿠팡 파트너스 활동으로 수수료를 받아요. 닮은 향수를 고르는 데에는 영향을 주지 않아요.")] if PAID else [])


def both(p, first):
    """겹치는 향과 두 제품의 AI 답변, 그 답변이 나온 질문을 나란히. 차는 이름이 곧 향이라 답변이 없다."""
    f = p["perfume"]
    say = lambda k, q: f'<dt>{e(k)}</dt><dd>“{e(q["text"])}”<span class="from">{e(q["model"])}의 답변 <a href="{GR}/q/{q["slug"]}">GenRank에서 질문 보기</a></span></dd>'
    mine, yours = say(p["kind"], p["quote"]) if p["quote"] else "", say("향수", f["quote"])
    return f"""<dl>{mine + yours if first == 'home' else yours + mine}</dl>"""


def photos(*two):
    return "".join(f'<figure><img src="../../img/{pic}.jpg" alt=""><figcaption>{e(name)}</figcaption></figure>' for pic, name in two)


def shop(f):
    return PAID.get(f["id"]) or SHOP.format(q=urllib.parse.quote(f"{full_name(f)} 향수"))


def buy(f):
    """쿠팡 버튼. 제휴 링크면 수수료 안내를 버튼보다 먼저 보여 준다."""
    paid, url = PAID.get(f["id"]), shop(f)
    return f"""<div class="act">{f'<p class="paid">{NOTICE}</p>' if paid else ''}<a class="btn" href="{e(url)}" target="_blank" rel="{'sponsored ' if paid else ''}noopener">쿠팡에서 찾아보기 {ARROW}</a>"""


def result(p, d):
    week = d["week"]
    f = p["perfume"]
    full = full_name(f)
    pic = f"perfume-{f['id']}"
    q, a = f"{p['name']}{particle(p['name'])} 비슷한 향의 향수는?", answer(p)
    body = f"""<main class="result"><div class="top">{photos((p['id'], p['name']), (pic, f['name']))}<a class="back" href="../../index.html">{BACK} 다시 고르기</a></div>
<section class="found"><p class="big"><small>겹치는 향</small>{e(names(p['shared']))}</p><h1><small>{e(p['name'])}{particle(p['name'])} 닮은 향수</small>{e(f['brand']) + '<br>' if full != f['name'] else ''}{e(f['name'])}</h1>
{smell(p)}{buy(f)}
<p class="src"><span>AI 답변에서 찾았어요. 향이 똑같지는 않아요</span> 출처: <a href="{GR}/q/{f['quote']['slug']}">GenRank.com</a> · {week_ko(week)}</p></div>
<p class="more-pick">맡아 보니 좋았나요? <a href="../../index.html">하나 더 고르면</a> 향수가 좁혀져요</p>{both(p, 'home')}</section>
<section class="basis">{steps(p)}{also(p, d)}{compare(p, d)}<h2>{e(q)}</h2><p>{e(a)}</p>
<p class="from">GenRank가 여러 AI에게 물어 모은 답변에서 두 제품에서 겹치는 향을 찾았어요. AI가 말한 내용이라 실제 향과 다를 수 있어요. 사진은 향을 떠올리도록 만든 이미지예요.</p></section></main>"""
    return page(f"{p['name']} 향과 비슷한 향수, {full} | {NAME}",
                f"{answer(p)} 닮은 다른 향수와 AI 답변 원문도 볼 수 있어요.", f"p/{p['id']}/", "../../", body, pic,
                ld(faq_ld([(q, a)]), {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": f"{p['name']}{particle(p['name'])} 닮은 향수", "item": f"{SITE}/p/{p['id']}/"}]}) if SITE else "")


def reverse(p, d):
    """향수에서 시작하는 화면: 집에 있는 무엇과 닮았는지 알고 사러 간다."""
    week = d["week"]
    f = p["perfume"]
    full, like = full_name(f), f"{p['name']}{particle(p['name'])}"
    q, a = f"{full} 향은 집에 있는 무엇과 비슷한가요?", f"{full}{'은' if particle(full) == '과' else '는'} {like} 닮았어요. {why(p)}"
    body = f"""<main class="result"><div class="top">{photos((f"perfume-{f['id']}", f['name']), (p['id'], p['name']))}<a class="back" href="../../index.html#perfume">{BACK} 다른 향수 보기</a></div>
<section class="found"><p class="big"><small>겹치는 향</small>{e(names(p['shared']))}</p><h1><small>{e(full)}, 집에 있는 것 중에는</small>{e(p['name'])}{particle(p['name'])} 닮았어요</h1>
{smell(p)}{buy(f)}
<p class="src"><span>AI 답변에서 찾았어요. 향이 똑같지는 않아요</span> 출처: <a href="{GR}/q/{f['quote']['slug']}">GenRank.com</a> · {week_ko(week)}</p></div>
{both(p, 'perfume')}</section>
<section class="basis">{steps(p)}{also(p, d)}<h2>{e(q)}</h2><p>{e(a)}</p>
<p class="from">GenRank가 여러 AI에게 물어 모은 답변에서 두 제품에서 겹치는 향을 찾았어요. AI가 말한 내용이라 실제 향과 다를 수 있어요. 사진은 향을 떠올리도록 만든 이미지예요.</p></section></main>"""
    return page(f"{full} 비슷한 향, 집에 있는 {p['name']} | {NAME}", f"{full}, 어떤 향일까요? {a} 사기 전에 집에서 먼저 맡아 보세요.", f"perfume/{f['id']}/", "../../", body, f"perfume-{f['id']}",
                ld(faq_ld([(q, a)]), {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": full, "item": f"{SITE}/perfume/{f['id']}/"}]}) if SITE else "")


SHORT = {"downy": "다우니", "pigeon": "피죤", "snuggle": "스너글", "hallabong": "살림백서"}


def softeners(d):
    return [p for p in d["pairs"] if p["kind"] == "섬유유연제" and p["quote"]]


def near(p, d, n=4):
    """그 집 제품과 향이 하나라도 겹치는 다른 향수. 많이 겹치고 답변에 자주 나온 순서."""
    hit = [(x["perfume"], [s for s in p["quote"]["scents"] if s in x["perfume"]["quote"]["scents"]]) for x in d["perfumes"] if x["perfume"]["id"] != p["perfume"]["id"]]
    return sorted((h for h in hit if h[1]), key=lambda h: -len(h[1]))[:n]


def compare(p, d):
    G = softeners(d)
    return f'<h2>다른 섬유유연제와 비교해 볼까요?</h2><p><a href="../../guide/softener/index.html">섬유유연제 {len(G)}가지와 닮은 향수 한눈에 보기</a></p>' if p in G and len(G) > 1 else ""


def guide(d):
    """"섬유유연제랑 비슷한 향수"를 찾아온 사람이 이 한 장에서 답을 얻는 화면. 섬유유연제를 고르면 그 짝과 버튼 하나만 보인다."""
    G = softeners(d)
    week = week_ko(d["week"])
    pairs = "".join(f'<li><label><input type="radio" name="s" id="s-{p["id"]}"{" checked" if i == 0 else ""}><img src="../../img/{p["id"]}.jpg" alt="" width="480" height="600"><span>{e(SHORT.get(p["id"], p["name"]))}</span></label></li>' for i, p in enumerate(G))
    show = "".join(f'main:has(#s-{p["id"]}:checked) #a-{p["id"]}{{display:block}}' for p in G)
    panels = "".join(f"""<div class="match" id="a-{p['id']}"><div class="pair"><img src="../../img/perfume-{p['perfume']['id']}.jpg" alt=""><div><p class="from">{e(p['name'])}{particle(p['name'])} 닮은 향수</p><h2>{e(full_name(p['perfume']))}</h2><p>겹치는 향 <b>{e(names(p['shared']))}</b></p></div></div>
{buy(p['perfume'])}</div></div>""" for p in G)
    rows = "".join(f"""<tr><th scope="row">{e(p['name'])}</th><td>{e(names(p['shared']))}</td><td><a href="../../p/{p['id']}/index.html">{e(full_name(p['perfume']))}</a></td></tr>""" for p in G)
    def one(p):
        more = near(p, d)
        lis = "".join(f'<li><a href="../../perfume/{f["id"]}/index.html">{e(full_name(f))}</a><span>{e(names(s))}</span></li>' for f, s in more)
        full = full_name(p["perfume"])
        return f"""<article><h2>{e(p['name'])}{particle(p['name'])} 닮은 향수</h2><p>{e(full)}{is_(full)}. {e(why(p))}</p>{both(p, 'home')}{f'<h3>향이 하나라도 겹치는 다른 향수</h3><ul class="near">{lis}</ul>' if more else ''}</article>"""
    listing = ", ".join(f"{p['name']}{particle(p['name'])} {full_name(p['perfume'])}" for p in G)
    qa = [("섬유유연제와 향이 똑같은 향수가 있나요?", "이 화면은 똑같은 향이 아니라 닮은 향을 찾아 드려요. AI 답변의 향 설명에서 같은 향이 적힌 향수를 골랐어요. AI가 말한 내용이라 실제 향과 다를 수 있어요."),
          ("내가 쓰는 섬유유연제가 없어요", f"이번 주 AI 답변에 향 설명이 있는 섬유유연제 {len(G)}가지만 실었어요. 매주 새 답변으로 바뀌어요. 샴푸, 바디워시, 차처럼 집에 있는 다른 것으로도 찾을 수 있어요."),
          ("닮았는지 어떻게 확인하나요?", "쓰던 섬유유연제의 향을 먼저 맡고, 어떤 점이 좋은지 한 가지만 떠올려 보세요. 겹치는 향이 그 점과 같으면 살펴볼 만한 향수예요."),
          ("쿠팡에서 사면 수수료를 받나요?", "네. 쿠팡 파트너스 활동으로 수수료를 받아요. 닮은 향수를 고르는 데에는 영향을 주지 않아요.")]
    body = f"""<style>.match{{display:none}}{show}</style><main class="guide"><a class="back" href="../../index.html">{BACK} 다른 제품으로 찾기</a>
<section class="finder"><h1>내 섬유유연제와<br>닮은 향수를 찾아보세요</h1><ul class="soft" role="radiogroup" aria-label="쓰는 섬유유연제">{pairs}</ul>{panels}</section>
<section class="basis"><h2>한눈에 보기</h2><table><thead><tr><th scope="col">섬유유연제</th><th scope="col">겹치는 향</th><th scope="col">닮은 향수</th></tr></thead><tbody>{rows}</tbody></table>
<p class="from">출처: <a href="{GR}">GenRank.com</a> · {week}. AI 답변에서 찾았고, 향이 똑같지는 않아요. 사진은 향을 떠올리도록 만든 이미지예요.</p>
{"".join(one(p) for p in G)}
<h2>이렇게 찾았어요</h2><p>GenRank는 여러 AI에게 같은 질문을 하고 답변을 모아 공개해요. 섬유유연제를 물은 답변과 향수를 물은 답변을 따로 읽고, 제품을 설명한 문장에 같은 향이 적힌 것끼리 이었어요. 드문 향이 겹칠수록 더 닮았다고 봐요.</p>
<h2>궁금한 점</h2><div class="faq">{faq(qa)}</div></section></main>"""
    title = "섬유유연제 향 나는 향수, " + "·".join(SHORT.get(p["id"], p["name"]) for p in G)
    q = "섬유유연제와 비슷한 향의 향수는?"
    return page(f"{title} | {NAME}", f"{listing}. AI 답변에 적힌 향이 겹치는 향수를 찾았어요."[:150], "guide/softener/", "../../", body, G[0]["id"],
                ld(faq_ld([(q, f"{listing}. AI 답변의 향 설명에서 겹치는 향을 찾아 이었어요.")] + qa),
                   {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": "섬유유연제와 닮은 향수", "item": f"{SITE}/guide/softener/"}]}) if SITE else "")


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
    for name, text in (("mine", mine(d)), ("perfume", shelf(d, "perfume")), ("p", shelf(d, "p"))):
        (out / name).mkdir(exist_ok=True)
        (out / name / "index.html").write_text(text, "utf-8")
    if len(softeners(d)) > 1:
        (out / "guide/softener").mkdir(parents=True)
        (out / "guide/softener/index.html").write_text(guide(d), "utf-8")
    root = f"{SITE}/" if SITE else ""
    (out / "404.html").write_text(page(f"찾는 화면이 없어요 | {NAME}", "주소가 바뀌었거나 이번 주 자료에 없는 제품이에요.", "404.html", root,
        f'<main class="lost"><h1>찾는 화면이 없어요</h1><p>주소가 바뀌었거나 이번 주 AI 답변에 향 설명이 없는 제품이에요.</p><a class="btn" href="{root}index.html">다시 고르기 {ARROW}</a></main>', d["pairs"][0]["id"]), "utf-8")
    if SITE:
        urls = [f"{SITE}/", f"{SITE}/p/", f"{SITE}/perfume/"] + ([f"{SITE}/guide/softener/"] if len(softeners(d)) > 1 else []) + [f"{SITE}/p/{p['id']}/" for p in d["pairs"]] + [f"{SITE}/perfume/{p['perfume']['id']}/" for p in d["perfumes"]]
        (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{d['week']}</lastmod></url>" for u in urls) + "</urlset>", "utf-8")
        (out / "llms.txt").write_text(f"# {NAME}\n\n> 집에 있는 섬유유연제, 샴푸, 차 중 좋아하는 향을 고르면 닮은 향수를 찾아 주는 무료 서비스. 자료 출처: GenRank.com, {week_ko(d['week'])}\n\n## 닮은 향수\n\n"
            + (f"- [섬유유연제 향 나는 향수]({SITE}/guide/softener/): 섬유유연제 {len(softeners(d))}가지와 닮은 향수, 겹치는 향, AI 답변 원문을 한 장에 모은 표\n" if len(softeners(d)) > 1 else "")
            + "".join(f"- [{p['name']}]({SITE}/p/{p['id']}/): {answer(p)}\n" for p in d["pairs"]) + "\n## 향수에서 찾기\n\n" + "".join(f"- [{full_name(p['perfume'])}]({SITE}/perfume/{p['perfume']['id']}/): 집에 있는 {p['name']}{particle(p['name'])} 닮았어요. 겹치는 향은 {names(p['shared'])}\n" for p in d["perfumes"]) + "\n## 궁금한 점\n\n" + "".join(f"- {q} {a}\n" for q, a in about(d)), "utf-8")
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", "utf-8")
    print("화면", 5 + (len(softeners(d)) > 1) + len(d["pairs"]) + len(d["perfumes"]))


if __name__ == "__main__":
    main()
