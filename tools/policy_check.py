"""Quét kịch bản / caption tìm từ dễ vi phạm chính sách quảng cáo TikTok & Facebook.

Dùng:  python policy_check.py <script.json | file.txt> [...]
Thoát mã 1 nếu có từ CẤM (phải sửa), mã 0 nếu chỉ có CẢNH BÁO hoặc sạch.
Danh sách nằm ở playbook/tu-cam.json để người dùng tự thêm bớt.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "playbook" / "tu-cam.json"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s.lower())
    return re.sub(r"\s+", " ", s)


def texts_from(path: Path) -> list[tuple[str, str]]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() != ".json":
        return [(path.name, raw)]
    data = json.loads(raw)
    out: list[tuple[str, str]] = []

    def walk(node, where):
        if isinstance(node, str):
            out.append((where, node))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{where}[{i}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                if k in ("source", "file", "logo", "voice", "style", "engine", "path"):
                    continue
                walk(v, f"{where}.{k}" if where else k)
    walk(data, "")
    return out


def main() -> int:
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    bad = 0
    for p in sys.argv[1:]:
        for where, text in texts_from(Path(p)):
            t = norm(text)
            for level in ("cam", "canh_bao"):
                for item in rules[level]:
                    pat = item["regex"] if "regex" in item else r"(?<!\w)" + re.escape(norm(item["tu"])) + r"(?!\w)"
                    if re.search(pat, t):
                        tag = "CẤM" if level == "cam" else "CẢNH BÁO"
                        print(f"[{tag}] {p} :: {where}: \"{text.strip()[:80]}\" -> {item.get('tu', pat)}"
                              f" | {item['ly_do']} | thay: {item.get('thay', '-')}")
                        bad += level == "cam"
    print(f"Tổng lỗi CẤM: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
