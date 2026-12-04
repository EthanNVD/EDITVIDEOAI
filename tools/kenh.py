"""Hai kiểu dựng theo 2 kênh mẫu — chọn theo video thô (shop 04/12/2026):

- "macarthur" (@macarthur.men, thương hiệu quý ông): video KHÔNG có người mặc — bày phẳng, tay cầm/sờ vải, mở hộp,
  xoè màu. Style `voice-quy-ong` (`plain.look = macarthur`): tiêu đề hãng viền đen + dòng vàng phát sáng, cảnh chậm.
- "review" (@ducthuanreview, review cá nhân): video CÓ người mặc / người đứng nói. Style `voice-nang-dong`
  (`plain.look = review`): chữ trắng không viền hiện từng từ, cắt nhịp review.

Tự dò: đếm khung có mặt người (YuNet) trên ~12 khung rải đều. Người mặc mà không lộ mặt (quay từ cổ xuống, chỉ quay
chân) thì máy không thấy → người viết kịch bản xem sheet.jpg và sửa bằng `make.py kenh <dự án> nguoi`.
Cấu hình (ngưỡng, style, cách dựng của mỗi kênh): `playbook/thu-vien.json → kenh`.
Chỉ cách EDIT cố định theo kênh; giọng văn kịch bản linh hoạt ở cả 2 kênh (xưng "mình", gọi "anh em").
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YUNET = ROOT / "assets" / "models" / "face_detection_yunet_2023mar.onnx"
CO_NGUOI, KHONG_NGUOI = "review", "macarthur"
ALIAS = {"nguoi": CO_NGUOI, "co-nguoi": CO_NGUOI, "review": CO_NGUOI,
         "khong-nguoi": KHONG_NGUOI, "khong": KHONG_NGUOI, "macarthur": KHONG_NGUOI}


def cau_hinh() -> dict:
    lib = json.loads((ROOT / "playbook" / "thu-vien.json").read_text(encoding="utf-8"))
    return lib.get("kenh") or {}


def do_mat(video: Path, dur: float, n: int = 12) -> float:
    """Tỉ lệ khung có mặt người (0–1) trên n khung rải đều; -1 nếu không dò được (thiếu OpenCV/model/video)."""
    try:
        import cv2
    except ImportError:
        return -1.0
    if not YUNET.exists() or not hasattr(cv2, "FaceDetectorYN") or not Path(video).exists():
        return -1.0
    cap = cv2.VideoCapture(str(video))
    det, seen, hit = None, 0, 0
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_MSEC, (k + 0.5) * dur / n * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        h, w = fr.shape[:2]
        s = 360 / max(1, min(w, h))  # cạnh ngắn 360 px như grade.py: mặt người đứng toàn thân vẫn ~20 px
        small = cv2.resize(fr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        if det is None:
            det = cv2.FaceDetectorYN.create(str(YUNET), "", (small.shape[1], small.shape[0]), 0.75, 0.3, 50)
        det.setInputSize((small.shape[1], small.shape[0]))
        _, faces = det.detect(small)
        seen += 1
        if faces is not None and any(f[14] > 0.75 for f in faces):
            hit += 1
    cap.release()
    return round(hit / seen, 2) if seen else -1.0


def tu_do(video: Path, dur: float) -> tuple[str, float]:
    """(kênh, tỉ lệ khung có mặt). Không dò được thì coi là có người (kiểu review — an toàn hơn cho cảnh người)."""
    ti_le = do_mat(video, dur)
    nguong = float(cau_hinh().get("nguong_mat", 0.25))
    return (CO_NGUOI if ti_le < 0 or ti_le >= nguong else KHONG_NGUOI), ti_le


def cua_clip(clip: dict) -> str:
    """Kênh đã ghi trong clip.json; dự án cũ chưa có thì dò ngay trên video nguồn."""
    k = ALIAS.get(str(clip.get("kenh", "")).lower())
    if k:
        return k
    src = clip.get("master") if clip.get("master") and Path(clip["master"]).exists() else clip.get("clip")
    return tu_do(Path(src or ""), float(clip.get("duration") or 30))[0]


def cach_dung_hop(style_goi_y: str, kenh: str) -> bool:
    """Cách dựng (style gợi ý ở bảng README) có thuộc kênh này không."""
    ds = (cau_hinh().get(kenh) or {}).get("cach_dung_style")
    return True if not ds else style_goi_y in ds
