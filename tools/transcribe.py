"""Nhận dạng lời nói tiếng Việt trong video (faster-whisper: GPU NVIDIA/CUDA nếu có, không thì CPU — tools/gpu.py) để biết video CÓ THOẠI hay không
và có mốc thời gian từng câu/từng chữ để cắt.

Dùng:  python tools/transcribe.py <video> <thư mục ra> [--model small]
Ra:    transcript.json  (segments + words có start/end, speech_ratio, has_speech)
       transcript.txt   (dạng dễ đọc: [12.34 → 15.10] câu nói ...), kèm các khoảng lặng > 0.6 s
Lần đầu tải model từ HuggingFace (small ≈ 470 MB) vào thư mục cache của máy.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import gpu  # noqa: F401  (ffmpeg đầy đủ; chọn cuda/cpu cho whisper)


def has_audio(video: Path) -> bool:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    return bool(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("outdir")
    ap.add_argument("--model", default=os.environ.get("WHISPER_MODEL", "small"))
    a = ap.parse_args()
    video, outdir = Path(a.video), Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                "default=nw=1:nk=1", str(video)], capture_output=True, text=True).stdout.strip())
    result = {"video": str(video), "duration": dur, "model": a.model, "segments": [], "speech_ratio": 0.0,
              "has_speech": False}
    if not has_audio(video):
        result["note"] = "video không có luồng âm thanh"
    else:
        from faster_whisper import WhisperModel
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "a.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
                            "-af", "highpass=f=80,afftdn=nf=-25", str(wav)], check=True)
            import soundfile as sf
            audio, _ = sf.read(str(wav), dtype="float32")  # tự đọc wav: tránh lỗi lệch phiên bản PyAV
            dev, ctype = gpu.whisper_device()  # AMD/Intel: ctranslate2 chỉ có CUDA -> CPU
            model = WhisperModel(a.model, device=dev, compute_type=ctype, cpu_threads=os.cpu_count() or 4)
            segs, info = model.transcribe(audio, language="vi", vad_filter=True, word_timestamps=True,
                                          beam_size=5, condition_on_previous_text=False,
                                          vad_parameters={"min_silence_duration_ms": 400})
            speech = 0.0
            for s in segs:
                words = [{"w": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2),
                          "p": round(w.probability, 2)} for w in (s.words or [])]
                # bỏ đoạn "ảo giác" xác suất thấp (nhạc nền, tiếng ồn bị nghe nhầm thành chữ)
                # no_speech_prob tính cho cả cửa sổ 30 s nên chỉ tin khi chữ cũng mờ (p thấp)
                avg_p = sum(w["p"] for w in words) / len(words) if words else 0.0
                if avg_p < 0.35 or (s.no_speech_prob > 0.6 and avg_p < 0.55):
                    continue
                result["segments"].append({"start": round(s.start, 2), "end": round(s.end, 2),
                                           "text": s.text.strip(), "words": words})
                speech += s.end - s.start
        result["speech_ratio"] = round(float(speech) / max(dur, 0.1), 3)
        n_words = sum(len(s["words"]) for s in result["segments"])
        result["has_speech"] = bool(result["speech_ratio"] >= 0.2 and n_words >= 12)
    (outdir / "transcript.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"# Thời lượng {dur:.2f}s — CÓ THOẠI: {'CÓ' if result['has_speech'] else 'KHÔNG'} "
             f"(tỉ lệ lời nói {result['speech_ratio'] * 100:.0f}%)", ""]
    prev = 0.0
    for s in result["segments"]:
        if s["start"] - prev > 0.6:
            lines.append(f"   … lặng {prev:.2f} → {s['start']:.2f} ({s['start'] - prev:.1f}s)")
        lines.append(f"[{s['start']:6.2f} → {s['end']:6.2f}] {s['text']}")
        prev = s["end"]
    (outdir / "transcript.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:3]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
