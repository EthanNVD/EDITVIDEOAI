"""Học phong cách từ một kênh TikTok/Reels/Shorts: lấy N video nhiều view nhất + M video mới nhất,
tải về (chỉ để phân tích nội bộ), rồi đo tự động cho từng video.

  python tools/hoc_kenh.py <link kênh> [--top 20] [--newest 10] [--scan 600] [--no-transcribe]

Ra thư mục mau/kenh/<tên kênh>/:
  danh-sach.json            toàn bộ video đã quét (id, view, like, ngày, tiêu đề)
  chon.json                 các video được chọn + lý do (top view / mới nhất)
  video/<id>.mp4            video tải về
  phan-tich/<id>/           transcript.txt/json, cuts.json, metrics.json, hook.jpg (0–4s), sheet.jpg (1 khung/s)
  tong-hop.json             bảng số liệu gộp để so sánh
  hook-<k>.jpg              ảnh ghép 3–4 giây đầu của 10 video/ảnh (để xem nhanh kiểu hook, chữ, bố cục)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if "yt_dlp" in cmd and re.search(r"(?i)solving (js|javascript) challenge|captcha", (r.stderr or "") + (r.stdout or "")):
        # Trang đòi vượt lớp chống bot: không làm. Người dùng tự tải video mẫu vào mau/video/ hoặc xem bằng trình duyệt.
        raise SystemExit("DỪNG: trang yêu cầu vượt thử thách chống bot — không tải tự động. "
                         "Hãy tự tải video mẫu bỏ vào mau/video/, hoặc phân tích bằng cách xem trong trình duyệt.")
    return r


def list_channel(url: str, scan: int) -> list[dict]:
    r = run([PY, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", str(scan), "-J", url])
    if r.returncode != 0 or not r.stdout.strip():
        raise SystemExit(f"Không đọc được kênh {url}:\n{r.stderr[-800:]}")
    data = json.loads(r.stdout)
    out = []
    for e in data.get("entries", []):
        out.append({"id": e["id"], "url": e.get("url") or e.get("webpage_url"), "views": e.get("view_count") or 0,
                    "likes": e.get("like_count"), "comments": e.get("comment_count"),
                    "time": e.get("timestamp"), "duration": e.get("duration"), "title": e.get("title") or ""})
    return out


def download(entry: dict, vdir: Path) -> Path | None:
    dst = vdir / f"{entry['id']}.mp4"
    if dst.exists():
        return dst
    r = run([PY, "-m", "yt_dlp", "-q", "--no-warnings", "-f", "b[ext=mp4]/b", "-S", "res:1080",
             "-o", str(vdir / "%(id)s.%(ext)s"), entry["url"]])
    if not dst.exists():
        cand = list(vdir.glob(f"{entry['id']}.*"))
        if cand:
            cand[0].rename(dst)
    if not dst.exists():
        print(f"  ! tải lỗi {entry['id']}: {r.stderr.strip()[-200:]}")
        return None
    return dst


def probe(v: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)])
    return json.loads(r.stdout)


def scene_cuts(v: Path) -> list[float]:
    r = run(["ffmpeg", "-hide_banner", "-i", str(v), "-vf", "scale=270:-2,select='gt(scene,0.28)',showinfo",
             "-an", "-f", "null", "-"])
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def audio_metrics(v: Path) -> dict:
    """Ước lượng: độ ồn, số 'cú' âm thanh nổi bật (SFX/phách), có nhạc nền liên tục không."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True)
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    if x.size < 16000:
        return {"has_audio": False}
    hop = 400  # 25 ms
    n = x.size // hop
    frames = x[: n * hop].reshape(n, hop)
    rms = np.sqrt((frames ** 2).mean(1) + 1e-9)
    db = 20 * np.log10(rms)
    spec = np.abs(np.fft.rfft(frames * np.hanning(hop), axis=1))
    flux = np.maximum(spec[1:] - spec[:-1], 0).sum(1)
    thr = np.median(flux) + 4 * flux.std()
    peaks = np.where((flux[1:-1] > thr) & (flux[1:-1] > flux[:-2]) & (flux[1:-1] > flux[2:]))[0]
    hi = spec[:, int(spec.shape[1] * 0.25):].sum(1) / (spec.sum(1) + 1e-9)  # tỉ lệ tần cao (nhạc/hi-hat)
    quiet = float((db < -45).mean())
    return {"has_audio": True, "mean_db": round(float(db.mean()), 1), "quiet_ratio": round(quiet, 3),
            "impacts": int(len(peaks)), "impacts_per_10s": round(len(peaks) / (x.size / 16000) * 10, 1),
            "impact_times": [round(float(p * hop / 16000), 2) for p in peaks[:60]],
            "hf_ratio": round(float(np.median(hi)), 3), "music_bed_likely": bool(quiet < 0.05)}


def strips(v: Path, adir: Path, dur: float):
    adir.mkdir(parents=True, exist_ok=True)
    times = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
    fil = ";".join(f"[0:v]trim=start={t}:duration=0.04,setpts=PTS-STARTPTS,scale=180:320,"
                   f"drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='{t:.1f}s':x=4:y=4:fontsize=18:"
                   f"fontcolor=yellow:box=1:boxcolor=black@0.6[f{i}]" for i, t in enumerate(times) if t < dur)
    k = len([t for t in times if t < dur])
    fil += ";" + "".join(f"[f{i}]" for i in range(k)) + f"hstack=inputs={k}[out]"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-filter_complex", fil, "-map", "[out]", "-frames:v", "1",
         str(adir / "hook.jpg")])
    cols = 10
    rows = max(1, int(np.ceil(dur / cols)))
    run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-vf",
         f"fps=1,scale=120:213,drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='%{{pts\\:hms}}':x=2:y=2:"
         f"fontsize=12:fontcolor=yellow:box=1:boxcolor=black@0.6,tile={cols}x{rows}", "-frames:v", "1",
         str(adir / "sheet.jpg")])


def mosaic(items: list[tuple[str, Path]], out: Path):
    """Ghép hook.jpg của nhiều video thành một ảnh (mỗi hàng một video)."""
    imgs = [(label, p) for label, p in items if p.exists()]
    if not imgs:
        return
    args, fil = [], []
    for i, (label, p) in enumerate(imgs):
        args += ["-i", str(p)]
        fil.append(f"[{i}:v]scale=-2:200,pad=iw+150:ih:150:0:color=black,drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':"
                   f"text='{label}':x=6:y=80:fontsize=16:fontcolor=white[r{i}]")
    # chiều rộng các hàng có thể khác nhau (video ngắn < 4s) -> pad cho bằng
    fil2 = ";".join(fil) + ";" + ";".join(f"[r{i}]pad=1400:200:0:0:color=black[q{i}]" for i in range(len(imgs)))
    fil2 += ";" + "".join(f"[q{i}]" for i in range(len(imgs))) + f"vstack=inputs={len(imgs)}[out]"
    run(["ffmpeg", "-v", "error", "-y"] + args + ["-filter_complex", fil2, "-map", "[out]", "-frames:v", "1", str(out)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--newest", type=int, default=10)
    ap.add_argument("--scan", type=int, default=600)
    ap.add_argument("--no-transcribe", action="store_true")
    a = ap.parse_args()
    handle = re.search(r"@([\w.\-]+)", a.url)
    name = handle.group(1) if handle else re.sub(r"\W+", "_", a.url)[-40:]
    base = ROOT / "mau" / "kenh" / name
    vdir, adir = base / "video", base / "phan-tich"
    vdir.mkdir(parents=True, exist_ok=True)

    lst_path = base / "danh-sach.json"
    if lst_path.exists():
        entries = json.loads(lst_path.read_text(encoding="utf-8"))
    else:
        print(f"quét kênh @{name} (tối đa {a.scan} video)…")
        entries = list_channel(a.url, a.scan)
        lst_path.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {len(entries)} video trong danh sách")
    newest = sorted(entries, key=lambda e: e["time"] or 0, reverse=True)[: a.newest]
    top = sorted(entries, key=lambda e: e["views"], reverse=True)[: a.top]
    chosen, seen = [], set()
    for tag, group in (("top", top), ("moi", newest)):
        for e in group:
            if e["id"] not in seen:
                seen.add(e["id"])
                chosen.append({**e, "tag": tag})
            elif tag == "moi":
                next(c for c in chosen if c["id"] == e["id"])["tag"] = "top+moi"
    (base / "chon.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = []
    for k, e in enumerate(chosen, 1):
        d = adir / e["id"]
        mfile = d / "metrics.json"
        if mfile.exists():
            summary.append(json.loads(mfile.read_text(encoding="utf-8")))
            continue
        print(f"[{k}/{len(chosen)}] {e['id']} {e['tag']} {e['views']} view — {e['title'][:50]}")
        v = download(e, vdir)
        if v is None:
            continue
        info = probe(v)
        dur = float(info["format"]["duration"])
        vs = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
        cuts = scene_cuts(v)
        strips(v, d, dur)
        (d / "cuts.json").write_text(json.dumps(cuts), encoding="utf-8")
        if not a.no_transcribe:
            run([PY, str(ROOT / "tools" / "transcribe.py"), str(v), str(d)])
        tr = json.loads((d / "transcript.json").read_text(encoding="utf-8")) if (d / "transcript.json").exists() else {}
        segs = tr.get("segments", [])
        words = sum(len(s.get("words", [])) for s in segs)
        gaps = np.diff([0.0] + cuts + [dur])
        m = {"id": e["id"], "tag": e["tag"], "views": e["views"], "likes": e["likes"], "comments": e["comments"],
             "date": datetime.fromtimestamp(e["time"]).strftime("%Y-%m-%d") if e["time"] else None,
             "title": e["title"], "duration": round(dur, 2), "size": f"{vs.get('width')}x{vs.get('height')}",
             "cuts": len(cuts), "cuts_per_10s": round(len(cuts) / dur * 10, 2),
             "avg_shot": round(float(gaps.mean()), 2), "first_cut": cuts[0] if cuts else None,
             "cuts_first_3s": len([c for c in cuts if c < 3]),
             "has_speech": tr.get("has_speech"), "speech_ratio": tr.get("speech_ratio"),
             "words_per_sec": round(words / dur, 2) if dur else None,
             "first_words": " ".join(w["w"] for s in segs for w in s.get("words", []) if w["start"] < 3.2),
             **audio_metrics(v)}
        mfile.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        summary.append(m)
    (base / "tong-hop.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = [(f"{m['tag']} {m['views']//1000}K" if m['views'] >= 1000 else f"{m['tag']} {m['views']}",
             adir / m["id"] / "hook.jpg") for m in summary]
    for i in range(0, len(rows), 10):
        mosaic(rows[i:i + 10], base / f"hook-{i // 10 + 1}.jpg")
    print(f"XONG {len(summary)} video -> {base}")


if __name__ == "__main__":
    main()
