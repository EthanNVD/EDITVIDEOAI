"""Xem thử các kiểu chữ động trên một đoạn video (không cần giọng đọc).

    python tools/thu_chu.py <style> <video> [--start 5] [--out _test/thu_chu]

Xuất _test/thu_chu/thu_chu.mp4 (9 s) và sheet ảnh các khung đại diện để kiểm tra phông, viền, hiệu ứng.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import render as R  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("style")
    ap.add_argument("video")
    ap.add_argument("--start", type=float, default=5.0)
    ap.add_argument("--out", default="_test/thu_chu")
    a = ap.parse_args()
    style = json.loads((ROOT / "styles" / f"{a.style}.json").read_text(encoding="utf-8"))
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    total = 9.0
    lines = [
        {"_start": 0.0, "_slot_end": 2.4, "overlays": [{"type": "title", "text": ["ĐÀN ÔNG ĐI LÀM", "mặc gì cho|chỉn chu?"],
                                                         "accent_lines": [1], "y": 430, "dur": 2.3}]},
        {"_start": 2.4, "_slot_end": 4.0, "overlays": [{"type": "label", "text": "Vải chéo 81 · dày dặn", "dur": 1.6}]},
        {"_start": 4.0, "_slot_end": 5.6, "overlays": [{"type": "slam", "text": "7 MÀU", "sub": "Size 28 – 36", "y": 820, "dur": 1.6}]},
        {"_start": 5.6, "_slot_end": 7.4, "overlays": [{"type": "outline", "text": "81", "sub": "Bản nâng cấp vải 79",
                                                         "y": 820, "dur": 1.8, "fill_at": 0.7}]},
        {"_start": 7.4, "_slot_end": 9.0, "overlays": [{"type": "marker", "text": "Lưng cao|dáng gọn", "y": 760, "dur": 0.8}],
         "overlay": {"type": "cta", "delay": 0.8}},
    ]
    fx = R.Fx()
    W, H = style["width"], style["height"]
    fonts = style["fonts"]
    head = R.ASS_HEAD.format(
        W=W, H=H, cap_font=fonts["caption"], cap_size=80, cap_color="&H00FFFFFF", cap_hi="&H0000D7FF", cap_outline=6,
        hook_font=fonts["hook"], hook_size=80, badge_font=fonts["badge"], badge_size=58, marker_size=style.get("marker_size", 92),
        label_font=fonts.get("label", fonts["badge"]), title_font=fonts.get("title", fonts["hook"]),
        big_font=fonts.get("big", fonts["hook"]), big_size=style.get("big_size", 170), sub_size=style.get("sub_size", 50),
        label_size=style["label"].get("size", 56), label_fg=style["label"].get("fg", "&H00FFFFFF"),
        label_ol=style["label"].get("outline_color", "&H00101010"), title_size=style["title"].get("size", 80),
        title_fg=style["title"].get("fg", "&H00FFFFFF"), title_ol=style["title"].get("outline_color", "&H00101010"))
    evs = [head.rstrip("\n")]
    for ln in lines:
        evs += R.overlay_events(ln, total, fx, W, H, style)
    (out / "thu.ass").write_text("\n".join(evs) + "\n", encoding="utf-8-sig")
    fontsdir = (ROOT / "assets" / "fonts").as_posix().replace(":", r"\:")
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"ass='{(out / 'thu.ass').as_posix().replace(':', chr(92) + ':')}':fontsdir='{fontsdir}'")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.start), "-t", str(total), "-i", a.video, "-an",
                    "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", str(out / "thu_chu.mp4")],
                   check=True)
    times = [0.25, 1.0, 2.0, 2.8, 4.1, 4.6, 5.9, 6.45, 7.9, 8.6]
    sel = "+".join(f"eq(n,{round(t * 30)})" for t in times)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "thu_chu.mp4"), "-vf",
                    f"select='{sel}',scale=270:480,tile=5x2", "-frames:v", "1", "-fps_mode", "vfr",
                    str(out / "sheet.jpg")], check=True)
    print(out / "sheet.jpg")


if __name__ == "__main__":
    main()
