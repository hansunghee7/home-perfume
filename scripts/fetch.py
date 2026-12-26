"""GenRank API v2에서 짝을 찾는 데 쓰는 질문의 이번 주 답변만 읽는다. 키는 환경 변수 GENRANK_API_KEY.

새 주가 아니면 아무것도 바꾸지 않는다. 답변 전문(raw/)은 저장소에 올리지 않는다.
"""
import json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import match

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://www.genrank.com/api/v2"
ASK = {
    "h_home": ["home-cleaning-best-fabric-softener", "home-cleaning-best-laundry-detergent", "beauty-bath-best-general", "beauty-bath-best-body-wash",
               "beauty-haircare-best-general", "home-decor-best-lighting-candle"],
    "r_perfume": ["beauty-fragrance-best-general", "beauty-fragrance-best-niche-fragrance", "beauty-fragrance-best-scent-family",
                  "beauty-fragrance-best-seasonal-fragrance", "beauty-fragrance-best-seasonal-fragrance-2", "perfumes-someone-buying-first-fragrance-ko"],
    "r_perfume_more": ["beauty-fragrance-best-perfume-types", "beauty-fragrance-best-solid-perfume"],
}
ENOUGH = 6  # 짝이 이보다 적으면 지난주 화면을 그대로 둔다


def call(path, **q):
    req = urllib.request.Request(f"{BASE}{path}?{urllib.parse.urlencode(dict(q, language='ko'))}",
                                 headers={"Authorization": f"Bearer {os.environ['GENRANK_API_KEY']}", "User-Agent": "home-perfume/1.0"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = json.loads(r.read())
            time.sleep(6.5)  # 기본 한도 분당 10회
            return body
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise SystemExit(f"GenRank 응답 {e.code} ({path})")
            time.sleep(int(e.headers.get("Retry-After") or 60))
    raise SystemExit(f"GenRank가 계속 응답하지 않는다 ({path})")


def main():
    out = ROOT / "data/pairs.json"
    last = json.loads(out.read_text("utf-8")) if out.exists() else dict(week="", perfumes=[])
    have = last["week"]
    week = max(r["week_start"] for r in call("/runs")["runs"] if r["status"] == "completed" and r["scope"] == "national")
    if week <= have and "--force" not in sys.argv:
        return print("새 주가 아니다", have)
    raw = ROOT / "raw/weekly"
    raw.mkdir(parents=True, exist_ok=True)
    for name, slugs in ASK.items():
        body = call("/questions/results", slugs=",".join(slugs))
        old = [r["question"]["slug"] for r in body["results"] if r["week_start"] != week]
        if old:
            sys.exit(f"아직 지난주 답변이 섞여 있어 다음에 다시 읽는다: {old}")
        (raw / f"{name}.json").write_text(json.dumps(body, ensure_ascii=False), "utf-8")
    d = match.build(raw)
    if len(d["pairs"]) < ENOUGH:
        sys.exit(f"짝이 {len(d['pairs'])}개뿐이라 지난주 화면을 그대로 둔다")
    seen = {p["perfume"]["id"] for p in last["perfumes"]}
    d["new"] = [p["perfume"]["id"] for p in d["perfumes"] if p["perfume"]["id"] not in seen] if have and week > have else last.get("new", [])
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
    print(d["week"], "짝", len(d["pairs"]))


def run():
    """새 답변을 못 받으면 까닭을 남긴다. 화면은 지난주 자료로 만들고 맨 위에 그 사실을 알린다."""
    note = ROOT / "data/status.json"
    note.unlink(missing_ok=True)
    try:
        main()
    except (SystemExit, OSError, ValueError, KeyError) as e:
        note.write_text(json.dumps(dict(failed=str(e)), ensure_ascii=False), "utf-8")
        print(f"::warning::{e}")


if __name__ == "__main__":
    run()
