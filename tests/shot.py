"""만든 화면을 휴대폰·PC 크기에서 눌러 보며 확인한다: 버튼이 첫 화면에 보이는지, 제품마다 제 결과로 가는지."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data/pairs.json").read_text("utf-8")); OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(exist_ok=True); bad = []
home = (ROOT / "dist/index.html").as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for tag, w, h, m in (("m", 390, 844, True), ("s", 360, 640, True), ("pc", 1280, 800, False)):
        if sys.argv[2:] and tag not in sys.argv[2:]: continue
        c = b.new_context(viewport=dict(width=w, height=h), device_scale_factor=2 if m else 1, has_touch=m, is_mobile=m); g = c.new_page()
        g.on("pageerror", lambda x: bad.append(("오류", str(x))))
        def seen(where):
            r = g.locator(".btn").bounding_box()
            if r["y"] + r["height"] > h or r["y"] < 0: bad.append((tag, where, "버튼이 첫 화면 밖", r))
            if g.evaluate("document.documentElement.scrollWidth>innerWidth"): bad.append((tag, where, "가로 넘침"))
        g.goto(home); g.wait_for_timeout(300); seen("홈"); g.screenshot(path=OUT / f"{tag}_home.png")
        for i, x in enumerate(D["pairs"]):
            g.goto(home); g.locator(".row").nth(i).click(); g.locator(".btn").click(); g.wait_for_load_state()
            t = g.locator("h1").inner_text()
            if x["perfume"]["name"] not in t: bad.append((tag, x["name"], t))
            seen(x["name"])
            if i in (0, 2, 7, 9): g.screenshot(path=OUT / f"{tag}_r{i}.png", full_page=i == 0 and m)
            g.locator(".back").click(); g.wait_for_load_state()
            if g.locator("input:checked").get_attribute("value") != x["id"]: bad.append((tag, x["name"], "고른 것이 남지 않음"))
        for i, x in enumerate(D["perfumes"]):
            f = x["perfume"]["id"]
            g.goto(home); g.locator(f'.cards a[href="perfume/{f}/index.html"]').click(); g.wait_for_load_state()
            if g.locator("img").evaluate_all("a=>a.some(i=>!i.naturalWidth)"): bad.append((tag, f, "깨진 사진"))
            if x["name"] not in g.locator("h1").inner_text(): bad.append((tag, f, "다른 제품"))
            seen("거꾸로 " + f)
            if i in (0, 5): g.screenshot(path=OUT / f"{tag}_q{i}.png")
            g.locator(".back").click(); g.wait_for_load_state()
        g.goto(home); g.locator("#perfume").scroll_into_view_if_needed(); g.evaluate("document.querySelector('#perfume').scrollIntoView()"); g.wait_for_timeout(500); g.screenshot(path=OUT / f"{tag}_more.png"); g.locator(".cards").screenshot(path=OUT / f"{tag}_cards.png")
        # 화면이 뜻대로 안 될 때: 인터넷 끊김, 자료가 지난주에 머묾, 사진 실패, 느린 이동
        bar = g.locator(".status")
        def told(where, word):
            g.wait_for_timeout(200)
            if not bar.is_visible() or word not in bar.inner_text(): bad.append((tag, where, "안내가 안 보임"))
        g.goto(home)
        if bar.is_visible(): bad.append((tag, "평소에 안내가 보임", bar.inner_text()))
        g.locator("#found").screenshot(path=OUT / f"{tag}_found.png"); g.goto(home)
        c.set_offline(True); told("끊김", "끊겼어요"); g.locator(".btn").click(); g.wait_for_timeout(200)
        if g.url != home: bad.append((tag, "끊겼는데 화면을 떠남"))
        g.screenshot(path=OUT / f"{tag}_offline.png"); c.set_offline(False); g.wait_for_timeout(200)
        if bar.is_visible(): bad.append((tag, "다시 연결됐는데 안내가 남음"))
        g.add_init_script("const N=Date.now;Date.now=()=>N()+40*864e5"); g.goto(home); told("오래된 자료", "주 자료를")
        g.route("**/downy.jpg", lambda r: r.abort()); g.goto((ROOT / "dist/p/downy/index.html").as_uri()); g.wait_for_timeout(300)
        if not g.locator(".top .nophoto").is_visible(): bad.append((tag, "사진 실패 안내가 없음"))
        g.screenshot(path=OUT / f"{tag}_nophoto.png")
        g.unroute("**/downy.jpg"); g.evaluate("dispatchEvent(new Event('online'))"); g.wait_for_timeout(500)
        if g.locator(".nophoto").count() or not g.locator(".top img").first.is_visible(): bad.append((tag, "연결된 뒤 사진을 다시 받지 못함"))
        c.close()
    b.close()
print("문제", len(bad), *bad, sep="\n")
