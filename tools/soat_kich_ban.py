"""Soát script.json TRƯỚC khi lồng giọng (không tốn GPU, chạy < 2 giây).

Dùng:  python tools/soat_kich_ban.py work/<sản phẩm>/<clip>      (hoặc make.py soat work/...)
In LỖI (phải sửa) và CẢNH BÁO (nên xem). Thoát mã 1 nếu còn LỖI, 0 nếu sạch / chỉ cảnh báo.

Độ dài ước theo tốc độ đo thật của giọng đang dùng ("rate" trong assets/voices/<giọng>/voice.json). Giọng mặc định
(playbook/thu-vien.json → giong_mac_dinh) là Minh Quân tốc độ gốc 1.0: 4,85 "đơn vị"/giây (đo 04/12/2026, 32 bước) —
mỗi âm tiết = 1, dấu , ; : = 0,6, dấu . ! ? = 0,9. Sai số từng câu ±8 %.
Lịch cảnh `visual` được tính bằng đúng hàm của render.py trên dòng thời gian ước lượng này.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import tts  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RATE = 4.85                      # đơn vị / giây khi giọng chưa đo "rate" — lấy theo Minh Quân 1.0 (giọng mặc định)
# giọng chuẩn = giọng mặc định trong thư viện (shop chọn Minh Quân 04/12/2026); một chỗ sửa cho cả variety + soát
VOICE_CHUAN = (json.loads((ROOT / "playbook" / "thu-vien.json").read_text(encoding="utf-8")).get("giong_mac_dinh")
               or {"engine": "clonevoice", "voice": "Minh Quân", "speed": 1.0, "steps": 32})
MAX_S = 49.5
CHAO = ("xin chào", "chào cả nhà", "chào các bạn", "chào anh em", "hôm nay mình giới thiệu",
        "hôm nay mình sẽ giới thiệu", "hôm nay em giới thiệu")


def don_vi(text: str) -> tuple[float, int]:
    """(đơn vị thời gian, số âm tiết) của một câu đọc."""
    toks = [m.group() for m in render.SYL_RE.finditer(text)]
    while toks and toks[-1] in ",;:.!?…":
        toks.pop()
    w = syl = 0.0
    for t in toks:
        if t in ",;:":
            w += 0.6
        elif t in ".!?…":
            w += 0.9
        else:
            n = len(t.split("-"))
            w += n
            syl += n
    return w, int(syl)


def cau_nho(text: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?…])\s+", text) if c.strip()]


def giong_tuy_chon() -> dict[str, float]:
    """Giọng clone của shop trong assets/voices: {tên viết thường: speed trong voice.json}."""
    out = {}
    for vj in (ROOT / "assets" / "voices").glob("*/voice.json"):
        meta = json.loads(vj.read_text(encoding="utf-8"))
        out[meta.get("name", vj.parent.name).lower()] = meta.get("speed", 1.0)
    return out


def toc_do_doc(ten: str) -> float | None:
    """Tốc độ đọc đo thật (đơn vị/giây, khoá "rate" trong voice.json) của giọng clone; None nếu chưa đo."""
    for vj in (ROOT / "assets" / "voices").glob("*/voice.json"):
        meta = json.loads(vj.read_text(encoding="utf-8"))
        if meta.get("name", vj.parent.name).lower() == ten.lower():
            return meta.get("rate")
    return None


def soat(project: Path) -> int:
    project = project.resolve()
    loi: list[str] = []
    canh_bao: list[str] = []
    sj = project / "script.json"
    if not sj.exists():
        print(f"LỖI: không có {sj}")
        return 1
    try:
        script = json.loads(sj.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"LỖI: script.json sai cú pháp JSON — dòng {e.lineno}, cột {e.colno}: {e.msg}")
        return 1
    clip = json.loads((project / "clip.json").read_text(encoding="utf-8")) if (project / "clip.json").exists() else {}
    plan = json.loads((project / "plan.json").read_text(encoding="utf-8")) if (project / "plan.json").exists() else {}

    # --- giọng chuẩn của shop
    v = script.get("voice") or {}
    tuy_chon = giong_tuy_chon()
    ten = str(v.get("voice", ""))
    if v.get("engine") == "clonevoice" and ten.lower() in tuy_chon and ten.lower() != VOICE_CHUAN["voice"].lower():
        # giọng TÙY CHỌN của shop (assets/voices, vd Adam, Minh Quân) — chỉ dùng khi shop yêu cầu thử
        toc_do = tuy_chon[ten.lower()]
        if v.get("steps") != VOICE_CHUAN["steps"]:
            loi.append(f'voice.steps = {v.get("steps")!r}, chuẩn là {VOICE_CHUAN["steps"]}')
        if v.get("speed", toc_do) != toc_do:
            loi.append(f'voice.speed = {v.get("speed")!r}, giọng "{ten}" giữ tốc độ {toc_do} (voice.json) → bỏ "speed" '
                       f'hoặc ghi {toc_do}')
        if not toc_do_doc(ten):
            canh_bao.append(f'giọng "{ten}" (speed {toc_do}) chưa đo tốc độ ("rate" trong voice.json) — độ dài ước '
                            f'theo {RATE} đơn vị/giây, video thật có thể lệch; xem lại độ dài sau khi lồng giọng')
    else:
        for k, val in VOICE_CHUAN.items():
            if v.get(k) != val:
                loi.append(f'voice.{k} = {v.get(k)!r}, chuẩn của shop là {val!r} → ghi "voice": '
                           f'{json.dumps(VOICE_CHUAN, ensure_ascii=False)}')

    # --- style
    style_name = script.get("style", "")
    sf = ROOT / "styles" / f"{style_name}.json"
    if not sf.exists():
        loi.append(f'style "{style_name}" không có trong styles/ → dùng đúng "style" của plan.json ({plan.get("style")})')
        style = json.loads((ROOT / "styles" / "voice-nang-dong.json").read_text(encoding="utf-8"))
    else:
        style = json.loads(sf.read_text(encoding="utf-8"))
        if plan.get("style") and style_name != plan["style"]:
            canh_bao.append(f'style "{style_name}" khác đề bài "{plan["style"]}"')
    # --- kênh: không người mặc -> kiểu MAC ARTHUR (voice-quy-ong), có người mặc -> kiểu review (voice-nang-dong)
    kenh = plan.get("kenh")
    kcfg = (json.loads((ROOT / "playbook" / "thu-vien.json").read_text(encoding="utf-8")).get("kenh") or {}).get(kenh) or {}
    if kcfg.get("style") and style_name != kcfg["style"]:
        loi.append(f'style "{style_name}" không phải kiểu kênh "{kenh}" ({kcfg.get("ten", "")}) → dùng "{kcfg["style"]}"; '
                   f'nếu video thật ra {"KHÔNG" if kenh == "review" else "CÓ"} người mặc thì chạy make.py kenh '
                   f'<dự án> {"khong-nguoi" if kenh == "review" else "nguoi"} rồi viết lại kịch bản')
    elif not kenh:
        canh_bao.append("plan.json chưa có kênh (đề bài cũ) — bốc lại: make.py kenh <dự án> nguoi|khong-nguoi")

    lines = script.get("lines") or []
    if not lines:
        loi.append('thiếu "lines" (danh sách câu)')
        return in_ket_qua(loi, canh_bao)
    if not script.get("nguyen_lieu"):
        canh_bao.append('thiếu "nguyen_lieu" (danh sách đoạn video thấy gì) — viết nó TRƯỚC lời, xem lam-video bước 5')

    # --- từng câu
    gap = style.get("gap_between_lines", 0.2)
    t = 0.0
    ids = set()
    speak_lines = []
    for i, ln in enumerate(lines):
        lid = ln.get("id") or f"#{i + 1}"
        if lid in ids:
            loi.append(f'câu "{lid}": id trùng')
        ids.add(lid)
        if ln.get("orig"):
            d = float(ln["orig"]["end"]) - float(ln["orig"]["start"])
            if not clip.get("has_speech"):
                canh_bao.append(f'câu "{lid}": "orig" trên video tắt tiếng = {d:.1f}s im lặng (chỉ hình). '
                                f'Chỉ dùng cho hook "hình trước, lời sau", ≤ 2 s')
        elif ln.get("mute"):
            d = float(ln["mute"])
        elif ln.get("speak"):
            txt = ln["speak"]
            speak_lines.append((lid, txt))
            w, syl = don_vi(tts.fix_english(txt))
            d = w / (toc_do_doc(ten) or RATE)
            if re.search(r"\d", txt):
                loi.append(f'câu "{lid}": có chữ số "{"".join(re.findall(r"[0-9.,%]+", txt))[:20]}" — viết số bằng chữ '
                           f'(vd 81 → "tám mốt", 4.8 → "bốn phẩy tám"); xem playbook/huong-dan-doc-so.md')
            for c in cau_nho(txt):
                n = don_vi(c)[1]
                if n > 30:
                    canh_bao.append(f'câu "{lid}": một câu {n} âm tiết (nên ≤ 22) — tách bằng dấu chấm: "{c[:50]}…"')
        else:
            loi.append(f'câu "{lid}": không có "speak" (lời đọc)')
            d = 0.0
        ln["_start"], ln["_dur"] = t, d
        t += d + ln.get("gap", 0.06 if ln.get("orig") else gap)
    total = t - (lines[-1].get("gap", gap)) + style.get("tail", 0.8)
    for i, ln in enumerate(lines):
        ln["_slot_end"] = lines[i + 1]["_start"] if i + 1 < len(lines) else total

    # --- hook
    if speak_lines:
        hid, htxt = speak_lines[0]
        low = unicodedata.normalize("NFC", htxt.lower())
        if any(low.startswith(c) or c in low[:40] for c in CHAO):
            loi.append(f'câu hook "{hid}": mở đầu bằng chào hỏi — cấm. Vào thẳng vấn đề/lợi ích')
        n = don_vi(cau_nho(htxt)[0])[1]
        if n > 16:
            canh_bao.append(f'câu hook "{hid}": câu đầu {n} âm tiết (nên ≤ 16 để nói xong trong 3 s)')

    # --- CTA
    last = lines[-1]
    ovs = ([last["overlay"]] if last.get("overlay") else []) + list(last.get("overlays") or [])
    if not any(o.get("type") == "cta" for o in ovs):
        loi.append('câu cuối thiếu mũi tên CTA → thêm "overlay": {"type": "cta", "arrow": [190, 1420], "delay": 0.2}')
    if "giỏ hàng" not in unicodedata.normalize("NFC", (last.get("speak") or "").lower()):
        loi.append('câu cuối phải nói "giỏ hàng" (vd "bấm giỏ hàng góc trái…")')
    n_nhan = sum(1 for ln in lines for o in ([ln["overlay"]] if ln.get("overlay") else []) + list(ln.get("overlays") or [])
                 if o.get("type") not in ("cta", "hook"))
    if n_nhan > 2:
        canh_bao.append(f"{n_nhan} nhãn chữ (badge/marker/price…) — tối đa 2 cả video")

    # --- độ dài
    lo_t, hi_t = (plan.get("target_seconds") or [30, 49])[:2]
    if total > MAX_S:
        loi.append(f"ước {total:.1f}s > {MAX_S}s — bớt khoảng {(total - hi_t) * 5.9:.0f} âm tiết")
    elif total > hi_t + 1:
        canh_bao.append(f"ước {total:.1f}s, dài hơn đề bài {lo_t}–{hi_t}s — bớt ~{(total - hi_t) * 5.9:.0f} âm tiết")
    elif total < lo_t - 1:
        canh_bao.append(f"ước {total:.1f}s, ngắn hơn đề bài {lo_t}–{hi_t}s — thêm ~{(lo_t - total) * 5.9:.0f} âm tiết "
                        f"Ý THẬT (chất liệu, tình huống dùng, phối đồ, mẹo size)")

    # --- cảnh
    src = None
    if clip.get("master") and render.local_path(clip["master"]).exists():
        src = render.local_path(clip["master"])
    elif (project / "master.mp4").exists():
        src = project / "master.mp4"
    src_dur = render.probe_duration(src) if src else 1e9
    shots = []
    try:
        shots, warns = render.build_shots(script, style, src_dur, clip.get("cuts", []))
        canh_bao += warns
    except (ValueError, KeyError) as e:
        loi.append(f"cảnh: {e}")
    if script.get("visual"):
        if script["visual"][0].get("at") or script["visual"][0].get("at_line"):
            canh_bao.append("visual #1 không cần 'at' (cảnh đầu luôn bắt đầu ở 0)")
        nl = script.get("nguyen_lieu") or []
        for k, vi in enumerate(script["visual"]):
            s = float(vi.get("src", -1))
            if s < 0 or s >= src_dur:
                loi.append(f"visual #{k + 1}: src {s} ngoài video gốc (dài {src_dur:.1f}s)")
            elif nl and not any(float(x.get("tu", 0)) - 0.5 <= s <= float(x.get("den", 0)) for x in nl):
                canh_bao.append(f"visual #{k + 1}: src {s}s không nằm trong đoạn nguyen_lieu nào — cảnh này có khớp lời?")
    # dùng một đoạn gốc quá 2 lần
    for i, a in enumerate(shots):
        same = [b for b in shots if abs(b["src"] - a["src"]) < 1.0]
        if len(same) > 2 and same[0] is a:
            canh_bao.append(f"đoạn gốc ~{a['src']:.1f}s dùng {len(same)} lần (tối đa 2)")
    lens = [s["dur"] for s in shots]
    if lens and max(lens) > 7.5:
        canh_bao.append(f"có cảnh dài {max(lens):.1f}s (> 7 s) — thêm điểm cắt")

    # --- caption
    if not script.get("tiktok_caption"):
        loi.append('thiếu "tiktok_caption"')
    hs = script.get("hashtags") or []
    if not 4 <= len(hs) <= 7:
        canh_bao.append(f"{len(hs)} hashtag (nên 4–7)")

    # --- cách xưng hô của shop: "mình" – "anh em" ở cả 2 kênh (không "các anh")
    for l in lines:
        if re.search(r"\bcác anh\b(?! em)", l.get("speak", ""), re.I):
            loi.append(f'câu {l.get("id", "?")}: gọi "các anh" — shop gọi "anh em" (xưng "mình")')

    # --- từ cấm (dùng đúng bộ kiểm của render)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "policy_check.py"), str(sj)], capture_output=True,
                       text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode != 0:
        loi.append("từ CẤM:\n    " + (r.stdout.strip() or r.stderr.strip()).replace("\n", "\n    "))
    elif "CẢNH BÁO" in r.stdout.upper():
        canh_bao.append("từ cần bằng chứng:\n    " + r.stdout.strip().replace("\n", "\n    "))

    print(f"Ước độ dài: {total:.1f}s (đề bài {lo_t}–{hi_t}s, sai số ±8 %) · {len(lines)} câu · {len(shots)} cảnh")
    return in_ket_qua(loi, canh_bao)


def in_ket_qua(loi, canh_bao) -> int:
    for x in loi:
        print("LỖI: " + x)
    for x in canh_bao:
        print("CẢNH BÁO: " + x)
    if not loi:
        print("SẠCH — được lồng giọng/dựng." if not canh_bao else "KHÔNG CÒN LỖI — đọc cảnh báo, sửa nếu hợp lý.")
    return 1 if loi else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(max(soat(Path(p)) for p in sys.argv[1:]))
