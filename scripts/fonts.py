"""화면에 쓰인 글자만 남긴 글꼴을 만든다(Noto Serif KR, Noto Sans KR, OFL). FONT_DIR에 원본 두 개가 있어야 한다."""
import os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(os.environ.get("FONT_DIR", "C:/Windows/Fonts"))
chars = "".join(sorted(set("".join(p.read_text("utf-8") for x in ("*.html", "*.js") for p in (ROOT / "dist").rglob(x))) | set(map(chr, range(32, 127)))))
out = ROOT / "site/font"
out.mkdir(parents=True, exist_ok=True)
(out / "chars.txt").write_text(chars, "utf-8")
for src, dst, axis in (("NotoSerifKR-VF.ttf", "serif", "wght=500"), ("NotoSansKR-VF.ttf", "sans", "wght=400:600")):
    tmp = out / f"{dst}.ttf"
    subprocess.run([sys.executable, "-m", "fontTools.subset", SRC / src, f"--text-file={out / 'chars.txt'}", f"--output-file={tmp}"], check=True)
    subprocess.run([sys.executable, "-m", "fontTools.varLib.instancer", tmp, axis, "-o", tmp, "-q"], check=True)
    subprocess.run([sys.executable, "-m", "fontTools.subset", tmp, "--unicodes=*", "--flavor=woff2", f"--output-file={out / (dst + '.woff2')}"], check=True)
    tmp.unlink()
(out / "chars.txt").unlink()
