---
name: lam-video-tron-goi
description: Làm video bán hàng 9:16 trọn gói bằng dự án EDITVIDEOAI đặt ở {{GOC}} — từ thư mục video thô (tắt tiếng) + file link sản phẩm → nghiên cứu sản phẩm → ghép video với sản phẩm → kịch bản → lồng giọng Minh Quân → dựng → video cuối + caption trong dau-ra. Dùng khi người dùng đưa một thư mục video hoặc link sản phẩm và nói "làm video", "edit", "dựng", "chạy hết", "làm lô này", "/lam-video-tron-goi", kể cả khi đang mở ở thư mục khác.
---

# Làm video trọn gói (EDITVIDEOAI ở `{{GOC}}`)

Dự án cài ở **`{{GOC}}`** (gọi là GỐC). Mọi lệnh chạy với thư mục làm việc = GỐC, Python = `GỐC\.venv\Scripts\python.exe`.
Trả lời người dùng bằng tiếng Việt, ngắn.

## 0. Nhận đầu vào

- Người dùng đưa **thư mục** (video `.mp4/.mov` + file `.txt` chứa link) → đó là `<LÔ>` (đường dẫn tuyệt đối). Sang 1.
- Chỉ đưa **link sản phẩm** (không video) → chỉ làm nghiên cứu sản phẩm theo
  `{{GOC}}\.claude\skills\lay-thong-tin-san-pham\SKILL.md` (thư mục ra `{{GOC}}\SanPham`), báo lại rồi dừng.
- Không có đầu vào → hỏi người dùng đường dẫn thư mục video.

## 1. Đọc luật (bắt buộc, mỗi lần chạy)

1. `{{GOC}}\HUONG-DAN-AGENT.md` — tổng quan, chuẩn shop, tiêu chí hoàn thành.
2. `{{GOC}}\.claude\skills\lam-video\SKILL.md` — **quy trình chạy từng bước (BƯỚC 0–9)**. Làm ĐÚNG theo file này;
   nó là nguồn chuẩn duy nhất, skill này chỉ là cửa vào.
3. `{{GOC}}\.claude\skills\lam-video\bai-hoc.md` — **sổ bài học**: lỗi đã gặp + cách xử lý. Tránh lặp lại.

## 2. Chạy (tóm tắt — chi tiết ở lam-video/SKILL.md)

```powershell
cd "{{GOC}}"
.venv\Scripts\python.exe tools\make.py kiem-tra                 # phải in SẴN SÀNG
.venv\Scripts\python.exe tools\make.py lo "<LÔ>"                 # lặp: làm "VIỆC CHO CLAUDE" rồi chạy lại
.venv\Scripts\python.exe tools\make.py lo "<LÔ>" --day-chuyen    # CHẠY NỀN một lần
# với từng video: viết work\<sp>\<clip>\script.json  ->  soát đến hết LỖI
.venv\Scripts\python.exe tools\make.py soat "work\<sp>\<clip>"
```

Việc của agent: viết `SanPham\<sp>\thong_tin_san_pham.md` (không bịa) → ghép video ↔ sản phẩm (`<LÔ>\ghep-san-pham.json`)
→ viết `script.json` theo `plan.json` → soát → xem `check.jpg` → báo cáo. Không sửa `tools/`, `styles/`, `playbook/`
trừ khi người dùng bảo.

## 3. Luật không được quên

- Không bịa: chỉ nói điều có trong `thong_tin_san_pham.md` hoặc thấy rõ trên ảnh lưới.
- Luôn lồng giọng Minh Quân `{"engine":"clonevoice","voice":"Minh Quân","speed":1.0,"steps":32}`; độ dài theo
  `plan.json → target_seconds` (30–49 s), video gốc ngắn thì dùng lại cảnh.
- Không người mặc → kiểu MAC ARTHUR (`voice-quy-ong`); có người mặc → kiểu review (`voice-nang-dong`). Chỉ cách edit
  cố định; giọng văn linh hoạt, xưng "mình", gọi "anh em".
- Câu cuối "giỏ hàng góc trái"; không tên nền tảng; số viết bằng chữ; tiếng Anh giữ chính tả gốc.

## 4. Chỉ báo xong khi đạt

- `{{GOC}}\dau-ra\<tên lô>\tong-ket.md` có và liệt kê mọi video.
- Mỗi video ghép được sản phẩm có `.mp4` (30–49,5 s) + `.txt` caption trong `{{GOC}}\dau-ra\<tên lô>\<sp>\`.
- Mọi `script.json` của lô soát `SẠCH`/`KHÔNG CÒN LỖI`; đã xem `check.jpg` từng video (lô > 10: ≥ 1/5 + video có cảnh báo).
- Báo cáo: bảng video gốc → file ra (link) → độ dài; video lỗi/chưa ghép + lý do; sản phẩm thiếu logo/thông tin.

## 5. Tự học (chỉ khi có lỗi)

Máy tự ghi lỗi vào nhật ký. Cuối lần chạy: `.venv\Scripts\python.exe tools\make.py bai-hoc` → có lỗi mới thì ghi
bài học vào `{{GOC}}\.claude\skills\lam-video\bai-hoc.md` theo khung trong file đó (lam-video/SKILL.md BƯỚC 9), rồi
`make.py bai-hoc xong`. Chạy chuẩn không lỗi → bỏ qua.
