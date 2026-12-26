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

    def test_rare_counts(self):
        for p in D["pairs"] + D["perfumes"]:
            k, n = p["rare"]
            self.assertTrue(1 <= k <= n and n >= len(D["perfumes"]), p["name"])

    def test_every_page_has_one_button_and_source(self):
        for f in (ROOT / "dist").rglob("index.html"):
            h = f.read_text("utf-8")
            self.assertEqual(h.count('class="btn"'), 1, f)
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
