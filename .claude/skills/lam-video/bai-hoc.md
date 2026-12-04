# SỔ BÀI HỌC — quy trình tự học

Mỗi lỗi đã gặp + cách xử lý + cách phòng. **Đọc file này ở BƯỚC 0** (trước khi chạy) và **ghi thêm ở BƯỚC 9**
(sau khi chạy, chỉ khi có lỗi). Chạy chuẩn, không lỗi → không ghi gì.

## Cách hệ thống tự học

```
lỗi xảy ra ──► máy TỰ GHI vào work/_nhat-ky-loi.jsonl (tools/nhat_ky.py, không lưu git)
               + agent tự ghi những lỗi máy không thấy (đề bài vô lý, ảnh kiểm tra sai, người dùng phải sửa…)
cuối lần chạy ──► make.py bai-hoc        (gom lỗi mới theo loại)
               ──► đối chiếu sổ này:  có bài rồi → làm theo + tăng "Gặp"
                                      chưa có   → thêm bài mới theo KHUNG
               ──► make.py bai-hoc xong
gặp lại lần 2 ──► NÂNG CẤP: biến bài học thành thứ máy tự chặn (soát / kiem-tra / bốc đề bài / code)
                  hoặc thành luật trong SKILL.md → đổi trạng thái thành ĐÃ TỰ ĐỘNG
```

**Bậc trạng thái** (càng về sau quy trình càng chuẩn):
`CHƯA RÕ NGUYÊN NHÂN` → `CẦN NHỚ` (agent phải tự làm đúng) → `ĐÃ TỰ ĐỘNG` (máy chặn/sửa, agent chỉ cần hiểu).

**Luật ghi bài học**
1. Nguyên nhân phải **đã kiểm bằng số đo/thử lại**. Chưa kiểm → ghi `CHƯA RÕ NGUYÊN NHÂN` + điều đã loại trừ.
   Không sửa code theo phỏng đoán (xem BH-18).
2. Bài học không được đổi CHUẨN SHOP (giọng, độ dài, 2 kiểu edit, không bịa…). Lỗi do chuẩn shop → hỏi người dùng.
3. Người dùng phải sửa/nhắc điều gì → đó cũng là một bài học (ghi lời người dùng, ngày).
4. Một bài = một loại lỗi. Gặp lại → tăng "Gặp", thêm ngày; không tạo bài trùng.
5. Sửa code/luật để phòng lỗi → ghi rõ file đã sửa ở "Cách phòng"; sổ này đi theo repo + zip nên mọi máy cùng học.

**KHUNG (chép khi thêm bài mới, số BH tăng dần):**

```markdown
### BH-NN · <tên lỗi ngắn>
- **Bước:** <sản phẩm | chuẩn bị | đề bài | kịch bản | giọng | dựng | kiểm tra | vận hành> · **Gặp:** 1 lần (DD/MM/YYYY) · **Trạng thái:** <…>
- **Dấu hiệu:** <lỗi in ra nguyên văn / điều thấy được>
- **Nguyên nhân:** <đã kiểm thế nào>
- **Cách xử lý:** <làm gì ngay lúc gặp>
- **Cách phòng:** <đã sửa ở đâu / luật mới / việc nâng cấp còn lại>
```

---

## Sản phẩm

### BH-01 · Link mới nhưng sản phẩm đã có
- **Bước:** sản phẩm · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** `lay_link` trả `da_co` cho một link chia sẻ chưa từng thấy (vd `vt.tiktok.com/ZS95Bm7…` của kính E2231).
- **Nguyên nhân:** cùng mã sản phẩm, khác link rút gọn — đúng thiết kế, không phải lỗi máy.
- **Cách xử lý:** KHÔNG viết lại `thong_tin_san_pham.md`; chỉ thêm dòng `| Link chia sẻ khác | <link> |` vào bảng.
- **Cách phòng:** máy tự ghi link vào `meta.json → link_khac`, lần sau nhận ra không cần mạng.

### BH-02 · Banner khuyến mãi theo thời gian trong ảnh sản phẩm
- **Bước:** sản phẩm · **Gặp:** 2 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** ảnh có "12.12 sale", "khuyến mãi 12 năm"… → đề bài bốc hook/khung ưu đãi.
- **Nguyên nhân:** chương trình có hạn, không phải dữ kiện sản phẩm.
- **Cách xử lý:** trong `thong_tin_san_pham.md` ghi rõ "(… — KHÔNG nói trong video)" hoặc "không dùng".
- **Cách phòng:** `tools/variety.py → facts()` bỏ mọi dòng có "không nói / không dùng".

## Đề bài

### BH-03 · Đề bài bốc cách dựng / khung / giọng văn KHÔNG LỜI
- **Bước:** đề bài · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** `plan.json` có approach 107/108/122 hoặc `khong-loi-*`, trong khi shop luôn lồng giọng.
- **Cách phòng:** `variety.py` loại mọi file chứa `khong-loi`; khung `khong-loi-chu-thich` cần `__never`.

### BH-04 · Khung cần giá / độ bền / trải nghiệm nhưng thông tin không có
- **Bước:** đề bài · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** đề bài đòi "giá dễ chịu", "mặc lâu vẫn bền", "mình đang dùng" → muốn đúng đề thì phải bịa.
- **Cách phòng:** `thu-vien.json` khung/hook có `needs` (`price`, `do_ben`, `trai_nghiem`); `facts()` chỉ bật khi
  thông tin có chữ tương ứng. 05/12/2026 thêm: cách dựng 113 "bằng chứng dùng lâu" và 118 "câu chuyện thật của người
  nói" cần `trai_nghiem` (`variety.py → APPROACH_NEEDS`).

### BH-05 · Dữ kiện "khuyến mãi" giả
- **Bước:** đề bài · **Gặp:** 3 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** `plan.json → facts` có `promo` dù sản phẩm không có ưu đãi. Ba nguồn đã gặp: chữ "mở bán" trong tên
  rao bán; banner ghi "không nói trong video"; chữ "giảm chói" (kính) khớp "giảm".
- **Cách phòng:** `facts()` bỏ khối "Tên đầy đủ", bỏ dòng "không nói/không dùng", chỉ bắt "giảm giá" / "giảm <số>".
  Gặp nguồn mới → thêm vào đây và sửa `facts()`.

### BH-06 · Đề bài kiểu QUẦN ÁO cho sản phẩm không phải quần áo
- **Bước:** đề bài · **Gặp:** 1 lần (04/12/2026, kính râm) · **Trạng thái:** ĐÃ TỰ ĐỘNG (nâng cấp 05/12/2026)
- **Dấu hiệu:** kính/phụ kiện mà đề bài ra "#116 Mặc thử theo chiều cao/size", khung có `xu-ly-vai`, `form`,
  `giai-phap-size`, `dan-chon-size`, CTA "chọn size".
- **Nguyên nhân:** thư viện cách dựng học từ kênh quần áo; `facts()` chưa có dữ kiện "loại sản phẩm".
- **Cách xử lý:** (nếu vẫn gặp) `make.py plan <DA>` bốc lại; CTA viết lại, bỏ "size".
- **Cách phòng (đã làm):** `tools/variety.py → la_quan_ao()` bật dữ kiện `quan_ao` khi TÊN hoặc dòng "Loại sản phẩm"
  có quần/áo/váy/đầm/sơ mi/vest/jean/kaki/polo… (không xét cả bài: phụ kiện hay ghi "phối với áo sơ mi").
  Cần `quan_ao`: cách dựng 106, 110, 115, 116, 119 (`APPROACH_NEEDS`); khung `nhieu-cach-mac`, `dung-nhom-size`,
  `nhu-cau-chuan-thuong-hieu`, `dang-tim-thi-xem`, `nghich-ly-loi-khuyen`, `qua-tang-go-lo` và hook `goi-vong-dang`
  (`thu-vien.json → needs`); CTA có chữ "size" bị loại. Thử 80 lần bốc cho video kính: 0 đề bài kiểu quần áo, 0 CTA
  "size"; quần jean vẫn bốc đủ kiểu như cũ. Sản phẩm loại mới (giày, túi, thắt lưng…) mà gặp khung không hợp →
  thêm bài học mới, cân nhắc dữ kiện loại riêng.

### BH-07 · Độ dài bám theo video gốc
- **Bước:** đề bài · **Gặp:** 1 lần (04/12/2026, video gốc 8 s) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** video gốc ngắn → đề bài/agent định làm video ngắn hoặc bỏ video.
- **Cách phòng:** độ dài theo giọng đọc (cửa sổ 6 s ngẫu nhiên trong 30–49 s); gốc ngắn thì dùng lại cảnh, đổi
  `zoom`/`focus` (lời shop 04/12/2026).

### BH-08 · Máy dò sai kênh khi người mặc không lộ mặt
- **Bước:** chuẩn bị · **Gặp:** — (đã biết trước) · **Trạng thái:** CẦN NHỚ
- **Dấu hiệu:** `kenh: macarthur` nhưng sheet thấy người mặc quay từ cổ xuống / chỉ quay chân.
- **Cách xử lý:** xem sheet rồi `make.py kenh <DA> nguoi` (hoặc `khong-nguoi`) — lệnh tự bốc lại đề bài.

## Kịch bản

### BH-09 · Gọi "các anh"
- **Bước:** kịch bản · **Gặp:** 2 lần (04/12/2026, video 08 + 09 lô LIVESTREAM) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Dấu hiệu:** kiểu MAC ARTHUR viết "các anh". Shop: luôn xưng "mình", gọi "anh em".
- **Cách phòng:** `soat_kich_ban.py` báo LỖI "các anh"; file giọng văn đã sửa.

### BH-10 · Từ cấm nằm trong `nguyen_lieu`
- **Bước:** kịch bản · **Gặp:** 1 lần (04/12/2026: "cảnh đẹp nhất") · **Trạng thái:** ĐÃ TỰ ĐỘNG (soát bắt)
- **Cách xử lý:** soát quét cả `nguyen_lieu` → mô tả cảnh bằng lời trung tính ("lên dáng gọn"), không so sánh tuyệt đối.

### BH-11 · Hai điểm cắt quá gần
- **Bước:** kịch bản · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG (soát cảnh báo)
- **Dấu hiệu:** `visual #N ('…') cách cảnh trước 0.95s < 1.2s — bỏ`.
- **Cách xử lý:** chọn cụm `at` cách cụm trước ≥ 6 âm tiết, hoặc đổi câu để cụm đó nằm xa hơn.

### BH-12 · Kịch bản ngắn hơn đề bài vẫn đem lồng giọng
- **Bước:** kịch bản · **Gặp:** 1 lần (04/12/2026, video 09: ước 33,6 s, đề bài 42–49 s) · **Trạng thái:** CẦN NHỚ
- **Cách xử lý:** cảnh báo "ngắn hơn đề bài" KHÔNG được bỏ qua: thêm ý THẬT (chất liệu, tình huống dùng, phối đồ)
  đến khi "Ước độ dài" nằm trong `target_seconds`.
- **Cách phòng (việc nâng cấp):** gặp lần 2 → đổi cảnh báo này thành LỖI khi ngắn hơn đề bài > 10 %.

### BH-13 · Tính từ về độ bền / độ chắc không có dữ kiện
- **Bước:** kịch bản · **Gặp:** 1 lần (04/12/2026, nháp "gọng nhựa nhám rất chắc tay") · **Trạng thái:** CẦN NHỚ
- **Cách xử lý:** "chắc", "bền", "không gãy", "dùng lâu" chỉ được nói khi thông tin có (`facts` có `do_ben`). Thay bằng
  điều THẤY được ("cầm lên là thấy gọng nhựa nhám màu đen").

## Giọng

### BH-14 · Engine CloneVoice sập (WinError 10054) → máy phải đọc từng câu
- **Bước:** giọng · **Gặp:** 1 lần (04/12/2026, video kính E2231) · **Trạng thái:** CHƯA RÕ NGUYÊN NHÂN
- **Dấu hiệu:** `CloneVoice lỗi ([WinError 10054] …), khởi động lại engine` ×3 rồi
  `! đọc liền lỗi … — đọc từng câu` → video vẫn ra nhưng giọng ghép từng câu (sai chuẩn shop, nghe cụt).
- **Nguyên nhân:** chưa rõ. ĐÃ LOẠI TRỪ: câu quá dài (câu đó 73 đơn vị, các bài trước đọc tốt câu 81). Xảy ra ngay
  sau một lần dựng bị ngắt giữa chừng (BH-17). Engine log không ghi lỗi.
- **Cách xử lý:** xoá file giọng đọc từng câu (giữ cụm đã đọc xong):
  `work/<DA>/cache/voice/*.wav` KHÔNG bắt đầu bằng `cum_` → chạy lại `make.py render <DA>`. Lần chạy lại đọc liền tốt.
- **Cách phòng:** máy giờ tự ghi vào nhật ký mỗi lần engine sập / phải đọc từng câu. Gặp lần 2 → đo: VRAM trống,
  app khác đang dùng GPU, đúng cụm nào sập, thử đọc riêng cụm đó.

### BH-15 · Nhận dạng lời thiếu bộ nhớ → chia câu theo ước lượng
- **Bước:** giọng · **Gặp:** 1 lần (04/12/2026, video 09 lô LIVESTREAM: `mkl_malloc` hết bộ nhớ) · **Trạng thái:** CẦN NHỚ
- **Dấu hiệu:** `! giọng: không nhận dạng được lời để kiểm tra (…)` rồi `chia theo ước lượng` → cắt cảnh có thể lệch lời,
  không biết có sót chữ.
- **Cách xử lý:** đóng app nặng (trình duyệt nhiều tab, game), xoá các `cum_*` của video đó, chạy lại render; không chạy
  lại được thì báo người dùng nghe kiểm tra video đó.

### BH-16 · Đổi giọng mặc định nhưng đề bài còn tốc độ giọng cũ
- **Bước:** giọng · **Gặp:** 1 lần (04/12/2026: đề bài còn speed 1.34 của Giọng Shop) · **Trạng thái:** ĐÃ TỰ ĐỘNG
- **Cách phòng:** giọng mặc định đặt MỘT chỗ `playbook/thu-vien.json → giong_mac_dinh`; đề bài, soát đọc từ đó.

## Vận hành (agent)

### BH-17 · Lệnh dựng chạy nền bị ngắt khi phiên kết thúc
- **Bước:** vận hành · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** CẦN NHỚ
- **Dấu hiệu:** thông báo "didn't finish before the previous session ended", log trống, không có mp4 mới.
- **Cách xử lý:** kiểm tra mp4 có thật trong `dau-ra/` trước khi báo xong; chưa có → chạy lại `make.py render <DA>`
  (giọng đã đọc giữ trong cache).

### BH-18 · Sửa theo phỏng đoán nguyên nhân
- **Bước:** vận hành · **Gặp:** 1 lần (04/12/2026: đoán "câu dài làm engine sập", thêm luật soát, đo lại thì sai) · **Trạng thái:** CẦN NHỚ
- **Cách xử lý:** đo trước (đếm đơn vị, so với lần chạy tốt, thử lại) rồi mới sửa code/luật. Đã sửa theo đoán sai → gỡ ra.

### BH-19 · Video lẻ nằm trong thư mục lẫn nhiều thứ
- **Bước:** vận hành · **Gặp:** 1 lần (04/12/2026: thư mục có .srt, ảnh, file nén, video khác) · **Trạng thái:** CẦN NHỚ
- **Cách xử lý:** KHÔNG chạy `make.py lo` cả thư mục. Video lẻ: lấy sản phẩm bằng link → `make.py new "<video>"
  --product "SanPham/<sp>"` → `plan` → viết kịch bản → `soat` → `render` → `check` (mục "MỘT VIDEO LẺ" trong SKILL.md).

### BH-20 · File log tự tạo trong `work/` lọt vào git
- **Bước:** vận hành · **Gặp:** 1 lần (04/12/2026: `render.log`) · **Trạng thái:** CẦN NHỚ
- **Cách xử lý:** ghi log tạm ra thư mục tạm (scratchpad), không ghi vào `work/`; trước khi commit xem `git status`.

### BH-21 · Sửa file bằng heredoc / sed làm hỏng dấu `\`
- **Bước:** vận hành · **Gặp:** 3 lần (04/12/2026: `\n` thành xuống dòng thật; `\d` mất dấu `\`; đường dẫn
  `lam-video\bai-hoc.md` trong chuỗi Python thành ký tự lùi `\b`) · **Trạng thái:** CẦN NHỚ (đã gặp lại → luật cứng)
- **Nguyên nhân:** shell và chuỗi Python thường đều hiểu `\` là ký tự thoát.
- **Cách xử lý:** sửa file bằng công cụ sửa file (Edit), không qua shell. Buộc dùng script thì chuỗi phải là raw
  (`r"..."`). Sau khi sửa: `.venv\Scripts\python.exe -m py_compile tools\<file>.py`, thử lệnh liên quan, và quét ký tự
  điều khiển lạ trong file vừa sửa.

### BH-22 · Lỗi in tiếng Việt (UnicodeEncodeError)
- **Bước:** vận hành · **Gặp:** 1 lần (04/12/2026) · **Trạng thái:** ĐÃ TỰ ĐỘNG cho `make.py`
- **Cách xử lý:** script Python tự viết thì đặt biến môi trường `PYTHONIOENCODING=utf-8` trước khi chạy.
