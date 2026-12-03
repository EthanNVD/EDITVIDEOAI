# script.json (đặt trong work/<sản phẩm>/<clip>/)

```json
{
  "product": "01_Denizo_Quan_Kaki_Nam_929",
  "product_dir": "SanPham/01_Denizo_Quan_Kaki_Nam_929",
  "out_dir": "D:/EDITVIDEOAI/dau-ra/01_Denizo_Quan_Kaki_Nam_929",
  "style": "review-that",
  "voice": { "engine": "clonevoice", "voice": "Quốc Bảo", "speed": 1.2, "steps": 16 },
  "logo": { "width": 190, "x": 60, "y": 300 },
  "hook_text": [],
  "lines": [
    {
      "id": "hook",
      "trans": "zoom",
      "speak": "Câu đọc AI: số viết bằng chữ, tên tiếng Anh phiên âm.",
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
      "overlay": { "type": "cta", "arrow": [110, 1330], "delay": 0.2 }
    }
  ],
  "hf": [
    { "template": "the-san-pham-3d", "start": 0.0, "vars": { "image": "@product", "headline": "LƯNG THUN CO GIÃN", "sub": "khoá YKK chắc chắn" } }
  ],
  "tiktok_caption": "Caption đăng bài, không tên nền tảng.",
  "hashtags": ["#quankakinam", "#denizo"]
}
```

- `source` bỏ trống = dùng `master.mp4` của dự án (đã chuẩn hoá + chỉnh màu/da). Chỉ ghi khi muốn dùng file khác.
- `product_dir`, `out_dir`: lấy từ `clip.json`. `out_dir` trống → `dau-ra/<product>/`.
- Mỗi câu: **`speak`** (giọng AI) HOẶC **`orig`** (đoạn thoại gốc `{start, end}` tính theo giây của master.mp4).
- `gap` (tuỳ chọn, giây): khoảng nghỉ sau câu. Mặc định: câu AI theo style, câu gốc 0,06.
- `caption`: không dùng (phụ đề lời đọc đang tắt ở mọi style). `hook_text`: chỉ dùng cho số liệu/ưu đãi thật.
- `logo`: tuỳ chọn; mặc định tự lấy `logo*.*` trong `product_dir`. `"show": false` để tắt.
- `hf`: thẻ HyperFrames chồng lên video (xem `nhanh/edit.md` mục 5). `@product`/`@logo` = ảnh trong `product_dir`.

Cách đọc số, giá, lượt bán, từ tiếng Anh trong `speak`: xem `huong-dan-doc-so.md`.

## shots: chọn cảnh cho từng câu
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
- `cta`: `{ "type": "cta", "arrow": [110, 1330], "delay": 0.2 }` — **chỉ mũi tên** bật ra rồi nhún về góc trái dưới;
  câu "bấm giỏ hàng góc trái" do giọng đọc nói. (`"show_text": true` + `text` chỉ khi người dùng yêu cầu hiện chữ.)
- `"hold": true` giữ nhãn tới hết video, `"delay"` trễ xuất hiện (giây), `"dur"` thời lượng hiện (giây).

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
Mọi câu dùng `speak` + `shots` có `src`. Tránh khung lộ miệng người đang nói: chọn cảnh cận sản phẩm, toàn thân
cắt đầu, hoặc `"zoom": 1.3–1.4, "focus": [0.5, 0.85–0.95]` (giữ phần dưới khung). Xem `check.jpg` để chắc.

## Đổi cỡ khung (cắt nhảy video người nói)
Cảnh khớp tiếng (`{}` không `src`) nhận `"zoom"` (1.0–1.35) và `"focus"` [x, y]: `{"zoom": 1.15, "focus": [0.5, 0.35]}`.
Đổi cỡ khung ở mỗi cảnh để giấu điểm cắt (xem `edit-library/kenh-mau/approaches/101-…`).

## Vùng an toàn (khung 1080×1920)
Chữ quan trọng trong y 290–1250, x 120–890. Logo góc trên trái y ≈ 300. Mũi tên CTA chỉ xuống góc trái dưới (giỏ hàng).
