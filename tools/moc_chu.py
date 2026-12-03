"""In lời thoại kèm mốc từng chữ, gọn để chọn điểm cắt (nhánh video có thoại).

  python tools/moc_chu.py <transcript.json> [--gap 0.25]

Mỗi câu: [bắt đầu–kết thúc] rồi các chữ; ' ⏸0.4 ' = khoảng ngừng giữa hai chữ (chỗ cắt nhảy đẹp);
'@12.34' trước chữ = mốc bắt đầu của chữ đó (in ở đầu câu và sau mỗi khoảng ngừng).
"""
import json
import sys
from pathlib import Path


def main():
    path = Path(sys.argv[1])
    gap = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.25
    data = json.loads(path.read_text(encoding="utf-8"))
    for s in data["segments"]:
        ws = s.get("words") or []
        out, prev = [], None
        for w in ws:
            if prev is None or w["start"] - prev["end"] >= gap:
                if prev is not None:
                    out.append(f"⏸{w['start'] - prev['end']:.1f} |{prev['end']:.2f}")
                out.append(f"@{w['start']:.2f}")
            out.append(w["w"] + ("?" if w["p"] < 0.4 else ""))
            prev = w
        end = f"{ws[-1]['end']:.2f}" if ws else f"{s['end']:.2f}"
        print(f"[{s['start']:.2f}–{s['end']:.2f}] " + " ".join(out) + f" |{end}")


if __name__ == "__main__":
    main()
