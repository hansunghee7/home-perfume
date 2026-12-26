"""만든 사진(이 PC에서 돌린 FLUX.2 klein 4B)을 화면용으로 줄인다. 어떤 장을 골랐는지 PICK에 남긴다."""
import json, pathlib, sys
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]); OUT = ROOT / "site/img"
PICK = {"downy": 23, "black-tea": 21, "green-tea": 22, "persil": 22}  # 다시 만든 사진의 번호. 없으면 11번
D = json.loads((ROOT / "data/pairs.json").read_text("utf-8"))
for n in [p["id"] for p in D["pairs"]] + [f"perfume-{p['perfume']['id']}" for p in D["perfumes"]]:
    im = Image.open(SRC / f"{n}_{PICK.get(n, 11)}.png").convert("RGB")
    im.save(OUT / f"{n}.jpg", quality=86, optimize=True, progressive=True)
