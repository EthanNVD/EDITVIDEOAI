"""Nhật ký lỗi — nửa TỰ ĐỘNG của quy trình tự học (xem .claude/skills/lam-video/SKILL.md, BƯỚC 9).

Máy tự ghi mọi lỗi / chỗ phải lùi về cách dự phòng (giọng sập, đọc từng câu, nén GPU lỗi, lệnh dừng…) vào
`work/_nhat-ky-loi.jsonl` (không lưu git — thuộc máy này). Cuối mỗi lần chạy, agent đọc bằng `make.py bai-hoc`,
rút thành BÀI HỌC trong `.claude/skills/lam-video/bai-hoc.md` (có lưu git — mọi máy cùng học), rồi
`make.py bai-hoc xong` để đánh dấu đã xem.

  python tools/make.py bai-hoc          # lỗi mới chưa rút bài học (gom theo loại)
  python tools/make.py bai-hoc xong     # đánh dấu đã rút bài học xong
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "work" / "_nhat-ky-loi.jsonl"
BAI_HOC = ROOT / ".claude" / "skills" / "lam-video" / "bai-hoc.md"


def ghi(buoc: str, loi: str, du_an=None, chi_tiet: str | None = None) -> None:
    """Ghi một lỗi. Không bao giờ làm hỏng lệnh đang chạy (lỗi khi ghi thì bỏ qua)."""
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        row = {"luc": time.strftime("%Y-%m-%d %H:%M:%S"), "buoc": buoc, "loi": str(loi)[:600],
               "du_an": str(du_an) if du_an else None, "xem": False}
        if chi_tiet:
            row["chi_tiet"] = str(chi_tiet)[-1500:]
        with FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def _doc() -> list[dict]:
    if not FILE.exists():
        return []
    rows = []
    for line in FILE.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def chua_xem() -> list[dict]:
    return [r for r in _doc() if not r.get("xem")]


def _loai(r: dict) -> str:
    """Khoá gom: bước + câu lỗi đã bỏ số, đường dẫn, chữ trong ngoặc kép."""
    s = re.sub(r'"[^"]*"|\([^)]*\)|[A-Za-z]:\\\S+|\d+(\.\d+)?', "…", r.get("loi", ""))
    return f"{r.get('buoc')}: {s[:120]}"


def xem() -> int:
    rows = chua_xem()
    if not rows:
        print("Nhật ký lỗi: không có lỗi mới. Quy trình chạy chuẩn — không cần thêm bài học.")
        return 0
    nhom: dict[str, list[dict]] = {}
    for r in rows:
        nhom.setdefault(_loai(r), []).append(r)
    print(f"Nhật ký lỗi: {len(rows)} lỗi mới, {len(nhom)} loại (cũ nhất {rows[0]['luc']}):\n")
    for k, rs in sorted(nhom.items(), key=lambda kv: -len(kv[1])):
        r = rs[-1]
        print(f"- {len(rs)}× {k}\n    lần cuối {r['luc']} · {r.get('du_an') or ''}\n    nguyên văn: {r['loi'][:300]}")
    print(f"\nVIỆC: với mỗi loại, tìm trong {BAI_HOC.relative_to(ROOT)}:\n"
          "  • đã có bài học → làm theo cách xử lý; tăng 'Gặp' của bài đó; gặp ≥ 2 lần mà chưa tự động → nâng cấp\n"
          "  • chưa có → thêm bài mới theo KHUNG ở đầu file (dấu hiệu, nguyên nhân THẬT đã kiểm, cách xử lý, cách phòng)\n"
          "Xong: .venv\\Scripts\\python.exe tools\\make.py bai-hoc xong")
    return len(rows)


def xong() -> None:
    rows = _doc()
    for r in rows:
        r["xem"] = True
    if rows:
        FILE.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Đã đánh dấu {len(rows)} dòng nhật ký là đã rút bài học.")


def nhac() -> None:
    """Một dòng nhắc ở cuối lô / dây chuyền / kiem-tra khi còn lỗi chưa rút bài học."""
    n = len(chua_xem())
    if n:
        print(f"\nTỰ HỌC: có {n} lỗi mới trong nhật ký → chạy `make.py bai-hoc`, ghi bài học vào "
              f"{BAI_HOC.relative_to(ROOT)} (SKILL.md BƯỚC 9).")
