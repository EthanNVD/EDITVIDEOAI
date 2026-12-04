# script.json (đặt trong work/<sản phẩm>/<clip>/)

```json
{
  "product": "01_Denizo_Quan_Kaki_Nam_929",
  "product_dir": "SanPham/01_Denizo_Quan_Kaki_Nam_929",
  "style": "review-that",
  "voice": { "engine": "clonevoice", "voice": "Giọng Shop", "speed": 1.34, "steps": 16 },
  "logo": { "width": 190, "x": 40, "y": 40 },
  "hook_text": [],
  "lines": [
    {
      "id": "hook",
      "trans": "zoom",
      "speak": "Câu đọc AI: số viết bằng chữ, tên tiếng Anh giữ chính tả gốc (không phiên âm).",
      "shots": [
        { "src": 12.0, "effect": "crash", "at": 0.3, "zoom": 1.15, "zoom_to": 1.5, "focus": [0.5, 0.55] },
        { "src": 4.0, "effect": "zoom_in", "trans": "whip" }
      ]
    },
    {
      "id": "loi-goc",
      "orig": { "start": 3.05, "end": 7.80 },
      "shots": [ {}, { "src": 25.0, "effect": "zoom_in", "w": 0.6 } ],
      "overlay": { "type": "badge", "text": "KHOÁ YKK", "y": 560 }
    },
    {
      "id": "cta",
      "speak": "Ưng thì bấm giỏ hàng góc trái chọn size luôn nha.",
      "shots": [ { "src": 20.0, "effect": "zoom_in" } ],
      "overlay": { "type": "cta", "arrow": [190, 1420], "delay": 0.2 }
    }
  ],
  "hf": [
    { "template": "the-san-pham-3d", "start": 0.0, "vars": { "image": "@product", "headline": "LƯNG THUN CO GIÃN", "sub": "khoá YKK chắc chắn" } }
  ],
  "tiktok_caption": "Caption đăng bài, không tên nền tảng.",
  "hashtags": ["#quankakinam", "#denizo"]
}
```

- `source` bỏ trống = video nguồn trong `clip.json` (`master`: video gốc nếu đã 9:16 — chỉnh màu đang tắt — hoặc
  `master.mp4` đã chuẩn hoá). Chỉ ghi khi muốn dùng file khác.
- `product_dir`, `out_dir`: bỏ trống, máy lấy từ `clip.json`. Đường dẫn cũ ở máy khác tự được dò lại theo thư mục dự án.
- Video thô tắt tiếng: mọi câu dùng `speak`; `orig` chỉ còn dùng làm 1–2 s hình chạy trước lời (hook "hình trước").
- `nguyen_lieu` (render bỏ qua): danh sách `{"tu","den","thay"}` — đoạn video thấy gì, viết TRƯỚC lời. Soát: `make.py soat`.
- Mỗi câu: **`speak`** (giọng AI) HOẶC **`orig`** (đoạn thoại gốc `{start, end}` tính theo giây của master.mp4).
- `gap` (tuỳ chọn, giây): khoảng nghỉ sau câu. Mặc định: câu AI theo style, câu gốc 0,06.
- `caption`: không dùng (phụ đề lời đọc đang tắt ở mọi style). `hook_text`: chỉ dùng cho số liệu/ưu đãi thật.
- `logo`: tuỳ chọn; mặc định tự lấy `logo*.*` trong `product_dir`. `"show": false` để tắt.
- `hf`: thẻ HyperFrames chồng lên video (xem `nhanh/edit.md` mục 5). `@product`/`@logo` = ảnh trong `product_dir`.

Cách đọc số, giá, lượt bán, từ tiếng Anh trong `speak`: xem `huong-dan-doc-so.md`.

## visual: dải hình TÁCH KHỎI LỜI (mặc định cho video lồng voice — học từ kênh mẫu 03/12/2026)
Kênh mẫu không đổi cảnh theo từng câu: chỉ 26–50 % lần cắt trùng chỗ hết câu, còn lại cắt **giữa câu, đúng lúc lời
nói tới thứ được cho xem**; cảnh dài ngắn xen kẽ (1,5–6 s), có câu dài mang 3–4 cảnh, có 2 câu ngắn đi chung 1 cảnh
(số đo: `mau/phan-tich/nhip-canh-03-12-2026.md`). Khi script có `"visual"`, mọi `shots` trong `lines` bị bỏ qua.

```json
"visual": [
  { "src": 58.0, "zoom": 1.1, "focus": [0.5, 0.5] },                       // cảnh đầu: từ giây 0
  { "src": 17.0, "at": "cúc cài", "zoom": 1.3, "focus": [0.5, 0.45] },     // cắt khi giọng nói "cúc cài"
  { "src": 41.6, "at": "Regular Fit", "trans": "dissolve", "zoom": 1.3 },   // hoà tan nhẹ 0,35 s (kiểu bày phẳng)
  { "src": 55.2, "at_line": "cta", "zoom": 1.3, "focus": [0.5, 0.95] }    // cắt đúng đầu câu id "cta"
]
```
- `at`: từ/cụm từ **viết y như trong `speak`** (không phân biệt hoa thường). Máy tính giây theo âm tiết và cắt sớm
  0,3 s (`"lead"` để đổi). Từ lặp lại: khớp lần nói kế tiếp sau cảnh trước; `"line": "<id>"` để chỉ tìm trong một câu.
- `at_line`: đầu câu; `t`: giây cố định; `shift`: cộng/trừ giây. Cảnh < 1,2 s bị bỏ (có cảnh báo khi render).
- `trans`: `cut` (mặc định) hoặc `dissolve`; style `calm` chặn mọi kiểu khác. `effect`/`zoom`/`focus`/`speed` như `shots`.
- Nhịp nên viết: **không cảnh nào trùng đúng một câu**; ≥ 1/2 điểm cắt nằm giữa câu, gắn vào danh từ chi tiết
  (cúc, cổ, cạp, túi, vải, màu); xen dài (4–6 s) – ngắn (1,5–2,5 s), không 3 cảnh liền nhau dài bằng nhau.
  Kiểu review: cắt thẳng, cảnh toàn thân dài xen cận chi tiết ngắn. Kiểu bày phẳng/quý ông: thêm `dissolve` ở
  1/3–1/2 số điểm cắt, cảnh cận chi tiết 2–3 s.

## shots: chọn cảnh cho từng câu (cách cũ — chỉ dùng khi không có `visual`)
- `src`: giây bắt đầu trong master.mp4 (đọc trên sheet.jpg). Thời lượng cảnh tự chia theo độ dài câu,
  điểm cắt trong câu tự bám phách nhạc (`beat_snap`). Câu `orig`: cảnh `{}` = hình khớp tiếng.
- `w`: tỉ trọng thời gian giữa các cảnh trong câu (mặc định 1).
- `effect`: `zoom_in`, `zoom_out`, `static`, `punch`, `crash`, `jumpcut`, `paparazzi`, `freeze`
  (thông số từng loại: `recipes/*.md`).
- `zoom`: phóng nền (1.0–1.5). `focus`: [x, y] 0–1, điểm giữ lại khi phóng.
- `trans`: chuyển cảnh vào cảnh này (`whip`, `zoom`, `flash`, `blur`, `slice`, `dissolve`, `leak`, `cut`). Đặt `trans`
  ở cấp câu để áp cho cảnh đầu câu. Chỉ dùng loại có trong đề bài.
- `speed`: 0.9–1.15 nếu cần kéo/dồn cảnh (không dùng cho cảnh khớp tiếng).

## overlay: tối đa 1 nhãn mỗi câu, tối đa 2 nhãn ưu đãi/số liệu cả video (+ CTA cuối)
- `badge` / `stats`: `{ "type": "badge", "text": "...", "y": 560 }` (`★` được hỗ trợ)
- `marker`: `{ "type": "marker", "text": "≤16 KÝ TỰ", "y": 560 }`
- `price`: `{ "type": "price", "price": "378K", "old": "480.000đ", "tag": "GIẢM 21%", "y": 660, "land": 1.33 }` (chỉ khi có giá thật)
- `cta`: `{ "type": "cta", "arrow": [190, 1420], "delay": 0.2 }` — **chỉ mũi tên** bật ra rồi nhún về góc trái dưới;
  câu "bấm giỏ hàng góc trái" do giọng đọc nói. (`"show_text": true` + `text` chỉ khi người dùng yêu cầu hiện chữ.)
- `"hold": true` giữ nhãn tới hết video, `"delay"` trễ xuất hiện (giây), `"dur"` thời lượng hiện (giây).

## hook: chữ câu mở đầu kiểu kênh review (đo 04/12/2026) — dùng được ở mọi style `text_mode: plain`
Đặt trong `overlays` của **câu đầu tiên**: `{ "type": "hook", "text": "Sơ mi này xứng đáng|từng đồng từng xu" }`.
- Nội dung = **câu nói đầu RÚT GỌN ý** (6–10 từ, giữ con số/đối tượng/lời hứa), viết như văn nói ("ĐƯỢC KO", "1M7").
- Tự in hoa, tự **xếp 2 dòng dài gần bằng nhau** (kênh mẫu luôn cân trên-dưới); `|` = chỗ tách tự chọn, nên đặt
  ở ranh giới ý. Một dòng nếu ≤ 14 ký tự.
- Hiện ở 0,1 s, **từng từ** 75 ms/từ, giữ tới khi nói xong câu đầu (2,2–3,3 s), mờ đi 0,15 s. **Không tiếng hiệu ứng.**
- Montserrat Black trắng, **không viền, bóng đen cứng** lệch xuống-phải, dòng dài nhất ~860 px, giữa khung (y 960;
  `"y"` để dời). Chỉnh chung trong style: `plain.hook` (`font`, `size_max`, `width`, `y`, `word_ms`, `min_hold`…).
- Dùng **thay cho** `title` ở câu đầu (đừng đặt cả hai). Style quý ông vẫn có thể dùng `title` kiểu Mac Arthur.
- **Vị trí theo cảnh** (17 video mẫu): đè lên vùng trống, không che sản phẩm — sản phẩm nửa trên (tay cầm) → y 1350;
  quần/giày (sản phẩm nửa dưới) → y 700; người cầm sản phẩm ngang ngực → y 1000; giơ sản phẩm trước người → y 800.

## Chữ ít (shop 04/12/2026)
Cả video: **hook** (hoặc tiêu đề hãng) + tối đa **1–2** chữ ý chính. Style giọng lồng: `plain.max_texts` = 3.
Chú thích `caption` (kiểu không lời) đếm riêng, tối đa 6.

## brand: thẻ tên hãng (đo 04/12/2026, áo polo Platinum)
Câu đầu: `{ "type": "brand", "text": ["MAC ARTHUR", "ÁO POLO", "PLATINUM"] }` — tên hãng chữ khít dần + gạch mảnh,
[hộp trắng chữ đen] quét trái→phải + chữ ánh kim gõ từng ký tự; dựng xong ~1,5 s, giữ ~3,6 s, y 420 (`"y"` để dời).
2 phần tử = không có chữ ánh kim. Chỉnh trong style: `plain.brand` (`size1`, `size2`, `y1`, `hold`, `metal`…).

## caption: chú thích tính năng góc dưới-trái (đo 04/12/2026, áo polo Hybrid không lời)
`{ "type": "caption", "text": "Chất vải nhẹ, mềm mại", "sub": "Thoáng khí • Nhanh khô", "dur": 7 }` — Anton 82 px
+ Montserrat Bold 50 px, x 96, đáy dòng 1 y 1390; trượt từ trái 0,28 s, dòng 2 vào sau 0,12 s; giữ hết `dur`
(mặc định tới hết câu). Viết thường có dấu; tiêu đề ≤ 6 từ, mỗi ý ≤ 3 từ, chỉ tính năng có thật.

## mute: đoạn không lời
Câu `{ "mute": 7.5, "overlays": [ {caption…} ] }` = 7,5 s chỉ nhạc + hình (không gọi giọng). Dùng cho cách dựng 122;
khi đó tăng nhạc nền (0,35–0,45).

## music_volume: mức nhạc nền theo cách dựng
Khoá gốc `"music_volume": 0.10` ghi đè `style.music.volume`. Kênh chủ shop (đợt 1) gần như không nhạc → 0,06–0,12;
kênh thương hiệu nhạc nhẹ dưới giọng → 0,15–0,2; không lời → 0,35–0,45. Chỉ dùng chuyển cảnh `cut`/`dissolve`
(các kiểu `whip`, `zoom`, `flash`, `blur`, `slice`, `leak` tự kèm tiếng vút — 17/17 video mẫu không có).

## overlays (nhiều chữ trong một câu) — chữ KHÔNG nền, chữ động học từ video-shotcraft
Mỗi câu có thể có `"overlays": [ ... ]` (ngoài `overlay`). Tất cả là chữ trắng viền tối + bóng mềm, không hộp nền.
Trong `text`, dấu `|` đánh dấu ranh giới cụm từ hiện lần lượt (tiếng Việt nên tách 1–3 chữ/cụm); không có `|` thì
tách theo từng chữ. Chi tiết thời gian: `edit-library/kenh-mau/README.md` mục "Chữ động".
- `title`: hook 1–2 dòng `{ "type": "title", "text": ["ĐI LÀM CHỈN CHU", "bắt đầu từ|chiếc quần âu"], "y": 470,
  "accent_lines": [1], "dur": 3.6 }` — dòng 1 phóng to rồi thu về, dòng 2 hiện từng cụm; ≤ 18 ký tự/dòng.
  `"lead": false` để dòng 1 cũng hiện từng cụm. **Không che mặt:** có mặt người ở 1/3 trên → `y` 1000–1100.
- `label`: `{ "type": "label", "text": "Vải chéo 81 · 4 mùa", "delay": 0.4, "dur": 2.4 }` — y mặc định theo style
  (≈ 1100), gạch nhấn quét dưới chân chữ (`"bar": false` để tắt); ≤ 1 nhãn / 6 s; chỉ từ khoá có thật.
- `marker`: `{ "type": "marker", "text": "Lưng cao|dáng ôm gọn", "y": 760, "dur": 2.6 }` — chữ lớn + nét bút dạ gạch chân.
- `outline`: `{ "type": "outline", "text": "81", "sub": "Bản nâng cấp vải 79", "y": 760, "fill_at": 0.7, "dur": 2.8,
  "accent": true }` — chữ rỗng co về rồi lấp đầy tức thì ở giây `fill_at` (tính từ lúc hiện) + loé sáng.
- `slam`: `{ "type": "slam", "text": "28 – 36", "sub": "Slimfit · Regular Fit", "y": 700, "dur": 2.8 }` — rơi đập
  xuống, rung khung 1 lần (`"shake": false` để tắt). Tối đa 2 lần/video.
- `ticker`: `{ "type": "ticker", "text": "T-MAX LUXURY • QUẦN ÂU VẢI CHÉO 81", "hold": true, "y": 1200 }` — chữ chạy
  suốt video, không dải nền (style quý ông).

## hf bám theo câu (video lồng voice)
Giờ của câu chỉ biết sau khi đọc giọng, nên thẻ HyperFrames dùng `"at_line": "<id câu>"` (+ `"start"` = giây lệch
so với đầu câu): `{ "template": "the-san-pham-3d", "at_line": "dong-hop", "start": 0.0, "vars": {...} }`.

## Video lồng voice từ clip có người nói
Mọi câu dùng `speak` + `shots` có `src`. Cảnh có mặt người dùng thoải mái (shop 04/12/2026), không cần zoom cắt mặt.

## Đổi cỡ khung (cắt nhảy video người nói)
Cảnh khớp tiếng (`{}` không `src`) nhận `"zoom"` (1.0–1.35) và `"focus"` [x, y]: `{"zoom": 1.15, "focus": [0.5, 0.35]}`.
Đổi cỡ khung ở mỗi cảnh để giấu điểm cắt (xem `edit-library/kenh-mau/approaches/101-…`).

## Vùng an toàn (khung 1080×1920)
Chữ quan trọng trong y 290–1250, x 120–890. Logo sát góc trên trái (x 40, y 40). Mũi tên CTA chỉ xuống góc trái dưới (giỏ hàng).
