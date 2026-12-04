"""Chạy cả lô: thư mục chứa nhiều video thô + file link sản phẩm -> video thành phẩm chia theo từng sản phẩm.

  python tools/make.py lo "<thư mục video thô>"          # chạy lại bao nhiêu lần cũng được: làm tiếp chỗ dở

Mỗi lần chạy, máy làm hết những khâu tự động được, theo thứ tự, rồi in VIỆC CHO CLAUDE (khâu cần đọc/viết):
  1. Lấy sản phẩm từ file link (.txt/.csv/.md) bằng script của skill lay-thong-tin-san-pham -> SanPham/NN_<tên>/
     (link đã có thư mục thì không tải lại). Ghi <thư mục>/lo.json: link -> thư mục sản phẩm.
     -> Claude: sản phẩm mới chưa có thong_tin_san_pham.md (xem ảnh, viết theo Bước 2 của skill đó);
                link lỗi / captcha / link video (theo mục "Khi script không lấy được").
  2. Ghép video <-> sản phẩm (video thô TẮT TIẾNG, không nhận dạng lời): lô 1 sản phẩm thì ghép hết; nhiều sản phẩm
     thì làm bảng <thư mục>/ghep-N.jpg (hàng trên ảnh sản phẩm P1..Pn, mỗi hàng dưới 5 khung của video Vk) TRƯỚC khi
     chuẩn bị. -> Claude: xem bảng + ghep-chu-thich.txt, ghi ghep-san-pham.json (lệnh lo tự chuyển dự án).
  3. Chuẩn bị từng video (make.py new: ảnh lưới; master chỉ khi gốc không 9:16 hoặc bật chỉnh màu) — chỉ khi mọi sản phẩm của lô đã có
     thông tin (thông tin được chép vào clip.json lúc chuẩn bị).
  4. Bốc đề bài (variety.plan) cho dự án đã ghép mà chưa có plan.json — tuần tự để bộ chống lặp thấy nhau.
     -> Claude: viết script.json theo plan.json (SKILL.md, nhanh/kich-ban.md, nhanh/edit.md).
  5. Render tuần tự mọi dự án có script.json mà chưa có video + ảnh kiểm tra check.jpg.
     -> Claude: xem check.jpg.
  6. Thành phẩm: dau-ra/<tên thư mục lô>/<NN_SanPham>/ gồm <clip>.mp4 + <clip>.txt (caption/hashtag),
     link_san_pham.txt (link lấy lúc nghiên cứu), anh_san_pham.jpg, thong_tin_san_pham.md; và
     dau-ra/<lô>/tong-ket.md (bảng video gốc -> file ra).
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import make as M
import render

STATE = "lo.json"


def _links(folder: Path) -> list[str]:
    out = []
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in (".txt", ".csv", ".md") and p.name not in (STATE, "tong-ket.md"):
            for u in M.LINK_RE.findall(p.read_text(encoding="utf-8", errors="ignore")):
                u = u.rstrip(").,;\"'>]")
                if u not in out:
                    out.append(u)
    return out


def _meta(pdir: Path) -> dict:
    p = pdir / "meta.json"
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}


def _known(url: str) -> Path | None:
    """Thư mục SanPham đã lấy từ link này (so input_url / product_url / product_id trong meta.json)."""
    pid = re.search(r"/product/(\d+)", url)
    for d in sorted(M.PRODUCTS.iterdir()) if M.PRODUCTS.exists() else []:
        m = _meta(d)
        if url in (m.get("input_url"), m.get("product_url")) or (pid and m.get("product_id") == pid.group(1)):
            return d
    return None


def step_products(folder: Path, st: dict, todo: list) -> list[Path]:
    links = _links(folder)
    if not links:
        todo.append(f"Không thấy file link (.txt/.csv/.md có link) trong {folder}")
    new = [u for u in links if u not in st["san_pham"] and not _known(u)]
    for u in links:
        if u not in st["san_pham"] and _known(u):
            st["san_pham"][u] = {"status": "da_co", "folder": _known(u).name}
    if new:
        print(f"1) lấy {len(new)} sản phẩm mới bằng skill lay-thong-tin-san-pham")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(M.FETCH),
                            "-OutDir", str(M.PRODUCTS)] + new, capture_output=True, text=True, encoding="utf-8")
        txt = r.stdout[r.stdout.find("["):] if "[" in r.stdout else "[]"
        try:
            rows = json.loads(txt)
        except ValueError:
            rows = []
            print(r.stdout[-800:], r.stderr[-800:])
        for row in rows if isinstance(rows, list) else [rows]:
            st["san_pham"][row.get("input")] = {"status": row.get("status"),
                                                "folder": Path(row["folder"]).name if row.get("folder") else None,
                                                "note": row.get("note")}
    prods = []
    for u in links:
        info = st["san_pham"].get(u) or {}
        if info.get("folder") and (M.PRODUCTS / info["folder"]).exists():
            d = M.PRODUCTS / info["folder"]
            if d not in prods:
                prods.append(d)
        elif info:
            todo.append(f"Link {u}: {info.get('status')} — {info.get('note') or ''} (xem skill lay-thong-tin-san-pham, "
                        f"mục 'Khi script không lấy được')")
    for d in prods:
        if not (d / "thong_tin_san_pham.md").exists():
            todo.append(f"Viết {d / 'thong_tin_san_pham.md'} (xem anh_san_pham.*, Bước 2 skill lay-thong-tin-san-pham;"
                        f" có logo hãng rõ thì cắt logo.png)")
    return prods


# ---------------------------------------------------------------- ghép video <-> sản phẩm bằng hình (video thô tắt tiếng)
BOARD_ROWS = 8  # số video mỗi tấm bảng ghép


def _frames(video: Path, n: int = 5, w: int = 144, h: int = 256):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    out = []
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * (0.12 + 0.76 * k / max(n - 1, 1))))
        ok, f = cap.read()
        if not ok:
            f = np.zeros((h, w, 3), np.uint8)
        fh, fw = f.shape[:2]  # cắt giữa về 9:16 rồi thu nhỏ
        if fw / fh > w / h:
            cw = int(fh * w / h); f = f[:, (fw - cw) // 2:(fw - cw) // 2 + cw]
        out.append(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA))
    cap.release()
    return out


def match_board(folder: Path, vids: list[Path], prods: list[Path]) -> list[Path]:
    """Tấm ảnh để Claude ghép cả lô một lần: hàng trên = ảnh sản phẩm P1..Pn, mỗi hàng dưới = 5 khung của video Vk.
    Chú thích tên ở <thư mục>/ghep-chu-thich.txt (OpenCV không vẽ được chữ có dấu)."""
    import cv2
    import numpy as np
    W, H, LAB = 144, 256, 70
    def label(img, txt):
        bar = np.full((img.shape[0], LAB, 3), 255, np.uint8)
        cv2.putText(bar, txt, (6, img.shape[0] // 2 + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 200), 2)
        return np.hstack([bar, img])
    tiles = []
    for d in prods:
        im = next((cv2.imread(str(p)) for p in sorted(d.glob("anh_san_pham.*"))), None)
        tiles.append(cv2.resize(im, (H, H)) if im is not None else np.zeros((H, H, 3), np.uint8))
    prow = []
    for i, t in enumerate(tiles):
        cv2.putText(t, f"P{i + 1}", (8, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 255), 3)
        prow.append(t)
    top = np.hstack(prow) if prow else np.zeros((H, H, 3), np.uint8)
    legend = ["SẢN PHẨM:"] + [f"  P{i + 1} = {d.name}" for i, d in enumerate(prods)] + ["", "VIDEO:"]
    boards = []
    for b in range(0, len(vids), BOARD_ROWS):
        rows = []
        for k, v in enumerate(vids[b:b + BOARD_ROWS], start=b + 1):
            rows.append(label(np.hstack(_frames(v, 5, W, H)), f"V{k}"))
            legend.append(f"  V{k} = {v.name}")
        body = np.vstack(rows)
        tw = max(top.shape[1], body.shape[1])
        pad = lambda im: np.hstack([im, np.full((im.shape[0], tw - im.shape[1], 3), 255, np.uint8)]) if im.shape[1] < tw else im
        out = folder / f"ghep-{b // BOARD_ROWS + 1}.jpg"
        cv2.imwrite(str(out), np.vstack([pad(top), np.full((12, tw, 3), 255, np.uint8), pad(body)]),
                    [cv2.IMWRITE_JPEG_QUALITY, 80])
        boards.append(out)
    (folder / "ghep-chu-thich.txt").write_text("\n".join(legend) + "\n", encoding="utf-8")
    return boards


def assign(folder: Path, clip: Path, prod: Path, out_root: Path):
    """Ghi ghep-san-pham.json; dự án đã chuẩn bị ở nhóm tạm thì chuyển về work/<sản phẩm>/<clip> + cập nhật clip.json."""
    mf = folder / M.MAP_FILE
    m = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {}
    m[clip.name] = prod.name
    mf.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    old = M.WORK / (M.slug(clip.parent.name) or "khac") / M.slug(clip.stem)
    newp = M.project_dir(clip, prod)
    if old.exists() and old != newp and not newp.exists():
        newp.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(newp))
    cj = newp / "clip.json"
    if cj.exists():
        c = json.loads(cj.read_text(encoding="utf-8"))
        if (newp / "master.mp4").exists():  # master tạo riêng (chỉnh màu / chuẩn hoá); không thì vẫn là video gốc
            c["master"] = str(newp / "master.mp4")
        c.update(product=prod.name, product_dir=str(prod), out_dir=str(out_root / prod.name),
                 logo=next((str(p) for p in sorted(prod.glob("logo*.*"))), None),
                 info=(prod / "thong_tin_san_pham.md").read_text(encoding="utf-8")
                 if (prod / "thong_tin_san_pham.md").exists() else "")
        cj.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")


def stale(proj: Path, mp4: Path) -> bool:
    """Chưa có video, hoặc script.json sửa sau lần dựng trước -> cần dựng (lại)."""
    return not mp4.exists() or (proj / "script.json").stat().st_mtime > mp4.stat().st_mtime


def source_ok(proj: Path) -> bool:
    """Video nguồn của dự án có ở máy này không (clip.json master / master.mp4). Clone sang máy mới thì
    master.mp4 (không lên git) mất -> phải chuẩn bị lại (~2 s, giữ plan.json + script.json)."""
    c = json.loads((proj / "clip.json").read_text(encoding="utf-8"))
    m = c.get("master")
    return bool(m and render.local_path(m).exists()) or (proj / "master.mp4").exists()


def run(folder: Path, render_now: bool = True):
    folder = folder.resolve()
    out_root = M.OUT / folder.name
    sf = folder / STATE
    st = json.loads(sf.read_text(encoding="utf-8")) if sf.exists() else {"san_pham": {}}
    todo: list[str] = []
    import gpu
    print(gpu.summary())

    prods = step_products(folder, st, todo)
    sf.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
    ready = prods and all((d / "thong_tin_san_pham.md").exists() for d in prods)
    vids = list(M.videos(folder))
    print(f"Lô '{folder.name}': {len(vids)} video, {len(prods)} sản phẩm"
          f"{'' if ready else ' — chờ thông tin sản phẩm, chưa chuẩn bị video'}")

    def product_of(v):
        p = M.find_product(v)
        return None if p and p not in prods and len(prods) == 1 else p  # thư mục cha trùng tên sản phẩm cũ

    # 3. nhiều sản phẩm: video tắt tiếng -> ghép bằng hình. Làm bảng TRƯỚC khi chuẩn bị để Claude ghép song song.
    loose = [v for v in vids if product_of(v) is None] if ready and len(prods) > 1 else []
    if loose:
        boards = match_board(folder, loose, prods)
        msg = (f"Ghép {len(loose)} video với sản phẩm: xem {', '.join(str(b) for b in boards)} "
               f"(chú thích {folder / 'ghep-chu-thich.txt'}), ghi {folder / M.MAP_FILE} "
               f'{{"<tên video>": "<thư mục sản phẩm>"}} rồi chạy lại.')
        print("3) " + msg, flush=True)
        todo.append(msg)

    rows = []
    for v in vids:
        prod = product_of(v)
        if ready and prod is None and len(prods) == 1:
            assign(folder, v, prods[0], out_root)
            prod = prods[0]
        proj = M.project_dir(v, prod)
        tmp = M.WORK / (M.slug(v.parent.name) or "khac") / M.slug(v.stem)
        if prod and not (proj / "clip.json").exists() and (tmp / "clip.json").exists():
            assign(folder, v, prod, out_root)  # Claude ghi ghep-san-pham.json: chuyển dự án đã chuẩn bị
        if ready and (proj / "clip.json").exists() and not source_ok(proj):
            print(f"2) chuẩn bị lại {v.name} (video nguồn trong clip.json không có ở máy này)")
            (proj / "clip.json").unlink()
        if ready and not (proj / "clip.json").exists():
            print(f"2) chuẩn bị {v.name}")
            M.new(v, prod, out_root / prod.name if prod else None, 1.0, False)
        if prod and (proj / "clip.json").exists() and not (proj / "plan.json").exists():
            import variety
            variety.plan(proj)
            print(f"4) đề bài {proj.relative_to(M.ROOT)}")
        sj = proj / "script.json"
        if prod and (proj / "plan.json").exists() and not sj.exists():
            todo.append(f"Viết kịch bản {proj.relative_to(M.ROOT)}/script.json theo plan.json "
                        f"(PY tools/make.py plan in đề bài; SKILL.md + nhanh/kich-ban.md + nhanh/edit.md)")
        mp4 = None
        if sj.exists():
            s = json.loads(sj.read_text(encoding="utf-8"))
            od = render.output_dir(s, proj)
            mp4 = od / f"{proj.name}.mp4"
            if render_now and stale(proj, mp4):
                print(f"5) render {proj.relative_to(M.ROOT)}")
                try:
                    render.render(proj)
                    M.check(proj)
                    todo.append(f"Xem {proj / 'check.jpg'}")
                except (SystemExit, Exception) as e:  # một video lỗi không chặn cả lô
                    todo.append(f"Render lỗi {proj.relative_to(M.ROOT)}: {e}")
            render.export_product(od, s.get("product_dir") or (prod and str(prod)))
        rows.append((v, prod, mp4 if mp4 and mp4.exists() else None))

    # 6. tổng kết
    out_root.mkdir(parents=True, exist_ok=True)
    lines = [f"# Lô {folder.name}", "", "| video gốc | sản phẩm | video ra | dài |", "|---|---|---|---|"]
    for v, prod, mp4 in rows:
        dur = f"{render.probe_duration(mp4):.1f} s" if mp4 else "—"
        rel = mp4.relative_to(out_root).as_posix() if mp4 else "chưa xong"
        lines.append(f"| {v.name} | {prod.name if prod else 'CHƯA GHÉP'} | {rel} | {dur} |")
    (out_root / "tong-ket.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    done = sum(1 for r in rows if r[2])
    print(f"\nXong {done}/{len(rows)} video · thành phẩm: {out_root}")
    if todo:
        print("\nVIỆC CHO CLAUDE (làm xong chạy lại `make.py lo`):")
        for t in todo:
            print("  - " + t)
    return todo


# ---------------------------------------------------------------- dây chuyền: giọng (GPU) ‖ dựng (CPU + nén GPU)
def _voice_ok(proj: Path) -> bool:
    mk = proj / "cache" / "voice.ok"
    return mk.exists() and mk.read_text(encoding="utf-8").strip() == str((proj / "script.json").stat().st_mtime_ns)


def pipeline(folder: Path, wait: float = 1800, render_workers: int = 1):
    """Chạy nền trong lúc Claude viết kịch bản. Kịch bản nào xuất hiện (hoặc sửa) là vào hàng GIỌNG (một engine
    GPU giữ ấm, đọc lần lượt); giọng xong vào hàng DỰNG (lọc CPU + nén GPU) chạy song song với hàng giọng.
    Trạng thái từng video: <thư mục>/day-chuyen.json. Dừng khi mọi video xong, hoặc `wait` giây không có gì mới."""
    import threading
    import time
    import queue
    folder = folder.resolve()
    t_start = time.time()
    todo = run(folder, render_now=False)  # sản phẩm, bảng ghép, chuẩn bị, đề bài (nhanh, tuần tự)
    out_root = M.OUT / folder.name
    status: dict[str, dict] = {}
    lock = threading.Lock()
    vq: "queue.Queue[Path]" = queue.Queue()
    rq: "queue.Queue[Path]" = queue.Queue()
    queued_v, queued_r = set(), set()
    rejected: dict[Path, int] = {}  # kịch bản còn LỖI soát (theo mtime): không lồng giọng cho tới khi sửa
    failed: dict[Path, int] = {}  # lồng giọng / dựng LỖI (theo mtime): không thử lại cho tới khi sửa script.json
    import contextlib
    import io
    import soat_kich_ban

    def say(msg):
        with lock:
            print(f"[{time.time() - t_start:6.0f}s] {msg}", flush=True)

    def mark(proj, **kv):
        with lock:
            status.setdefault(proj.name, {}).update(kv)
            (folder / "day-chuyen.json").write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")

    def voice_worker():
        while True:
            proj = vq.get()
            if proj is None:
                return
            mt = (proj / "script.json").stat().st_mtime_ns
            try:
                t = time.time()
                dur = render.voice(proj)
                (proj / "cache" / "voice.ok").write_text(str(mt), encoding="utf-8")
                say(f"giọng xong {proj.name[:12]} ({dur:.1f}s lời, {time.time() - t:.0f}s)")
                mark(proj, giong="xong")
                with lock:
                    queued_r.add(proj)  # thêm trước khi bỏ khỏi hàng giọng: vòng quét không xếp trùng
                rq.put(proj)
            except (SystemExit, Exception) as e:
                with lock:
                    failed[proj] = mt
                say(f"giọng LỖI {proj.name[:12]}: {e}")
                mark(proj, giong=f"lỗi: {e}")
            finally:
                with lock:
                    queued_v.discard(proj)

    def render_worker():
        while True:
            proj = rq.get()
            if proj is None:
                return
            mt = (proj / "script.json").stat().st_mtime_ns
            try:
                t = time.time()
                s = json.loads((proj / "script.json").read_text(encoding="utf-8"))
                render.render(proj)
                M.check(proj)
                od = render.output_dir(s, proj)
                render.export_product(od, s.get("product_dir") or json.loads(
                    (proj / "clip.json").read_text(encoding="utf-8")).get("product_dir"))
                say(f"DỰNG XONG {proj.name[:12]} ({time.time() - t:.0f}s) -> xem {proj / 'check.jpg'}")
                mark(proj, dung="xong", check=str(proj / "check.jpg"))
            except (SystemExit, Exception) as e:
                with lock:
                    failed[proj] = mt
                say(f"dựng LỖI {proj.name[:12]}: {e}")
                mark(proj, dung=f"lỗi: {e}")
            finally:
                with lock:
                    queued_r.discard(proj)

    threads = [threading.Thread(target=voice_worker, daemon=True)]
    threads += [threading.Thread(target=render_worker, daemon=True) for _ in range(render_workers)]
    for th in threads:
        th.start()
    say(f"dây chuyền chạy: 1 hàng giọng + {render_workers} hàng dựng · chờ kịch bản tối đa {wait:.0f}s không có gì mới")
    last_new = time.time()
    while True:
        projs = []
        for v in M.videos(folder):
            prod = M.find_product(v)
            proj = M.project_dir(v, prod) if prod else None
            if proj and (proj / "plan.json").exists():
                projs.append(proj)
        pending = 0
        for proj in projs:
            sj = proj / "script.json"
            if not sj.exists():
                pending += 1
                continue
            with lock:
                busy = proj in queued_v or proj in queued_r
            if busy:  # đang lồng giọng / đang dựng (mp4 đang ghi dở cũng "mới hơn" script) -> chưa xong
                pending += 1
                continue
            s = json.loads(sj.read_text(encoding="utf-8"))
            mp4 = render.output_dir(s, proj) / f"{proj.name}.mp4"
            if not stale(proj, mp4):
                continue
            with lock:
                if failed.get(proj) == sj.stat().st_mtime_ns:
                    continue  # đã lỗi với đúng bản này: chờ sửa script.json (không tính là đang chờ)
            pending += 1
            if _voice_ok(proj):
                with lock:
                    queued_r.add(proj)
                rq.put(proj)
            else:
                mt = sj.stat().st_mtime_ns
                if rejected.get(proj) == mt:
                    continue  # vẫn bản lỗi cũ: chờ sửa
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    bad = soat_kich_ban.soat(proj)
                if bad:
                    rejected[proj] = mt
                    errs = [x for x in buf.getvalue().splitlines() if x.startswith("LỖI")]
                    say(f"kịch bản {proj.name[:12]} còn LỖI, chưa lồng giọng (sửa script.json là tự chạy lại):\n    "
                        + "\n    ".join(errs))
                    mark(proj, kich_ban="lỗi soát", loi=errs)
                    continue
                rejected.pop(proj, None)
                with lock:
                    queued_v.add(proj)
                say(f"có kịch bản {proj.name[:12]} -> hàng giọng")
                mark(proj, kich_ban="có", giong="chờ")
                vq.put(proj)
            last_new = time.time()
        with lock:
            busy_any = bool(queued_v or queued_r)
        if busy_any:
            last_new = time.time()
        if projs and not pending:
            break
        if time.time() - last_new > wait:
            say(f"dừng: {wait:.0f}s không có kịch bản mới ({pending} video chưa xong)")
            break
        time.sleep(3)
    vq.put(None)
    for _ in range(render_workers):
        rq.put(None)
    for th in threads:
        th.join(timeout=5)
    run(folder, render_now=False)  # chép link/ảnh + tong-ket.md
    if failed:
        say(f"{len(failed)} video LỖI (xem {folder / 'day-chuyen.json'}): {', '.join(p.name[:12] for p in failed)}")
    say(f"HẾT dây chuyền · tổng {time.time() - t_start:.0f}s · thành phẩm {out_root}")
