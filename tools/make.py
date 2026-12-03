"""Lệnh chính của bộ edit video bán hàng (chạy từ thư mục gốc dự án, bằng .venv\\Scripts\\python.exe).

  python tools/make.py setup                          # 1 lần: SFX/nhạc, font, model nhận diện mặt
  python tools/make.py scan <thư mục vào>             # liệt kê video và trạng thái (chưa làm / có kịch bản / xong)
  python tools/make.py lay-sp <thư mục video thô>   # bước 0: lấy thông tin sản phẩm từ file link trong thư mục
  python tools/make.py new <video> [--product <SanPham/..>] [--out <thư mục ra>] [--strength 1.0] [--no-face]
        # chuẩn hoá 9:16 + chỉnh sáng/màu/da -> master.mp4, ảnh lưới chọn cảnh, nhận dạng lời nói, clip.json
  python tools/make.py plan <work/...>                # bốc đề bài sáng tạo ngẫu nhiên, tránh lặp (plan.json)
  python tools/make.py render <work/...>              # dựng video từ script.json
  python tools/make.py render-all <thư mục vào>       # dựng mọi dự án đã có script.json mà chưa có video
  python tools/make.py check <work/...>               # xuất ảnh kiểm tra 8 khung của video đã dựng
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import sfx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORK, OUT, PRODUCTS = ROOT / "work", ROOT / "dau-ra", ROOT / "SanPham"
PY = sys.executable
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm"}
FONTS = ["seguibl.ttf", "segoeuib.ttf", "seguisym.ttf", "arialbd.ttf", "arial.ttf"]
YUNET_URL = ("https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/"
             "face_detection_yunet_2023mar.onnx")


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()


def setup():
    sfx.main()
    fdir = ROOT / "assets" / "fonts"
    fdir.mkdir(parents=True, exist_ok=True)
    for f in FONTS:
        src = Path("C:/Windows/Fonts") / f
        if src.exists() and not (fdir / f).exists():
            shutil.copy(src, fdir / f)
    m = ROOT / "assets" / "models" / "face_detection_yunet_2023mar.onnx"
    if not m.exists():
        m.parent.mkdir(parents=True, exist_ok=True)
        print("tải model nhận diện mặt YuNet (OpenCV Zoo, ~230 KB)")
        try:
            urllib.request.urlretrieve(YUNET_URL, m)
        except Exception as e:  # không có mạng: grade.py tự dùng Haar có sẵn trong OpenCV
            print(f"  không tải được ({e}); sẽ dùng bộ dò mặt Haar dự phòng")
    print("setup xong")


def videos(folder: Path):
    for c in sorted(folder.rglob("*")):
        if c.is_file() and c.suffix.lower() in VIDEO_EXT and "work" not in c.parts and "dau-ra" not in c.parts:
            yield c


MAP_FILE = "ghep-san-pham.json"  # trong thư mục video thô: {"<tên file video>": "<tên thư mục SanPham>"}


def find_product(clip: Path) -> Path | None:
    """Ghép video với thư mục sản phẩm: ghep-san-pham.json cạnh video, video nằm trong SanPham/<sp>/...,
    hoặc thư mục cha trùng tên sản phẩm."""
    clip = clip.resolve()
    mf = clip.parent / MAP_FILE
    if mf.exists():
        m = json.loads(mf.read_text(encoding="utf-8"))
        name = m.get(clip.name) or m.get(clip.stem)
        if name:
            p = Path(name) if Path(name).is_absolute() else PRODUCTS / name
            if p.exists():
                return p
    for parent in clip.parents:
        if (parent / "thong_tin_san_pham.md").exists():
            return parent
    if PRODUCTS.exists():
        names = {slug(clip.parent.name), slug(clip.stem)}
        for p in PRODUCTS.iterdir():
            core = re.sub(r"^\d+_", "", slug(p.name))
            if p.is_dir() and any(n and (core in n or n in core) for n in names):
                return p
    return None


def project_dir(clip: Path, product: Path | None) -> Path:
    group = product.name if product else slug(clip.parent.name) or "khac"
    return WORK / group / slug(clip.stem)


def scan(folder: Path):
    todo = 0
    for c in videos(folder):
        prod = find_product(c)
        proj = project_dir(c, prod)
        sj = proj / "script.json"
        done = False
        if sj.exists():
            s = json.loads(sj.read_text(encoding="utf-8"))
            out_dir = Path(s["out_dir"]) if s.get("out_dir") else OUT / s["product"]
            done = (out_dir / f"{proj.name}.mp4").exists()
        state = "XONG" if done else ("có kịch bản" if sj.exists() else ("đã chuẩn bị" if (proj / "clip.json").exists() else "CHƯA LÀM"))
        todo += not done
        print(f"[{state}] {c}  ->  sản phẩm: {prod.name if prod else 'CHƯA GHÉP'}")
    print(f"Còn {todo} video cần làm")


def contact_sheets(master: Path, proj: Path, dur: float):
    font = ROOT / "assets" / "fonts" / "arialbd.ttf"
    shutil.copy(font if font.exists() else Path("C:/Windows/Fonts/arialbd.ttf"), proj / "f.ttf")
    vf = ("fps=2,scale=180:320,drawtext=fontfile=f.ttf:text='%{pts\\:hms}':x=4:y=4:fontsize=20:"
          "fontcolor=yellow:box=1:boxcolor=black@0.6,tile=10x8")
    sheets = []
    start, i = 0.0, 1
    while start < dur:  # 80 khung = 40 giây mỗi tấm
        name = "sheet.jpg" if i == 1 else f"sheet{i}.jpg"
        cmd = ["ffmpeg", "-v", "error", "-y"]
        if start:
            cmd += ["-ss", f"{start}"]
        subprocess.run(cmd + ["-i", str(master), "-vf", vf if not start else vf.replace("%{pts\\:hms}", f"%{{pts\\:hms\\:{start}}}"),
                              "-frames:v", "1", name], cwd=proj, check=True)
        sheets.append(name)
        start += 40
        i += 1
    (proj / "f.ttf").unlink()
    return sheets


def new(clip: Path, product: Path | None, out_dir: Path | None, strength: float, no_face: bool):
    clip = clip.resolve()
    product = product.resolve() if product else find_product(clip)
    proj = project_dir(clip, product)
    proj.mkdir(parents=True, exist_ok=True)
    master = proj / "master.mp4"
    print(f"1/3 chuẩn hoá 9:16 + cân sáng/màu + làm mịn da -> {master}")
    args = [PY, str(ROOT / "tools" / "grade.py"), str(clip), str(master), "--strength", str(strength),
            "--report", str(proj / "grade.json")]
    if no_face:
        args.append("--no-face")
    subprocess.run(args, check=True)
    dur = render.probe_duration(master)
    print("2/3 ảnh lưới chọn cảnh")
    sheets = contact_sheets(master, proj, dur)
    print("3/3 nhận dạng lời nói")
    subprocess.run([PY, str(ROOT / "tools" / "transcribe.py"), str(master), str(proj)], check=True)
    tr = json.loads((proj / "transcript.json").read_text(encoding="utf-8"))
    info = ""
    if product and (product / "thong_tin_san_pham.md").exists():
        info = (product / "thong_tin_san_pham.md").read_text(encoding="utf-8")
    logo = next((str(p) for p in sorted(product.glob("logo*.*"))), None) if product else None
    meta = {"clip": str(clip), "master": str(master), "duration": round(dur, 2),
            "product": product.name if product else None, "product_dir": str(product) if product else None,
            "logo": logo, "has_speech": tr["has_speech"], "speech_ratio": tr["speech_ratio"],
            "sheets": sheets, "out_dir": str(out_dir.resolve()) if out_dir else None, "info": info}
    (proj / "clip.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDự án: {proj}\nThời lượng: {dur:.1f}s | Có thoại: {'CÓ' if tr['has_speech'] else 'KHÔNG'}"
          f" | Sản phẩm: {product.name if product else 'CHƯA GHÉP — tự ghép theo ảnh hoặc ghi product_dir'}"
          f" | Logo: {'có' if logo else 'KHÔNG (sẽ không chèn logo)'}\n"
          f"Xem {', '.join(sheets)} + transcript.txt rồi viết script.json (playbook/script-format.md)")


LINK_RE = re.compile(r"https?://\S+")
# ưu tiên bản skill nằm trong dự án (đi kèm git, dùng được ở máy khác), không có thì lấy bản trong ~/.claude
_FETCH_REL = Path("skills") / "lay-thong-tin-san-pham" / "scripts" / "fetch_products.ps1"
FETCH = next((p for p in (ROOT / ".claude" / _FETCH_REL, Path.home() / ".claude" / _FETCH_REL) if p.exists()),
             ROOT / ".claude" / _FETCH_REL)


def lay_sp(folder: Path):
    """Bước 0: tìm file chứa link sản phẩm trong thư mục video thô (txt/csv/md) và chạy script của skill
    lay-thong-tin-san-pham. Sau đó Claude xem ảnh + viết thong_tin_san_pham.md cho thư mục 'ok'
    (theo skill), rồi ghi ghep-san-pham.json để ghép từng video với sản phẩm của nó."""
    files = [p for p in sorted(folder.iterdir()) if p.is_file() and p.suffix.lower() in (".txt", ".csv", ".md")
             and LINK_RE.search(p.read_text(encoding="utf-8", errors="ignore"))]
    if not files:
        print(f"Không thấy file link sản phẩm trong {folder} (cần .txt/.csv/.md có link).")
        return
    if not FETCH.exists():
        raise SystemExit(f"Không thấy script của skill lay-thong-tin-san-pham: {FETCH}")
    print("File link:", ", ".join(p.name for p in files))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(FETCH),
                    "-OutDir", str(PRODUCTS)] + [str(p) for p in files], check=True)
    todo = [p.name for p in PRODUCTS.iterdir() if p.is_dir() and (p / "meta.json").exists()
            and not (p / "thong_tin_san_pham.md").exists()]
    if todo:
        print("Cần viết thong_tin_san_pham.md (xem ảnh, theo skill lay-thong-tin-san-pham):", ", ".join(todo))
    if not (folder / MAP_FILE).exists():
        print(f"Chưa có {folder / MAP_FILE}: nghe/xem từng video rồi ghi {{\"<file video>\": \"<thư mục SanPham>\"}}")


def render_all(folder: Path):
    for c in videos(folder):
        proj = project_dir(c, find_product(c))
        sj = proj / "script.json"
        if not sj.exists():
            continue
        s = json.loads(sj.read_text(encoding="utf-8"))
        out_dir = Path(s["out_dir"]) if s.get("out_dir") else OUT / s["product"]
        if not (out_dir / f"{proj.name}.mp4").exists():
            render.render(proj)


def check(proj: Path):
    proj = proj.resolve()
    s = json.loads((proj / "script.json").read_text(encoding="utf-8"))
    out_dir = Path(s["out_dir"]) if s.get("out_dir") else OUT / s["product"]
    video = out_dir / f"{proj.name}.mp4"
    dur = render.probe_duration(video)
    times = [0.2, 1.5, 3.0] + [dur * k / 6 for k in range(2, 6)] + [dur - 0.5]
    sel = "+".join(f"eq(n\\,{int(t * 30)})" for t in times)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"select='{sel}',scale=270:480,tile=8x1", "-fps_mode", "vfr", "-frames:v", "1",
                    str(proj / "check.jpg")], check=True)
    print(f"{proj / 'check.jpg'}  (video {dur:.1f}s, khung tại {', '.join(f'{t:.1f}' for t in times)}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("cmd")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--product")
    ap.add_argument("--out")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--no-face", action="store_true")
    a = ap.parse_args()
    if a.cmd == "setup":
        setup()
    elif a.cmd == "scan":
        scan(Path(a.path))
    elif a.cmd == "lay-sp":
        lay_sp(Path(a.path))
    elif a.cmd == "new":
        new(Path(a.path), Path(a.product) if a.product else None, Path(a.out) if a.out else None,
            a.strength, a.no_face)
    elif a.cmd == "render":
        render.render(Path(a.path))
    elif a.cmd == "render-all":
        render_all(Path(a.path))
    elif a.cmd == "check":
        check(Path(a.path))
    elif a.cmd == "plan":
        import variety
        print(variety.brief(variety.plan(Path(a.path).resolve())))
    else:
        print(__doc__)
