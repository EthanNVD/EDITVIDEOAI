# Nhánh edit (ý tưởng dựng → script.json)

Đầu vào: đề bài `plan.json`, file cách dựng `approach_file` (đọc mục (c)–(h)), `recipes/*.md` khi cần thông số,
sheet ảnh của clip.

## 1. Chọn cảnh (`shots[].src`)

- Đọc giây trên sheet. Mỗi câu 1–3 cảnh; cảnh khớp lời (nói khoá → cận khoá; nói form → toàn thân).
- Không dùng cảnh mờ, rung, chuyển động lỗi, tay che sản phẩm. Không dùng một đoạn nguồn quá 2 lần.
- Cảnh có mặt người: dùng thoải mái (video thô của shop có mặt người không nói; shop 04/12/2026).

## 2. Hiệu ứng và nhịp

- Lấy bảng (d) của cách dựng làm khung; thủ pháp có dấu ★ là "nhân vật chính", chỉ làm chính 1 lần.
- Giới hạn mỗi video: crash ≤ 2, jumpcut ≤ 2, paparazzi ≤ 1, freeze ≤ 2, marker ≤ 2, price ≤ 1,
  cú va đập toàn khung (crash rung + paparazzi + price) ≤ 3.
- Chuyển cảnh chỉ dùng các loại trong `transitions` của đề bài (`cut` luôn được dùng).
- Sau thông tin quan trọng (thương hiệu, con số, ưu đãi) giữ yên ≥ 1 giây.

## 3. Chữ trên hình (không phụ đề lời đọc)

- `hook_text`: mặc định KHÔNG dùng. Chỉ dùng khi hook là số liệu/ưu đãi thật (≤ 2 dòng, ≤ 14 ký tự/dòng).
- Nhãn `overlay` (badge / marker / price): tối đa 2 cái cả video, chỉ cho ưu đãi hoặc số liệu nổi bật có trong thông tin.
- Câu cuối luôn có `overlay` `cta`: `{"type":"cta","arrow":[190,1420],"delay":0.2}` — chỉ mũi tên, không chữ (giọng đọc nói câu CTA).
  (đổi chữ cho hợp, ≤ 16 ký tự/dòng, không tên nền tảng).
- Vùng an toàn 1080×1920: chữ quan trọng trong y 290–1250, x 120–890. Riêng mũi tên CTA chỉ xuống góc trái dưới.

## 4. Logo hãng

- Tự lấy `logo*.png|webp|jpg` trong thư mục sản phẩm, đặt góc trên trái (x 40, y 40, rộng 190) cả video.
- Muốn đổi: `"logo": {"width": 170, "x": 40, "y": 40, "opacity": 0.9}`. Không có file logo → không chèn
  (ghi vào báo cáo cuối để người dùng bổ sung).

## 5. Thẻ HyperFrames (`hf`) theo đề bài

| Đề bài `hf` | Ghi vào script.json |
|---|---|
| `khong` | không có khoá `hf` |
| `3d-mo-dau` | `{"template":"the-san-pham-3d","start":0.0,"vars":{"image":"@product","headline":"<≤18 ký tự>","sub":"<≤26 ký tự>"}}` |
| `3d-truoc-cta` | như trên, `start` = giây bắt đầu câu CTA − 3.0 |
| `so-lieu-giua` | `{"template":"the-uu-dai","start":<giữa video>,"vars":{"big":"4 MÀU","label":"be · xám · đen · navy","y":560}}` |
| `ca-hai` | cả hai dòng trên |

- Chữ trong thẻ phải là dữ kiện thật. Thẻ 3D che phần trên khung 3 giây: đừng đặt đè lên cảnh quan trọng nhất.
- Thẻ đếm vào giới hạn "tối đa 2 nhãn" ở mục 3.
- Thêm thẻ mới: tạo `hf/templates/<tên>/index.html` (đọc skill `hyperframes` trước), khai báo biến bằng
  `data-composition-variables`, nền trong suốt, rồi thêm lựa chọn vào `the_hyperframes` trong `playbook/thu-vien.json`.

## 6. Màu, sáng, da

- **Chỉnh màu đang TẮT** (shop 04/12/2026, `playbook/thu-vien.json → chinh_mau: false`): render đọc thẳng video gốc.
- Khi shop bật lại (`chinh_mau: true`): `master.mp4` được cân sáng/cân trắng/làm mịn da tự động (`grade.json`).
  Còn tối/ám màu → `make.py new ... --strength 1.3`; da bệt nhựa/mất vân vải → `--strength 0.6`;
  sản phẩm màu be/kem bị nhoè chất vải → thêm `--no-face`.
- `style.grade` chỉ là sắc thái nhẹ của phong cách, không chỉnh nặng thêm.
