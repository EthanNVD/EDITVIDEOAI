"""Dựng video từ script.json.

giọng đọc -> dòng thời gian (khớp khung hình, bám nhịp nhạc) -> từng cảnh (zoom, crash, jump-cut, freeze,
chụp liên thanh) -> chuyển cảnh (xfade) -> lớp chữ ASS (hook, phụ đề karaoke, nhãn, giá đập) -> âm thanh -> mp4.
Công thức cảnh xem recipes/ (chuyển thể từ video-shotcraft, Apache-2.0).
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

import gpu  # chọn phần cứng: ffmpeg đầy đủ, bộ nén GPU theo card, zoom CPU/GPU (tools/gpu.py)
import tts
import nhat_ky  # TỰ HỌC: ghi lỗi / chỗ lùi về dự phòng (make.py bai-hoc)

ROOT = Path(__file__).resolve().parents[1]
SR = 44100

# chuyển cảnh: tên -> (xfade transition, thời lượng giây, sfx)
XFADE = {
    "whip": ("slideleft", 0.20, "swoosh"),
    "zoom": ("zoomin", 0.25, "whoosh"),
    "flash": ("fadewhite", 0.18, "whoosh"),
    "blur": ("hblur", 0.25, "swoosh"),
    "slice": ("hlslice", 0.25, "swoosh"),
    "dissolve": ("fade", 0.35, None),
}
FILTER_THREADS = 4  # luồng lọc ffmpeg (đo 04/12/2026: 2→4 luồng không chậm hơn, cần cho giải mã GPU) (style.filter_threads / EDITVIDEO_FILTER_THREADS)
PAPARAZZI_CUTS = [0, 22, 40]  # khung hình: khoảng cách 22f -> 18f, dồn dập dần (beat-cut-moves)


# ---------------------------------------------------------------- tiện ích
def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def ts(sec):
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}:{sec % 60:05.2f}"


def load_mono(path):
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError(f"{path} phải là {SR} Hz")
    return data.mean(axis=1)


def place(track, sig, start, gain=1.0):
    s = int(round(start * SR))
    if s < 0:
        sig, s = sig[-s:], 0
    e = min(len(track), s + len(sig))
    if e > s:
        track[s:e] += sig[: e - s] * gain


# ---------------------------------------------------------------- dòng thời gian
def orig_wav(source, a, b, cache):
    """Cắt lời thoại gốc [a, b] từ video đã chuẩn hoá: lọc ồn, lọc rền thấp, mono 44.1 kHz."""
    cache.mkdir(parents=True, exist_ok=True)
    out = cache / f"orig_{a:07.3f}_{b:07.3f}.wav"
    has_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(source)], capture_output=True, text=True).stdout.strip()
    if not out.exists() and not has_audio:  # video thô tắt tiếng: đoạn "orig" thành khoảng lặng (hình chạy trước lời)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono",
                        "-t", f"{b - a:.3f}", str(out)], check=True)
    if not out.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(source),
                        "-vn", "-ac", "1", "-ar", str(SR), "-af",
                        "highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,"
                        "afade=t=in:d=0.02,areverse,afade=t=in:d=0.04,areverse",
                        str(out)], check=True)
    return out


def build_timeline(script, style, project, source=None):
    """Mỗi câu là MỘT trong hai loại:
    - "speak": câu đọc bằng giọng AI (video không thoại, hoặc chèn hook/CTA).
    - "orig": {"start": a, "end": b}: đoạn lời thoại gốc trong video (video có thoại).
    - "mute": giây: không lời, chỉ nhạc + hình (chữ chú thích `caption` gánh nội dung).
    """
    gap = style["gap_between_lines"]
    cache = project / "cache" / "voice"
    t = 0.0
    # đọc liền (mặc định với giọng clone): mỗi chuỗi câu "speak" liên tiếp đọc MỘT lần rồi chia theo chỗ ngắt hơi;
    # khoảng lặng giữa các câu là chỗ ngắt thật của giọng, không chèn gap_between_lines
    take = {}
    if script["voice"].get("engine") in ("clonevoice", "vieneu") and script["voice"].get("lien", True):
        runs, cur = [], []
        for i, line in enumerate(script["lines"]):
            if line.get("orig") or line.get("mute"):
                runs, cur = runs + [cur], []
            else:
                cur.append(i)
        for run in runs + [cur]:
            if len(run) < 2:
                continue
            try:
                parts = tts.say_take([script["lines"][i]["speak"] for i in run], script["voice"], cache)
            except Exception as e:  # đọc liền lỗi: về kiểu từng câu (vẫn cùng giọng)
                print(f"  ! đọc liền lỗi ({e}) — đọc từng câu")
                nhat_ky.ghi("giong", f"đọc liền lỗi, phải đọc từng câu (sai chuẩn shop): {e}", project)
                break
            for i, (w, g) in zip(run, parts):
                take[i] = (w, g if i != run[-1] else None)
    for li, line in enumerate(script["lines"]):
        if line.get("orig"):
            a, b = float(line["orig"]["start"]), float(line["orig"]["end"])
            wav = orig_wav(source, a, b, cache)
        elif line.get("mute"):
            # đoạn chỉ có nhạc + hình (kiểu video không lời của kênh thương hiệu): khoảng lặng "mute" giây
            cache.mkdir(parents=True, exist_ok=True)
            wav = cache / f"mute_{float(line['mute']):.2f}.wav"
            if not wav.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                                "-t", f"{float(line['mute']):.2f}", str(wav)], check=True)
        elif li in take:
            wav = take[li][0]
        else:
            try:
                wav = tts.say(line["speak"], script["voice"], cache)
            except Exception as e:  # giọng hỏng: CHỈ đổi giọng khi script ghi rõ "fallback" (shop luôn dùng giọng chuẩn Minh Quân)
                fb = script["voice"].get("fallback")
                if not fb or script["voice"].get("engine") == fb.get("engine"):
                    raise SystemExit(f"DỪNG: giọng {script['voice'].get('voice', script['voice'].get('engine'))} lỗi: "
                                     f"{e} — chạy `make.py kiem-tra`; không tự đổi sang giọng khác.") from e
                print(f"  ! giọng {script['voice'].get('engine')} lỗi ({e}); cả video đổi sang giọng dự phòng {fb}")
                script["voice"] = fb
                return build_timeline(script, style, project, source)
        d = tts.duration(wav)
        line["_wav"], line["_start"], line["_dur"] = wav, t, d
        # lời gốc nối sát nhau cho tự nhiên; câu AI giữ khoảng thở của style
        if li in take and take[li][1] is not None:
            line["gap"] = take[li][1]  # khoảng ngắt thật của bản đọc liền
        t += d + line.get("gap", 0.06 if line.get("orig") else gap)
    last_gap = script["lines"][-1].get("gap", 0.06 if script["lines"][-1].get("orig") else gap)
    total = t - last_gap + style["tail"]
    lines = script["lines"]
    for i, line in enumerate(lines):
        line["_slot_end"] = lines[i + 1]["_start"] if i + 1 < len(lines) else total
    return total


SYL_RE = re.compile(r"[^\W_]+(?:-[^\W_]+)*|[,;:]|[.!?…]", re.UNICODE)


def keyword_time(line, kw, after=0):
    """Giây (tuyệt đối) giọng đọc bắt đầu nói `kw` trong câu `line`, tìm từ ký tự `after`.
    Ước lượng theo âm tiết: tiếng Việt đọc đều từng âm tiết (từ nối gạch '-' = nhiều âm tiết);
    dấu , ; : nghỉ ~0,6 âm tiết, dấu . ! ? nghỉ ~0,9. Trả (giây, vị trí ký tự) hoặc None."""
    text = line.get("speak") or ""
    i = text.lower().find(kw.lower(), after)
    if i < 0:
        return None
    toks = []
    for m in SYL_RE.finditer(text):
        tok = m.group()
        toks.append((m.start(), 0.6 if tok in ",;:" else 0.9 if tok in ".!?…" else float(len(tok.split("-")))))
    while toks and text[toks[-1][0]] in ",;:.!?…":  # dấu câu cuối: TTS đã cắt lặng
        toks.pop()
    total = sum(w for _, w in toks) or 1.0
    before = sum(w for p, w in toks if p < i)
    return line["_start"] + line["_dur"] * before / total, i


def calm_fx(effect, trans, style):
    """Kênh mẫu: chỉ cắt thẳng hoặc hoà tan nhẹ; chỉ zoom chậm/đứng yên (không punch/crash/chớp)."""
    if style.get("calm"):
        trans = trans if trans in ("cut", "dissolve") else "cut"
        effect = effect if effect in ("zoom_in", "zoom_out", "static") else "zoom_in"
    return effect, trans


def visual_shots(script, style):
    """Dải hình tách khỏi lời (học từ kênh mẫu 03/12/2026): script["visual"] là danh sách cảnh theo thứ tự;
    cảnh đầu bắt đầu ở 0, mỗi cảnh sau bắt đầu khi giọng đọc nói tới từ khoá `at` (cắt sớm `lead` giây, mặc định
    style.cut_lead = 0,3), hoặc ở đầu câu `at_line`, hoặc ở giây `t`; `shift` cộng thêm giây. Từ khoá được tìm
    lần lượt từ chỗ cảnh trước, nên từ lặp lại sẽ khớp lần nói kế tiếp; `line` giới hạn tìm trong một câu.
    Cảnh ngắn hơn style.visual_min (1,2 s) bị bỏ kèm cảnh báo."""
    fps = style["fps"]
    lines = script["lines"]
    ids = {ln.get("id"): k for k, ln in enumerate(lines)}
    end_t = lines[-1]["_slot_end"]
    lead_def = style.get("cut_lead", 0.3)
    vmin = style.get("visual_min", 1.2)
    warnings, starts = [], []
    cur_line, cur_pos = 0, 0
    for k, v in enumerate(script["visual"]):
        if "src" not in v:
            raise ValueError(f"visual #{k + 1} thiếu 'src'")
        if k == 0:
            t = 0.0
        elif "at" in v:
            rng = [ids[v["line"]]] if v.get("line") else range(cur_line, len(lines))
            hit = None
            for li in rng:
                r = keyword_time(lines[li], v["at"], cur_pos if li == cur_line else 0)
                if r:
                    hit, cur_line, cur_pos = r[0], li, r[1] + len(v["at"])
                    break
            if hit is None:
                raise ValueError(f"visual #{k + 1}: không thấy '{v['at']}' trong lời đọc (sau cảnh trước)")
            t = hit - v.get("lead", lead_def)
        elif "at_line" in v:
            li = ids[v["at_line"]]
            t, cur_line, cur_pos = lines[li]["_start"] - v.get("lead", 0.0), li, 0
        elif "t" in v:
            t = float(v["t"])
        else:
            raise ValueError(f"visual #{k + 1} cần 'at', 'at_line' hoặc 't'")
        t += v.get("shift", 0.0)
        if starts and t - starts[-1][0] < vmin:
            warnings.append(f"visual #{k + 1} ('{v.get('at', v.get('at_line', t))}') cách cảnh trước "
                            f"{t - starts[-1][0]:.2f}s < {vmin}s — bỏ")
            continue
        starts.append((t, v))
    if end_t - starts[-1][0] < vmin and len(starts) > 1:
        warnings.append(f"cảnh cuối chỉ {end_t - starts[-1][0]:.2f}s — gộp vào cảnh trước")
        starts.pop()
    shots = []
    frames = [round(t * fps) for t, _ in starts] + [round(end_t * fps)]
    for k, (t, v) in enumerate(starts):
        n = frames[k + 1] - frames[k]
        line = next((ln for ln in lines if ln["_start"] - 0.01 <= t < ln["_slot_end"]), lines[0])
        effect, trans = calm_fx(v.get("effect", "zoom_in"), v.get("trans", "cut") if k else "cut", style)
        if n / fps > 7.5:
            warnings.append(f"cảnh #{k + 1} dài {n / fps:.1f}s (kênh mẫu hiếm khi > 7 s)")
        shots.append({**v, "f": frames[k], "n": n, "t": frames[k] / fps, "dur": n / fps,
                      "speed": v.get("speed", 1.0), "effect": effect, "zamt": style.get("zoom_amount", 0.10),
                      "zoom": v.get("zoom", 1.0), "focus": v.get("focus", [0.5, 0.5]),
                      "trans": trans, "line": line, "first_in_line": k == 0})
    return shots, warnings


def build_shots(script, style, src_dur, cuts=()):
    fps = style["fps"]
    bpm = style.get("music", {}).get("bpm")
    beat = 60.0 / bpm if (bpm and style.get("beat_snap")) else None
    shots, warnings = visual_shots(script, style) if script.get("visual") else ([], [])
    for line in ([] if script.get("visual") else script["lines"]):
        f0, f1 = round(line["_start"] * fps), round(line["_slot_end"] * fps)
        if shots:  # nối liền khung hình với câu trước
            f0 = shots[-1]["f"] + shots[-1]["n"]
        items = line.get("shots") or [{}]
        if style.get("min_shot") and not line.get("orig"):
            # nhịp kênh mẫu: không chia câu thành cảnh ngắn hơn min_shot giây (thường còn 1 cảnh / câu)
            slot = line["_slot_end"] - line["_start"]
            items = items[:max(1, int(slot // style["min_shot"]))]
        if line.get("orig"):  # cảnh không ghi src = hình khớp tiếng (người nói đúng khẩu hình)
            o = float(line["orig"]["start"])
            items = [dict(s, _sync=o) if "src" not in s else s for s in items]
        elif any("src" not in s for s in items):
            raise ValueError(f"câu '{line.get('id')}' có cảnh thiếu 'src'")
        wsum = sum(s.get("w", 1) for s in items)
        bounds, acc = [f0], 0.0
        for s in items[:-1]:
            acc += s.get("w", 1) / wsum
            b = f0 + (f1 - f0) * acc
            if beat:  # cắt trên phách nhạc nếu lệch < 0,3 s và cảnh còn >= 0,5 s (music-beat-sync)
                snapped = round(b / fps / beat) * beat * fps
                if (abs(snapped - b) < 0.3 * fps and snapped - bounds[-1] >= 0.5 * fps
                        and f1 - snapped >= 0.5 * fps):
                    b = snapped
            bounds.append(int(round(b)))
        bounds.append(f1)
        for k, s in enumerate(items):
            n = bounds[k + 1] - bounds[k]
            trans = s.get("trans") or (line.get("trans") if k == 0 else None) or "cut"
            if "_sync" in s:
                s = dict(s, src=s["_sync"] + max(0.0, bounds[k] / fps - line["_start"]),
                         effect=s.get("effect", "static"))
            effect, trans = calm_fx(s.get("effect", "zoom_in"), trans, style)
            shots.append({**s, "f": bounds[k], "n": n, "t": bounds[k] / fps, "dur": n / fps,
                          "speed": s.get("speed", 1.0), "effect": effect,
                          "zamt": style.get("zoom_amount", 0.10),
                          "zoom": s.get("zoom", 1.0), "focus": s.get("focus", [0.5, 0.5]),
                          "trans": trans, "line": line, "first_in_line": k == 0})
    # khung dư cho chuyển cảnh xfade: cảnh trước kéo dài thêm đúng thời lượng chuyển cảnh
    for i, s in enumerate(shots):
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        s["extra"] = round(XFADE[nxt["trans"]][1] * fps) if nxt and nxt["trans"] in XFADE else 0
        need = (s["n"] + s["extra"]) / fps * s["speed"]
        if s["effect"] == "paparazzi":
            need = 0.1
        if s["src"] + need > src_dur - 0.05:
            new = max(0.0, src_dur - 0.05 - need)
            warnings.append(f"cảnh {s['src']:.1f}s thiếu {s['src'] + need - src_dur:.2f}s, lùi về {new:.1f}s")
            s["src"] = new
        # cảnh vắt qua chỗ cắt có sẵn trong video gốc (clip.json "cuts") -> hình nhảy giữa cảnh
        cut = next((c for c in cuts if s["src"] + 0.15 < c < s["src"] + need - 0.15), None)
        if cut is not None:
            warnings.append(f"cảnh #{i + 1} (gốc {s['src']:.1f}s, dài {need:.1f}s) vắt qua chỗ cắt gốc {cut:.1f}s "
                            f"— hình nhảy giữa cảnh; dời src hoặc thêm điểm cắt")
    return shots, warnings


# ---------------------------------------------------------------- hình: từng cảnh
def zoom_expr(s, fps):
    N = s["n"] + s["extra"]
    b = s["zoom"]
    eff = s["effect"]
    a = s.get("zamt", 0.10)
    if eff == "zoom_in":
        return f"{b}*(1+{a}*min(on/{N},1))"
    if eff == "zoom_out":
        return f"{b}*(1+{1.2 * a:.3f}-{1.2 * a:.3f}*min(on/{N},1))"
    if eff == "punch":
        return f"{b}*(1.10+0.14*exp(-on/5))"
    if eff == "crash":  # crash-zoom-punch: lùi nhẹ 6f rồi đẩy gấp 6f, chạm đích nảy lại hoặc rung
        a = max(8, round(s.get("at", 0.35) * fps))
        Z = s.get("zoom_to", 1.7)
        ov = 0.05 if s.get("land", "shake") == "bounce" else 0.0
        return (f"{b}*if(lt(on,{a - 6}),1+0.015*on/{a - 6},if(lt(on,{a}),1.015-0.045*(on-{a - 6})/6,"
                f"if(lt(on,{a + 6}),0.97+({Z}-0.97)*pow((on-{a})/6,2),{Z}*(1+{ov}*exp(-(on-{a + 6})/2.5)))))")
    if eff == "jumpcut":  # rhythm-interrupt: 3 nấc phóng to, nhảy cứng không chuyển tiếp
        L = s.get("levels", [1.0, 1.22, 1.5])
        return f"{b}*if(lt(on,{N}/3),{L[0]},if(lt(on,2*{N}/3),{L[1]},{L[2]}))"
    if eff == "paparazzi":  # beat-cut-moves: 3 lần chụp, mỗi lần một cỡ khung, có dư chấn 1.03->1
        L = s.get("levels", [1.0, 1.4, 1.85])
        c = PAPARAZZI_CUTS
        return (f"{b}*if(lt(on,{c[1]}),{L[0]}*(1+0.03*exp(-on/2)),if(lt(on,{c[2]}),"
                f"{L[1]}*(1+0.03*exp(-(on-{c[1]})/2)),{L[2]}*(1+0.03*exp(-(on-{c[2]})/2))))")
    if eff == "freeze":  # speed-ramp-freeze: chạy rồi đứng hình, phóng nhẹ trong lúc đứng
        a = max(1, round(s.get("at", 1.0) * fps))
        return f"{b}*(1+0.05*min(on,{a})/{a}+0.02*max(on-{a},0)/{N})"
    return f"{b}"


def shake_terms(s, shakes, fps):
    """Rung khung khi có cú đập (impact). Biên độ tính theo điểm ảnh của khung đã phóng 1,5 lần."""
    tx, ty = "", ""
    for t0, amp in shakes:
        k = round((t0 - s["t"]) * fps)
        if 0 <= k < s["n"] + s["extra"]:
            a = amp * 1.5
            tx += f"+{a}*exp(-(on-{k})/2.2)*sin((on-{k})*2.6)*gte(on,{k})"
            ty += f"+{a * 0.7}*exp(-(on-{k})/2.2)*cos((on-{k})*3.1)*gte(on,{k})"
    return tx, ty


def shot_chain(i, s, style, shakes, zoom="cpu"):
    """Một cảnh: chỉnh tốc độ/khung, phóng + lia theo zoom_expr, rung khi va đập.
    zoom="cpu": phóng 1,5 lần (lanczos) rồi zoompan — trên RX 580 nhanh gấp đôi GPU (đo 04/12/2026).
    zoom="gpu": libplacebo (Vulkan) cắt khung lẻ điểm ảnh + phóng ewa_lanczos — dùng trên NVIDIA."""
    W, H, fps = style["width"], style["height"], style["fps"]
    N = s["n"] + s["extra"]
    head = f"[{i}:v]setpts=(PTS-STARTPTS)/{s['speed']},fps={fps}"
    if s["effect"] == "paparazzi":
        head += f",trim=end_frame=1,loop=loop={N + 5}:size=1:start=0,setpts=N/{fps}/TB"
    elif s["effect"] == "freeze":
        a = max(1, round(s.get("at", 1.0) * fps))
        head += f",trim=end_frame={a},tpad=stop_mode=clone:stop_duration={N / fps + 1:.2f}"
    z = zoom_expr(s, fps)
    fx, fy = s["focus"]
    tx, ty = shake_terms(s, shakes, fps)
    tail = (f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={N},setpts=PTS-STARTPTS,"
            f"format=yuv420p,setsar=1,settb=AVTB[v{i}]")
    if zoom == "gpu":
        # cùng công thức: 'on' (khung ra) -> 'n'; biên độ rung tính trên khung 1,5 lần -> chia 1,5 về khung gốc
        zn = re.sub(r"\bon\b", "n", z)
        sx = re.sub(r"\bon\b", "n", tx).replace("+", "+(1/1.5)*") if tx else ""
        sy = re.sub(r"\bon\b", "n", ty).replace("+", "+(1/1.5)*") if ty else ""
        return (f"{head},libplacebo=w={W}:h={H}:crop_w='iw/({zn})':crop_h='ih/({zn})':"
                f"crop_x='(iw-cw)*{fx}{sx}':crop_y='(ih-ch)*{fy}{sy}':upscaler=ewa_lanczos:format=yuv420p,{tail}")
    return (f"{head},scale={int(W * 1.5)}:{int(H * 1.5)}:flags=lanczos,"
            f"zoompan=z='{z}':x='(iw-iw/zoom)*{fx}{tx}':y='(ih-ih/zoom)*{fy}{ty}':d=1:s={W}x{H}:fps={fps},{tail}")


def video_graph(shots, source, style, shakes, zoom="cpu", hw_off=False):
    args, chains = [], []
    for i, s in enumerate(shots):
        src_len = (s["n"] + s["extra"]) / style["fps"] * s["speed"] + 0.4
        # -threads 1: mỗi cảnh một bộ giải mã; giải mã đa luồng giữ nhiều khung đệm/luồng → 15+ cảnh hết RAM (04/12/2026)
        args += gpu.hwdec_args(hw_off) + ["-threads", "1", "-ss", f"{s['src']:.3f}", "-t", f"{src_len:.3f}",
                                    "-i", str(source)]
        chains.append(shot_chain(i, s, style, shakes, zoom))
    acc = "v0"
    for i in range(1, len(shots)):
        s, out = shots[i], f"x{i}"
        if s["trans"] in XFADE:
            name, d, _ = XFADE[s["trans"]]
            chains.append(f"[{acc}][v{i}]xfade=transition={name}:duration={d}:offset={s['t']:.4f}[{out}]")
        else:
            chains.append(f"[{acc}][v{i}]concat=n=2:v=1:a=0,settb=AVTB[{out}]")
        acc = out
    return args, chains, acc


# ---------------------------------------------------------------- chữ (ASS)
ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{cap_font},{cap_size},{cap_color},&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,{cap_outline},4,5,40,40,0,1
Style: Kar,{cap_font},{cap_size},{cap_hi},{cap_color},&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,{cap_outline},4,5,40,40,0,1
Style: Hook,{hook_font},{hook_size},&H00FFFFFF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,10,5,5,30,30,0,1
Style: Badge,{label_font},{badge_size},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,1,0,1,5,3,5,30,30,0,1
Style: Marker,{title_font},{marker_size},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,1,0,1,5,3,5,30,30,0,1
Style: Red,{label_font},60,&H00FFFFFF,&H000000FF,&H002020E0,&H80000000,0,0,0,0,100,100,0,0,1,5,2,5,30,30,0,1
Style: Price,{hook_font},170,&H0000E5FF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,12,6,5,30,30,0,1
Style: Old,{badge_font},80,&H00E6E6E6,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,6,0,5,30,30,0,1
Style: Box,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Label,{label_font},{label_size},{label_fg},&H000000FF,{label_ol},&H80000000,0,0,0,0,100,100,1,0,1,4,3,5,30,30,0,1
Style: Title,{title_font},{title_size},{title_fg},&H000000FF,{title_ol},&H80000000,-1,0,0,0,100,100,1,0,1,5,4,5,30,30,0,1
Style: Tick,{label_font},44,&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,3,0,1,3,2,4,0,0,0,1
Style: Big,{big_font},{big_size},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,6,5,5,30,30,0,1
Style: Sub,{label_font},{sub_size},&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,4,0,1,4,3,5,30,30,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

POP = r"\fscx60\fscy60\t(0,110,\fscx108\fscy108)\t(110,180,\fscx100\fscy100)"
WORD_RE = re.compile(r"\w+", re.UNICODE)


def ev(start, end, style, text, layer=1):
    return f"Dialogue: {layer},{ts(start)},{ts(end)},{style},,0,0,0,,{text}"


def inline_color(c):
    return f"&H{c.replace('&H', '').replace('&', '')[-6:]}&"


def syllables(text):
    return max(1, len(WORD_RE.findall(text)))


def caption_events(line, cs):
    """Phụ đề 2–4 chữ/lần. mode 'karaoke': chữ đổi màu theo giọng đọc (type-rhythm-sync).
    mode 'off' (mặc định của dự án này): không chạy phụ đề lời đọc; chữ trên hình chỉ còn
    logo, nhãn ưu đãi/số liệu và CTA."""
    if cs.get("mode", "off") == "off" or not line.get("caption"):
        return []
    words = line["caption"].split()
    keys = {w.lower() for k in line.get("keywords", []) for w in WORD_RE.findall(k)}
    keys |= {"".join(WORD_RE.findall(k)).lower() for k in line.get("keywords", [])}
    # không tách cụm từ khoá ra hai lần hiện
    glue = {i for k in line.get("keywords", []) if len(k.split()) > 1
            for i in range(len(words) - 1)
            if " ".join(words[i:i + len(k.split())]).lower().strip(",.!?") == k.lower()}
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        full = len(cur) >= cs["max_words"] and i not in glue
        if full or re.search(r"[,.!?–-]$", w):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    total = sum(syllables(" ".join(c)) for c in chunks)
    hi, base = inline_color(cs["highlight"]), inline_color(cs["color"])
    karaoke = cs.get("mode") == "karaoke"
    t, out = line["_start"], []
    for i, c in enumerate(chunks):
        d = line["_dur"] * syllables(" ".join(c)) / total
        end = t + d if i + 1 < len(chunks) else line["_slot_end"] - 0.02
        parts = []
        for w in c:
            core = "".join(WORD_RE.findall(w)).lower()
            up = w.upper()
            if karaoke:
                k = max(1, int(d * 100 * syllables(w) / syllables(" ".join(c))))
                big = r"\fscx115\fscy115" if core in keys else ""
                back = r"\fscx100\fscy100" if core in keys else ""
                parts.append(f"{{\\kf{k}{big}}}{up}{{{back}}}" if big else f"{{\\kf{k}}}{up}")
            else:
                parts.append(f"{{\\c{hi}}}{up}{{\\c{base}}}" if core in keys else up)
        anim = POP if cs.get("pop") else ""
        out.append(ev(t, end, "Kar" if karaoke else "Cap", f"{{\\pos(540,{cs['y']}){anim}}}" + " ".join(parts)))
        t += d
    return out


def flash(t0, W, H, frames=4, alpha="40"):
    ms = int(frames / 30 * 1000)
    return ev(t0, t0 + frames / 30 + 0.02, "Box",
              f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\alpha&H{alpha}&\\t(0,{ms},\\alpha&HFF&)\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}",
              layer=9)


def light_leak(t0, W, H):
    """transition-hidden-cut kiểu 'vệt sáng ấm' giấu điểm cắt."""
    return ev(t0 - 0.12, t0 + 0.35, "Box",
              f"{{\\an7\\pos(0,0)\\1c&H3D8CFF&\\alpha&HFF&\\blur60\\t(0,120,\\alpha&H70&)\\t(150,470,\\alpha&HFF&)\\p1}}"
              f"m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}", layer=8)


def speed_lines(t0, W, H, n=18):
    """Tia tập trung (impact-feedback) quanh mép khung, nhấp 0,2 s khi giá đập xuống."""
    import math
    cx, cy, parts = W / 2, H / 2, []
    for k in range(n):
        a = 2 * math.pi * k / n + 0.11 * (k % 3)
        r0, r1 = 1150, 640 + 90 * (k % 4)
        w = 0.018
        p = [(cx + r0 * math.cos(a - w), cy + r0 * math.sin(a - w)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
             (cx + r0 * math.cos(a + w), cy + r0 * math.sin(a + w))]
        parts.append(f"m {p[0][0]:.0f} {p[0][1]:.0f} l {p[1][0]:.0f} {p[1][1]:.0f} {p[2][0]:.0f} {p[2][1]:.0f}")
    return ev(t0, t0 + 0.22, "Box", f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\alpha&H30&\\t(60,220,\\alpha&HFF&)\\p1}}"
                                     + " ".join(parts) + "{\\p0}", layer=8)


def text_width(text, size):
    """Ước lượng bề rộng chữ (px) cho phông đậm không chân: chữ hoa ~0,68, chữ thường ~0,55, dấu cách ~0,28."""
    w = 0.0
    for ch in text:
        w += 0.28 if ch == " " else (0.68 if ch.isupper() or ch.isdigit() else 0.55)
    return int(w * size)


def word_reveal(text, start_ms=0, gap_ms=110, win_ms=380, blur=16, rest_blur=0.6):
    """blur-slide (video-shotcraft): từng cụm từ hiện từ nhoè ra nét + mờ ra rõ, cùng một đường cong ease-out,
    cách nhau ~4 khung. Chữ tiếng Việt nên tách theo cụm 1–2 từ (dấu '|' trong text = ranh giới cụm tự chọn)."""
    chunks = [c.strip() for c in text.split("|")] if "|" in text else text.split(" ")
    out = []
    for i, c in enumerate(chunks):
        t0 = start_ms + i * gap_ms
        out.append(f"{{\\alpha&HFF&\\blur{blur}\\t({t0},{t0 + win_ms},0.45,\\alpha&H00&\\blur{rest_blur})}}{c}")
    return " ".join(out), start_ms + (len(chunks) - 1) * gap_ms + win_ms


def accent_bar(t0, t1, cx, y, w, color, H, h=9, delay_ms=0):
    """Gạch nhấn mảnh dưới chữ, quét trái → phải 10 khung (marker-underline-title, bản gọn: không nền chữ)."""
    x0, x1 = cx - w // 2, cx + w // 2
    d = delay_ms
    return ev(t0, t1, "Box", f"{{\\an7\\pos(0,0)\\1c{color}\\blur1\\clip({x0},0,{x0},{H})"
                             f"\\t({d},{d + 330},0.5,\\clip({x0},0,{x1},{H}))\\fad(0,180)\\p1}}"
                             f"m {x0} {y} l {x1} {y - 3} l {x1} {y + h - 3} l {x0} {y + h}{{\\p0}}", layer=3)


class Fx:
    """Gom các sự kiện ngoài chữ: âm thanh, rung khung, khung va đập."""

    def __init__(self):
        self.sfx, self.shakes, self.impacts = [], [], []
        self._cut_i = 0
        self.text_free_at, self.text_count = 0.0, 0  # chế độ chữ 'plain': giãn cách + đếm số lần chữ
        self.caption_count = 0  # chú thích tính năng góc dưới-trái (đếm riêng, không giãn cách với chữ khác)

    def cut_sfx(self, t, gain=0.7):
        # S2: hai mẫu luân phiên, âm lượng giảm dần để không thành "súng máy"
        name = ["whoosh", "swoosh"][self._cut_i % 2]
        g = gain * max(0.55, 1 - 0.12 * self._cut_i)
        self._cut_i += 1
        self.sfx.append((name, t - 0.2, g))


def overlay_events(line, total, fx, W, H, style):
    """Mỗi câu có thể có 'overlay' (một) và/hoặc 'overlays' (nhiều) — chữ trên hình gắn với câu đó."""
    out = []
    for ov in ([line["overlay"]] if line.get("overlay") else []) + list(line.get("overlays", [])):
        out += one_overlay(ov, line, total, fx, W, H, style)
    return out


def balance_lines(text, max_one=14):
    """Tách chữ thành 2 dòng dài gần bằng nhau (kênh mẫu luôn xếp chữ cân trên-dưới). '|' = chỗ tách tự chọn.
    Ngắn (≤ max_one ký tự) thì để một dòng."""
    if "|" in text:
        a, b = text.split("|", 1)
        return [a.strip(), b.strip()]
    words = text.split()
    if len(text) <= max_one or len(words) < 2:
        return [text]
    best = min(range(1, len(words)),
               key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


def hook_text(ov, line, total, fx, pl, txt):
    """Chữ hook đầu video kiểu @ducthuanreview (đo 04/12/2026 trên 3 video, 8 khung/s):
    - nội dung = câu nói đầu tiên RÚT GỌN ý (6–10 từ), viết như văn nói, in hoa, 2 dòng dài gần bằng nhau;
    - hiện ngay ~0,1 s, TỪNG TỪ ~75 ms/từ (cả câu ~0,5 s), không tiếng hiệu ứng;
    - giữ tới khi nói xong câu đầu (2,2–3,3 s kể từ đầu câu), mờ đi ~0,15 s trong khoảng lặng;
    - chữ trắng rất đậm, KHÔNG viền, bóng đen CỨNG lệch xuống-phải; dòng dài nhất ~80 % bề ngang; giữa khung."""
    hk = {"font": "Montserrat Black", "size_max": 100, "width": 860, "y": 960, "line_gap": 1.18, "shad": 6,
          "fscx": 106, "fsp": 2, "word_ms": 75, "word_fade_ms": 90, "fade_out_ms": 150,
          "min_hold": 2.2, "max_hold": 3.3, **pl.get("hook", {})}
    raw = ov["text"] if isinstance(ov["text"], str) else " | ".join(ov["text"])
    lines = [txt(s) for s in balance_lines(raw.replace("  ", " ").strip(), hk.get("max_one", 14))]
    t0 = line["_start"] + ov.get("delay", 0.1)
    speech_end = line["_start"] + line["_dur"] + 0.15
    t1 = min(max(speech_end, line["_start"] + hk["min_hold"]), line["_start"] + hk["max_hold"], total)
    if ov.get("dur"):
        t1 = min(t0 + float(ov["dur"]), total)
    # cùng một cỡ cho 2 dòng, dòng dài nhất rộng ~hk.width px
    longest = max(lines, key=lambda s: text_width(s, 100))
    w100 = text_width(longest, 100) * 0.7 * hk["fscx"] / 100 + hk["fsp"] * max(len(longest) - 1, 0)
    size = int(min(hk["size_max"], 100 * hk["width"] / max(w100, 1)))
    gap = int(size * hk["line_gap"])
    y_mid = ov.get("y", hk["y"])
    ys = [y_mid] if len(lines) == 1 else [y_mid - gap // 2, y_mid + gap - gap // 2]
    out, k = [], 0
    for y, s in zip(ys, lines):
        parts = []
        for w in s.split(" "):
            a = k * hk["word_ms"]
            parts.append(f"{{\\1a&HFF&\\4a&HFF&\\t({a},{a + hk['word_fade_ms']},\\1a&H00&\\4a&H00&)}}{w}")
            k += 1
        tags = (f"\\pos(540,{y})\\fn{hk['font']}\\fs{size}\\b0\\bord0\\shad{hk['shad']}\\fscx{hk['fscx']}"
                f"\\fsp{hk['fsp']}\\1c&HFFFFFF&\\4c&H000000&\\blur0.4\\fad(0,{hk['fade_out_ms']})")
        out.append(ev(t0, t1, "Title", f"{{{tags}}}" + " ".join(parts), layer=6))
    fx.text_free_at = t1 + pl.get("gap", 2.0)
    fx.text_count += 1
    return out


def caption_text(ov, line, total, fx, pl):
    """Chú thích tính năng góc dưới-trái (@macarthur.men áo polo Hybrid, video KHÔNG lời — đo 04/12/2026):
    dòng 1 chữ hẹp đậm (Anton) viết thường có dấu, dòng 2 nhỏ hơn, các ý cách nhau ' • ' (vd 'Thoáng khí • Nhanh khô');
    đặt x ~9 % bề ngang, đáy dòng 2 ở ~76 % chiều cao; chữ trắng + bóng mềm (đọc được cả trên vải trắng);
    trượt nhẹ từ trái 0,28 s + mờ dần, dòng 2 vào sau 0,12 s; giữ suốt đoạn nói về tính năng đó rồi mờ 0,2 s.
    ov: {"type":"caption","text":"Chất vải nhẹ, mềm mại","sub":"Thoáng khí • Nhanh khô","dur":4.5}"""
    cp = {"font": "Anton", "sub_font": "Montserrat Bold", "size": 82, "sub_size": 50, "x": 96, "y": 1390,
          "gap": 80, "max": 6, "slide": 40, "min_hold": 1.8, **pl.get("caption", {})}
    if fx.caption_count >= cp["max"]:
        return []
    t0 = line["_start"] + ov.get("delay", 0.15)
    t1 = min(t0 + float(ov["dur"]), total) if ov.get("dur") else min(max(line["_slot_end"], t0 + cp["min_hold"]), total)
    x, y, s = ov.get("x", cp["x"]), ov.get("y", cp["y"]), cp["slide"]
    shadow = "\\bord0\\shad2\\4c&H000000&\\blur0.8"
    title = ov["text"] if isinstance(ov["text"], str) else " ".join(ov["text"])
    out = [ev(t0, t1, "Title", f"{{\\an1\\move({x - s},{y},{x},{y},0,280)\\fn{cp['font']}\\fs{cp['size']}\\b0"
                               f"\\1c&HFFFFFF&{shadow}\\4a&H70&\\fad(160,200)}}{title.replace('|', ' ')}", layer=6)]
    if ov.get("sub"):
        y2 = y + cp["gap"]
        out.append(ev(t0, t1, "Title", f"{{\\an1\\move({x - s},{y2},{x},{y2},120,400)\\fn{cp['sub_font']}"
                                       f"\\fs{cp['sub_size']}\\b0\\1c&HFFFFFF&{shadow}\\1a&HFF&\\4a&HFF&"
                                       f"\\t(120,400,\\1a&H18&\\4a&H80&)\\fad(0,200)}}{ov['sub']}", layer=6))
    fx.caption_count += 1
    return out


def brand_badge(ov, line, total, fx, pl, txt):
    """Thẻ tên thương hiệu mở đầu (@macarthur.men áo polo Platinum — đo 04/12/2026, 8 khung/s):
    dòng 1 tên hãng chữ đậm trắng, chữ giãn rộng rồi khít lại (0,45 s) + gạch mảnh phía trên quét từ giữa ra;
    dòng 2 = [hộp trắng chữ đen 'ÁO POLO'] quét trái→phải + chữ ánh kim (xám bạc, viền tối) gõ từng ký tự.
    Dựng xong ~1,5 s, giữ tới ~3,5 s, đặt ở 1/4 trên khung (không che sản phẩm ở giữa).
    ov: {"type":"brand","text":["MAC ARTHUR","ÁO POLO","PLATINUM"]} (2 phần tử = không có chữ ánh kim)."""
    bd = {"font": "Montserrat Black", "size1": 84, "size2": 72, "y1": 420, "line_gap": 1.85, "pad": 26,
          "hold": 3.6, "char_ms": 55, "metal": "&HC4C4C4&", "metal_hi": "&HF4F4F4&", **pl.get("brand", {})}
    texts = [txt(t) for t in (ov["text"] if isinstance(ov["text"], list) else [ov["text"]])]
    t0 = line["_start"] + ov.get("delay", 0.05)
    t1 = min(t0 + float(ov.get("dur", bd["hold"])), total)
    f, s1, s2 = bd["font"], bd["size1"], bd["size2"]
    wid = lambda t, s: int(text_width(t, s) * 0.7)  # noqa: E731 — đo thật libass ≈ 0,7 lần ước lượng
    y1 = ov.get("y", bd["y1"])
    fo = "\\fad(0,220)"
    out = [ev(t0, t1, "Title", f"{{\\an5\\pos(540,{y1})\\fn{f}\\fs{s1}\\b0\\bord0\\shad3\\4c&H000000&\\4a&H70&"
                               f"\\1c&HFFFFFF&\\fsp40\\alpha&HFF&\\t(0,450,0.5,\\fsp4\\alpha&H00&){fo}}}{texts[0]}",
                  layer=6)]
    bw = int(wid(texts[0], s1) * 0.55)
    yb = y1 - int(s1 * 0.78)
    out.append(ev(t0, t1, "Box", f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\bord0\\shad0\\clip(540,0,540,1920)"
                                 f"\\t(120,520,0.6,\\clip({540 - bw // 2},0,{540 + bw // 2},1920)){fo}\\p1}}"
                                 f"m {540 - bw // 2} {yb} l {540 + bw // 2} {yb} l {540 + bw // 2} {yb + 5} "
                                 f"l {540 - bw // 2} {yb + 5}{{\\p0}}", layer=6))
    if len(texts) > 1:
        y2 = y1 + int(s1 * bd["line_gap"])
        wb = wid(texts[1], s2) + 2 * bd["pad"]
        wm = wid(texts[2], s2) + 10 if len(texts) > 2 else 0
        x0 = 540 - (wb + (18 + wm if wm else 0)) // 2
        h2 = int(s2 * 0.66)
        out.append(ev(t0, t1, "Box", f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\bord0\\shad3\\4a&H90&\\clip({x0},0,{x0},1920)"
                                     f"\\t(350,650,0.6,\\clip({x0},0,{x0 + wb},1920)){fo}\\p1}}"
                                     f"m {x0} {y2 - h2} l {x0 + wb} {y2 - h2} l {x0 + wb} {y2 + h2} l {x0} {y2 + h2}"
                                     f"{{\\p0}}", layer=6))
        out.append(ev(t0, t1, "Title", f"{{\\an4\\pos({x0 + bd['pad']},{y2})\\fn{f}\\fs{s2}\\b0\\bord0\\shad0"
                                       f"\\1c&H000000&\\alpha&HFF&\\t(520,680,\\alpha&H00&){fo}}}{texts[1]}", layer=7))
        if wm:
            xm = x0 + wb + 18
            chars = "".join(f"{{\\alpha&HFF&\\t({700 + i * bd['char_ms']},{740 + i * bd['char_ms']},\\alpha&H00&)}}{c}"
                            for i, c in enumerate(texts[2]))
            base = f"\\an4\\pos({xm},{y2})\\fn{f}\\fs{s2}\\b0{fo}"
            # ánh kim: lớp xám bạc viền tối + nửa trên sáng hơn (giả dải chuyển màu kim loại)
            out.append(ev(t0, t1, "Title", f"{{{base}\\1c{bd['metal']}\\3c&H202020&\\bord3\\shad2\\4a&H80&}}{chars}",
                          layer=7))
            out.append(ev(t0, t1, "Title", f"{{{base}\\1c{bd['metal_hi']}\\bord0\\shad0"
                                           f"\\clip(0,0,1080,{y2 - int(s2 * 0.08)})}}{chars}", layer=8))
    fx.text_free_at = t1 + pl.get("gap", 2.0)
    fx.text_count += 1
    return out


def plain_overlay(ov, line, total, fx, W, H, style):
    """Chữ kiểu kênh mẫu (@ducthuanreview, @macarthur.men — đo 03/12/2026): chữ in hoa đậm, trắng, viền tối mảnh
    + bóng mềm; hiện bằng mờ dần ~0,16 s, đứng yên, tắt mờ ~0,22 s. Không phóng/nhoè/gạch chân/rung/tiếng 'vút'.
    Chữ ít: tối đa style.plain.max_texts lần / video, lần sau cách lần trước >= plain.gap giây (dư thì bỏ)."""
    pl = style.get("plain", {})
    kind = ov["type"]
    if kind in pl.get("drop", ["ticker"]):
        return []
    if kind == "caption":  # chú thích tính năng: đếm riêng, không bị luật giãn cách chữ chặn
        return caption_text(ov, line, total, fx, pl)
    t0 = line["_start"] + ov.get("delay", 0.1)
    if t0 < fx.text_free_at or fx.text_count >= pl.get("max_texts", 4):
        return []
    hold = pl.get("title_hold", 3.2) if kind == "title" else pl.get("hold", 2.4)
    t1 = min(t0 + min(float(ov.get("dur", hold)), hold), total)
    font = pl.get("font", "Be Vietnam Pro Black")
    oc = inline_color(pl.get("outline_color", "&H00202020"))
    accent = inline_color(style.get("accent", "&H0070C8E0"))
    fade = f"\\fad({pl.get('fade_in_ms', 160)},{pl.get('fade_out_ms', 220)})"

    def txt(s):
        s = s.replace("|", " ").replace("  ", " ").strip()
        return s.upper() if pl.get("upper", True) else s

    def one(y, size, text, col="", fnt=None):
        # giữ một dòng: chữ dài thì thu cỡ cho vừa bề ngang. Đo thật (libass 04/12/2026): Be Vietnam Pro Black và
        # Montserrat Bold/ExtraBold/Black in hoa đều rộng ~0,7 lần ước lượng của text_width
        w = text_width(txt(text), size) * 0.7
        size = int(size * min(1.0, pl.get("max_width", 960) / max(w, 1)))
        tags =(f"\\pos(540,{y})\\fn{fnt or font}\\fs{size}\\b0\\bord{pl.get('bord', 3)}\\shad{pl.get('shad', 3)}"
                f"\\1c&HFFFFFF&\\3c{oc}\\4c&H000000&\\4a&H60&\\blur0.8{col}{fade}")
        return ev(t0, t1, "Title", f"{{{tags}}}{txt(text)}", layer=6)

    look = pl.get("look", "plain")

    def fit(text, size, max_w=None):
        w = text_width(txt(text), size) * 0.7 * pl.get("fscx", 100) / 100
        w += pl.get("fsp", 0) * max(len(txt(text)) - 1, 0)
        k = min(1.0, (max_w or pl.get("max_width", 960)) / max(w, 1))
        return int(size * k), int(w * k)

    if kind == "hook":
        return hook_text(ov, line, total, fx, pl, txt)
    if kind == "brand":
        return brand_badge(ov, line, total, fx, pl, txt)

    if look == "review":
        # @ducthuanreview: chữ trắng đậm, KHÔNG viền, bóng đen cứng lệch xuống-phải; hiện TỪNG TỪ (hiệu ứng
        # "đánh máy" của CapCut, ~75 ms/từ); đặt giữa khung ngang ngực; mọi chữ cùng một kiểu.
        texts = ov["text"] if isinstance(ov["text"], list) else [ov["text"]]
        if kind in ("outline", "slam"):
            texts = [ov["text"]] + ([ov["sub"]] if ov.get("sub") else [])
        if kind not in ("title", "outline", "slam", "label", "marker", "badge", "stats"):
            return []
        size0 = pl.get("title_size", 74) if kind == "title" else pl.get("label_size", 66)
        y0 = ov.get("y", pl.get("title_y", 960)) if kind == "title" else pl.get("label_y", 1000)
        rf = pl.get("review_font", pl.get("font", "Montserrat ExtraBold"))
        step, win, k = pl.get("word_ms", 75), pl.get("word_fade_ms", 110), 0
        out = []
        # các dòng chữ thường cùng một cỡ (theo dòng dài nhất) cho cân trên-dưới
        body = [t for i, t in enumerate(texts) if not (kind in ("outline", "slam") and i == 0)]
        same = min((fit(t, size0)[0] for t in body), default=size0)
        for i, t in enumerate(texts):
            size = fit(t, pl.get("big_size", 130))[0] if (kind in ("outline", "slam") and i == 0) else same
            words = txt(t).split(" ")
            parts = []
            for w in words:
                a = k * step
                parts.append(f"{{\\1a&HFF&\\4a&HFF&\\t({a},{a + win},\\1a&H00&\\4a&H{pl.get('shadow_alpha', '30')}&)}}{w}")
                k += 1
            yy = y0 + i * int(size0 * pl.get("line_gap", 1.25))
            if kind in ("outline", "slam") and i > 0:  # dòng phụ dưới con số to
                yy += int(pl.get("big_size", 130) * 0.35)
            tags = (f"\\pos(540,{yy})\\fn{rf}\\fs{size}\\b0\\bord0"
                    f"\\shad{pl.get('shad', 5)}\\fscx{pl.get('fscx', 100)}\\fsp{pl.get('fsp', 0)}"
                    f"\\1c&HFFFFFF&\\4c&H000000&\\blur0.6\\fad(0,{pl.get('fade_out_ms', 200)})")
            out.append(ev(t0, t1, "Title", f"{{{tags}}}" + " ".join(parts), layer=6))
        fx.text_free_at = t1 + pl.get("gap", 3.0)
        fx.text_count += 1
        return out

    if look == "macarthur" and kind == "title":
        # @macarthur.men (mẫu văn bản CapCut): dòng 1 chữ đậm trắng viền đen dày + 2 gạch đôi (trên-trái,
        # dưới-phải); dòng 2 chữ tròn Montserrat trắng viền đen, phát sáng vàng; sao ✦ nhỏ lấp lánh quanh dòng 2.
        texts = ov["text"] if isinstance(ov["text"], list) else [ov["text"]]
        s1, w1 = fit(texts[0], pl.get("title_size", 92), pl.get("max_width", 900))
        y1 = ov.get("y", pl.get("title_y", 470))
        out = []
        f1 = pl.get("font", "Be Vietnam Pro Black")
        out.append(ev(t0, t1, "Title", f"{{\\pos(540,{y1})\\fn{f1}\\fs{s1}\\b0\\bord{pl.get('bord', 6)}\\shad2"
                                       f"\\1c&HFFFFFF&\\3c&H000000&\\4c&H000000&\\4a&H70&{fade}}}{txt(texts[0])}",
                      layer=6))
        # 2 gạch đôi: dài ~1/3 dòng 1, quét ra trong 0,3 s
        bl = int(w1 * 0.34)
        xl, xr = 540 - w1 // 2, 540 + w1 // 2
        ytop, ybot = y1 - int(s1 * 0.74), y1 + int(s1 * 0.62)
        for (x0, yb, grow_left) in ((xl - 8, ytop, False), (xr + 8 - bl, ybot, True)):
            bars = " ".join(f"m {x0} {yb + d} l {x0 + bl} {yb + d} l {x0 + bl} {yb + d + 5} l {x0} {yb + d + 5}"
                            for d in (0, 11))
            c0 = f"\\clip({x0 + bl},0,{x0 + bl},{H})" if grow_left else f"\\clip({x0},0,{x0},{H})"
            out.append(ev(t0, t1, "Box", f"{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\3c&H000000&\\bord2\\shad0{c0}"
                                         f"\\t(60,360,0.6,\\clip({x0},0,{x0 + bl},{H}))\\fad(0,{pl.get('fade_out_ms', 220)})"
                                         f"\\p1}}{bars}{{\\p0}}", layer=6))
        if len(texts) > 1:
            f2 = pl.get("font2", "Montserrat Black")
            s2, w2 = fit(texts[1], int(pl.get("title_size", 92) * pl.get("title2_ratio", 0.92)), pl.get("max_width", 900))
            y2 = y1 + int(s1 * pl.get("line2_gap", 1.5))
            glow = inline_color(pl.get("glow_color", "&H0033CCFF"))
            base = f"\\pos(540,{y2})\\fn{f2}\\fs{s2}\\b0{fade}"
            out.append(ev(t0, t1, "Title", f"{{{base}\\1a&HFF&\\3c{glow}\\3a&H20&\\bord{pl.get('glow_bord', 14)}"
                                           f"\\shad0\\blur{pl.get('glow_blur', 9)}}}{txt(texts[1])}", layer=5))
            out.append(ev(t0, t1, "Title", f"{{{base}\\1c&HFFFFFF&\\3c&H000000&\\bord{pl.get('bord2', 5)}\\shad0}}"
                                           f"{txt(texts[1])}", layer=6))
            xl2, xr2 = 540 - w2 // 2, 540 + w2 // 2
            stars = [(xl2 - 34, y2 - int(s2 * 0.8), 17, 150), (xl2 - 74, y2 - int(s2 * 0.3), 11, 520),
                     (540 + w2 // 4, y2 + int(s2 * 0.82), 14, 330), (xr2 - 12, y2 + int(s2 * 1.0), 13, 760),
                     (xr + 46, y1 - int(s1 * 0.45), 10, 900)]
            dur_ms = int((t1 - t0) * 1000)
            for (cx, cy, r, d) in stars:
                q = max(2, int(r * 0.24))
                shape = (f"m 0 {-r} l {q} {-q} l {r} 0 l {q} {q} l 0 {r} l {-q} {q} l {-r} 0 l {-q} {-q}")
                tw, tt = [], d
                while tt < dur_ms - 300:
                    tw.append(f"\\t({tt},{tt + 260},\\fscx100\\fscy100\\alpha&H00&)"
                              f"\\t({tt + 260},{tt + 620},\\fscx45\\fscy45\\alpha&HA0&)")
                    tt += 1100
                out.append(ev(t0, t1, "Box", f"{{\\an5\\pos({cx},{cy})\\1c&HFFFFFF&\\bord0\\shad0\\blur0.7"
                                             f"\\fscx45\\fscy45\\alpha&HFF&{''.join(tw)}\\fad(0,200)\\p1}}{shape}{{\\p0}}",
                              layer=7))
        fx.text_free_at = t1 + pl.get("gap", 3.0)
        fx.text_count += 1
        return out

    out = []
    if kind == "title":
        texts = ov["text"] if isinstance(ov["text"], list) else [ov["text"]]
        size = pl.get("title_size", 80)
        y0 = ov.get("y", pl.get("title_y", 470))
        for i, t in enumerate(texts):
            col = f"\\1c{accent}" if (pl.get("accent_title") and i in ov.get("accent_lines", [])) else ""
            out.append(one(y0 + i * int(size * 1.18), size if i == 0 else int(size * pl.get("title2_ratio", 1.0)), t, col))
    elif kind in ("outline", "slam"):
        y = ov.get("y", pl.get("big_y", 900))
        big = pl.get("big_size", 120)
        out.append(one(y, big, ov["text"]))
        if ov.get("sub"):
            out.append(one(y + int(big * 0.85), pl.get("label_size", 60), ov["sub"]))
    elif kind in ("label", "marker", "badge", "stats"):
        out.append(one(pl.get("label_y", 1080), pl.get("label_size", 60), ov["text"], fnt=pl.get("label_font")))
    else:
        return []
    fx.text_free_at = t1 + pl.get("gap", 3.0)
    fx.text_count += 1
    return out


def one_overlay(ov, line, total, fx, W, H, style):
    if style.get("text_mode") == "plain" and ov["type"] != "cta":
        return plain_overlay(ov, line, total, fx, W, H, style)
    t0 = line["_start"] + ov.get("delay", 0.1)
    t1 = total if ov.get("hold") else (t0 + ov["dur"] if ov.get("dur") else line["_slot_end"])
    t1 = min(t1, total)
    y = ov.get("y", 560)
    kind, out = ov["type"], []
    lb = style.get("label", {})
    accent = style.get("accent", style.get("title", {}).get("accent", "&H0070C8E0"))
    if kind == "label":  # nhãn từ khoá: chữ trắng viền tối (không hộp nền), hiện từng cụm + gạch nhấn quét
        x = ov.get("x", 540)
        y = ov.get("y", lb.get("y", 1080))
        size = lb.get("size", 56)
        body, end_ms = word_reveal(ov["text"], 0, 90, 340, 14)
        out_ms = int((t1 - t0) * 1000)
        anim = f"\\move({x},{y + 22},{x},{y},0,340)\\fad(0,200)"
        out.append(ev(t0, t1, "Label", f"{{{anim}}}{body}", layer=4))
        if ov.get("bar", lb.get("bar", True)):
            w = min(880, text_width(ov["text"].replace("|", ""), size))
            out.append(accent_bar(t0, t1, x, y + int(size * 0.62), w, inline_color(accent), H, delay_ms=end_ms - 120))
        if lb.get("sfx", "pop"):
            fx.sfx.append((lb.get("sfx", "pop"), t0, lb.get("sfx_gain", 0.45)))
        _ = out_ms
    elif kind == "title":  # tiêu đề hook: 1–2 dòng chữ lớn không nền; dòng đầu phóng to rồi thu về (lead-word-zoom)
        texts = ov["text"] if isinstance(ov["text"], list) else [ov["text"]]
        size = style.get("title", {}).get("size", 76)
        y0 = ov.get("y", 420)
        lead = ov.get("lead", style.get("title", {}).get("lead", True))
        for i, txt in enumerate(texts):
            yy = y0 + i * int(size * 1.3)
            col = f"\\1c{inline_color(accent)}" if i in ov.get("accent_lines", []) else ""
            if i == 0 and lead:  # chiếm khung, đẩy gần thêm 6% rồi thu về cỡ thật trên một đường cong
                anim = (f"\\q2\\pos(540,{yy})\\blur10\\fscx175\\fscy175\\alpha&HFF&\\t(0,90,\\alpha&H00&\\blur2)"
                        f"\\t(0,380,\\fscx185\\fscy185)\\t(380,760,0.4,\\fscx100\\fscy100\\blur0.6)\\fad(0,180)")
                out.append(ev(t0, t1, "Title", f"{{{anim}{col}}}{txt.replace('|', '')}", layer=6))
            else:
                body, _e = word_reveal(txt, 560 if lead else 140 * i, 110, 400, 18)
                anim = f"\\move(540,{yy + 34},540,{yy},{560 if lead else 140 * i},{(560 if lead else 140 * i) + 420})\\fad(0,180)"
                out.append(ev(t0, t1, "Title", f"{{{anim}{col}}}{body}", layer=6))
        fx.sfx.append((ov.get("sfx", "whoosh"), t0, 0.45))
    elif kind == "slam":  # score-slam: chữ/số to rơi từ trước ống kính (ease-in), nảy về 100%, rung nhẹ 1 lần
        y = ov.get("y", 900)
        size = style.get("big_size", 170)
        col = f"\\1c{inline_color(accent)}" if ov.get("accent", True) else ""
        anim = (f"\\q2\\pos(540,{y})\\alpha&H60&\\blur10\\fscx260\\fscy260"
                f"\\t(0,200,2.2,\\fscx94\\fscy94\\alpha&H00&\\blur0.6)\\t(200,330,\\fscx100\\fscy100)\\fad(0,200)")
        out.append(ev(t0, t1, "Big", f"{{{anim}{col}}}{ov['text']}", layer=6))
        if ov.get("sub"):
            body, _e = word_reveal(ov["sub"], 330, 90, 360, 14)
            yy = y + int(size * 0.68)
            out.append(ev(t0, t1, "Sub", f"{{\\move(540,{yy + 20},540,{yy},330,690)\\fad(0,200)}}{body}", layer=6))
        land = t0 + 0.2
        fx.sfx += [("whoosh", t0 - 0.12, 0.5), ("thump", land, 0.8)]
        if ov.get("shake", True):
            fx.shakes.append((land, 9))
    elif kind == "outline":  # outline-word-fill: chữ rỗng co từ 3,2 lần về đúng chỗ, rồi lấp đầy tức thì + loé sáng
        y = ov.get("y", 900)
        fill_ms = int(ov.get("fill_at", 0.85) * 1000)
        col = inline_color(accent) if ov.get("accent", False) else "&HFFFFFF&"
        anim = (f"\\q2\\pos(540,{y})\\1a&HFF&\\3a&HFF&\\3c&HE0E0E0&\\bord3\\shad0\\blur4\\fscx320\\fscy320"
                f"\\t(0,70,\\3a&H00&)\\t(0,370,0.45,\\fscx100\\fscy100\\blur0.5)"
                f"\\t({fill_ms - 200},{fill_ms - 10},\\3c&HFFFFFF&\\blur2)"
                f"\\t({fill_ms},{fill_ms + 1},\\1a&H00&\\1c{col}\\3c&H101010&\\bord6\\shad5\\blur0.6)"
                f"\\fad(0,200)")
        out.append(ev(t0, t1, "Big", f"{{{anim}}}{ov['text']}", layer=6))
        # loé sáng một lần đúng khung lấp đầy (8 khung)
        out.append(ev(t0 + fill_ms / 1000, t0 + fill_ms / 1000 + 0.3, "Big",
                      f"{{\\pos(540,{y})\\1a&H40&\\3c&HFFFFFF&\\bord14\\blur22\\shad0\\t(0,270,\\alpha&HFF&)}}{ov['text']}",
                      layer=5))
        if ov.get("sub"):
            body, _e = word_reveal(ov["sub"], fill_ms + 120, 90, 360, 14)
            yy = y + int(style.get("big_size", 170) * 0.68)
            out.append(ev(t0, t1, "Sub", f"{{\\move(540,{yy + 20},540,{yy},{fill_ms + 120},{fill_ms + 480})"
                                         f"\\fad(0,200)}}{body}", layer=6))
        fx.sfx += [("whoosh", t0, 0.45), ("ding", t0 + fill_ms / 1000, 0.55)]
    elif kind == "ticker":  # dải chữ chạy ngang (kiểu thương hiệu): chữ trắng viền tối chạy phải → trái, không dải nền
        yy = ov.get("y", 1190)
        text = ("     •     ".join([ov["text"]] * ov.get("repeat", 3)))
        dur_ms = int((t1 - t0) * 1000)
        speed = ov.get("speed", 140)  # điểm ảnh/giây
        x_end = W - speed * (t1 - t0)
        out.append(ev(t0, t1, "Tick", f"{{\\move({W},{yy},{int(x_end)},{yy},0,{dur_ms})\\fad(200,200)}}{text}",
                      layer=4))
    elif kind in ("badge", "stats"):
        text = ov["text"].replace("★", r"{\fnSegoe UI Symbol}★{\fnSegoe UI Bold}")
        out.append(ev(t0, t1, "Badge", f"{{\\pos(540,{y}){POP}}}{text}", layer=2))
        fx.sfx.append(("pop", t0, 1.0))
    elif kind == "marker":  # marker-underline-title: chữ to + vệt bút dạ quét từ trái sang phải
        # bản không nền: nét bút dạ mảnh, hơi xiên lên, sát chân chữ, quét 10 khung sau khi chữ đã đứng yên
        size = style.get("marker_size", 96)
        w = min(960, text_width(ov["text"].replace("|", ""), size))
        x0, x1 = 540 - w // 2 - 10, 540 + w // 2 + 10
        yb = y + int(size * 0.55)
        stroke = (f"m {x0} {yb + 6} b {x0 + w * 0.3} {yb + 2} {x1 - w * 0.3} {yb - 6} {x1} {yb - 10} "
                  f"l {x1 - 6} {yb + 6} b {x1 - w * 0.3} {yb + 8} {x0 + w * 0.3} {yb + 14} {x0 + 4} {yb + 20}")
        body, end_ms = word_reveal(ov["text"], 0, 100, 380, 16)
        out.append(ev(t0, t1, "Marker", f"{{\\move(540,{y + 26},540,{y},0,400)\\fad(0,180)}}{body}", layer=3))
        out.append(ev(t0 + end_ms / 1000 + 0.15, t1, "Box",
                      f"{{\\an7\\pos(0,0)\\1c{inline_color(accent)}\\blur1.2\\clip({x0},0,{x0},{H})"
                      f"\\t(0,330,0.5,\\clip({x0},0,{x1 + 10},{H}))\\fad(0,180)\\p1}}{stroke}{{\\p0}}", layer=2))
        fx.sfx.append(("swoosh", t0 + end_ms / 1000 + 0.1, 0.45))
    elif kind == "price":  # product-card-progressive-assemble + score-slam
        land = line["_start"] + ov.get("land", 0.9)
        if ov.get("old"):
            out.append(ev(t0, t1, "Old", f"{{\\pos(540,{y + 150})\\fad(150,0)}}{ov['old']}", layer=2))
            w = text_width(ov["old"], 80)
            xs, ys = 540 - w // 2 - 10, y + 150
            out.append(ev(t0 + 0.35, t1, "Box", f"{{\\an7\\pos(0,0)\\1c&H2020E0&\\clip({xs},0,{xs},{H})"
                                                f"\\t(0,200,\\clip({xs},0,{xs + w + 20},{H}))\\p1}}"
                                                f"m {xs} {ys - 4} l {xs + w + 20} {ys - 12} l {xs + w + 20} {ys} l {xs} {ys + 8}{{\\p0}}",
                          layer=3))
            fx.sfx.append(("swoosh", t0 + 0.3, 0.5))
        slam = r"\alpha&HFF&\fscx280\fscy280\t(0,1,\alpha&H00&)\t(0,130,0.5,\fscx92\fscy92)\t(130,220,\fscx100\fscy100)"
        out.append(ev(land - 0.13, t1, "Price", f"{{\\pos(540,{y}){slam}}}{ov['price']}", layer=4))
        if ov.get("tag"):
            out.append(ev(land + 0.25, t1, "Red", f"{{\\pos(540,{y - 165}){POP}}}{ov['tag']}", layer=3))
        out.append(speed_lines(land, W, H))
        fx.sfx += [("riser", land - 1.15, 0.6), ("thump", land, 1.0), ("ding", land + 0.05, 0.7),
                   ("sparkle", land + 0.2, 0.6)]
        fx.shakes.append((land, 16))
        fx.impacts.append(land)
    elif kind == "cta":
        # Chỉ mũi tên (giọng đọc đã nói "bấm giỏ hàng góc trái"); không hiện chữ trừ khi "show_text": true.
        if ov.get("show_text") and ov.get("text"):
            x, yy = ov.get("x", 430), ov.get("y", 1420)
            out.append(ev(t0, t1, "Badge", f"{{\\pos({x},{yy}){POP}}}{ov['text']}", layer=3))
        ax, ay = ov.get("arrow", [190, 1420])
        sc = int(ov.get("arrow_scale", 1.35) * 100)
        arrow = "m 30 0 l 70 0 l 70 80 l 100 80 l 50 140 l 0 80 l 30 80"
        color = inline_color(ov.get("arrow_color", "&H0000E5FF"))
        # vào: bật từ 0 → 110% → 100%; sau đó nhún về phía góc trái dưới mỗi 0,6 s
        out.append(ev(t0, min(t1, t0 + 0.6), "Box",
                      f"{{\\an7\\move({ax},{ay},{ax},{ay})\\frz-45\\1c{color}\\3c&H101010&"
                      f"\\bord5\\shad4\\4a&H80&\\fscx0\\fscy0\\t(0,180,\\fscx{sc + 15}\\fscy{sc + 15})"
                      f"\\t(180,300,\\fscx{sc}\\fscy{sc})\\p1}}{arrow}{{\\p0}}", layer=3))
        t, k = t0 + 0.6, 0
        while t < t1 - 0.05:
            seg = min(0.3, t1 - t)
            ms = int(seg * 1000)
            a, b = ((ax, ay), (ax - 26, ay + 26)) if k % 2 == 0 else ((ax - 26, ay + 26), (ax, ay))
            out.append(ev(t, t + seg, "Box",
                          f"{{\\an7\\move({a[0]},{a[1]},{b[0]},{b[1]},0,{ms})\\frz-45"
                          f"\\1c{color}\\3c&H101010&\\bord5\\shad4\\4a&H80&\\fscx{sc}\\fscy{sc}\\p1}}{arrow}{{\\p0}}",
                          layer=3))
            t += seg
            k += 1
        cta_sfx = ov.get("sfx", style.get("sfx", {}).get("cta", "pop"))  # "" = mũi tên im (kênh mẫu 04/12/2026)
        if cta_sfx:
            fx.sfx.append((cta_sfx, t0, 0.8))
    return out


def shot_events(s, fx, W, H, style):
    """Chữ/hiệu ứng gắn với cảnh: chớp khi chụp liên thanh, đứng hình + khoanh tròn, rung khi crash."""
    out, fps = [], style["fps"]
    if s["effect"] == "paparazzi":
        for c in PAPARAZZI_CUTS:
            tc = s["t"] + c / fps
            out.append(flash(tc, W, H, frames=4, alpha="08"))
            fx.sfx.append(("shutter", tc, 0.9))
    elif s["effect"] == "crash":
        a = max(8, round(s.get("at", 0.35) * fps))
        tl = s["t"] + (a + 6) / fps
        fx.sfx.append(("whoosh", s["t"] + (a - 6) / fps, 0.8))
        fx.sfx.append(("impact", tl, 0.8))
        if s.get("land", "shake") == "shake":
            fx.shakes.append((tl, 14))
    elif s["effect"] == "jumpcut":
        for k in (1, 2):
            fx.sfx.append(("click", s["t"] + k * s["dur"] / 3, 0.8))
    elif s["effect"] == "freeze":
        tf = s["t"] + s.get("at", 1.0)
        out.append(flash(tf, W, H, frames=3, alpha="20"))
        fx.sfx.append(("shutter", tf, 0.8))
        note = s.get("note")
        if note:
            cx, cy, r = note.get("x", 540), note.get("y", 900), note.get("r", 170)
            ring = (f"m {cx - r} {cy} b {cx - r} {cy - r * 1.1} {cx + r} {cy - r * 1.1} {cx + r} {cy} "
                    f"b {cx + r} {cy + r * 1.1} {cx - r * 0.9} {cy + r * 1.05} {cx - r * 0.95} {cy - r * 0.15}")
            out.append(ev(tf + 0.05, s["t"] + s["dur"], "Box",
                          f"{{\\an7\\pos(0,0)\\1a&HFF&\\3c&H00E5FF&\\bord9\\blur1\\3a&HFF&\\t(0,120,\\3a&H00&)"
                          f"\\org({cx},{cy})\\frz8\\t(0,200,\\frz0)\\p1}}{ring}{{\\p0}}", layer=4))
            ly = note.get("label_y", cy - r - 90)
            out.append(ev(tf + 0.2, s["t"] + s["dur"], "Badge", f"{{\\pos(540,{ly}){POP}}}{note['text']}", layer=5))
            fx.sfx.append(("pop", tf + 0.2, 0.9))
    return out


def build_ass(script, style, shots, total, path, fx):
    W, H = style["width"], style["height"]
    cs, hs, fonts = style["caption"], style["hook"], style["fonts"]
    lines_out = [ASS_HEAD.format(
        W=W, H=H, cap_font=fonts["caption"], cap_size=cs["size"], cap_color=cs["color"], cap_hi=cs["highlight"],
        cap_outline=cs["outline"], hook_font=fonts["hook"], hook_size=hs["size"], badge_font=fonts["badge"],
        badge_size=style.get("badge_size", 62), marker_size=style.get("marker_size", 96),
        label_font=fonts.get("label", fonts["badge"]), title_font=fonts.get("title", fonts["hook"]),
        big_font=fonts.get("big", fonts.get("title", fonts["hook"])),
        big_size=style.get("big_size", 170), sub_size=style.get("sub_size", 50),
        label_size=style.get("label", {}).get("size", 56), label_fg=style.get("label", {}).get("fg", "&H00FFFFFF"),
        label_ol=style.get("label", {}).get("outline_color", "&H00101010"),
        title_size=style.get("title", {}).get("size", 76), title_fg=style.get("title", {}).get("fg", "&H00FFFFFF"),
        title_ol=style.get("title", {}).get("outline_color", "&H00101010")).rstrip("\n")]
    sfx_cfg = style["sfx"]
    if sfx_cfg.get("start"):
        fx.sfx.append((sfx_cfg["start"], 0.0, 1.0))
    lines = script["lines"]
    hook = lines[0]
    # hook: dòng đầu phóng to rồi thu về (lead-word-zoom), các dòng sau trượt + hết nhoè (blur-slide)
    for i, txt in enumerate(script.get("hook_text", [])):
        color = f"\\c{inline_color(hs['accent_color'])}" if i in hs.get("accent_lines", [1]) else ""
        y = hs["y"] + i * int(hs["size"] * 1.15)
        d0 = int(hs.get("stagger_ms", 140) * i)
        if i == 0 and hs.get("lead_zoom", True):
            anim = r"\fscx230\fscy230\t(0,320,0.5,\fscx100\fscy100)"
        else:
            anim = f"\\move(540,{y + 46},540,{y},{d0},{d0 + 260})\\blur12\\alpha&HFF&\\t({d0},{d0 + 260},\\blur0\\alpha&H00&)"
        pos = "" if "move" in anim else f"\\pos(540,{y})"
        lines_out.append(ev(0.05, hook["_slot_end"], "Hook", f"{{{pos}{color}{anim}}}{txt}", layer=6))
    for line in lines:
        lines_out += caption_events(line, cs)
        lines_out += overlay_events(line, total, fx, W, H, style)
    for k, s in enumerate(shots):
        lines_out += shot_events(s, fx, W, H, style)
        if k == 0:
            continue
        in_hook = s["line"] is hook
        if s["trans"] in XFADE:
            name = XFADE[s["trans"]][2]
            if name:
                fx.sfx.append((name, s["t"] - 0.12, 0.7))
        elif s["trans"] == "leak":
            lines_out.append(light_leak(s["t"], W, H))
            fx.sfx.append(("swoosh", s["t"] - 0.15, 0.6))
        elif s["effect"] not in ("paparazzi",) and style.get("cut_sfx", True):
            # cắt nhảy trong video nói chuyện (cut_sfx = false): cắt im, không chớp, không 'vút'
            if (in_hook and hs.get("flash")) or (s["first_in_line"] and style.get("flash_on_line_change")):
                lines_out.append(flash(s["t"], W, H))
            if in_hook or s["first_in_line"]:
                fx.cut_sfx(s["t"], 0.8 if in_hook else 0.6)
    for line in lines:
        if (line.get("overlay") or {}).get("type") == "cta" and sfx_cfg.get("before_cta"):
            fx.sfx.append((sfx_cfg["before_cta"], line["_start"] - 1.1, 0.5))
    Path(path).write_text("\n".join(lines_out) + "\n", encoding="utf-8-sig")


# ---------------------------------------------------------------- âm thanh
def build_audio(script, style, total, fx, project):
    n = int(total * SR) + SR
    voice = np.zeros(n, dtype=np.float32)
    for line in script["lines"]:
        place(voice, load_mono(line["_wav"]), line["_start"])
    sfx = np.zeros(n, dtype=np.float32)
    vol = style["sfx"].get("volume", 0.5)
    for name, t0, g in fx.sfx:
        f = ROOT / "assets" / "sfx" / f"{name}.wav"
        if name and f.exists():
            place(sfx, load_mono(f), t0, vol * g)
    vp, sp = project / "cache" / "voice_track.wav", project / "cache" / "sfx_track.wav"
    sf.write(str(vp), voice[: int(total * SR)], SR)
    sf.write(str(sp), sfx[: int(total * SR)], SR)
    return vp, sp


# ---------------------------------------------------------------- chính
MAX_SECONDS = 49.5  # đầu ra phải dưới 50 giây


def find_logo(script, project):
    """Logo hãng: script.logo.file, hoặc logo.png/jpg/webp trong thư mục sản phẩm. Không có thì None."""
    cfg = script.get("logo") or {}
    if cfg.get("file"):
        p = Path(cfg["file"])
        p = p if p.is_absolute() else (ROOT / p)
        return p if p.exists() else None
    pdir = script.get("product_dir")
    if pdir:
        base = local_path(pdir)
        for ext in ("png", "webp", "jpg", "jpeg"):
            for p in base.glob(f"logo*.{ext}"):
                return p
    return None


def logo_chain(idx, cfg, base, total):
    """Logo sát góc trên trái (shop yêu cầu 04/12/2026), hiện cả video."""
    w = int(cfg.get("width", 190))
    x, y = cfg.get("x", 40), cfg.get("y", 40)
    op = cfg.get("opacity", 0.92)
    t0 = cfg.get("from", 0.0)
    return (f"[{idx}:v]format=rgba,scale={w}:-1:flags=lanczos,colorchannelmixer=aa={op},"
            f"fade=t=in:st={t0}:d=0.3:alpha=1[logo];"
            f"[{base}][logo]overlay={x}:{y}:enable='between(t,{t0},{total})'[withlogo]")


PROJECT_DIRS = ("work", "dau-ra", "SanPham", "assets", "VIDEO THO", "mau")


def local_path(p) -> Path:
    """Đường dẫn ghi ở máy khác / bản sao khác của dự án (vd D:/EDITVIDEOAI/work/...) -> đúng chỗ trong dự án ĐANG
    chạy: phần từ thư mục dự án (work, dau-ra, SanPham…) trở đi được nối vào ROOT. Đường tương đối tính từ ROOT.
    Đường ngoài dự án (thư mục video của người dùng) giữ nguyên."""
    p = Path(p)
    if not p.is_absolute():
        return (ROOT / p).resolve()
    try:
        p.relative_to(ROOT)
        return p
    except ValueError:
        pass
    parts = p.parts[1:]
    for i, part in enumerate(parts):
        if part in PROJECT_DIRS and (i == 0 or parts[i - 1] != "work"):
            return ROOT.joinpath(*parts[i:])
    return p


def output_dir(script, project):
    """Thư mục ra: script.out_dir > clip.json out_dir (make.py lo đặt dau-ra/<lô>/<sản phẩm>) > dau-ra/<sản phẩm>."""
    if script.get("out_dir"):
        return local_path(script["out_dir"])
    cj = project / "clip.json"
    if cj.exists():
        od = json.loads(cj.read_text(encoding="utf-8")).get("out_dir")
        if od:
            return local_path(od)
    return ROOT / "dau-ra" / script["product"]


def export_product(out_dir, product_dir):
    """Đặt cạnh video thành phẩm: link_san_pham.txt (link lấy lúc nghiên cứu), ảnh sản phẩm, thông tin sản phẩm."""
    if not product_dir:
        return
    pdir = local_path(product_dir)
    if not pdir.exists():
        return
    import shutil
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    if (pdir / "meta.json").exists():
        meta = json.loads((pdir / "meta.json").read_text(encoding="utf-8-sig"))
    lines = [f"Sản phẩm: {meta.get('title') or pdir.name}"]
    if meta.get("input_url"):
        lines.append(f"Link chia sẻ: {meta['input_url']}")
    if meta.get("product_url"):
        lines.append(f"Link sản phẩm: {meta['product_url']}")
    if meta.get("platform"):
        lines.append(f"Nền tảng: {meta['platform']} · lấy lúc {meta.get('fetched_at', '')}")
    (out_dir / "link_san_pham.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for p in [*pdir.glob("anh_san_pham.*"), pdir / "thong_tin_san_pham.md"]:
        if p.exists():
            shutil.copy2(p, out_dir / p.name)


def check_policy(project):
    """Chặn render nếu kịch bản/caption còn từ CẤM (playbook/tu-cam.json)."""
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "policy_check.py"), str(project / "script.json")],
                       capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit("DỪNG: script.json còn từ CẤM — viết lại các câu trên rồi render lại.")


def load_job(project: Path):
    """script + style + video nguồn của một dự án (đã kiểm từ cấm)."""
    project = project.resolve()
    check_policy(project)
    script = json.loads((project / "script.json").read_text(encoding="utf-8"))
    if not script.get("product_dir") and (project / "clip.json").exists():  # logo + link lấy theo sản phẩm đã ghép
        script["product_dir"] = json.loads((project / "clip.json").read_text(encoding="utf-8")).get("product_dir")
    style = json.loads((ROOT / "styles" / f"{script.get('style', 'chot-don')}.json").read_text(encoding="utf-8"))
    # nguồn mặc định: master.mp4 đã chuẩn hoá 1080x1920 + chỉnh màu/da (make.py new tạo ra)
    # không chỉnh màu + video gốc đã 9:16 thì clip.json "master" trỏ thẳng video gốc (make.py new)
    cj = project / "clip.json"
    cmaster = json.loads(cj.read_text(encoding="utf-8")).get("master") if cj.exists() else None
    cmaster = local_path(cmaster) if cmaster else None
    source = local_path(script.get("source") or (cmaster if cmaster and cmaster.exists() else project / "master.mp4"))
    if not source.exists():
        raise SystemExit(f"DỪNG: không có video nguồn {source} — chạy `make.py lo <thư mục lô>` (tự chuẩn bị lại) "
                         f"hoặc `make.py new <video gốc>` rồi dựng lại.")
    return project, script, style, source


def voice(project: Path) -> float:
    """Chỉ lồng giọng (GPU) vào cache/voice — dây chuyền `lo` chạy hàng giọng tách khỏi hàng dựng hình.
    Trả về độ dài lời (giây). Câu đã đọc rồi lấy lại từ cache."""
    project, script, style, source = load_job(project)
    return build_timeline(script, style, project, source)


def render(project: Path):
    project, script, style, source = load_job(project)
    src_dur = probe_duration(source)
    W, H, fps = style["width"], style["height"], style["fps"]

    total = build_timeline(script, style, project, source)
    if total > MAX_SECONDS + style["tail"]:
        raise SystemExit(f"DỪNG: lời đọc dài {total:.1f}s, vượt {MAX_SECONDS}s — rút gọn câu/bớt câu rồi render lại.")
    cj = project / "clip.json"
    cuts = json.loads(cj.read_text(encoding="utf-8")).get("cuts", []) if cj.exists() else []
    shots, warnings = build_shots(script, style, src_dur, cuts)
    total = min((shots[-1]["f"] + shots[-1]["n"]) / fps, MAX_SECONDS)
    for w in warnings:
        print("  ! " + w)
    (project / "cache").mkdir(parents=True, exist_ok=True)
    fx = Fx()
    build_ass(script, style, shots, total, project / "cache" / "subs.ass", fx)
    voice_wav, sfx_wav = build_audio(script, style, total, fx, project)

    zoom0 = style.get("zoom_backend") or gpu.zoom_backend()
    vargs, chains, last = video_graph(shots, source, style, fx.shakes, zoom0)
    n = len(shots)
    music = ROOT / "assets" / "music" / style["music"]["file"]
    fontsdir = os.path.relpath(ROOT / "assets" / "fonts", project).replace("\\", "/")
    post = style.get("grade") or "null"
    if fx.impacts:  # khung va đập: tách màu RGB 3 khung (impact-feedback)
        en = "+".join(f"between(t,{t:.3f},{t + 0.1:.3f})" for t in fx.impacts)
        post += f",rgbashift=rh=-14:bh=14:enable='{en}'"
    graph = chains + [f"[{last}]{post},ass=cache/subs.ass:fontsdir={fontsdir}[vass]"]
    extra_in, cur, k = [], "vass", n + 3

    # lớp hiệu ứng HyperFrames (Three.js/GSAP) đã render trong suốt: đặt đúng giây, nằm trên cùng
    import hf  # noqa: E402  (tools/hf.py)
    for i, item in enumerate(script.get("hf", []) if style.get("hf", True) else []):
        mov = hf.render_overlay(item, project, script)
        st = float(item.get("start", 0.0))
        if item.get("at_line"):  # thẻ bám theo câu (video lồng voice: giờ câu chỉ biết sau khi đọc)
            ln = next((x for x in script["lines"] if x.get("id") == item["at_line"]), None)
            if ln is None:
                raise ValueError(f"hf at_line '{item['at_line']}' không có trong lines")
            st = ln["_start"] + float(item.get("start", 0.0))
        extra_in += ["-i", str(mov)]
        graph.append(f"[{k}:v]format=yuva420p,setpts=PTS-STARTPTS+{st:.3f}/TB[hf{i}]")
        graph.append(f"[{cur}][hf{i}]overlay=0:0:eof_action=pass:format=auto[vhf{i}]")
        cur, k = f"vhf{i}", k + 1

    logo = find_logo(script, project)
    if logo is not None and (script.get("logo") or {}).get("show", True):
        extra_in += ["-loop", "1", "-i", str(logo)]
        graph.append(logo_chain(k, script.get("logo") or {}, cur, total))
        cur, k = "withlogo", k + 1
    graph.append(f"[{cur}]format=yuv420p[vout]")

    mv = script.get("music_volume", style["music"]["volume"])  # cách dựng tự chọn mức nhạc (117: 0,08–0,12)
    graph += [
        f"[{n}:a]aformat=sample_rates=44100:channel_layouts=mono,asplit=2[vo1][vo2]",
        f"[{n + 1}:a]aformat=sample_rates=44100:channel_layouts=mono,atrim=0:{total:.3f},volume={mv},"
        f"afade=t=in:d=0.3,afade=t=out:st={max(0.0, total - 1.2):.2f}:d=1.2[mu]",
        "[mu][vo2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[duck]",
        f"[{n + 2}:a]aformat=sample_rates=44100:channel_layouts=mono[fx]",
        "[vo1][duck][fx]amix=inputs=3:normalize=0,"
        f"loudnorm=I={style['loudness']}:TP=-1.5:LRA=11,aresample=44100[aout]",
    ]
    out_dir = output_dir(script, project)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{project.name}.mp4"
    # nén theo card (tools/gpu.py: NVIDIA nvenc, AMD amf, Intel qsv); zoom GPU lỗi -> zoom CPU; nén GPU lỗi -> x264
    enc_order = gpu.encoder_order(style.get("encoder"))
    # lần đầu: zoom đã chọn + giải mã GPU; thử lại: zoom CPU + giải mã CPU (đỡ tốn RAM), cuối cùng nén x264
    tries = list(dict.fromkeys([(zoom0, enc_order[0]), ("cpu", enc_order[0]), ("cpu", "x264")]))
    ft = os.environ.get("EDITVIDEO_FILTER_THREADS") or str(style.get("filter_threads", FILTER_THREADS))
    for k_try, (zoom, name) in enumerate(tries):
        if k_try:
            vargs, chains, _ = video_graph(shots, source, style, fx.shakes, zoom, hw_off=True)
            graph[:len(chains)] = chains
        cmd = (["ffmpeg", "-v", "error", "-stats", "-y", "-filter_complex_threads", ft] + vargs +
               ["-i", str(voice_wav), "-stream_loop", "-1", "-i", str(music), "-i", str(sfx_wav)] + extra_in +
               ["-filter_complex", ";".join(graph), "-map", "[vout]", "-map", "[aout]",
                "-t", f"{total:.3f}", "-r", str(fps)] + gpu.ENCODERS[name] +
               ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
        (project / "cache" / "ffmpeg_cmd.txt").write_text(" ".join(cmd), encoding="utf-8")
        try:
            subprocess.run(cmd, cwd=project, check=True)
            print(f"  zoom: {zoom} · nén: {name}")
            break
        except subprocess.CalledProcessError:
            if k_try == len(tries) - 1:
                raise
            print(f"  ! zoom {zoom} / nén {name} lỗi — thử zoom {tries[k_try + 1][0]} / nén {tries[k_try + 1][1]}")
            nhat_ky.ghi("dung", f"zoom {zoom} / nén {name} lỗi, lùi về zoom {tries[k_try + 1][0]} / nén {tries[k_try + 1][1]}", project)

    cap = script.get("tiktok_caption", "")
    (out_dir / f"{project.name}.txt").write_text(f"{cap}\n\n{' '.join(script.get('hashtags', []))}\n", encoding="utf-8")
    export_product(out_dir, script.get("product_dir"))  # link + ảnh sản phẩm cạnh video
    import variety  # noqa: E402  ghi đề bài đã dùng vào lịch sử để video sau tránh lặp
    variety.log(project)
    print(f"XONG {out}  ({total:.1f}s, {n} cảnh, {len(fx.sfx)} SFX, logo: {'có' if logo else 'không'})")
    return out
