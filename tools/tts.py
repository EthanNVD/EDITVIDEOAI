"""Giọng đọc. Chọn engine trong script.json -> "voice": {"engine": "edge" | "vieneu" | "clonevoice", ...}.

- edge   : giọng Microsoft (vi-VN-NamMinhNeural / vi-VN-HoaiMyNeural), cần mạng. Dùng tạm.
- vieneu : VieNeu-TTS chạy trên máy (CPU). Cần đăng nhập HuggingFace và đồng ý điều khoản neucodec.
- clonevoice : "Minh Quân" (MẶC ĐỊNH từ 04/12/2026, assets/voices/minh-quan, tốc độ gốc 1.0 = ~4,85 đơn vị/giây);
               "Giọng Shop" (speed 1.34), "Adam" là giọng tùy chọn; + 6 giọng preset (Quốc Bảo…) trong runtime/voices.
               Thiếu "speed" trong script -> dùng "speed" ghi trong voice.json của giọng.
               Chạy bằng engine audio.cpp (OmniVoice) trong thư mục runtime/ của repo,
               tải 1 lần bằng `python tools/setup_runtime.py`. Không cần app CloneVoice riêng,
               không cần ổ D:. Windows dùng GPU Vulkan (~10 s/câu), Linux dùng CPU (chậm hơn nhiều).
               {"engine":"clonevoice","voice":"Minh Quân","speed":1.0,"steps":32}
               Model OmniVoice là CC-BY-NC: chỉ dùng phi thương mại.
Video lồng giọng: say_take() ĐỌC LIỀN theo cụm ~14 s (shop 04/12/2026: đọc từng câu rồi ghép nghe ngang, cụt;
đọc cả bài 50 s một lần thì engine đọc sót chữ), có nhận dạng lời kiểm tra sót chữ, rồi chia lại theo câu ở chỗ
ngắt hơi để dựng cảnh khớp lời. "lien": false trong voice = kiểu cũ say() từng câu (cache theo câu).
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

import nhat_ky  # TỰ HỌC: ghi lỗi giọng (make.py bai-hoc)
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
        parts.append(_voice_fingerprint(voice.get("voice", "Minh Quân")))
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
        self.voice_wav, self.voice_text, self.voice_speed = find_clone_voice(voice.get("voice", "Minh Quân"), self.app)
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
                "options": {"language": "vi", "num_inference_steps": voice.get("steps", 32),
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
                nhat_ky.ghi("giong", f"engine CloneVoice sập, khởi động lại: {e}", self.work)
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


def _trim_ends(src, dst):
    """Chỉ cắt lặng ĐẦU và CUỐI (giữ nguyên chỗ ngắt hơi bên trong — đó là ranh giới câu của bản đọc liền)."""
    f = "silenceremove=start_periods=1:start_threshold=-45dB"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "44100",
                    "-af", f"{f},areverse,{f},areverse", str(dst)], check=True)


def _weight(text):
    """Đơn vị thời gian của một câu (âm tiết = 1, , ; : = 0,6, . ! ? = 0,9) — giống soat_kich_ban.don_vi."""
    import re
    w = 0.0
    for t in re.findall(r"[^\W_]+(?:-[^\W_]+)*|[,;:]|[.!?…]", text):
        w += 0.6 if t in ",;:" else 0.9 if t in ".!?…" else len(t.split("-"))
    return max(w, 1.0)


def _pauses(y, sr, th_db=-40.0, min_len=0.08):
    """Các khoảng ngắt hơi [(bắt đầu, kết thúc) giây] trong bản đọc: khung 10 ms có RMS < th_db, dài ≥ min_len."""
    import numpy as np
    hop = int(0.01 * sr)
    n = len(y) // hop
    rms = np.sqrt(np.mean(y[:n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = 20 * np.log10(rms + 1e-9) < th_db
    out, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * 0.01 >= min_len and i > 0 and j < n:
                out.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return out


_asr = None


def _toks(text):
    """Âm tiết viết thường, bỏ dấu (so khớp chịu được lỗi nhận dạng dấu thanh/tiếng Anh)."""
    import re
    import unicodedata
    s = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", s)


def _asr_words(y, sr):
    """Nhận dạng lời (faster-whisper, CPU) bản đọc: [(âm tiết bỏ dấu, giây bắt đầu)]; None nếu không có ASR."""
    import numpy as np
    global _asr
    try:
        if _asr is None:
            from faster_whisper import WhisperModel
            _asr = WhisperModel(os.environ.get("EDITVIDEO_ASR_MODEL", "small"), device="cpu", compute_type="int8")
        n = int(len(y) * 16000 / sr)
        a16 = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
        segs, _ = _asr.transcribe(a16, language="vi", word_timestamps=True, beam_size=5)
        words = []
        for s in segs:
            for w in s.words or []:
                for k, t in enumerate(_toks(w.word)):
                    words.append((t, w.start + k * 0.12))
        return words
    except Exception as e:  # noqa: BLE001
        print(f"  ! giọng: không nhận dạng được lời để kiểm tra ({e})")
        nhat_ky.ghi("giong", f"không nhận dạng được lời để kiểm tra sót chữ: {e}")
        return None


def _check(text, words):
    """(độ khớp 0–1, số âm tiết liền nhau bị ĐỌC SÓT dài nhất). Nghe nhầm tiếng Anh/dấu thanh (thay bằng cụm
    dài tương đương) không tính là sót."""
    import difflib
    a, b = _toks(text), [w for w, _ in words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    miss = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete" or (op == "replace" and (j2 - j1) < (i2 - i1) / 2):
            miss = max(miss, i2 - i1)
    return sm.ratio(), miss


def _line_starts(texts, words):
    """Giây bắt đầu câu 2..n trong một cụm đọc liền (so khớp âm tiết kịch bản với lời nhận dạng); None = không chắc."""
    import difflib
    script, starts = [], []
    for t in texts:
        starts.append(len(script))
        script += _toks(t)
    sm = difflib.SequenceMatcher(None, script, [w for w, _ in words], autojunk=False)
    m = {blk.a + k: blk.b + k for blk in sm.get_matching_blocks() for k in range(blk.size)}
    out = []
    for st in starts[1:]:
        hit = None
        for d in range(4):  # chữ đầu câu, hoặc 1–3 chữ sau nếu chữ đầu nhận sai (lùi lại theo nhịp đọc)
            if st + d in m:
                hit = words[m[st + d]][1] - d * 0.17
                break
        out.append(hit)
    return out


def _split(y, sr, texts, words):
    """Chia bản đọc liền của một cụm thành từng câu, cắt TRONG chỗ ngắt hơi. Trả [(mẫu âm, giây lặng sau)]."""
    import numpy as np
    total = len(y) / sr
    if len(texts) == 1:
        return [(y, 0.0)]
    pauses = _pauses(y, sr, min_len=0.05)
    marks = _line_starts(texts, words) if words else [None] * (len(texts) - 1)
    ws = [_weight(t) for t in texts]
    cuts, prev = [], 0.0
    for i in range(len(texts) - 1):
        if marks[i] is not None:
            exp, win = marks[i], 0.45
        else:
            rest = sum(ws[i:])
            exp, win = prev + (total - prev) * ws[i] / rest, 1.0
            print(f"  ! giọng: không khớp được chữ đầu câu \"{texts[i + 1][:30]}…\" — chia theo ước lượng")
            nhat_ky.ghi("giong", f"chia câu theo ước lượng (cắt cảnh có thể lệch lời): \"{texts[i + 1][:40]}\"")
        cand = [p for p in pauses if p[0] > prev + 0.3 and p[0] - win <= exp <= p[1] + win]
        if cand:
            p = min(cand, key=lambda p: abs(p[1] - exp))
            a, b = p[0] + 0.03, max(p[0] + 0.03, p[1] - 0.02)
        else:
            a = b = max(exp - 0.02, prev + 0.3)
        cuts.append((a, b))
        prev = b
    bounds = [0.0] + [c for ab in cuts for c in ab] + [total]
    out, f = [], int(0.008 * sr)
    for i in range(len(texts)):
        s, e = bounds[2 * i], bounds[2 * i + 1]
        seg = y[int(s * sr):int(e * sr)].copy()
        if len(seg) > 2 * f:  # vuốt 8 ms hai đầu, tránh tiếng tách ở chỗ chia
            seg[:f] *= np.linspace(0, 1, f)
            seg[-f:] *= np.linspace(1, 0, f)
        out.append((seg, round(bounds[2 * i + 2] - e, 3) if i + 1 < len(texts) else 0.0))
    return out


def _groups(texts, lim):
    """Gom câu liên tiếp thành cụm đọc liền ≤ lim đơn vị (câu dài hơn lim đứng riêng)."""
    out, cur, w = [], [], 0.0
    for i, t in enumerate(texts):
        tw = _weight(t)
        if cur and w + tw > lim:
            out.append(cur)
            cur, w = [], 0.0
        cur.append(i)
        w += tw
    return out + [cur] if cur else out


def say_take(texts, voice, cache_dir: Path):
    """ĐỌC LIỀN theo CỤM rồi chia lại theo câu để dựng cảnh khớp lời.

    Đo 04/12/2026 (Giọng Shop và Minh Quân, 32 bước): đọc cả bài ~50 s một lần thì engine ĐỌC SÓT/ĐẢO cả cụm câu
    (khớp chữ 0,83); đọc liền cụm ≤ ~14 s thì đúng chữ (0,90–0,96). Nên: gom các câu liên tiếp thành cụm ≤ "cum"
    đơn vị (mặc định 70 ≈ 14 s Minh Quân), đọc liền từng cụm, NHẬN DẠNG LỜI kiểm tra sót chữ — sót thì đọc lại
    (tối đa 3 lần, giữ bản khớp nhất) — rồi cắt câu trong chỗ ngắt hơi thật. Giữa hai cụm: khoảng nghỉ của style.
    Trả [(wav câu, giây lặng sau câu | None = cuối cụm)]."""
    import numpy as np
    cache_dir.mkdir(parents=True, exist_ok=True)
    fixed = [fix_english(t).strip() for t in texts]
    out = []
    for g in _groups(fixed, float(voice.get("cum", 70))):
        gt = [fixed[i] for i in g]
        k = _key("\n".join(gt) + "\n#cum", voice)
        manifest = cache_dir / f"cum_{k}.json"
        rows = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else None
        if not rows or not all((cache_dir / r["wav"]).exists() for r in rows):
            text = " ".join(gt)
            best = None
            for attempt in range(3):
                raw = cache_dir / f"cum_{k}_raw.wav"
                full = cache_dir / f"cum_{k}_try{attempt}.wav"
                engine = voice.get("engine", "edge")
                if engine == "clonevoice":
                    global _clone
                    if _clone is None:
                        _clone = _CloneVoice(voice, cache_dir.parent)
                    _clone.say(text, {**voice, "chunk": max(int(voice.get("chunk", 0)), len(text) + 50)}, raw)
                elif engine == "vieneu":
                    _vieneu_say(text, voice, raw)
                else:
                    raise ValueError(f"Engine '{engine}' không đọc liền được — dùng say() từng câu")
                _trim_ends(raw, full)
                raw.unlink(missing_ok=True)
                y, sr = sf.read(str(full))
                y = y if y.ndim == 1 else y[:, 0]
                words = _asr_words(y, sr)
                ratio, miss = _check(text, words) if words is not None else (1.0, 0)
                if best is None or (miss, -ratio) < (best[3], -best[2]):
                    best = (y, sr, ratio, miss, words)
                full.unlink(missing_ok=True)
                if miss < 4 and ratio >= 0.85:
                    break
                print(f"  ! giọng đọc sót/sai (khớp {ratio:.2f}, sót {miss} âm tiết) \"{text[:40]}…\" — đọc lại")
            y, sr, ratio, miss, words = best
            if miss >= 4 or ratio < 0.85:
                print(f"  ! CẢNH BÁO giọng: sau 3 lần vẫn khớp {ratio:.2f} (sót {miss}) — nghe lại cụm \"{text[:40]}…\"")
                nhat_ky.ghi("giong", f"đọc sót sau 3 lần (khớp {ratio:.2f}, sót {miss}): \"{text[:60]}\"", cache_dir.parent)
            rows = []
            for j, (seg, gap) in enumerate(_split(y, sr, gt, words)):
                name = f"cum_{k}_{j:02d}.wav"
                sf.write(str(cache_dir / name), seg.astype(np.float32), sr)
                rows.append({"wav": name, "gap": gap if j + 1 < len(gt) else None})
            manifest.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        out += [(cache_dir / r["wav"], r["gap"]) for r in rows]
    return out


def duration(path: Path) -> float:
    info = sf.info(str(path))
    return info.frames / info.samplerate
