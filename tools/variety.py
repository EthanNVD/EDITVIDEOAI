"""Bốc "đề bài" sáng tạo cho từng video để 100 video không video nào giống video nào.

  python tools/variety.py plan <work/...> [--seed N]   # ghi plan.json + in đề bài
  python tools/variety.py log <work/...>               # (render.py tự gọi) ghi đề bài đã dùng vào lịch sử
  python tools/variety.py stats                        # xem nguyên liệu nào đang bị dùng nhiều

Đề bài gồm: cách dựng (edit-library), phong cách (styles), kiểu hook, khung kịch bản, mẹo giữ chân,
bộ chuyển cảnh, thẻ HyperFrames, câu CTA, tốc độ giọng, độ dài mục tiêu, kiểu kịch bản mẫu (nếu có).
- Lọc theo dữ kiện sản phẩm thật (có giá? có sao? có màu?...) và theo video có thoại hay không.
- Theo KÊNH của video thô (tools/kenh.py): không có người mặc -> kiểu MAC ARTHUR, có người mặc -> kiểu review.
- Bốc ngẫu nhiên có trọng số; món nào dùng càng gần đây trọng số càng thấp (cùng sản phẩm phạt nặng hơn).
- Thêm nguyên liệu: sửa playbook/thu-vien.json, thêm file vào edit-library/approaches/, styles/,
  hf/templates/, playbook/kich-ban/phong-cach/ — không cần sửa file này.
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path

import kenh as kenh_mod

ROOT = Path(__file__).resolve().parents[1]
LIB = json.loads((ROOT / "playbook" / "thu-vien.json").read_text(encoding="utf-8"))
HISTORY = ROOT / "work" / "_lich-su.jsonl"
STYLE_OF_ENERGY = {"Cao": ["chot-don", "nang-dong"], "Trung bình cao": ["chot-don", "review-that"],
                   "Trung bình": ["review-that", "sang-trong"], "Thấp": ["sang-trong", "review-that"]}


# ---------------------------------------------------------------- dữ kiện sản phẩm
QUAN_AO_RE = re.compile(r"\b(quần|áo|váy|đầm|sơ mi|vest|blazer|hoodie|cardigan|jeans?|kaki|khaki|polo|t-shirt)\b")


def la_quan_ao(info: str) -> bool:
    """Sản phẩm là quần áo? Chỉ xét TÊN (dòng tiêu đề + tên đầy đủ) và dòng "Loại sản phẩm" — không xét cả bài, vì
    phụ kiện hay ghi "phối với áo sơ mi" (bài học BH-06: kính râm bị bốc đề bài "mặc thử theo size")."""
    low = info.lower()
    phan = [low.split("\n", 1)[0]]
    m = re.search(r"\*\*tên đầy đủ[^\n]*\n([^\n]+)", low)
    if m:
        phan.append(m.group(1))
    m = re.search(r"\|\s*loại sản phẩm\s*\|([^|\n]+)", low)
    if m:
        phan.append(m.group(1))
    return bool(QUAN_AO_RE.search(" ".join(phan)))


def facts(clip: dict) -> set[str]:
    info = clip.get("info") or ""
    f0 = {"quan_ao"} if la_quan_ao(info) else set()  # khung/cách dựng nói size, vải, form, "mặc" cần dữ kiện này
    known = info.split("## Chưa lấy được")[0].lower()
    # bỏ khối "Tên đầy đủ" (tên rao bán hay gắn "[mở bán Tết]", "[DEAL]"…) — không phải ưu đãi/dữ kiện thật
    known = re.sub(r"\*\*tên đầy đủ[^\n]*\n(?:[^\n]+\n)*", "", known)
    # bỏ dòng ghi rõ là KHÔNG dùng (vd "banner khuyến mãi … KHÔNG nói trong video")
    known = "\n".join(l for l in known.splitlines() if not re.search(r"không (nói|dùng)", l))
    f = set(f0)
    if re.search(r"(giá|price)[^\n|]*\|?\s*[^\n]*\d[\d.,]*\s*(k|đ|vnđ|nghìn|000)", known):
        f.add("price")
    if re.search(r"(giảm giá|giảm \d|deal|khuyến mãi|voucher|ưu đãi|sale|mở bán)", known):
        f.add("promo")
    if re.search(r"\d[.,]\d\s*(sao|★|/5)", known):
        f.add("rating")
    if re.search(r"(đã bán|lượt bán)\s*[:|]?\s*\d", known):
        f.add("sold")
    if re.search(r"(màu sắc|\d+\s*màu)", known):
        f.add("colors")
    if re.search(r"(chất liệu|vải|cotton|kaki|da |len|lụa|linen|denim)", known):
        f.add("material")
    if re.search(r"(khóa|khoá|cúc|đường may|túi|logo|mác|ykk|chi tiết)", known):
        f.add("detail")
    if re.search(r"(bền|giặt máy|không phai|chống phai|không xù|chống xù|phai màu)", known):
        f.add("do_ben")  # có dữ kiện độ bền thật -> được nói "độ bền"
    if re.search(r"(trải nghiệm|đã dùng|đã mặc|dùng \S+ (năm|tháng)|mặc \S+ (năm|tháng)|khách (khen|phản hồi))", known):
        f.add("trai_nghiem")  # có trải nghiệm dùng thật -> được kể "mình đang dùng", "dùng lâu vẫn…"
    # chế độ lồng voice (mặc định): tắt tiếng gốc kể cả khi video có người nói → coi như video không thoại
    long_voice = LIB.get("che_do", "long-voice") == "long-voice"
    f.add("speech" if clip.get("has_speech") and not long_voice else "no_speech")
    return f


def ok(item: dict, f: set[str]) -> bool:
    if any(n not in f for n in item.get("needs", [])):
        return False
    if item.get("needs_any") and not any(n in f for n in item["needs_any"]):
        return False
    return True


# ---------------------------------------------------------------- lịch sử
def history() -> list[dict]:
    if not HISTORY.exists():
        return []
    return [json.loads(x) for x in HISTORY.read_text(encoding="utf-8").splitlines() if x.strip()]


def penalty(kind: str, value: str, hist: list[dict], product: str | None) -> float:
    """1.0 = chưa dùng gần đây; dùng ở 1–2 video vừa rồi gần như bị loại; cùng sản phẩm phạt nặng hơn."""
    w = 1.0
    for age, h in enumerate(reversed(hist[-30:])):
        if h.get(kind) == value:
            same = product and h.get("product") == product
            w *= min(1.0, (0.15 if same else 0.35) + age * (0.05 if same else 0.08))
    return max(w, 0.02)


def pick(rng: random.Random, items: list, kind: str, hist, product, key=lambda x: x, weight=lambda x: 1.0):
    ws = [weight(i) * penalty(kind, key(i), hist, product) for i in items]
    return rng.choices(items, weights=ws, k=1)[0]


# ---------------------------------------------------------------- nguồn nguyên liệu dạng file
LIBS = {"kenh-mau": "edit-library/kenh-mau", "cu": "edit-library"}  # kenh-mau = học từ kênh mẫu (ưu tiên)


def approaches() -> list[dict]:
    rows = []
    for src, folder in LIBS.items():
        readme_p = ROOT / folder / "README.md"
        if not readme_p.exists():
            continue
        readme = readme_p.read_text(encoding="utf-8")
        for m in re.finditer(r"^\| (\d+) \| \[(.+?)\]\((approaches/.+?\.md)\) \| (.+?) \| (.+?) \| (.+?) \| `(.+?)` \|$",
                             readme, re.M):
            rows.append({"id": m.group(1), "ten": m.group(2), "file": f"{folder}/{m.group(3)}", "nguon": src,
                         "y_tuong": m.group(4), "energy": m.group(5), "hop_voi": m.group(6), "style": m.group(7)})
    return rows


def script_styles() -> list[dict]:
    """Kiểu kịch bản học từ kịch bản mẫu của shop: playbook/kich-ban/phong-cach/*.md (dòng đầu = tên)."""
    d = ROOT / "playbook" / "kich-ban" / "phong-cach"
    out = []
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        first = p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        out.append({"id": p.stem, "ten": first, "file": str(p.relative_to(ROOT)).replace("\\", "/")})
    return out


def styles() -> list[str]:
    return sorted(p.stem for p in (ROOT / "styles").glob("*.json"))


# ---------------------------------------------------------------- bốc đề bài
APPROACH_NEEDS = {  # cách dựng cần dữ kiện gì (theo tên file)
    "gia": ["price"], "neo-gia": ["price"], "tiet-kiem": ["price"], "re-nhu": ["price"], "bang-gia": ["price"],
    "dem-nguoc-het-sale": ["promo"], "khach-moi": ["promo"], "sao-mo-dau": ["rating"], "luot-ban": ["sold"],
    "con-so-khung": ["sold"], "trich-dan-khach": ["rating"], "dem-nguoc-ba-hai-mot": ["price"], "bao-hanh": ["__never"], "hoan-tien": ["__never"],
    "tat-ca-bang-chung": ["rating", "sold"], "so-sanh-cu-moi": ["__never"], "mac-thu-truoc-sau": ["person"],
    "ke-chuyen-nguoi-mac": ["person"], "can-canh-duong-may": ["detail"], "cham-chat-lieu": ["material"],
    # chỉ hợp quần áo (BH-06): nhiều cách mặc, công sở, lookbook nhiều bộ, mặc thử theo chiều cao, xoè màu sờ vải
    "mot-mon-nhieu-cach": ["quan_ao"], "voice-cau-chuyen-quy-ong": ["quan_ao"], "lookbook-nhieu-bo": ["quan_ao"],
    "mac-thu-theo-chieu-cao": ["quan_ao"], "xoe-mau-so-chat": ["quan_ao", "material"],
    # "mình dùng từ năm ngoái tới giờ" là xương sống -> phải có trải nghiệm dùng thật (BH-04)
    "bang-chung-dung-lau": ["trai_nghiem"],
    "nguoi-noi-cam-sp-anh-that": ["trai_nghiem"],  # câu chuyện thật của người nói là lý do mua
}


def approach_transitions(a: dict) -> list[str]:
    try:
        text = (ROOT / a["file"]).read_text(encoding="utf-8")
    except OSError:
        return []
    m = re.search(r"\(e\) Chuyển cảnh.*?Dùng:([^\n]+)", text, re.S)
    return re.findall(r"`(\w+)`", m.group(1)) if m else []


def approach_length(a: dict) -> list[int] | None:
    """Độ dài theo loại cách dựng: dòng '**Độ dài:** 34–42 s' trong file cách dựng (đo từ video mẫu)."""
    try:
        text = (ROOT / a["file"]).read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"\*\*Độ dài:\*\*\s*(\d+)\s*[–-]\s*(\d+)", text)
    return [int(m.group(1)), int(m.group(2))] if m else None


GIONG = LIB.get("giong_mac_dinh") or {"engine": "clonevoice", "voice": "Minh Quân", "speed": 1.0, "steps": 32}
LEN_MIN, LEN_MAX = 30, 49  # shop yêu cầu 04/12/2026: video ra 30–50 s tuỳ loại (render dừng nếu > 49 s)


def approach_ok(a: dict, f: set[str]) -> bool:
    if a["id"] in LIB.get("cach_dung_tat", {}).get("ds", []):
        return False
    if a["file"].endswith("-thoai.md") and "speech" not in f:
        return False
    if "khong-loi" in a["file"]:
        return False  # repo luôn lồng giọng (shop 04/12/2026): không dùng cách dựng không lời
    for k, needs in APPROACH_NEEDS.items():
        if k in a["file"] and any(n not in f for n in needs):
            return False
    return True


def plan(project: Path, seed: int | None = None) -> dict:
    clip = json.loads((project / "clip.json").read_text(encoding="utf-8"))
    f = facts(clip)
    # 2 kênh, 2 kiểu dựng: không có người mặc -> MAC ARTHUR (voice-quy-ong); có người mặc -> review (voice-nang-dong)
    kenh = kenh_mod.cua_clip(clip)
    kcfg = kenh_mod.cau_hinh().get(kenh) or {}
    if kenh == kenh_mod.CO_NGUOI:
        f.add("person")
    hist = history()
    product = clip.get("product")
    rng = random.Random(seed if seed is not None else time.time_ns())

    aps = [a for a in approaches() if approach_ok(a, f)]
    aps = [a for a in aps if kenh_mod.cach_dung_hop(a["style"], kenh)] or aps
    # thư viện kênh mẫu được ưu tiên; thư viện cũ (nhiều hiệu ứng kiểu affiliate) chỉ là dự phòng
    main = [a for a in aps if a["nguon"] == "kenh-mau"]
    if main and rng.random() < LIB.get("uu_tien_kenh_mau", 0.9):
        aps = main
    ap = pick(rng, aps, "approach", hist, product, key=lambda a: a["id"])
    if ap["nguon"] == "kenh-mau":
        st_choices = ["review-noi", "quy-ong"] if "speech" in f else ["quy-ong", "sang-trong"]
    else:
        st_choices = [s for s in STYLE_OF_ENERGY.get(ap["energy"], styles()) if s in styles()] or styles()
    st_choices = [s for s in st_choices if s in styles()] or styles()
    # 70% theo phong cách gợi ý của cách dựng, 30% phong cách khác để tạo bất ngờ
    style = ap["style"] if rng.random() < 0.7 and ap["style"] in styles() else pick(rng, st_choices, "style", hist, product)
    if LIB.get("che_do", "long-voice") == "long-voice" and not style.startswith("voice-"):
        # lồng voice: chỉ dùng style chữ không nền + nhạc to hơn
        voice_st = [s for s in styles() if s.startswith("voice-")]
        style = pick(rng, voice_st, "style", hist, product) if voice_st else style
    if LIB.get("che_do", "long-voice") == "long-voice" and kcfg.get("style") in styles():
        style = kcfg["style"]  # lồng voice: mỗi kênh đúng một style (kiểu chữ + nhịp của kênh mẫu)
    elif kcfg.get("cach_dung_style") and style not in kcfg["cach_dung_style"]:
        style = next((s for s in kcfg["cach_dung_style"] if s in styles()), style)
    hooks = [h for h in LIB["hook_types"] if ok(h, f)]
    hook = pick(rng, hooks, "hook", hist, product, key=lambda h: h["id"])
    frames = [k for k in LIB["khung_kich_ban"] if ok(k, f)]
    if "speech" in f:  # video có thoại: ưu tiên giữ lời gốc
        frame = next(k for k in frames if k["id"] == "giu-loi-goc") if rng.random() < 0.6 else \
            pick(rng, frames, "frame", hist, product, key=lambda k: k["id"])
    else:
        frames = [k for k in frames if k["id"] != "giu-loi-goc"]
        frame = pick(rng, frames, "frame", hist, product, key=lambda k: k["id"])
    keep = pick(rng, LIB["giu_chan"], "retention", hist, product, key=lambda r: r["id"])
    # chuyển cảnh phải ăn khớp với cách dựng: lấy từ mục (e) của file cách dựng, bốc 1–3 loại trong đó
    own = approach_transitions(ap)
    if own:
        k = rng.randint(1, min(3, len(own)))
        trans = sorted(set(rng.sample(own, k)) | {"cut"})
    else:
        trans = pick(rng, LIB["bo_chuyen_canh"], "transitions", hist, product, key=lambda t: "+".join(t))
    cards = [c for c in LIB["the_hyperframes"] if ok(c, f)]
    if ap["nguon"] == "kenh-mau" and ("speech" in f or kenh == kenh_mod.CO_NGUOI):  # có người: không thẻ 3D che người
        cards = [c for c in cards if c["id"] in ("khong", "so-lieu-giua")] or cards
    card = pick(rng, cards, "hf", hist, product, key=lambda c: c["id"], weight=lambda c: c.get("w", 1))
    # CTA nói "size" chỉ cho quần áo (BH-06)
    ctas = [c for c in LIB["cta"] if "quan_ao" in f or "size" not in c.lower()]
    cta = pick(rng, ctas, "cta", hist, product)
    # độ dài: giọng đọc quyết định (shop 04/12/2026) — ngẫu nhiên trong 30–49 s, KHÔNG theo độ dài video gốc
    # (gốc ngắn thì dùng lại cảnh, đổi zoom/điểm giữ) và không theo cách dựng; cửa sổ 6 s quanh một mốc ngẫu nhiên
    rong = LIB.get("do_dai_cua_so", 6)
    lo = rng.randint(LEN_MIN, LEN_MAX - rong)
    hi = lo + rong
    # giọng văn LINH HOẠT ở cả 2 kênh (chỉ cách edit cố định theo kênh); bỏ giọng văn không lời vì luôn lồng giọng
    sstyles = [s for s in script_styles() if "khong-loi" not in s["id"]]
    sstyle = pick(rng, sstyles, "script_style", hist, product, key=lambda s: s["id"]) if sstyles else None
    p = {
        "project": str(project), "product": product, "facts": sorted(f),
        "kenh": kenh, "kenh_ten": kcfg.get("ten", kenh),
        "approach": ap["id"], "approach_name": ap["ten"], "approach_file": ap["file"], "approach_idea": ap["y_tuong"],
        "style": style, "hook": hook["id"], "hook_name": hook["ten"], "hook_example": hook.get("mau"),
        "frame": frame["id"], "frame_name": frame["ten"], "frame_lines": frame["cau"],
        "retention": keep["id"], "retention_name": keep["ten"],
        "transitions": "+".join(trans), "hf": card["id"], "hf_name": card["ten"],
        "cta": cta, "voice": GIONG, "voice_speed": GIONG["speed"], "target_seconds": [lo, hi],
        "script_style": sstyle["id"] if sstyle else None, "script_style_file": sstyle["file"] if sstyle else None,
        "seed": seed,
    }
    (project / "plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def brief(p: dict) -> str:
    out = [
        f"ĐỀ BÀI cho {p['project']}",
        f"- KÊNH: {p.get('kenh_ten') or p.get('kenh') or '?'} — EDIT đúng kiểu kênh này (style, chữ, nhịp cảnh); giọng văn "
        f"linh hoạt, xưng 'mình', gọi 'anh em' (sai kênh thì: make.py kenh <dự án> nguoi|khong-nguoi)",
        f"- Cách dựng chính: #{p['approach']} {p['approach_name']} — {p['approach_idea']} (đọc {p['approach_file']}; "
        f"nếu có mục (h) 'Dấu hiệu riêng' thì làm đúng để không lẫn kiểu)",
        f"- Phong cách: {p['style']} | Bộ chuyển cảnh: {p['transitions']} | Thẻ HyperFrames: {p['hf_name']}",
        f"- Hook: {p['hook_name']} (ví dụ: {p['hook_example']})",
        f"- Khung kịch bản: {p['frame_name']} → {' / '.join(p['frame_lines'])}",
        f"- Giữ chân: {p['retention_name']}",
        f"- CTA (được diễn đạt lại, giữ ý 'giỏ hàng góc trái'): {p['cta']}",
        f"- Giọng (mặc định, chép y vào script.json): {json.dumps(p.get('voice') or GIONG, ensure_ascii=False)}",
        f"- Độ dài mục tiêu (giọng đọc): {p['target_seconds'][0]}–{p['target_seconds'][1]}s (tối đa 49s) — video gốc "
        f"ngắn hơn thì dùng lại cảnh, đổi zoom/điểm giữ",
        f"- Dữ kiện sản phẩm có: {', '.join(p['facts'])}",
    ]
    if p.get("script_style"):
        out.append(f"- Giọng văn kịch bản mẫu: {p['script_style']} (đọc {p['script_style_file']})")
    return "\n".join(out)


def log(project: Path):
    pf = project / "plan.json"
    if not pf.exists():
        return
    p = json.loads(pf.read_text(encoding="utf-8"))
    keep = {k: p.get(k) for k in ("product", "kenh", "approach", "style", "hook", "frame", "retention", "transitions",
                                  "hf", "cta", "script_style")}
    keep["project"], keep["time"] = str(project), time.strftime("%Y-%m-%d %H:%M")
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(keep, ensure_ascii=False) + "\n")


def stats():
    hist = history()
    print(f"{len(hist)} video đã dựng")
    for kind in ("approach", "style", "hook", "frame", "retention", "transitions", "hf", "script_style"):
        c = Counter(h.get(kind) for h in hist)
        print(f"{kind:12s} " + ", ".join(f"{k}×{v}" for k, v in c.most_common(8)))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "plan":
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else None
        print(brief(plan(Path(sys.argv[2]).resolve(), seed)))
    elif sys.argv[1] == "log":
        log(Path(sys.argv[2]).resolve())
    elif sys.argv[1] == "stats":
        stats()
