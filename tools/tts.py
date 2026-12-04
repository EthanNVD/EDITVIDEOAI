"""Giọng đọc. Chọn engine trong script.json -> "voice": {"engine": "edge" | "vieneu" | "clonevoice", ...}.

- edge   : giọng Microsoft (vi-VN-NamMinhNeural / vi-VN-HoaiMyNeural), cần mạng. Dùng tạm.
- vieneu : VieNeu-TTS chạy trên máy (CPU). Cần đăng nhập HuggingFace và đồng ý điều khoản neucodec.
- clonevoice : "Giọng Shop" (MẶC ĐỊNH, giọng chính của shop, assets/voices/giong-shop, speed 1.34 = ~6 âm
               tiết/giây) + 6 giọng preset (Quốc Bảo…) trong runtime/voices.
               Thiếu "speed" trong script -> dùng "speed" ghi trong voice.json của giọng.
               Chạy bằng engine audio.cpp (OmniVoice) trong thư mục runtime/ của repo,
               tải 1 lần bằng `python tools/setup_runtime.py`. Không cần app CloneVoice riêng,
               không cần ổ D:. Windows dùng GPU Vulkan (~10 s/câu), Linux dùng CPU (chậm hơn nhiều).
               {"engine":"clonevoice","voice":"Giọng Shop","speed":1.34,"steps":16}
               Model OmniVoice là CC-BY-NC: chỉ dùng phi thương mại.
Mỗi câu được lưu cache theo nội dung, sửa câu nào chỉ đọc lại câu đó.
"""
import asyncio
import functools
import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path

import soundfile as sf

import gpu  # noqa: F401  (đặt ffmpeg đầy đủ lên PATH; chọn engine theo card)

_vieneu = None
_LEX = None


def fix_english(text):
    """Áp bảng playbook/doc-tieng-anh.json: giữ chính tả tiếng Anh gốc (giọng clone đọc chuẩn hơn phiên âm)."""
    global _LEX
    import re
    if _LEX is None:
        p = Path(__file__).resolve().parents[1] / "playbook" / "doc-tieng-anh.json"
        rows = json.loads(p.read_text(encoding="utf-8")).get("thay", {}) if p.exists() else {}
        _LEX = [(re.compile(rf"(?<!\w){re.escape(k)}(?!\w)", re.IGNORECASE), v)
                for k, v in sorted(rows.items(), key=lambda kv: -len(kv[0]))]
    for pat, rep in _LEX:
        text = pat.sub(rep, text)
    return text


@functools.lru_cache(maxsize=None)
def _voice_fingerprint(name: str) -> str:
    """Dấu vân tay mẫu giọng clone (file reference.wav + lời): thay mẫu giọng là cache cũ tự bỏ, không lẫn giọng cũ."""
    try:
        wav, text, _ = find_clone_voice(name)
        return hashlib.sha1(wav.read_bytes() + text.encode("utf-8")).hexdigest()[:10]
    except (ValueError, OSError):
        return ""


def _key(text, voice):
    parts = [text, voice]
    if voice.get("engine") == "clonevoice":
        parts.append(_voice_fingerprint(voice.get("voice", "Giọng Shop")))
    raw = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def _to_wav(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "44100",
                    "-af", "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB:stop_duration=0.25",
                    str(dst)], check=True)


def _edge(text, voice, out_mp3):
    import edge_tts

    async def run():
        c = edge_tts.Communicate(text, voice.get("name", "vi-VN-NamMinhNeural"),
                                 rate=voice.get("rate", "+10%"), pitch=voice.get("pitch", "+0Hz"))
        await c.save(str(out_mp3))

    import time
    for attempt in range(5):
        try:
            asyncio.run(run())
            return
        except Exception as e:  # dịch vụ hay ngắt kết nối tạm thời
            if attempt == 4:
                raise
            print(f"  giọng edge lỗi ({type(e).__name__}), thử lại sau {3 * (attempt + 1)}s")
            time.sleep(3 * (attempt + 1))


def _vieneu_say(text, voice, out_wav):
    global _vieneu
    if _vieneu is None:
        from vieneu import VieNeuTTS
        _vieneu = VieNeuTTS()
    kw = {}
    if voice.get("preset"):
        kw["voice"] = _vieneu.get_preset_voice(voice["preset"])
    audio = _vieneu.infer(text, **kw)
    _vieneu.save(audio, str(out_wav))


def _runtime_root(voice):
    """Thư mục runtime/ của repo (chứa models/, engines/, voices/)."""
    if voice.get("runtime_dir"):
        return Path(voice["runtime_dir"])
    return Path(__file__).resolve().parents[1] / "runtime"


def find_clone_voice(name, runtime=None):
    """(reference.wav, lời mẫu, speed) của giọng clone. Giọng riêng của shop nằm trong repo (assets/voices) để
    chuyển máy không mất, và được ưu tiên; giọng preset ở runtime/voices."""
    voices_dir = Path(runtime or Path(__file__).resolve().parents[1] / "runtime") / "voices"
    own = Path(__file__).resolve().parents[1] / "assets" / "voices"
    for vj in [*own.glob("*/voice.json"), *voices_dir.glob("*/voice.json")]:
        meta = json.loads(vj.read_text(encoding="utf-8"))
        if meta.get("name", "").lower() == name.lower() or vj.parent.name.startswith(name):
            return vj.parent / "reference.wav", meta["transcript"], meta.get("speed", 1.0)
    raise ValueError(f"Không thấy giọng '{name}' trong {own} hay {voices_dir} — chạy `python tools/setup_runtime.py`")


class _CloneVoice:
    """Gọi thẳng engine audio.cpp (OmniVoice) trong thư mục runtime/ của repo.

    Không cần app CloneVoice, không cần ổ D:. Chạy `python tools/setup_runtime.py`
    1 lần để tải model + engine + giọng preset vào runtime/.

    Lưu ý giấy phép: model OmniVoice là CC-BY-NC (phi thương mại).
    """

    RESTART_EVERY = 8  # audio.cpp Vulkan trên RX 580 hay tự thoát sau ~15 lượt trong một tiến trình

    def __init__(self, voice, work_dir: Path):
        import atexit
        self.system = platform.system().lower()
        if self.system not in ("windows", "linux"):
            raise RuntimeError(f"Giọng clonevoice chưa hỗ trợ {platform.system()} (chỉ Windows/Linux)")
        self.app = _runtime_root(voice)
        # chọn phần cứng theo máy (không cần sửa script.json): tools/gpu.py tự chọn cuda (NVIDIA, có engine cuda)
        # > vulkan (AMD/NVIDIA/Intel) > cpu; ghi đè: EDITVIDEO_TTS_BACKEND (cuda|vulkan|cpu),
        # EDITVIDEO_TTS_DEVICE (số thứ tự GPU), EDITVIDEO_TTS_THREADS (luồng CPU)
        self.backend = voice.get("backend") or gpu.tts_backend(self.app / "engines")
        self.device = int(os.environ.get("EDITVIDEO_TTS_DEVICE") or voice.get("device", 0))
        self.threads = int(os.environ.get("EDITVIDEO_TTS_THREADS") or voice.get("threads", os.cpu_count() or 4))
        self.work = work_dir / "clonevoice-engine"
        self.work.mkdir(parents=True, exist_ok=True)
        self.proc, self.port, self.count = None, None, 0
        self.model_id = "omnivoice-aff"
        self.model_path = self.app / "models" / "OmniVoice-GGUF" / "omnivoice-q8.gguf"
        server_name = "audiocpp_server.exe" if self.system == "windows" else "audiocpp_server"
        self.exe = self.app / "engines" / self.backend / server_name
        if not self.model_path.exists():
            raise RuntimeError(f"Chưa có model ở {self.model_path} — chạy `python tools/setup_runtime.py` trước")
        if not self.exe.exists():
            raise RuntimeError(f"Chưa có engine ở {self.exe} — chạy `python tools/setup_runtime.py` trước")
        self.voice_wav, self.voice_text, self.voice_speed = find_clone_voice(voice.get("voice", "Giọng Shop"), self.app)
        atexit.register(self.stop)

    def start(self):
        import socket
        import time
        import urllib.request
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.port = s.getsockname()[1]
        s.close()
        cfg = self.work / "server.json"
        cfg.write_text(json.dumps({
            "host": "127.0.0.1", "port": self.port, "backend": self.backend, "device": self.device, "threads": self.threads,
            "lazy_load": False, "ui_enabled": False, "ui_management": False, "max_loaded_models": 1,
            "idle_unload_ms": 0, "max_request_body_bytes": 1048576, "busy_timeout_ms": 0,
            "models": [{"id": self.model_id, "family": "omnivoice", "task": "tts", "mode": "offline",
                        "path": str(self.model_path.resolve())}],
        }), encoding="utf-8")
        # thư mục tạm NGẮN: engine bung file phụ của model vào đây; đường > 260 ký tự trên Windows là engine thoát
        # ngay (gặp khi dự án nằm sâu: ...\work\<sản phẩm>\<clip>\cache\clonevoice-engine\tmp\audiocpp-gguf\...)
        import tempfile
        tmp = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "evai-tts"
        tmp.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))
        self.log = open(self.work / "engine.log", "ab")
        kwargs = {"cwd": str(self.exe.parent), "env": env, "stdout": self.log, "stderr": self.log}
        if self.system == "windows":
            kwargs["creationflags"] = 0x08000000
        self.proc = subprocess.Popen([str(self.exe), "--config", str(cfg), "--no-ui"], **kwargs)
        deadline = time.time() + 300
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"Engine CloneVoice thoát sớm, xem {self.work / 'engine.log'}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/v1/models", timeout=2) as r:
                    if self.model_id in r.read().decode("utf-8", "ignore"):
                        self.count = 0
                        return
            except OSError:
                pass
            time.sleep(1)
        raise RuntimeError("Engine CloneVoice không sẵn sàng sau 5 phút")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=10)
        self.proc = None

    def say(self, text, voice, out_wav):
        import urllib.request
        for attempt in range(3):
            if self.proc is None or self.proc.poll() is not None or self.count >= self.RESTART_EVERY:
                self.stop()
                self.start()
            body = json.dumps({
                "model": self.model_id, "input": text, "voice_ref": str(self.voice_wav.resolve()),
                "reference_text": self.voice_text, "response_format": "wav", "speed": voice.get("speed", self.voice_speed),
                "options": {"language": "vi", "num_inference_steps": voice.get("steps", 16),
                            "text_chunk_size": voice.get("chunk", 200)},
            }).encode("utf-8")
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/audio/speech", data=body,
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    Path(out_wav).write_bytes(r.read())
                self.count += 1
                return
            except OSError as e:
                print(f"  CloneVoice lỗi ({e}), khởi động lại engine")
                self.stop()
        raise RuntimeError("CloneVoice không tạo được giọng sau 3 lần")


_clone = None


def say(text, voice, cache_dir: Path) -> Path:
    """Trả về file wav 44.1 kHz mono đã cắt khoảng lặng đầu/cuối."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    text = fix_english(text)
    k = _key(text, voice)
    final = cache_dir / f"{k}.wav"
    if final.exists():
        return final
    engine = voice.get("engine", "edge")
    if engine == "edge":
        raw = cache_dir / f"{k}.mp3"
        _edge(text, voice, raw)
    elif engine == "vieneu":
        raw = cache_dir / f"{k}_raw.wav"
        _vieneu_say(text, voice, raw)
    elif engine == "clonevoice":
        global _clone
        if _clone is None:
            _clone = _CloneVoice(voice, cache_dir.parent)
        raw = cache_dir / f"{k}_raw.wav"
        _clone.say(text, voice, raw)
    else:
        raise ValueError(f"Engine giọng không hỗ trợ: {engine}")
    _to_wav(raw, final)
    raw.unlink(missing_ok=True)
    return final


def duration(path: Path) -> float:
    info = sf.info(str(path))
    return info.frames / info.samplerate
