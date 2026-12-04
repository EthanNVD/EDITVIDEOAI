"""Kiểm tra máy đã đủ đồ để làm video chưa (chạy sau khi cài, hoặc khi có lỗi lạ).

Dùng:  .venv\\Scripts\\python.exe tools\\make.py kiem-tra
Mỗi dòng: OK / THIẾU (kèm lệnh sửa). Thoát mã 1 nếu thiếu thứ bắt buộc.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
PY = r".venv\Scripts\python.exe"


def main() -> int:
    thieu = 0

    def ok(msg):
        print(f"  OK     {msg}")

    def bad(msg, fix, must=True):
        nonlocal thieu
        thieu += must
        print(f"  {'THIẾU' if must else 'NÊN  '}  {msg}\n           → {fix}")

    print("== Thư mục dự án")
    if len(str(ROOT)) > 60:
        bad(f"đường dẫn dự án dài {len(str(ROOT))} ký tự ({ROOT})",
            r"nên đặt ngắn, vd D:\EDITVIDEOAI (Windows giới hạn 260 ký tự cho đường dẫn file)", False)
    else:
        ok(f"{ROOT}")
    print("== Phần mềm")
    v = sys.version_info
    (ok if (v.major, v.minor) == (3, 12) else lambda m: bad(m, "cài Python 3.12, tạo lại .venv (cai-dat.ps1)"))(
        f"Python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    for mod in ("cv2", "numpy", "scipy", "soundfile", "requests"):
        try:
            __import__(mod)
            ok(f"thư viện {mod}")
        except ImportError:
            bad(f"thư viện {mod}", rf"{PY} -m pip install -r requirements.txt")
    import gpu  # noqa: E402 — tự đưa runtime/ffmpeg/bin lên PATH
    ff = shutil.which("ffmpeg")
    if ff:
        ver = subprocess.run([ff, "-version"], capture_output=True, text=True).stdout.split("\n")[0]
        (ok if "runtime" in ff.replace("\\", "/") else lambda m: bad(m, rf"{PY} tools\setup_runtime.py", False))(
            f"ffmpeg: {ver[:60]} ({ff})")
    else:
        bad("ffmpeg", rf"{PY} tools\setup_runtime.py")
    node = shutil.which("node")
    if node:
        ok("Node " + subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip())
    else:
        bad("Node.js (thẻ HyperFrames)", "cài Node.js ≥ 20 từ nodejs.org")
    (ok if (ROOT / "hf" / "node_modules").exists() else lambda m: bad(m, "npm install --prefix hf"))(
        "hf/node_modules (HyperFrames)")

    print("== Giọng (Minh Quân, clonevoice/OmniVoice)")
    man = json.loads((ROOT / "tools" / "runtime_manifest.json").read_text(encoding="utf-8"))
    mp = ROOT / "runtime" / man["model"]["dest"]
    if mp.exists() and mp.stat().st_size == man["model"]["size"]:
        ok(f"model {mp.name} ({mp.stat().st_size / 1e9:.2f} GB, đúng kích thước bản ghim)")
    else:
        bad(f"model OmniVoice ({mp})", rf"{PY} tools\setup_runtime.py")
    eng = ROOT / "runtime" / "engines"
    have = sorted(p.name for p in eng.iterdir()) if eng.exists() else []
    (ok if have else lambda m: bad(m, rf"{PY} tools\setup_runtime.py"))(f"engine giọng: {', '.join(have) or 'không có'}")
    gs = ROOT / "assets" / "voices" / "minh-quan"
    if (gs / "reference.wav").exists() and (gs / "voice.json").exists():
        vj = json.loads((gs / "voice.json").read_text(encoding="utf-8"))
        ok(f"mẫu giọng Minh Quân (speed {vj.get('speed')}, {vj.get('rate')} đơn vị/giây)")
    else:
        bad("assets/voices/minh-quan (mẫu giọng chuẩn)", "git pull — file này nằm trong repo")

    print("== Phông, model phụ")
    fd = ROOT / "assets" / "fonts"
    for f in ("BeVietnamPro-Bold.ttf", "Montserrat-Bold.ttf", "PlayfairDisplay-VF.ttf"):
        (ok if (fd / f).exists() else lambda m: bad(m, "git pull"))(f"phông {f}")
    (ok if (fd / "seguibl.ttf").exists() else lambda m: bad(m, rf"{PY} tools\make.py setup", False))(
        "phông Segoe (chép từ Windows)")
    (ok if (ROOT / "assets" / "models" / "face_detection_yunet_2023mar.onnx").exists()
     else lambda m: bad(m, rf"{PY} tools\make.py setup", False))("model dò mặt YuNet")
    (ok if any((ROOT / "assets" / "sfx").glob("*.wav")) else lambda m: bad(m, rf"{PY} tools\make.py setup"))(
        "nhạc / SFX")

    print("== Phần cứng (tự chọn)")
    try:
        for line in gpu.summary().splitlines():
            print("         " + line)
    except Exception as e:  # noqa: BLE001
        bad(f"dò GPU lỗi: {e}", "xem tools/gpu.py", False)

    print("== Skill Claude")
    for s in ("lam-video", "edit-video-ban-hang", "lay-thong-tin-san-pham"):
        (ok if (ROOT / ".claude" / "skills" / s / "SKILL.md").exists() else lambda m: bad(m, "git pull"))(f"/{s}")

    print()
    print("SẴN SÀNG — gõ /lam-video trong Claude Code." if not thieu else f"CÒN THIẾU {thieu} thứ — chạy lệnh → ở trên.")
    return 1 if thieu else 0


if __name__ == "__main__":
    sys.exit(main())
