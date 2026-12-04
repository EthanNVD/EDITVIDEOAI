# Nhánh hàng loạt (3 → 100+ video) — DÂY CHUYỀN

Video thô **tắt tiếng**, **không chỉnh màu** (shop 04/12/2026) → chuẩn bị chỉ còn ảnh lưới + chỗ cắt gốc (~2 s/video).
Việc nặng còn lại: Claude viết kịch bản (~2 phút/video), lồng giọng GPU (~4,4 s máy / 1 s tiếng ở 16 bước —
nút cổ chai, MỘT engine vì card 4 GB chạy 2 engine là sập), dựng + nén (~40 s, lọc CPU + nén GPU).
Nguyên tắc: **việc khác tài nguyên thì chạy chồng nhau; cùng tài nguyên thì xếp hàng.**

```
Claude:  [ghép cả lô] [viết nhóm 1 (3 video)] [viết nhóm 2] [viết nhóm 3] … [soát check.jpg]
GPU giọng:                         [v1][v2][v3]          [v4][v5][v6] …         (một engine giữ ấm)
Dựng:                                 [v1] [v2] [v3]        [v4] …              (ngay sau giọng)
```

## Bước 1 — Mở dây chuyền (chạy NỀN, run_in_background)

`PY tools/make.py lo "<thư mục>" --day-chuyen [--cho 1800]` — làm một lượt nhanh: lấy sản phẩm, bảng ghép,
chuẩn bị, đề bài (tuần tự để chống lặp), rồi **đứng chờ**: kịch bản nào xuất hiện/sửa là tự vào hàng giọng → hàng
dựng → `check.jpg` + chép link/ảnh sản phẩm. Kịch bản còn LỖI soát thì máy in lỗi, không lồng giọng, chờ sửa. Trạng thái: `<thư mục>/day-chuyen.json`. Dừng khi xong hết, hoặc
`--cho` giây không có gì mới. Thiếu thông tin sản phẩm / chưa ghép → lệnh in VIỆC CHO CLAUDE và chưa chuẩn bị:
làm xong rồi mở lại.

## Bước 2 — Ghép cả lô một lần (lô nhiều sản phẩm)

Xem `<thư mục>/ghep-N.jpg` (hàng trên P1..Pn = ảnh sản phẩm, mỗi hàng Vk = 5 khung một video) +
`ghep-chu-thich.txt`, ghi `ghep-san-pham.json` cho mọi video MỘT lần. Lô 1 sản phẩm: tự ghép, bỏ bước này.

## Bước 3 — Viết kịch bản theo nhóm 3 (subagent song song)

Mỗi nhóm 3 video = 3 subagent (Agent, general-purpose) chạy CÙNG LÚC; nhóm xong là ghi `script.json` ngay —
dây chuyền tự lồng giọng nhóm đó trong lúc nhóm sau đang viết. Không đợi cả lô.
Brief cho mỗi subagent: chép mẫu ở `.claude/skills/lam-video/brief-subagent.md`. Tóm tắt:
- dự án `work/<sản phẩm>/<clip>`; đọc `plan.json` (đề bài), `clip.json` (`info` = thông tin sản phẩm thật,
  `doan_lien` = các đoạn liền mạch của video gốc), xem `sheet*.jpg`;
- luật: SKILL.md mục "Luật bất di bất dịch" + `nhanh/kich-ban.md` + `nhanh/edit.md` + `playbook/script-format.md`;
- **viết theo nguyên liệu**: TRƯỚC khi viết lời, ghi `"nguyen_lieu"` trong script.json = danh sách
  `{"tu": giây, "den": giây, "thay": "cận cạp quần, tay chỉ cúc"}` đọc từ sheet. Mỗi ý trong lời phải có
  (1) dữ kiện trong `info` hoặc thấy rõ trong nguyên liệu, và (2) một cảnh `visual` lấy từ đoạn nguyên liệu khớp ý đó.
  Không nói điều không thấy/không có trong thông tin. Mỗi cảnh nằm trọn trong một `doan_lien`;
- độ dài lời theo đề bài (~5,4 âm tiết/giây kể cả nghỉ), tiếng Anh viết đúng chính tả gốc;
- chạy `PY tools/make.py soat <dự án>` đến khi hết LỖI (độ dài, số, cảnh, CTA, từ cấm); KHÔNG render;
- trả về 2 dòng: hook + độ dài ước tính + cảnh báo.
Claude chính duyệt nhanh từng script (sự thật, từ cấm, cảnh khớp ý) trước khi nhóm sau bắt đầu.

## Bước 4 — Soát

Khi dây chuyền in `DỰNG XONG … -> xem check.jpg`: xem ảnh. Lỗi → sửa `script.json` (dây chuyền thấy file mới hơn
video sẽ tự lồng lại câu đổi + dựng lại). ≤ 10 video xem hết; nhiều hơn xem 1/5 + mọi video có cảnh báo
(`! … vắt qua chỗ cắt gốc`, cảnh trống). `PY tools/variety.py stats` để chắc không nguyên liệu nào dùng quá dày.

## Bước 5 — Báo cáo

`dau-ra/<lô>/tong-ket.md` (video → file ra, độ dài) + lỗi + sản phẩm thiếu logo/thông tin.

## Tăng tốc thêm
- Số bước giọng (`voice.steps`): **shop chọn giữ 16** (04/12/2026) — không tự hạ. 12 nhanh hơn ~27 %, whisper
  nghe lại gần như bằng 16; 8 nhanh gấp đôi nhưng sai chữ nhiều hơn. Chỉ đổi khi shop tự yêu cầu.
- Máy NVIDIA (CUDA): engine giọng `cuda` tự chọn (tools/gpu.py), nhanh hơn Vulkan nhiều → hàng dựng có thể thành
  nút cổ chai: `lo.pipeline(..., render_workers=2)`.
- Chỉnh màu bật lại (`thu-vien.json → chinh_mau: true`) làm chuẩn bị chậm ~2 phút/video, chạy trước khi viết.
