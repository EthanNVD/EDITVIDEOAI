"""Render lớp hiệu ứng HyperFrames (HTML + GSAP/Three.js) thành video trong suốt (MOV ProRes 4444)
để render.py đặt chồng lên video chính.

script.json:
  "hf": [
    {"template": "the-san-pham-3d", "start": 0.0,
     "vars": {"image": "@product", "headline": "LƯNG THUN CO GIÃN", "sub": "khoá YKK chắc chắn"}},
    {"template": "the-uu-dai", "start": 12.4, "vars": {"big": "4 MÀU", "label": "be · xám · đen · navy"}}
  ]
"@product" = ảnh sản phẩm trong thư mục sản phẩm; "@logo" = logo hãng; đường dẫn khác = file ảnh bất kỳ.
Kết quả được cache theo (template + vars): đổi chữ mới render lại.

Chạy tay để thử:  python tools/hf.py <template> <out.mov> '{"big":"4 MÀU"}'
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HF = ROOT / "hf"
TEMPLATES = HF / "templates"
LIBS = {"gsap.min.js": HF / "node_modules/gsap/dist/gsap.min.js",
        "three.module.js": HF / "node_modules/three/build/three.module.js",
        "three.core.js": HF / "node_modules/three/build/three.core.js"}
FONTS = ["seguibl.ttf", "segoeuib.ttf"]
IMAGE_KEYS = ("image", "logo", "photo")


def _npx() -> str:
    for name in ("npx.cmd", "npx"):
        p = shutil.which(name)
        if p:
            return p
    raise RuntimeError("Không thấy npx (Node.js). Cài Node.js 22.19+ rồi chạy lại.")


def _resolve_image(val: str, script: dict | None) -> Path | None:
    pdir = None
    if script and script.get("product_dir"):
        pdir = Path(script["product_dir"])
        pdir = pdir if pdir.is_absolute() else ROOT / pdir
    if val == "@product" and pdir:
        for p in sorted(pdir.glob("anh_san_pham.*")) + sorted(pdir.glob("*.jpg")) + sorted(pdir.glob("*.png")):
            if not p.stem.startswith("logo"):
                return p
    if val == "@logo" and pdir:
        for p in sorted(pdir.glob("logo*.*")):
            return p
    p = Path(val)
    p = p if p.is_absolute() else ROOT / p
    return p if p.exists() else None


def build(template: str, vars_: dict, work: Path, script: dict | None = None) -> Path:
    src = TEMPLATES / template
    if not (src / "index.html").exists():
        raise ValueError(f"Không có template HyperFrames '{template}' trong {TEMPLATES}")
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(src, work)
    (work / "lib").mkdir(exist_ok=True)
    for name, p in LIBS.items():
        shutil.copy(p, work / "lib" / name)
    fdir = work / "assets" / "fonts"
    fdir.mkdir(parents=True, exist_ok=True)
    for f in FONTS:
        for base in (ROOT / "assets" / "fonts", Path("C:/Windows/Fonts")):
            if (base / f).exists():
                shutil.copy(base / f, fdir / f)
                break
    out_vars = {}
    for k, v in vars_.items():
        if isinstance(v, str) and (k in IMAGE_KEYS or v.startswith("@")):
            img = _resolve_image(v, script)
            if img is None:
                raise FileNotFoundError(f"HyperFrames: không tìm thấy ảnh cho {k}={v}")
            dst = work / "assets" / f"{k}{img.suffix.lower()}"
            shutil.copy(img, dst)
            v = f"assets/{dst.name}"
        out_vars[k] = v
    (work / "vars.json").write_text(json.dumps(out_vars, ensure_ascii=False), encoding="utf-8")
    return work


def render(template: str, vars_: dict, out: Path, script: dict | None = None, work: Path | None = None) -> Path:
    work = work or out.with_suffix("")
    build(template, vars_, work, script)
    cmd = [_npx(), "--prefix", str(HF), "hyperframes", "render", str(work), "--format", "mov", "--fps", "30",
           "--quality", "standard", "--workers", "1", "--low-memory-mode", "--quiet",
           "--variables-file", str(work / "vars.json"), "-o", str(out)]
    print(f"  HyperFrames: render {template} -> {out.name} (máy yếu: 1–3 phút)")
    subprocess.run(cmd, check=True)
    return out


def render_overlay(item: dict, project: Path, script: dict) -> Path:
    tpl = item["template"]
    vars_ = item.get("vars", {})
    tpl_hash = hashlib.sha1((TEMPLATES / tpl / "index.html").read_bytes()).hexdigest()[:8]
    key = hashlib.sha1(json.dumps([tpl, vars_, tpl_hash], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
    cache = project / "cache" / "hf"
    cache.mkdir(parents=True, exist_ok=True)
    out = cache / f"{tpl}_{key}.mov"
    if out.exists():
        return out
    return render(tpl, vars_, out, script, cache / f"{tpl}_{key}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    v = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    render(sys.argv[1], v, Path(sys.argv[2]).resolve())
