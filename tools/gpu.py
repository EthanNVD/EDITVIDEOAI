"""Chọn phần cứng cho cả dự án — một chỗ duy nhất, tự nhận máy (NVIDIA / AMD / Intel / chỉ CPU).

Dùng ở: render (nén + zoom cảnh), tts (engine audio.cpp), transcribe (faster-whisper).
Import module này là đủ để mọi lệnh "ffmpeg"/"ffprobe" sau đó dùng bản đầy đủ ở runtime/ffmpeg/bin (có Vulkan,
libplacebo, NVENC, AMF, QSV) nếu đã tải bằng `make.py setup` — không có thì dùng ffmpeg trên PATH.

Ghi đè bằng biến môi trường (không cần sửa code/script):
  EDITVIDEO_GPU      nvidia | amd | intel | cpu   (mặc định: tự nhận)
  EDITVIDEO_ENCODER  nvenc | amf | qsv | x264     (mặc định: theo GPU; lỗi thì tự về x264)
  EDITVIDEO_ZOOM     gpu | cpu                    (mặc định: gpu trên NVIDIA, cpu trên AMD/Intel — đo 04/12/2026:
                     libplacebo trên RX 580 chậm gấp đôi CPU vì phải chép khung qua lại; lỗi thì tự về cpu)
  EDITVIDEO_TTS_BACKEND  cuda | vulkan | cpu      (mặc định: cuda nếu NVIDIA và đã có engine cuda, rồi vulkan, rồi cpu)
  EDITVIDEO_WHISPER_DEVICE  cuda | cpu            (mặc định: cuda nếu ctranslate2 thấy GPU NVIDIA)
"""
from __future__ import annotations

import functools
import os
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FF_DIR = ROOT / "runtime" / "ffmpeg" / "bin"
SYSTEM = platform.system().lower()


def _use_runtime_ffmpeg() -> None:
    """Đặt runtime/ffmpeg/bin lên đầu PATH của tiến trình (tiến trình con thừa hưởng)."""
    exe = FF_DIR / ("ffmpeg.exe" if SYSTEM == "windows" else "ffmpeg")
    if exe.exists() and str(FF_DIR) not in os.environ.get("PATH", "").split(os.pathsep)[:1]:
        os.environ["PATH"] = str(FF_DIR) + os.pathsep + os.environ.get("PATH", "")


_use_runtime_ffmpeg()


def _run(cmd: list[str], timeout: float = 20) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              encoding="utf-8", errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return ""


@functools.cache
def adapters() -> list[str]:
    """Tên các card màn hình của máy."""
    if SYSTEM == "windows":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_VideoController).Name"])
    else:
        out = _run(["sh", "-c", "lspci 2>/dev/null | grep -Ei 'vga|3d|display'"])
    names = [x.strip() for x in out.splitlines() if x.strip()]
    if shutil.which("nvidia-smi") and not any("nvidia" in n.lower() for n in names):
        names += [x.strip() for x in _run(["nvidia-smi", "-L"]).splitlines() if x.strip()]
    return names


@functools.cache
def vendor() -> str:
    """nvidia | amd | intel | cpu — card mạnh nhất có mặt (rời trước, onboard sau)."""
    env = os.environ.get("EDITVIDEO_GPU", "").lower()
    if env in ("nvidia", "amd", "intel", "cpu"):
        return env
    low = " | ".join(adapters()).lower()
    if "nvidia" in low:
        return "nvidia"
    if "amd" in low or "radeon" in low:
        return "amd"
    if "intel" in low:
        return "intel"
    return "cpu"


@functools.cache
def _ff_list(kind: str) -> str:
    return _run(["ffmpeg", "-hide_banner", f"-{kind}"])


def has_encoder(name: str) -> bool:
    return f" {name} " in _ff_list("encoders")


def has_filter(name: str) -> bool:
    return f" {name} " in _ff_list("filters")


ENCODERS = {
    "nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "20",
              "-b:v", "10M", "-maxrate", "16M"],
    "amf": ["-c:v", "h264_amf", "-usage", "transcoding", "-quality", "quality", "-rc", "qvbr",
            "-qvbr_quality_level", "20", "-b:v", "10M", "-maxrate", "16M"],
    "qsv": ["-c:v", "h264_qsv", "-global_quality", "20", "-look_ahead", "0"],
    "x264": ["-c:v", "libx264", "-preset", "medium", "-crf", "19"],
}
_ENC_CODEC = {"nvenc": "h264_nvenc", "amf": "h264_amf", "qsv": "h264_qsv", "x264": "libx264"}
_VENDOR_ENC = {"nvidia": "nvenc", "amd": "amf", "intel": "qsv", "cpu": "x264"}


@functools.cache
def encoder_works(name: str) -> bool:
    """Bộ nén có trong ffmpeg VÀ chạy được trên máy này (thử nén 1 khung, ~0,3 s, nhớ trong tiến trình)."""
    if name == "x264":
        return True
    if not has_encoder(_ENC_CODEC[name]):
        return False
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:r=30:d=0.1"]
                       + ENCODERS[name] + ["-f", "null", "-"], capture_output=True, timeout=60)
    return r.returncode == 0


def encoder_order(prefer: str | None = None) -> list[str]:
    """Thứ tự thử bộ nén video; luôn kết thúc bằng x264 (CPU) để không bao giờ kẹt."""
    first = (os.environ.get("EDITVIDEO_ENCODER") or prefer or _VENDOR_ENC[vendor()]).lower()
    order = [first, "x264"] if first in ENCODERS else ["x264"]
    return [e for e in dict.fromkeys(order) if encoder_works(e)]


# bản master (nguồn trung gian, bị giải mã lại nhiều lần) -> chất lượng cao hơn bản đăng
MASTER = {
    "nvenc": ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "16",
              "-b:v", "30M", "-maxrate", "50M"],
    "amf": ["-c:v", "h264_amf", "-usage", "transcoding", "-quality", "quality", "-rc", "qvbr",
            "-qvbr_quality_level", "16", "-b:v", "30M", "-maxrate", "50M"],
    "qsv": ["-c:v", "h264_qsv", "-global_quality", "16", "-look_ahead", "0"],
    "x264": ["-c:v", "libx264", "-preset", "fast", "-crf", "17"],
}


def master_encoder() -> list[str]:
    return MASTER[encoder_order()[0]]


HWDEC_DEFAULT = "auto"  # đo 04/12/2026 (RX 580, 17 cảnh): giải mã d3d11va 34 s so với CPU 45–52 s; tốn ~3,7 GB RAM


def hwdec_args(off: bool = False) -> list[str]:
    """Giải mã video nguồn bằng GPU (khung tự chép về RAM cho bộ lọc). EDITVIDEO_HWDEC=cuda|d3d11va|vaapi|none.
    off=True: render đang thử lại sau lỗi (thường thiếu bộ nhớ) -> giải mã CPU."""
    env = os.environ.get("EDITVIDEO_HWDEC", "").lower()
    if off or env == "none" or (not env and HWDEC_DEFAULT == "none") or vendor() == "cpu":
        return []
    hw = env or {"nvidia": "cuda", "amd": "d3d11va" if SYSTEM == "windows" else "vaapi",
                 "intel": "d3d11va" if SYSTEM == "windows" else "vaapi"}.get(vendor(), "")
    return ["-hwaccel", hw] if hw else []


BENCH = ROOT / "runtime" / "gpu_bench.json"
_ZOOM_CPU = ("fps=30,scale=1620:2880:flags=lanczos,zoompan=z='1.2*(1+0.05*min(on/100,1))':"
             "x='(iw-iw/zoom)*0.5':y='(ih-ih/zoom)*0.5':d=1:s=1080x1920:fps=30")
_ZOOM_GPU = ("fps=30,libplacebo=w=1080:h=1920:crop_w='iw/(1.2*(1+0.05*min(n/100,1)))':"
             "crop_h='ih/(1.2*(1+0.05*min(n/100,1)))':crop_x='(iw-cw)*0.5':crop_y='(ih-ch)*0.5':"
             "upscaler=ewa_lanczos:format=yuv420p")


def _time_zoom(vf: str) -> float:
    import time
    t = time.time()
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4",
                        "-vf", vf, "-f", "null", "-"], capture_output=True, timeout=120)
    return time.time() - t if r.returncode == 0 else float("inf")


@functools.cache
def zoom_backend() -> str:
    """cpu (phóng + zoompan) hoặc gpu (libplacebo/Vulkan) — chọn cái NHANH HƠN, đo một lần trên máy này rồi ghi
    runtime/gpu_bench.json (xoá file để đo lại). RX 580 04/12/2026: CPU 5,9 s / GPU 10,9 s cho 30 s video -> cpu.
    Ghi đè: EDITVIDEO_ZOOM=cpu|gpu."""
    import json
    env = os.environ.get("EDITVIDEO_ZOOM", "").lower()
    if env in ("gpu", "cpu"):
        return "gpu" if env == "gpu" and has_filter("libplacebo") else "cpu"
    if vendor() == "cpu" or not has_filter("libplacebo"):
        return "cpu"
    key = f"{shutil.which('ffmpeg')} | {'; '.join(adapters())}"
    try:
        old = json.loads(BENCH.read_text(encoding="utf-8"))
        if old.get("key") == key:
            return old["zoom"]
    except (OSError, ValueError, KeyError):
        pass
    cpu, gpu = _time_zoom(_ZOOM_CPU), _time_zoom(_ZOOM_GPU)
    pick = "gpu" if gpu < cpu * 0.9 else "cpu"
    BENCH.parent.mkdir(parents=True, exist_ok=True)
    BENCH.write_text(json.dumps({"key": key, "zoom": pick, "cpu_s": round(cpu, 2), "gpu_s": round(gpu, 2)},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  đo zoom (4 s thử): CPU {cpu:.1f}s · GPU {gpu:.1f}s -> dùng {pick}")
    return pick


def tts_backend(engines_dir: Path) -> str:
    """Engine audio.cpp: cuda (NVIDIA, cần runtime/engines/cuda) > vulkan (mọi GPU, Windows) > cpu."""
    env = os.environ.get("EDITVIDEO_TTS_BACKEND", "").lower()
    if env:
        return env
    if vendor() == "nvidia" and (engines_dir / "cuda").is_dir():
        return "cuda"
    if vendor() != "cpu" and (engines_dir / "vulkan").is_dir():
        return "vulkan"
    return "cpu"


def whisper_device() -> tuple[str, str]:
    """(device, compute_type) cho faster-whisper: cuda/float16 nếu có GPU NVIDIA dùng được, không thì cpu/int8."""
    env = os.environ.get("EDITVIDEO_WHISPER_DEVICE", "").lower()
    try:
        import ctranslate2
        n = ctranslate2.get_cuda_device_count()
    except Exception:
        n = 0
    if env == "cpu" or (env != "cuda" and n == 0):
        return "cpu", "int8"
    return "cuda", "float16"


def summary() -> str:
    return (f"GPU: {vendor()} ({'; '.join(adapters()) or 'không thấy card'}) · nén: {encoder_order()[0]} · "
            f"zoom: {zoom_backend()} · ffmpeg: {shutil.which('ffmpeg')}")


if __name__ == "__main__":
    print(summary())
    print("whisper:", whisper_device())
    print("tts:", tts_backend(ROOT / "runtime" / "engines"))
