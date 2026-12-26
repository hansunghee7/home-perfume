import json, pathlib, re, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from match import scents

D = json.loads((ROOT / "data/pairs.json").read_text("utf-8"))


class T(unittest.TestCase):
    def test_shared_scents_are_in_both_quotes(self):
        for p in D["pairs"] + D["perfumes"]:
            self.assertTrue(p["shared"], p["name"])
            for s in p["shared"]:
                self.assertIn(s, scents(p["perfume"]["quote"]["text"]))
                self.assertIn(s, scents(p["quote"]["text"]) if p["quote"] else [p["name"]])

    def test_quotes_are_verbatim(self):
        """저장본이 있을 때만: 인용은 꾸밈 기호를 뺀 답변 원문에 그대로 있어야 한다."""
        raw = list((ROOT / "raw").glob("*.json"))
        if not raw:
            self.skipTest("답변 원문은 저장소에 없다")
        from match import clean, lines
        text = "\n".join(clean(l) for *_, ls in lines(raw) for l in ls)
        for p in D["pairs"] + D["perfumes"]:
            for q in filter(None, (p["quote"], p["perfume"]["quote"])):
                self.assertIn(q["text"], text)

    def test_weekly_fetch_reads_every_question_we_quote(self):
        from fetch import ASK
        used = {q["slug"] for p in D["pairs"] + D["perfumes"] for q in (p["quote"], p["perfume"]["quote"]) if q}
        self.assertLessEqual(used, set(sum(ASK.values(), [])))

    def test_no_claim_beyond_the_quotes(self):
        """근거 문장에 향이 있다는 것만 말한다. 다른 향수에는 없다는 말은 이 자료로 할 수 없다."""
        for f in (ROOT / "dist").rglob("index.html"):
            self.assertNotRegex(f.read_text("utf-8"), "개에만 있|향이 없는 향수", f)

    def test_api_error_is_told_on_screen(self):
        """GenRank가 500을 보내면 자료는 그대로 두고 화면에 알릴 표시를 남긴다."""
        import tempfile, urllib.error
        from unittest import mock
        import fetch
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "data").mkdir()
            old = (ROOT / "data/pairs.json").read_text("utf-8")
            (root / "data/pairs.json").write_text(old, "utf-8")
            err = urllib.error.HTTPError("u", 500, "x", {}, None)
            with mock.patch.object(fetch, "ROOT", root), mock.patch.dict("os.environ", GENRANK_API_KEY="x"), mock.patch("urllib.request.urlopen", side_effect=err):
                fetch.run()
            self.assertIn("500", json.loads((root / "data/status.json").read_text("utf-8"))["failed"])
            self.assertEqual((root / "data/pairs.json").read_text("utf-8"), old)
        self.assertIn("'stuck' in document.body.dataset", (ROOT / "site/app.js").read_text("utf-8"))

    def test_facts_add_up(self):
        f = D["facts"]
        self.assertTrue(f["few"][0]["n"] <= f["reach"] <= sum(x["n"] for x in f["few"]))
        self.assertLessEqual(f["reach"], f["perfumes"])
        self.assertLessEqual(f["homely"], f["asked"])
        self.assertGreaterEqual(f["perfumes"], len(D["perfumes"]))

    def test_every_quote_and_number_links_to_genrank(self):
        for f in (ROOT / "dist").rglob("index.html"):
            h = f.read_text("utf-8")
            links = set(re.findall(r"genrank\.com/ko-kr/q/([a-z0-9-]+)", h))
            self.assertTrue(links and links <= set(D["questions"]), f)
        h = (ROOT / "dist/index.html").read_text("utf-8")
        self.assertEqual(h.count('class="q"'), h.count("<blockquote>") + len(D["perfumes"]))

    def test_every_page_has_one_button_and_source(self):
        for f in (ROOT / "dist").rglob("index.html"):
            h = f.read_text("utf-8")
            # 고르는 화면은 짝마다 버튼이 하나씩 있고, 고른 짝만 보인다
            seen = re.split(r'(?=<div class="match")', h.split('<section class="basis">')[0])[1:] or [h]
            for part in seen:
                self.assertEqual(part.count('class="btn"'), 1, f)
            self.assertEqual(h.count('class="btn"'), len(seen), f)
            if len(seen) > 1:
                self.assertIn(".match{display:none}", h, f)
                self.assertEqual(len(re.findall(r'type="radio"[^>]* checked', h)), 1, f)
                for i in re.findall(r'<div class="match" id="a-([^"]+)"', h):
                    self.assertIn(f"main:has(#s-{i}:checked) #a-{i}{{display:block}}", h, f)
            self.assertIn("출처: ", h)
            self.assertNotIn("GENRANK_API_KEY", h)
            for img in re.findall(r'src="([^"]+\.jpg)"', h):
                self.assertTrue((f.parent / img).resolve().exists(), img)

    def test_paid_links_come_with_notice(self):
        from build import NOTICE, PAID
        self.assertEqual(len(PAID), len(set(PAID.values())), "같은 링크를 두 향수에 썼다")
        for u in PAID.values():
            self.assertRegex(u, r"^https://link\.coupang\.com/a/[A-Za-z0-9]+$")
        for f in (ROOT / "dist").rglob("index.html"):
            h = f.read_text("utf-8")
            if "link.coupang.com" in h:
                self.assertLess(h.index(NOTICE), h.index("link.coupang.com"), f)
            else:
                self.assertNotIn(NOTICE, h, f)


if __name__ == "__main__":
    unittest.main()
