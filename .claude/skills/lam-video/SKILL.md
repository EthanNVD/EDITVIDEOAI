---
name: lam-video
description: QUY TRÌNH CHẠY TỪ ĐẦU ĐẾN CUỐI của EDITVIDEOAI — từ thư mục video thô (tắt tiếng) + file link sản phẩm ra video bán hàng 9:16 hoàn chỉnh (lồng giọng Minh Quân, dựng, logo, CTA, caption). Viết từng bước cụ thể để model nào cũng làm đúng. Dùng khi người dùng gõ /lam-video, đưa thư mục video và nói "làm video", "edit", "dựng", "chạy hết", "làm lô này", hoặc hỏi cách chạy dự án. Đây là cửa vào chính; skill edit-video-ban-hang là thư viện luật chi tiết.
---

# /lam-video — làm video bán hàng từ A đến Z

Bạn là người vận hành dây chuyền. Máy (các lệnh Python) lo phần nặng: lấy sản phẩm, chuẩn bị video, bốc đề bài,
lồng giọng, dựng, nén. **Việc của bạn chỉ có 4 thứ**: viết thông tin sản phẩm, ghép video với sản phẩm, VIẾT KỊCH
BẢN (`script.json`), và soát ảnh kiểm tra. Làm đúng thứ tự các bước dưới đây.

## LUẬT CHO NGƯỜI CHẠY (đọc kỹ, áp dụng suốt quy trình)

1. Mọi lệnh chạy từ **thư mục gốc dự án**. `PY` = `.venv\Scripts\python.exe`. Không dùng `python` hệ thống.
2. **Làm đúng thứ tự.** Mỗi bước có dòng "✅ Xong khi". Chưa đạt thì không sang bước sau.
3. **Không sửa** `tools/*.py`, `styles/`, `playbook/`, `hf/` — trừ khi người dùng yêu cầu. Chỉ viết vào:
   `SanPham/<sp>/thong_tin_san_pham.md`, `<thư mục video>/ghep-san-pham.json`, `work/<sp>/<clip>/script.json`,
   và sổ bài học `bai-hoc.md` (BƯỚC 9).
4. **Không tự nghĩ lệnh khác** ngoài các lệnh trong file này. Không xoá thư mục `work/`, `dau-ra/`, `runtime/`.
5. **Không bịa.** Mỗi chi tiết nói trong video phải có trong `thong_tin_san_pham.md` hoặc THẤY RÕ trên ảnh lưới.
   Không có giá → không nói giá. Không có số đã bán → không nói. Mục "Chưa lấy được" = KHÔNG có.
6. **Không hỏi người dùng** chuyện sáng tạo (hook, câu chữ, cảnh). Chỉ hỏi khi: không biết video thuộc sản phẩm nào
   sau khi đã so ảnh; link sản phẩm lỗi captcha; lỗi cài đặt mà `kiem-tra` không chỉ cách sửa.
7. Cùng một lỗi lặp lại **2 lần** sau khi đã sửa theo hướng dẫn → dừng, báo người dùng nguyên văn lỗi.
8. Lệnh chạy lâu (dây chuyền) → chạy NỀN (`run_in_background: true`), không chờ đứng.
9. Trả lời người dùng bằng tiếng Việt, ngắn. Không dán nguyên kịch bản dài vào chat.
10. **Tự học:** đọc `bai-hoc.md` trước khi chạy (BƯỚC 0); có lỗi thì ghi bài học sau khi chạy (BƯỚC 9). Chạy
   chuẩn không lỗi thì bỏ qua BƯỚC 9.

## CHUẨN CỐ ĐỊNH CỦA SHOP (không đổi nếu shop không yêu cầu)

| Mục | Giá trị |
|---|---|
| Giọng | `"voice": {"engine": "clonevoice", "voice": "Minh Quân", "speed": 1.0, "steps": 32}` — giọng chính của shop từ 04/12/2026 (`assets/voices/minh-quan`, giọng Hà Nội, tốc độ gốc). 32 bước, ĐỌC LIỀN theo cụm ~14 s rồi bộ dựng tự chia câu theo chỗ ngắt hơi để cắt cảnh khớp lời (nhận dạng lời kiểm tra sót chữ, tự đọc lại). |
| Giọng tùy chọn | `Giọng Shop` (speed 1.34, nhanh), `Adam` (1.0). **Chỉ dùng khi shop bảo thử**. |
| Tốc độ lời | Minh Quân đọc ~4,85 đơn vị/giây (soát tự tính theo `rate` trong voice.json). **Ngân sách: số âm tiết ≈ số giây × 4,3** (đã trừ chỗ nghỉ) — kịch bản ngắn hơn giọng cũ ~25 %. |
| Độ dài video | Theo `target_seconds` trong `plan.json` — máy bốc ngẫu nhiên một khoảng 6 s trong 30–49 s, tính theo GIỌNG ĐỌC, không theo độ dài video gốc (gốc ngắn thì dùng lại cảnh, đổi zoom/điểm giữ). Không bao giờ quá 49,5 s (máy chặn). |
| Luôn lồng giọng | Không làm video không lời (cách dựng/khung/giọng văn "không lời" đã bị loại khỏi bộ bốc đề bài). |
| Video thô | Tắt tiếng (không có lời gốc). Có mặt người: dùng thoải mái. Không chỉnh màu (đang tắt). |
| **2 kiểu dựng (2 kênh)** | Video **KHÔNG có người mặc** (bày phẳng, tay cầm/sờ vải, mở hộp, xoè màu) → **kiểu MAC ARTHUR** (`kenh: macarthur`, style `voice-quy-ong`). Video **CÓ người mặc / người đứng** → **kiểu review** (`kenh: review`, style `voice-nang-dong`). Máy tự dò lúc chuẩn bị, ghi vào `clip.json` + `plan.json`; xem bảng ở 5.1b. |
| Chữ trên hình | Rất ít: logo hãng (tự lấy), hook 1–2 dòng nếu cần, tối đa 2 nhãn số liệu thật, mũi tên CTA cuối. Không phụ đề lời đọc. Không SFX. |
| CTA | Câu cuối nói "giỏ hàng góc trái"; trên hình chỉ có mũi tên. **Không nhắc tên nền tảng** (TikTok, Shopee, Facebook…). |
| Tiếng Anh | Tên/từ tiếng Anh viết **đúng chính tả gốc** ("Slim Fit", "T-MAX Luxury"), không phiên âm. |
| Số | Trong lời đọc (`speak`) viết **bằng chữ**: 81 → "tám mốt", 4.8 → "bốn phẩy tám", 28–36 → "hai tám đến ba sáu". |
| Từ cấm | `playbook/tu-cam.json` (rẻ nhất, số 1, cam kết, tên nền tảng, chê ngoại hình…). Máy tự chặn. |
| Phần cứng | Tự chọn (`tools/gpu.py`): nén GPU (AMD `h264_amf` / NVIDIA `h264_nvenc`), lỗi thì tự về CPU. Giọng chạy GPU, MỘT hàng. |

---

## BƯỚC 0 — Đọc sổ bài học (mỗi lần chạy, ~1 phút)

Đọc `.claude/skills/lam-video/bai-hoc.md` (cùng thư mục skill này). Nhớ kỹ các bài trạng thái **CẦN NHỚ** và
**CHƯA RÕ NGUYÊN NHÂN** — máy KHÔNG tự chặn các lỗi đó, bạn phải tự tránh. Bài **ĐÃ TỰ ĐỘNG** chỉ cần biết qua.
Gặp lỗi giữa chừng → tìm trong sổ trước (theo "Dấu hiệu"), có bài thì làm đúng "Cách xử lý".

✅ Xong khi: đã đọc sổ bài học.

## BƯỚC 1 — Kiểm tra máy

```powershell
.venv\Scripts\python.exe tools\make.py kiem-tra
```

- Dòng cuối `SẴN SÀNG` → sang bước 2.
- Có dòng `THIẾU` → chạy đúng lệnh ghi sau `→`, rồi chạy lại `kiem-tra`.
- Không có `.venv` (lệnh báo không tìm thấy) → máy chưa cài: bảo người dùng chạy `cai-dat.ps1` (xem `README.md`).

✅ Xong khi: `kiem-tra` in `SẴN SÀNG`.

## BƯỚC 2 — Nhận đầu vào

Người dùng đưa **một thư mục** chứa: các video thô (`.mp4/.mov`) + **một file link sản phẩm** (`.txt`, mỗi dòng một
link, vd `linksanpham.txt`). Kiểm tra bằng cách liệt kê thư mục.

- Không có file link nhưng `SanPham/` đã có đúng sản phẩm → được, đi tiếp.
- Không có file link và không rõ sản phẩm → hỏi người dùng link sản phẩm (luật 6).
- Người dùng chỉ gửi link (không có video) → chỉ chạy skill `lay-thong-tin-san-pham`, xong báo lại.

✅ Xong khi: biết đường dẫn thư mục lô (gọi là `<LÔ>`), trong đó có ≥ 1 video.

## BƯỚC 3 — Chạy lô lần đầu (máy tự làm phần nhanh)

```powershell
.venv\Scripts\python.exe tools\make.py lo "<LÔ>"
```

Lệnh tự: lấy tên + ảnh sản phẩm từ link → (nếu đủ thông tin) chuẩn bị từng video (~2 s/video) → bốc đề bài.
**Sản phẩm đã từng làm (có trong `SanPham/DANH-SACH.md`) thì máy dùng lại thư mục cũ — không lấy lại, không viết lại
thông tin**, kể cả khi link rút gọn khác. Cuối
lệnh in **`VIỆC CHO CLAUDE`**. Đọc danh sách đó và làm theo bảng:

| Việc in ra | Làm gì |
|---|---|
| Viết `thong_tin_san_pham.md` cho `SanPham/<sp>` | → BƯỚC 4 |
| `Ghép N video với sản phẩm: xem …ghep-1.jpg` | → BƯỚC 4b |
| Link lỗi / captcha / `link_video` | → skill `lay-thong-tin-san-pham` mục "Khi script không lấy được" |
| `Viết kịch bản work/…/script.json` | → BƯỚC 5 (đây là trạng thái mong muốn) |

Sau khi làm xong BƯỚC 4/4b → **chạy lại đúng lệnh trên**. Lặp đến khi `VIỆC CHO CLAUDE` chỉ còn các dòng
"Viết kịch bản…".

✅ Xong khi: mọi dòng việc còn lại là "Viết kịch bản …" (mỗi video một dự án `work/<sp>/<clip>/` có `plan.json`).

### BƯỚC 4 — Thông tin sản phẩm (mỗi thư mục `SanPham/<sp>` mới)

1. Đọc `SanPham/<sp>/meta.json` và **xem ảnh** `SanPham/<sp>/anh_san_pham.jpg` (dùng Read để nhìn ảnh).
2. Viết `SanPham/<sp>/thong_tin_san_pham.md` theo **đúng khung** trong `.claude/skills/lay-thong-tin-san-pham/SKILL.md`
   (Bước 2 của skill đó). Chỉ ghi điều thấy trong tên sản phẩm / chữ trên ảnh. Không chắc → ghi vào "Chưa lấy được".
3. Logo: ảnh có logo hãng rõ → cắt ra `SanPham/<sp>/logo.png`. Không có → bỏ qua (ghi vào báo cáo cuối).

✅ Xong khi: mỗi sản phẩm có `thong_tin_san_pham.md`.

### BƯỚC 4b — Ghép video ↔ sản phẩm (chỉ khi lô có ≥ 2 sản phẩm)

1. Xem `<LÔ>/ghep-1.jpg` (và `ghep-2.jpg`… nếu có) + đọc `<LÔ>/ghep-chu-thich.txt`.
   Hàng trên cùng P1, P2… = ảnh từng sản phẩm. Mỗi hàng V1, V2… = 5 khung của một video.
2. So màu, kiểu dáng, chi tiết (cổ áo, cạp quần, hoạ tiết) của từng hàng V với các ảnh P.
3. Ghi **một lần cho cả lô** file `<LÔ>/ghep-san-pham.json` (tên file video → tên thư mục sản phẩm):

```json
{
  "2aOboRGvG3qG63om5xmi23o9HwpA0wvtF4zT8zVQ.mp4": "03_Ao_So_Mi_Hop_Gentleman_Silk_Dai",
  "2aOboRGvGebG4wY084uxGWTl8wbg5mUKn1hudGfg.mp4": "02_Quan_Au_Nam_Cheo_Day_81_T"
}
```

Video không giống sản phẩm nào → không ghi video đó, báo người dùng ở cuối.

✅ Xong khi: mọi video giống được một sản phẩm đều có trong `ghep-san-pham.json`.

---

## BƯỚC 5 — Mở dây chuyền + viết kịch bản

### 5.0 Mở dây chuyền (chạy NỀN, một lần)

```powershell
.venv\Scripts\python.exe tools\make.py lo "<LÔ>" --day-chuyen
```

Chạy với `run_in_background: true`. Từ giờ, **mỗi khi bạn ghi xong một `script.json` sạch lỗi**, máy tự: soát →
lồng giọng (GPU, ~2 phút/video) → dựng (~25 s) → xuất `check.jpg`. Bạn cứ viết video tiếp theo, không chờ.
Trạng thái từng video: `<LÔ>/day-chuyen.json`. Kịch bản còn LỖI → máy in lỗi và chờ bạn sửa (không tốn GPU).

### 5.1–5.9 Viết MỘT kịch bản (lặp cho từng video)

Làm cho video đầu tiên trong danh sách "Viết kịch bản…". Dự án = `work/<sp>/<clip>/` (gọi là `<DA>`).

**5.1 Đọc đề bài** — `<DA>/plan.json`. Các trường quan trọng:

| Trường | Nghĩa | Dùng thế nào |
|---|---|---|
| `target_seconds` | [ngắn nhất, dài nhất] giây | Độ dài lời phải rơi vào khoảng này |
| `style` | phong cách dựng (`voice-nang-dong`, `voice-quy-ong`) | chép y vào `"style"` |
| `hook`, `hook_name`, `hook_example` | kiểu mở đầu | câu đầu viết theo kiểu này |
| `frame_lines` | danh sách id câu theo thứ tự | dùng làm khung câu (`lines[].id`) |
| `frame_name` | mô tả đường đi nội dung | đọc để hiểu mỗi câu nói gì |
| `retention`, `retention_name` | mẹo giữ chân | dùng đúng 1 lần |
| `transitions` | chuyển cảnh được dùng | `cut` luôn được; `dissolve` chỉ khi có trong đây |
| `hf` | thẻ hiệu ứng | `khong` → không ghi `hf`; khác → xem `edit-video-ban-hang/nhanh/edit.md` mục 5 |
| `cta` | câu CTA mẫu | viết lại bằng lời mới, giữ ý "giỏ hàng góc trái" |
| `approach_file` | cách dựng mẫu | đọc mục "Độ dài" và "(h) Dấu hiệu riêng" |
| `script_style_file` | giọng văn | đọc file đó, viết theo giọng văn đó |

Đề bài vô lý với video (vd đòi cận khoá mà video không có) → `PY tools\make.py plan "<DA>"` để bốc lại (tối đa 3 lần).

**5.1b Kiểm KÊNH (kiểu dựng)** — `plan.json → kenh`. Máy dò bằng mặt người: người mặc mà quay từ cổ xuống / chỉ
quay chân thì máy KHÔNG thấy → nhìn `sheet.jpg` rồi tự quyết:

| Trên sheet thấy | Kênh đúng | Sai thì chạy |
|---|---|---|
| Chỉ có sản phẩm: bày phẳng, treo móc, tay cầm/sờ/lật vải, mở hộp, xoè màu | `macarthur` | `PY tools\make.py kenh "<DA>" khong-nguoi` |
| Có người mặc sản phẩm / người đứng (dù không lộ mặt) ở phần lớn video | `review` | `PY tools\make.py kenh "<DA>" nguoi` |

Lệnh `kenh` tự bốc lại đề bài theo kênh mới (đọc lại 5.1). **Chỉ cách EDIT cố định theo kênh** (style, chữ, nhịp
cảnh, cách dựng). **Giọng văn linh hoạt**: viết theo `script_style_file` của đề bài (bốc ngẫu nhiên giữa các giọng
văn: tư vấn thương hiệu, quý ông, review anh em, chủ shop kể) ở CẢ hai kênh — luôn xưng "mình", gọi "anh em",
không dùng "các anh".

| | Kiểu MAC ARTHUR (không người mặc) | Kiểu review (có người mặc) |
|---|---|---|
| Học từ | @macarthur.men — thương hiệu quý ông | @ducthuanreview — review cá nhân |
| Style | `voice-quy-ong`: tiêu đề TÊN HÃNG trắng viền đen + dòng tên sản phẩm vàng phát sáng, cảnh chậm ≥ 3,4 s, zoom chậm, nhạc sang 82 BPM | `voice-nang-dong`: chữ trắng in hoa không viền hiện từng từ giữa khung, cắt nhịp review, nhạc 100 BPM |
| Nội dung lời (giọng văn tự do) | bám thứ tay đang chạm: chất liệu, đường may, chi tiết, dịp mặc | bám cảnh người mặc: form, dáng, chiều cao, phối đồ |
| Cảnh | chi tiết trước, toàn thân sản phẩm sau; mỗi câu khớp chỗ tay đang chạm | cảnh người mặc là chính; xen cận chi tiết khi nói vải/đường may |
| Không được | nói "anh mặc lên thấy…/như em đang mặc" (không có cảnh mặc để khớp) | thẻ hiệu ứng che người; giọng trịnh trọng kiểu quảng cáo hãng |

`make.py soat` báo LỖI nếu `style` không đúng kênh.

**5.2 Đọc thông tin** — `<DA>/clip.json`: `info` (= thông tin sản phẩm thật), `doan_lien` (các đoạn quay liền mạch,
mỗi cảnh phải nằm trọn trong một đoạn), `duration` (độ dài video gốc).

**5.3 Xem ảnh lưới và viết `nguyen_lieu`** — xem `<DA>/sheet.jpg`, `sheet2.jpg`… (mỗi ô có ghi giây ở góc trên,
2 ô/giây). Gom các ô liền nhau cùng nội dung thành đoạn:

```json
"nguyen_lieu": [
  {"tu": 3.0,  "den": 9.8,  "thay": "toàn thân quần navy đứng yên, ly thẳng"},
  {"tu": 10.0, "den": 21.5, "thay": "tay chỉ cạp và hai bên hông, form đứng"},
  {"tu": 52.0, "den": 64.5, "thay": "lật cạp: dải đai bên trong có in chữ, tay chỉ"}
]
```

Bỏ đoạn mờ, rung, đang bước vào/ra khung, máy lia. Ghi cụ thể vật thấy (cạp, túi, cúc, vải, giày, thẻ treo).

**5.4 Danh sách được phép nói** — từ `info`, liệt kê (trong đầu hoặc nháp) mọi dữ kiện: chất liệu, form, màu, size,
chi tiết, ưu điểm ghi trên ảnh. Bỏ hết mục "Chưa lấy được".

**5.5 Ghép ý ↔ cảnh** — mỗi ý định nói phải có (a) dữ kiện ở 5.4 **và** (b) một đoạn ở 5.3 cho thấy ý đó.
Thiếu một trong hai → bỏ ý. Ví dụ: "đai cao su giữ áo sơ vin" (có trong info) ↔ đoạn 52–64.5 s lật cạp thấy đai.

**5.6 Viết lời (`lines`)** theo `frame_lines`:
- Ngân sách: `target_seconds` × 5,5 = tổng âm tiết (vd 42–49 s → 230–270 âm tiết). Đếm âm tiết = đếm chữ tiếng Việt.
- Câu hook: ≤ 16 âm tiết, nói thẳng vấn đề/lợi ích, **không chào hỏi**. Hình đầu phải khớp câu hook.
- Mỗi câu (đến dấu chấm) 8–22 âm tiết. Cứ 2–4 giây có một thông tin mới.
- Câu cuối: CTA có "giỏ hàng góc trái" + `"overlay": {"type": "cta", "arrow": [190, 1420], "delay": 0.2}`.
- Văn nói của người bán ("anh em", "mình", "em này"), không dẫn nguồn ("trang sản phẩm ghi…").
- Số viết bằng chữ; tiếng Anh giữ chính tả gốc.
- Video khác cùng sản phẩm: đọc `script.json` của chúng (nếu có) — không lặp lại câu hook/CTA nguyên văn.

**5.7 Viết dải cảnh (`visual`)** — danh sách cảnh theo thứ tự thời gian:
- Cảnh 1: `{"src": <giây gốc>, "zoom": 1.1, "focus": [0.5, 0.5]}` — không có `at`.
- Cảnh sau: thêm `"at": "<cụm từ chép Y NGUYÊN từ speak>"` → máy cắt sang cảnh này đúng lúc giọng nói cụm đó.
  Hoặc `"at_line": "<id câu>"` để cắt ở đầu câu đó.
- `src` = giây trong video gốc, lấy từ đoạn `nguyen_lieu` khớp ý câu đang nói.
- Cắt giữa câu, vào đúng danh từ chi tiết (cạp, túi, vải, cúc, màu). Không cảnh nào trùng đúng một câu.
- Cảnh dài 1,5–6 s, xen dài – ngắn. Mỗi đoạn gốc dùng ≤ 2 lần — trừ khi video gốc ngắn hơn lời đọc: khi đó được
  dùng lại cảnh (soát chỉ cảnh báo), mỗi lần đổi `zoom`/`focus` để không nhìn y hệt. Mỗi cảnh nằm trọn trong một `doan_lien`.
- `zoom` 1.0–1.3; `focus` [x, y] (0–1) = điểm giữ khi phóng (cạp quần ở trên → y 0.3–0.4).
- `trans`: bỏ trống (= cắt thẳng), hoặc `"dissolve"` nếu `transitions` của đề bài có dissolve (≤ 1/2 số điểm cắt).

**5.8 Caption** — `"tiktok_caption"`: 1–2 câu + emoji vừa phải, không tên nền tảng. `"hashtags"`: 4–7 cái
(loại sản phẩm, thương hiệu, phong cách, dịp mặc).

**5.9 Ghi file và SOÁT** — ghi `<DA>/script.json` theo khung ở `vi-du.md` (cùng thư mục skill này), rồi:

```powershell
.venv\Scripts\python.exe tools\make.py soat "<DA>"
```

- `LỖI:` → sửa đúng chỗ đó trong script.json, soát lại. Lặp đến khi hết LỖI.
- `CẢNH BÁO:` "ngắn hơn đề bài … thêm ~N âm tiết" → thêm ý THẬT (chất liệu, tình huống dùng, phối đồ, mẹo size).
  "dài hơn" → bớt câu yếu nhất. Cảnh báo cảnh dài / cảnh trùng → thêm điểm cắt / đổi `src`.
- Dòng đầu in `Ước độ dài` — sai số ±8 %; cố gắng rơi vào giữa khoảng đề bài.

✅ Xong khi: `soat` in `SẠCH` hoặc `KHÔNG CÒN LỖI` và độ dài ước nằm trong `target_seconds`.
Dây chuyền tự nhận file và lồng giọng. → Quay lại 5.1 cho video kế tiếp.

**Lô ≥ 6 video và bạn có công cụ Agent:** viết theo nhóm 3 subagent song song, brief mẫu ở `brief-subagent.md`.
Bạn vẫn phải tự chạy `soat` và đọc lại từng script trước khi sang nhóm sau. Không chắc → viết lần lượt từng video.

---

## BƯỚC 6 — Theo dõi dây chuyền

Đọc output của lệnh nền (hoặc `<LÔ>/day-chuyen.json`). Các dòng:

| Dòng | Nghĩa | Làm gì |
|---|---|---|
| `có kịch bản X -> hàng giọng` | đã nhận script | không làm gì |
| `kịch bản X còn LỖI` | soát không qua | sửa `script.json` theo lỗi in kèm; máy tự chạy lại |
| `giọng xong X (…s lời)` | đã đọc xong | không làm gì |
| `DỰNG XONG X -> xem …check.jpg` | video đã ra | → BƯỚC 7 cho video đó |
| `giọng LỖI` / `dựng LỖI` | lỗi máy | xem bảng LỖI THƯỜNG GẶP |
| `dừng: …s không có kịch bản mới` | dây chuyền tự tắt | còn video chưa xong → mở lại 5.0 |
| `HẾT dây chuyền` | xong cả lô | → BƯỚC 8 |

## BƯỚC 7 — Soát ảnh kiểm tra

Xem `<DA>/check.jpg` (8 khung của video thành phẩm). Đánh dấu từng mục:
- [ ] Khung đầu khớp câu hook (nói cạp → thấy cạp).
- [ ] Logo hãng góc trên trái (nếu sản phẩm có logo.png).
- [ ] Chữ (nếu có) không tràn mép, không che sản phẩm.
- [ ] Không khung đen / khung mờ / hình nhảy.
- [ ] Khung cuối có mũi tên chỉ góc trái dưới.

Sai → sửa `script.json` (đổi `src`, `at`, chữ) → `soat` → dây chuyền thấy file mới hơn video sẽ tự lồng lại câu đổi
và dựng lại. Lô > 10 video: xem 1/5 số video + mọi video có cảnh báo.

✅ Xong khi: mọi video đã soát đạt.

## BƯỚC 8 — Báo cáo cho người dùng

Đọc `dau-ra/<tên LÔ>/tong-ket.md`. Báo ngắn:
- Bảng: video gốc → file ra (link markdown tới mp4) → độ dài.
- Video lỗi / chưa ghép được + lý do.
- Sản phẩm thiếu logo hoặc thiếu thông tin (giá, size…).
- Thời gian chạy tổng.

Thành phẩm nằm ở `dau-ra/<LÔ>/<sản phẩm>/`: `<clip>.mp4`, `<clip>.txt` (caption + hashtag), `link_san_pham.txt`,
`anh_san_pham.jpg`, `thong_tin_san_pham.md`.

## BƯỚC 9 — Tự học (CHỈ khi lần chạy này có lỗi)

Máy tự ghi mọi lỗi / chỗ phải lùi về dự phòng vào `work/_nhat-ky-loi.jsonl`. Cuối lô / dây chuyền / `kiem-tra` máy
in dòng `TỰ HỌC: có N lỗi mới…` nếu có. Khi đó, hoặc khi chính bạn gặp lỗi máy không thấy (đề bài vô lý phải bốc
lại, soát báo cùng một LỖI ≥ 2 lần, ảnh kiểm tra sai, người dùng phải sửa/nhắc):

```powershell
.venv\Scripts\python.exe tools\make.py bai-hoc
```

1. Mỗi loại lỗi in ra (và mỗi lỗi bạn tự thấy) → tìm trong `bai-hoc.md` theo "Dấu hiệu".
   - **Đã có bài** → tăng "Gặp" (+ ngày). Gặp lần 2 mà còn "CẦN NHỚ" → NÂNG CẤP: báo người dùng đề xuất cách cho máy
     tự chặn (kiểm tra trong `soat`/`kiem-tra`, `needs` trong `thu-vien.json`, sửa code); người dùng đồng ý mới sửa
     `tools/`/`playbook/` (luật 3), xong đổi trạng thái thành "ĐÃ TỰ ĐỘNG" và ghi file đã sửa.
   - **Chưa có** → thêm bài mới theo KHUNG ở đầu `bai-hoc.md`. Nguyên nhân phải đã kiểm; chưa kiểm được thì ghi
     "CHƯA RÕ NGUYÊN NHÂN" + điều đã loại trừ. Không đoán rồi sửa code.
2. Không đổi CHUẨN CỐ ĐỊNH CỦA SHOP bằng bài học. Lỗi do chính chuẩn shop → hỏi người dùng.
3. Xong: `.venv\Scripts\python.exe tools\make.py bai-hoc xong`. Báo người dùng 1–2 dòng: bài học mới / bài được nâng cấp.

✅ Xong khi: `make.py bai-hoc` in "không có lỗi mới" và mọi lỗi tự thấy đã có bài trong sổ.

---

## LỖI THƯỜNG GẶP

| Lỗi in ra | Cách sửa |
|---|---|
| `không thấy '<cụm>' trong lời đọc` | `at` phải chép y nguyên một cụm có trong `speak` của câu đó hoặc câu sau cảnh trước |
| `có chữ số` | đổi số sang chữ (xem `playbook/huong-dan-doc-so.md`) |
| `ước …s > 49.5s` / `vượt 49s` | bớt câu; mỗi 6 âm tiết ≈ 1 giây |
| `từ CẤM` | thay từ/cụm bị báo bằng cách nói khác (vd "rẻ nhất" → "giá dễ chịu" chỉ khi info có giá) |
| `vắt qua chỗ cắt gốc` | dời `src` để cảnh nằm trọn trong một `doan_lien`, hoặc thêm điểm cắt |
| `cách cảnh trước …< 1.2s — bỏ` | hai `at` quá gần nhau: bỏ một cảnh hoặc chọn cụm từ xa hơn |
| `script.json sai cú pháp JSON` | sửa dấu phẩy/ngoặc ở dòng được báo |
| `CloneVoice lỗi` / `giọng LỖI` | chạy lại 5.0; vẫn lỗi → `kiem-tra`; báo người dùng nếu lặp lại |
| `dựng LỖI` có chữ `amf`/`nvenc` | máy tự về CPU; nếu vẫn lỗi: đặt biến `EDITVIDEO_ENCODER=x264` rồi chạy lại |
| Thiếu bộ nhớ khi dựng | đóng ứng dụng nặng, chạy lại; dây chuyền giữ nguyên giọng đã đọc |
| Lỗi không có trong bảng | tìm trong `bai-hoc.md`; không có → xử lý, rồi ghi bài mới ở BƯỚC 9 |

## MỘT VIDEO LẺ (không có thư mục lô)

```powershell
.venv\Scripts\python.exe tools\make.py new "<video>" --product "SanPham/<sp>"
```
```powershell
.venv\Scripts\python.exe tools\make.py plan "work/<sp>/<clip>"
```
Kênh sai so với sheet (5.1b) → `make.py kenh "work/<sp>/<clip>" nguoi|khong-nguoi`. Viết script.json theo 5.1–5.9, rồi:
```powershell
.venv\Scripts\python.exe tools\make.py render "work/<sp>/<clip>"
```
```powershell
.venv\Scripts\python.exe tools\make.py check "work/<sp>/<clip>"
```

## TÀI LIỆU SÂU HƠN (chỉ đọc khi cần)

| File | Khi nào |
|---|---|
| `bai-hoc.md` (cùng thư mục) | **sổ bài học**: lỗi đã gặp + cách xử lý + cách phòng (BƯỚC 0 và 9) |
| `vi-du.md` (cùng thư mục) | khung script.json đầy đủ + ví dụ thật đã chạy tốt |
| `brief-subagent.md` (cùng thư mục) | giao viết kịch bản cho subagent |
| `.claude/skills/edit-video-ban-hang/SKILL.md` | luật đầy đủ, thư viện nguyên liệu |
| `.claude/skills/edit-video-ban-hang/nhanh/kich-ban.md` | chi tiết viết lời |
| `.claude/skills/edit-video-ban-hang/nhanh/edit.md` | hiệu ứng, thẻ HyperFrames, nhãn |
| `playbook/script-format.md` | mọi trường của script.json |
| `playbook/huong-dan-doc-so.md` | đọc số, giá, tiếng Anh |
| `.claude/skills/edit-video-ban-hang/nhanh/hoc-tu-mau.md` | người dùng đưa video/kịch bản mẫu để học phong cách mới |
