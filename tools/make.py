"""Lệnh chính của bộ edit video bán hàng (chạy từ thư mục gốc dự án, bằng .venv\\Scripts\\python.exe).

  python tools/make.py kiem-tra                       # máy đã cài đủ chưa (python, ffmpeg, node, model, giọng, GPU)
  python tools/make.py soat <work/...>                # soát script.json TRƯỚC khi lồng giọng (độ dài, số, cảnh, CTA)
  python tools/make.py setup                          # 1 lần: SFX/nhạc, font, model nhận diện mặt
  python tools/make.py lo <thư mục video thô>         # CẢ LÔ: link -> sản phẩm -> chuẩn bị -> ghép -> đề bài -> render
                                                      # -> dau-ra/<lô>/<sản phẩm>/ (chạy lại = làm tiếp chỗ dở)
  python tools/make.py lo <thư mục> --day-chuyen      # DÂY CHUYỀN: chạy nền; kịch bản nào xong là lồng giọng (GPU)
                                                      # rồi dựng ngay, song song với lúc Claude viết kịch bản tiếp
  python tools/make.py scan <thư mục vào>             # liệt kê video và trạng thái (chưa làm / có kịch bản / xong)
  python tools/make.py lay-sp <thư mục video thô>   # bước 0: lấy thông tin sản phẩm từ file link trong thư mục
  python tools/make.py new <video> [--product <SanPham/..>] [--out <thư mục ra>] [--strength 1.0] [--no-face]
        # ảnh lưới chọn cảnh + chỗ cắt gốc -> clip.json (chỉnh màu tắt; gốc không 9:16 thì chuẩn hoá master.mp4)
  python tools/make.py plan <work/...>                # bốc đề bài sáng tạo ngẫu nhiên, tránh lặp (plan.json)
  python tools/make.py kenh <work/...> [nguoi|khong-nguoi]  # xem/sửa KÊNH: có người mặc -> kiểu review,
                                                      # không người mặc -> kiểu MAC ARTHUR (sửa thì bốc lại đề bài)
  python tools/make.py giong <work/...>               # chỉ lồng giọng (GPU) vào cache — dây chuyền dùng
  python tools/make.py render <work/...>              # dựng video từ script.json
  python tools/make.py render-all <thư mục vào>       # dựng mọi dự án đã có script.json mà chưa có video
  python tools/make.py check <work/...>               # xuất ảnh kiểm tra 8 khung của video đã dựng
  python tools/make.py bai-hoc [xong]                 # TỰ HỌC: lỗi máy tự ghi chưa rút bài học (xong = đã ghi bài học)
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

import os
os.environ.setdefault("PYTHONIOENCODING", "utf-8")  # tiến trình con (policy_check, grade…) cũng in UTF-8
for _s in (sys.stdout, sys.stderr):  # in tiếng Việt cả khi chuyển qua ống / ghi log (Windows mặc định cp1252)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import nhat_ky  # noqa: E402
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
            out_dir = render.output_dir(s, proj)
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


def grading_on() -> bool:
    """Chỉnh màu + làm mịn da (grade.py, ~2 phút/video) đang TẮT theo shop 04/12/2026; bật lại: playbook/thu-vien.json
    "chinh_mau": true, hoặc biến môi trường EDITVIDEO_GRADE=1 (=0 để ép tắt)."""
    env = os.environ.get("EDITVIDEO_GRADE")
    if env is not None:
        return env == "1"
    lib = json.loads((ROOT / "playbook" / "thu-vien.json").read_text(encoding="utf-8"))
    return bool(lib.get("chinh_mau", False))


def display_size(clip: Path) -> tuple[int, int]:
    """Kích thước khi phát (đã tính xoay trong metadata: điện thoại hay lưu 1280x720 + xoay -90)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation", "-of", "json", str(clip)],
                         capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    rot = next((abs(int(float(d.get("rotation", 0)))) for d in st.get("side_data_list", []) if "rotation" in d), 0)
    return (h, w) if rot % 180 == 90 else (w, h)


def detect_cuts(video: Path, thr: float = 0.3) -> list[float]:
    """Chỗ cắt có sẵn trong video thô (đổi cảnh đột ngột), ~1–2 s/video. Kịch bản chọn cảnh trong một đoạn liền."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-an", "-vf",
                        f"scale=128:-2,select='gt(scene\\,{thr})',metadata=print:key=lavfi.scene_score",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [round(float(t), 2) for t in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def normalize(clip: Path, master: Path):
    """Chỉ đưa về 1080x1920 30 fps (xoay theo metadata, phủ kín rồi cắt giữa) — một lệnh ffmpeg, giải mã + nén GPU."""
    import gpu
    vf = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,fps=30,format=yuv420p"
    for hw_off in (False, True):
        cmd = ["ffmpeg", "-v", "error", "-y", *gpu.hwdec_args(hw_off), "-i", str(clip), "-map", "0:v:0", "-map", "0:a:0?",
               "-vf", vf, *gpu.master_encoder(), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(master)]
        if subprocess.run(cmd).returncode == 0:
            return
    raise SystemExit(f"Không chuẩn hoá được {clip}")


def new(clip: Path, product: Path | None, out_dir: Path | None, strength: float, no_face: bool):
    clip = clip.resolve()
    product = product.resolve() if product else find_product(clip)
    proj = project_dir(clip, product)
    proj.mkdir(parents=True, exist_ok=True)
    master = proj / "master.mp4"
    if grading_on():
        print(f"1/2 chuẩn hoá 9:16 + cân sáng/màu + làm mịn da -> {master}")
        args = [PY, str(ROOT / "tools" / "grade.py"), str(clip), str(master), "--strength", str(strength),
                "--report", str(proj / "grade.json")]
        if no_face:
            args.append("--no-face")
        subprocess.run(args, check=True)
    else:
        w, h = display_size(clip)
        if abs(w / h - 9 / 16) < 0.01:  # đã dọc 9:16: render đọc thẳng video gốc (cảnh nào cũng được scale khi render)
            print(f"1/2 video gốc đã 9:16 ({w}x{h}) — không chỉnh màu, không tạo master")
            master = clip
        else:
            print(f"1/2 chuẩn hoá {w}x{h} -> 9:16 (không chỉnh màu) -> {master}")
            normalize(clip, master)
    dur = render.probe_duration(master)
    print("2/2 ảnh lưới chọn cảnh")
    sheets = contact_sheets(master, proj, dur)
    cuts = detect_cuts(master)
    edges = [0.0, *cuts, round(dur, 2)]
    doan = [f"{a:.1f}–{b:.1f}s" for a, b in zip(edges, edges[1:])]
    print(f"   đoạn liền mạch trong video gốc: {', '.join(doan)}")
    # video thô tắt tiếng (shop 04/12/2026): không nhận dạng lời; nội dung = kịch bản mới + giọng lồng
    info = ""
    if product and (product / "thong_tin_san_pham.md").exists():
        info = (product / "thong_tin_san_pham.md").read_text(encoding="utf-8")
    logo = next((str(p) for p in sorted(product.glob("logo*.*"))), None) if product else None
    import kenh
    k, ti_le = kenh.tu_do(master, dur)
    print(f"   kênh: {k} (khung có mặt người {ti_le:.0%}) — sai thì: make.py kenh <dự án> nguoi|khong-nguoi")
    meta = {"clip": str(clip), "master": str(master), "duration": round(dur, 2),
            "product": product.name if product else None, "product_dir": str(product) if product else None,
            "logo": logo, "has_speech": False, "speech_ratio": 0.0, "cuts": cuts, "doan_lien": doan,
            "sheets": sheets, "out_dir": str(out_dir.resolve()) if out_dir else None, "info": info,
            "kenh": k, "kenh_nguon": "tu-do", "ti_le_mat": ti_le}
    (proj / "clip.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDự án: {proj}\nThời lượng: {dur:.1f}s"
          f" | Sản phẩm: {product.name if product else 'CHƯA GHÉP — tự ghép theo ảnh hoặc ghi product_dir'}"
          f" | Logo: {'có' if logo else 'KHÔNG (sẽ không chèn logo)'}\n"
          f"Xem {', '.join(sheets)} rồi viết script.json (playbook/script-format.md)")


LINK_RE = re.compile(r"https?://\S+")
# ưu tiên bản skill nằm trong dự án (đi kèm git, dùng được ở máy khác), không có thì lấy bản trong ~/.claude
_FETCH_REL = Path("skills") / "lay-thong-tin-san-pham" / "scripts" / "fetch_products.ps1"
FETCH = next((p for p in (ROOT / ".claude" / _FETCH_REL, Path.home() / ".claude" / _FETCH_REL) if p.exists()),
             ROOT / ".claude" / _FETCH_REL)


def _meta_sp(pdir: Path) -> dict:
    p = pdir / "meta.json"
    try:
        return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    except ValueError:
        return {}


def sp_cua_link(url: str) -> Path | None:
    """Thư mục SanPham đã có của link này — so link gốc, link sản phẩm, các link khác từng gặp (link_khac) và mã
    sản phẩm trong link. Có rồi thì KHÔNG lấy lại, không viết lại thông tin (shop 04/12/2026)."""
    pid = re.search(r"/product/(\d+)|[?&]product_id=(\d+)", url)
    pid = (pid.group(1) or pid.group(2)) if pid else None
    for d in sorted(PRODUCTS.iterdir()) if PRODUCTS.exists() else []:
        m = _meta_sp(d)
        if url in (m.get("input_url"), m.get("product_url")) or url in (m.get("link_khac") or []) \
                or (pid and m.get("product_id") == pid):
            return d
    return None


def ghi_link_khac(pdir: Path, url: str):
    """Link rút gọn mới (vt.tiktok.com/...) của sản phẩm đã có: ghi vào meta.json để lần sau nhận ra ngay, khỏi mở mạng."""
    m = _meta_sp(pdir)
    if not m or url in (m.get("input_url"), m.get("product_url")) or url in (m.get("link_khac") or []):
        return
    m["link_khac"] = (m.get("link_khac") or []) + [url]
    (pdir / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


def lay_link(links: list[str]) -> dict[str, dict]:
    """Lấy sản phẩm cho danh sách link: link của sản phẩm đã có -> 'da_co' (không mở mạng, không làm lại); link mới mới
    chạy script của skill lay-thong-tin-san-pham. Trả {link: {status, folder, note}}."""
    out, new = {}, []
    for u in links:
        d = sp_cua_link(u)
        if d:
            out[u] = {"status": "da_co", "folder": d.name}
        elif u not in new:
            new.append(u)
    if new:
        if not FETCH.exists():
            raise SystemExit(f"Không thấy script của skill lay-thong-tin-san-pham: {FETCH}")
        print(f"   lấy {len(new)} link mới (bỏ qua {len(out)} link sản phẩm đã có)")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(FETCH),
                            "-OutDir", str(PRODUCTS)] + new, capture_output=True, text=True, encoding="utf-8")
        txt = r.stdout[r.stdout.find("["):] if "[" in r.stdout else "[]"
        try:
            rows = json.loads(txt)
        except ValueError:
            rows = []
            print(r.stdout[-800:], r.stderr[-800:])
        for row in rows if isinstance(rows, list) else [rows]:
            folder = Path(row["folder"]) if row.get("folder") else None
            if row.get("status") == "da_co" and folder and row.get("input"):
                ghi_link_khac(folder, row["input"])  # cùng sản phẩm, link chia sẻ khác
            out[row.get("input")] = {"status": row.get("status"), "folder": folder.name if folder else None,
                                     "note": row.get("note")}
    elif out:
        print(f"   {len(out)} link đều là sản phẩm đã có — không lấy lại")
    danh_sach_sp()
    return out


def danh_sach_sp():
    """SanPham/DANH-SACH.md: bảng mọi sản phẩm đã làm (ảnh, tên, link, có thông tin/logo chưa) — xem trên GitHub."""
    if not PRODUCTS.exists():
        return
    rows = ["# Sản phẩm đã làm", "", "Tự tạo bởi `make.py` (lay-sp / lo) — không sửa tay. Thông tin chi tiết: "
            "`thong_tin_san_pham.md` trong từng thư mục.", "",
            "| # | Ảnh | Sản phẩm | Link | Thông tin | Logo |", "|---|---|---|---|---|---|"]
    for d in sorted(p for p in PRODUCTS.iterdir() if p.is_dir() and (p / "meta.json").exists()):
        m = _meta_sp(d)
        anh = next((p.name for p in sorted(d.glob("anh_san_pham.*"))), None)
        img = f'<img src="{d.name}/{anh}" width="80">' if anh else ""
        ten = re.sub(r"\s+", " ", str(m.get("title") or d.name)).replace("|", "/").strip()
        ten = ten.replace("[", "(").replace("]", ")")  # [DEAL] trong tên làm hỏng link markdown
        link = m.get("product_url") or m.get("input_url") or ""
        so = d.name.split("_", 1)[0]
        rows.append(f"| {so} | {img} | [{ten}]({d.name}/) | {f'[mở]({link})' if link else ''} | "
                    f"{'có' if (d / 'thong_tin_san_pham.md').exists() else 'CHƯA'} | "
                    f"{'có' if any(d.glob('logo.*')) else ''} |")
    (PRODUCTS / "DANH-SACH.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def lay_sp(folder: Path):
    """Bước 0: tìm file chứa link sản phẩm trong thư mục video thô (txt/csv/md) và lấy sản phẩm cho link MỚI (link của
    sản phẩm đã có thì bỏ qua). Sau đó Claude xem ảnh + viết thong_tin_san_pham.md cho thư mục 'ok'
    (theo skill), rồi ghi ghep-san-pham.json để ghép từng video với sản phẩm của nó."""
    files = [p for p in sorted(folder.iterdir()) if p.is_file() and p.suffix.lower() in (".txt", ".csv", ".md")
             and LINK_RE.search(p.read_text(encoding="utf-8", errors="ignore"))]
    if not files:
        print(f"Không thấy file link sản phẩm trong {folder} (cần .txt/.csv/.md có link).")
        return
    print("File link:", ", ".join(p.name for p in files))
    links = []
    for p in files:
        for u in LINK_RE.findall(p.read_text(encoding="utf-8", errors="ignore")):
            u = u.rstrip(").,;\"'>]")
            if u not in links:
                links.append(u)
    for u, r in lay_link(links).items():
        print(f"   {r.get('status'):16} {r.get('folder') or ''}  {u}  {r.get('note') or ''}")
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
        out_dir = render.output_dir(s, proj)
        if not (out_dir / f"{proj.name}.mp4").exists():
            render.render(proj)


def check(proj: Path):
    proj = proj.resolve()
    s = json.loads((proj / "script.json").read_text(encoding="utf-8"))
    out_dir = render.output_dir(s, proj)
    video = out_dir / f"{proj.name}.mp4"
    dur = render.probe_duration(video)
    times = [0.2, 1.5, 3.0] + [dur * k / 6 for k in range(2, 6)] + [dur - 0.5]
    sel = "+".join(f"eq(n\\,{int(t * 30)})" for t in times)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"select='{sel}',scale=270:480,tile=8x1", "-fps_mode", "vfr", "-frames:v", "1",
                    str(proj / "check.jpg")], check=True)
    print(f"{proj / 'check.jpg'}  (video {dur:.1f}s, khung tại {', '.join(f'{t:.1f}' for t in times)}s)")


def set_kenh(proj: Path, gia_tri: str | None):
    """Xem / sửa kênh của dự án: nguoi (có người mặc -> kiểu review) | khong-nguoi (kiểu MAC ARTHUR). Sửa thì bốc lại
    đề bài (plan.json) theo kênh mới; script.json cũ (nếu có) viết theo kiểu kia -> phải viết lại."""
    import kenh
    import variety
    proj = proj.resolve()
    cj = proj / "clip.json"
    clip = json.loads(cj.read_text(encoding="utf-8"))
    if not gia_tri:
        print(f"{proj.name}: kênh {clip.get('kenh') or '(chưa ghi — dò khi bốc đề bài)'}"
              f" ({clip.get('kenh_nguon', '?')}, khung có mặt {clip.get('ti_le_mat', '?')})")
        return
    k = kenh.ALIAS.get(gia_tri.lower())
    if not k:
        raise SystemExit(f"Kênh '{gia_tri}' không hiểu — dùng: nguoi | khong-nguoi")
    clip.update({"kenh": k, "kenh_nguon": "tay"})
    cj.write_text(json.dumps(clip, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{proj.name}: kênh = {k}. Bốc lại đề bài:\n")
    print(variety.brief(variety.plan(proj)))
    if (proj / "script.json").exists():
        print(f"\nCHÚ Ý: {proj / 'script.json'} viết theo đề bài cũ — viết lại theo đề bài trên rồi make.py soat.")


def chay(a):
    if a.cmd == "setup":
        setup()
    elif a.cmd == "scan":
        scan(Path(a.path))
    elif a.cmd == "lo":
        import lo
        if a.day_chuyen:
            lo.pipeline(Path(a.path), wait=a.cho)
        else:
            lo.run(Path(a.path))
    elif a.cmd == "lay-sp":
        lay_sp(Path(a.path))
    elif a.cmd == "new":
        new(Path(a.path), Path(a.product) if a.product else None, Path(a.out) if a.out else None,
            a.strength, a.no_face)
    elif a.cmd == "giong":
        print(f"lời dài {render.voice(Path(a.path)):.1f}s")
    elif a.cmd == "render":
        render.render(Path(a.path))
    elif a.cmd == "render-all":
        render_all(Path(a.path))
    elif a.cmd == "check":
        check(Path(a.path))
    elif a.cmd == "plan":
        import variety
        print(variety.brief(variety.plan(Path(a.path).resolve())))
    elif a.cmd == "kenh":
        set_kenh(Path(a.path), a.gia_tri)
    elif a.cmd == "soat":
        import soat_kich_ban
        sys.exit(soat_kich_ban.soat(Path(a.path)))
    elif a.cmd == "kiem-tra":
        import kiem_tra
        code = kiem_tra.main()
        nhat_ky.nhac()
        sys.exit(code)
    elif a.cmd == "bai-hoc":
        nhat_ky.xong() if (a.path or "").lower() == "xong" else nhat_ky.xem()
    else:
        print(__doc__)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("cmd")
    ap.add_argument("path", nargs="?")
    ap.add_argument("gia_tri", nargs="?", help="kenh: nguoi | khong-nguoi")
    ap.add_argument("--product")
    ap.add_argument("--out")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--no-face", action="store_true")
    ap.add_argument("--day-chuyen", action="store_true", help="lo: chạy hàng giọng (GPU) + hàng dựng song song, chờ kịch bản")
    ap.add_argument("--cho", type=float, default=1800, help="lo --day-chuyen: giây chờ kịch bản mới trước khi dừng")
    a = ap.parse_args()
    try:
        chay(a)
    except KeyboardInterrupt:
        raise
    except SystemExit as e:  # SystemExit(số) là mã thoát bình thường (vd soát còn LỖI); SystemExit("…") là lệnh dừng vì lỗi
        if not isinstance(e.code, (int, type(None))):
            nhat_ky.ghi(a.cmd, e.code, a.path)
        raise
    except Exception as e:  # noqa: BLE001 — ghi nhật ký (để tự học) rồi vẫn báo lỗi như cũ
        import traceback
        nhat_ky.ghi(a.cmd, f"{type(e).__name__}: {e}", a.path, traceback.format_exc())
        raise
