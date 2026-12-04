"""Chuẩn hoá + làm đẹp video thô cho video bán hàng.

Một lần chạy làm hết:
  1. Đưa về khung dọc 1080x1920, 30fps (scale + crop giữa, tự xoay theo metadata).
  2. Cân bằng trắng tự động (gray-world có giới hạn, giữ đúng màu sản phẩm).
  3. Cân bằng sáng: kéo điểm đen/trắng, gamma đưa trung vị độ sáng về mức "sáng, sạch".
  4. Mặt: tìm khuôn mặt (YuNet nếu có model, không thì Haar), làm mịn da CHỈ trong vùng
     mặt/cổ theo mặt nạ màu da, giữ lại một phần vân da để không bị "nhựa", rồi nâng sáng mặt.
     Không làm mịn toàn khung vì vải màu be/kem trùng màu da sẽ bị nhoè chất vải.
  5. ffmpeg: tăng bão hoà nhẹ, khử nhiễu nhẹ, làm nét CAS 0,6 (thử 04/12/2026: nét chỉ may/vân vải hơn unsharp
     và hơn Real-ESRGAN — AI làm mờ đường may, xoá cúc), giữ nguyên âm thanh gốc.

Dùng:  python grade.py <vao.mp4> <ra.mp4> [--no-face] [--strength 0..1] [--report grade.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu  # noqa: E402  (ffmpeg đầy đủ + bộ nén GPU theo card)

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent.parent
YUNET = ROOT / "assets" / "models" / "face_detection_yunet_2023mar.onnx"


def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def has_audio(info: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in info.get("streams", []))


def norm_filter() -> str:
    # scale để phủ kín 1080x1920 rồi crop giữa; fps cố định để audio/video khớp.
    return (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H},setsar=1,fps={FPS},format=bgr24")


def reader(src: Path, start: float | None = None, frames: int | None = None, scale: float = 1.0):
    vf = norm_filter()
    if scale != 1.0:
        vf += f",scale={int(W*scale)}:{int(H*scale)}"
    cmd = ["ffmpeg", "-v", "error", *gpu.hwdec_args()]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(src)]
    if frames is not None:
        cmd += ["-frames:v", str(frames)]
    cmd += ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=10**8)


# ---------------------------------------------------------------- phân tích màu/sáng
def sample_frames(src: Path, duration: float, n: int = 14) -> list[np.ndarray]:
    frames = []
    sw, sh = W // 4, H // 4
    for i in range(n):
        t = duration * (i + 0.5) / n
        p = reader(src, start=t, frames=1, scale=0.25)
        buf = p.stdout.read(sw * sh * 3)
        p.stdout.close(); p.wait()
        if len(buf) == sw * sh * 3:
            frames.append(np.frombuffer(buf, np.uint8).reshape(sh, sw, 3))
    return frames


def analyse(frames: list[np.ndarray], strength: float) -> dict:
    px = np.concatenate([f.reshape(-1, 3) for f in frames]).astype(np.float32) / 255.0
    luma = px @ np.array([0.114, 0.587, 0.299], np.float32)  # BGR

    # Cân bằng trắng: chỉ lấy điểm trung tính-ish (không quá tối/sáng/bão hoà) để
    # màu sản phẩm sặc sỡ không kéo lệch cả khung.
    mx, mn = px.max(1), px.min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    m = (luma > 0.15) & (luma < 0.9) & (sat < 0.35)
    if m.sum() < 500:
        m = (luma > 0.1) & (luma < 0.95)
    mean = px[m].mean(0)
    gray = mean.mean()
    gains = np.clip(gray / np.maximum(mean, 1e-4), 0.88, 1.12)
    gains = 1 + (gains - 1) * 0.75 * strength          # sửa 75%, chừa chút không khí gốc
    gains[2] *= 1.0 + 0.015 * strength                   # ấm nhẹ: da hồng hào hơn
    gains /= gains.mean() / 1.0

    lb, l50, lw = np.percentile(luma, [0.8, 50, 99.6])
    black = float(np.clip(lb, 0.0, 0.07)) * strength
    white = float(np.clip(lw, 0.82, 1.0))
    white = 1 - (1 - white) * strength
    mid = float(np.clip((l50 - black) / max(white - black, 1e-3), 0.05, 0.95))
    # đường cong y^(1/gamma): gamma > 1 làm sáng, < 1 làm tối. Chỉ sửa khi lệch khỏi vùng "sáng, sạch"
    # 0.42–0.62; nền trắng studio sáng sẵn thì gần như giữ nguyên.
    if mid < 0.42:
        target = 0.47
    elif mid > 0.62:
        target = 0.58
    else:
        target = mid
    gamma = float(np.clip(np.log(mid) / np.log(target), 0.8, 1.35))
    gamma = 1 + (gamma - 1) * strength
    return {"wb_gains_bgr": [round(float(g), 4) for g in gains], "black": round(black, 4),
            "white": round(white, 4), "gamma": round(gamma, 4),
            "median_luma_before": round(float(l50), 4)}


def build_lut(a: dict) -> np.ndarray:
    x = np.arange(256, dtype=np.float32) / 255.0
    lut = np.zeros((256, 1, 3), np.uint8)
    for c in range(3):
        y = np.clip(x * a["wb_gains_bgr"][c], 0, 1)
        y = np.clip((y - a["black"]) / (a["white"] - a["black"]), 0, 1)
        y = y ** (1 / a["gamma"])
        # S-curve rất nhẹ cho "đã mắt" mà không gắt
        y = y + 0.06 * np.sin(2 * np.pi * y) * -0.5 * (1 - abs(2 * y - 1))
        lut[:, 0, c] = np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)
    return lut


# ---------------------------------------------------------------- khuôn mặt
class Faces:
    def __init__(self):
        self.det_w = 360
        self.boxes: list[np.ndarray] = []
        self.miss = 0
        self.yunet = None
        if YUNET.exists() and hasattr(cv2, "FaceDetectorYN"):
            self.yunet = cv2.FaceDetectorYN.create(str(YUNET), "", (self.det_w, int(self.det_w * H / W)),
                                                  0.75, 0.3, 50)
        else:
            self.haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    def detect(self, frame: np.ndarray) -> list[np.ndarray]:
        s = self.det_w / W
        small = cv2.resize(frame, (self.det_w, int(H * s)), interpolation=cv2.INTER_AREA)
        found = []
        if self.yunet is not None:
            _, faces = self.yunet.detect(small)
            if faces is not None:
                found = [f[:4] / s for f in faces if f[14] > 0.75]
        else:
            g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            for (x, y, w, h) in self.haar.detectMultiScale(g, 1.1, 6, minSize=(28, 28)):
                found.append(np.array([x, y, w, h], np.float32) / s)
        return found

    def update(self, frame: np.ndarray) -> list[np.ndarray]:
        found = self.detect(frame)
        if not found:
            self.miss += 1
            if self.miss > 8:
                self.boxes = []
            return self.boxes
        self.miss = 0
        new = []
        for f in found:  # nối với hộp cũ gần nhất cho mượt, khỏi giật
            best = min(self.boxes, key=lambda b: np.abs(b[:2] - f[:2]).sum(), default=None)
            if best is not None and np.abs(best[:2] - f[:2]).sum() < f[2]:
                f = best * 0.6 + f * 0.4
            new.append(f.astype(np.float32))
        self.boxes = new
        return self.boxes


def beautify(frame: np.ndarray, boxes: list[np.ndarray], strength: float) -> np.ndarray:
    for (x, y, w, h) in boxes:
        # mở rộng: trán, má, xuống cổ
        x0 = int(max(0, x - 0.35 * w)); x1 = int(min(W, x + 1.35 * w))
        y0 = int(max(0, y - 0.45 * h)); y1 = int(min(H, y + 1.7 * h))
        if x1 - x0 < 24 or y1 - y0 < 24:
            continue
        roi = frame[y0:y1, x0:x1]
        ycc = cv2.cvtColor(roi, cv2.COLOR_BGR2YCrCb)
        skin = cv2.inRange(ycc, (40, 133, 77), (255, 175, 130))
        ell = np.zeros_like(skin)
        cx, cy = int(x + w / 2 - x0), int(y + h * 0.62 - y0)
        cv2.ellipse(ell, (cx, cy), (int(w * 0.75), int(h * 1.05)), 0, 0, 360, 255, -1)
        mask = cv2.bitwise_and(skin, ell)
        k = max(3, int(w * 0.08) | 1)
        mask = cv2.GaussianBlur(mask, (k * 2 + 1, k * 2 + 1), 0).astype(np.float32) / 255.0
        if mask.max() < 0.05:
            continue
        # làm mịn: bilateral ở nửa độ phân giải (nhanh), rồi trả lại 35% vân da mịn
        half = cv2.resize(roi, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        d = max(5, int(w * 0.03))
        sm = cv2.bilateralFilter(half, d, 38, d)
        sm = cv2.resize(sm, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        r = roi.astype(np.float32)
        detail = r - cv2.GaussianBlur(r, (0, 0), 1.2)
        sm = sm + 0.35 * detail
        a = (0.7 * strength * mask)[..., None]
        out = r * (1 - a) + sm * a
        # nâng sáng mặt kiểu "screen" nhẹ: vùng tối nâng nhiều hơn vùng đã sáng
        lift = (0.10 * strength * mask)[..., None]
        out = out + (255 - out) * lift
        frame[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    return frame


# ---------------------------------------------------------------- chạy
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--no-face", action="store_true")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--report")
    ap.add_argument("--sharpen", choices=["unsharp", "cas", "none"], default="cas")
    ap.add_argument("--cas", type=float, default=0.6, help="độ nét cas 0..1")
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    info = probe(src)
    duration = float(info["format"]["duration"])
    params = analyse(sample_frames(src, duration), a.strength)
    lut = build_lut(params)

    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if has_audio(info):
        enc += ["-i", str(src), "-map", "0:v", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    sat = 1 + 0.07 * a.strength
    # làm nét: "cas" (Contrast Adaptive Sharpening) nét rõ hơn mà ít viền trắng hơn unsharp; "unsharp" là cách cũ
    sharp = {"unsharp": "unsharp=5:5:0.35:5:5:0", "cas": f"cas={a.cas:.2f}", "none": "null"}[a.sharpen]
    enc += ["-vf", f"eq=saturation={sat:.3f},hqdn3d=1.2:1.2:3:3,{sharp},format=yuv420p",
            *gpu.master_encoder(), "-movflags", "+faststart", str(dst)]  # GPU theo card, không có thì x264

    dec = reader(src)
    out = subprocess.Popen(enc, stdin=subprocess.PIPE)
    faces = None if a.no_face else Faces()
    n, face_frames, size = 0, 0, W * H * 3
    boxes: list[np.ndarray] = []
    while True:
        buf = dec.stdout.read(size)
        if len(buf) < size:
            break
        f = cv2.LUT(np.frombuffer(buf, np.uint8).reshape(H, W, 3), lut)
        if faces is not None:
            if n % 3 == 0:
                boxes = faces.update(f)
            if boxes:
                f = beautify(f.copy(), boxes, a.strength)
                face_frames += 1
        out.stdin.write(f.tobytes())
        n += 1
    dec.wait(); out.stdin.close(); rc = out.wait()
    params.update({"frames": n, "face_frames": face_frames, "duration": duration,
                   "face_detector": ("yunet" if faces and faces.yunet is not None else "haar") if faces else "off"})
    if a.report:
        Path(a.report).write_text(json.dumps(params, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(params, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
