# Ví dụ script.json chuẩn (đã qua `make.py soat`, ước 43,3 s)

Dự án: `work/02_Quan_Au_Nam_Cheo_Day_81_T/2aoborgvgebg4wy084uxgwtl8wbg5mukn1hudgfg` (quần âu T-MAX Luxury, video
gốc 76 s, quay một mạch). Đề bài (`plan.json`): `target_seconds` [42, 49], style `voice-nang-dong`, hook "gọi đúng
nhóm", khung `hook-nhom → noi-kho → giai-phap-size → vi-du-ban-than → form → phoi-do → dan-chon-size → cta`,
`transitions` cut+dissolve, `hf` 3d-mo-dau, `retention` the-uu-dai-giua.

## Cách nghĩ từng bước (làm y vậy cho video mới)

1. **Nguyên liệu** (xem sheet.jpg + sheet2.jpg): ghi 10 đoạn, bỏ 0–2,8 s (đang bước vào khung) và 74–76 s (máy lia).
2. **Được phép nói** (từ `info`): vải chéo 81 bản nâng cấp vải 79, dày mềm, 4 mùa · Slim Fit + Regular Fit ·
   lưng cao · 7 màu (đen, trắng, navy, be, xám đậm, xám nhạt, xanh rêu) · size 28–36 + big size · phối sơ mi/áo len
   + thắt lưng da + giày lười/giày tây · thương hiệu T-MAX Luxury. **Thấy trên hình**: quần navy, ly ép, túi sau có
   khuy, thẻ treo, dải đai trong cạp in chữ, giày da đen.
   **KHÔNG có**: giá, số đã bán, đánh giá, "chống nhăn", "giữ áo sơ vin" → không nói.
3. **Ghép ý ↔ cảnh**: "vải chéo 81" ↔ 26–31,5 (cận cạp + ly) · "túi khuy cài" ↔ 32–39,5 · "lật cạp" ↔ 52–64,5 ·
   "phối giày tây" ↔ 22–25,5 (thấy giày) · "ống quần đứng dáng" ↔ 40–46,5 (xoay nghiêng).
4. **Độ dài**: 42–49 s × 5,5 ≈ 230–270 âm tiết. Bản nháp đầu soát ra 36 s ("thêm ~35 âm tiết") → thêm ý thật
   (dòng cao cấp của hãng, 7 màu đủ tên, áo len) → 43,3 s.
5. **Soát** báo "hàn quốc — xuất xứ phải có trong thông tin" → đổi câu (info chỉ ghi "phong cách"); "cao cấp" được
   giữ vì tên sản phẩm có chữ "Cao Cấp".

## File hoàn chỉnh

```json
{
  "product": "02_Quan_Au_Nam_Cheo_Day_81_T",
  "style": "voice-nang-dong",
  "voice": { "engine": "clonevoice", "voice": "Giọng Shop", "speed": 1.34, "steps": 16 },
  "nguyen_lieu": [
    { "tu": 3.0,  "den": 9.8,  "thay": "toàn thân quần navy đứng yên, ly thẳng, áo sơ mi trắng sơ vin" },
    { "tu": 10.0, "den": 21.5, "thay": "tay chỉ cạp và hai bên hông, form quần đứng" },
    { "tu": 22.0, "den": 25.5, "thay": "toàn thân, thấy giày da đen, tay xoè giới thiệu" },
    { "tu": 26.0, "den": 31.5, "thay": "cận cạp + đường ly ép, tay vuốt cạp" },
    { "tu": 32.0, "den": 39.5, "thay": "nghiêng người: túi sau có khuy cài, thẻ treo hàng hãng" },
    { "tu": 40.0, "den": 46.5, "thay": "toàn thân xoay nghiêng, thấy dáng ống quần" },
    { "tu": 47.0, "den": 51.5, "thay": "tay mở khuy cạp" },
    { "tu": 52.0, "den": 64.5, "thay": "lật cạp: dải đai bên trong có in chữ hãng, tay chỉ" },
    { "tu": 65.0, "den": 67.5, "thay": "cận khuy cạp" },
    { "tu": 68.0, "den": 73.5, "thay": "toàn thân đứng, tay chỉnh cạp" }
  ],
  "lines": [
    { "id": "hook-nhom",
      "speak": "Ngoài ba mươi đi làm, anh em nên có một chiếc quần âu thật chuẩn." },
    { "id": "noi-kho",
      "speak": "Quần mỏng thì nhăn, quần sai dáng thì ngồi cả ngày rất khó chịu, đứng lên trông thiếu chỉn chu." },
    { "id": "giai-phap-size",
      "speak": "Đây là dòng quần âu nam cao cấp của T-MAX Luxury, size từ hai tám đến ba sáu, có cả size lớn. Vải chéo tám mốt, bản nâng cấp của vải bảy chín, dày dặn mà vẫn mềm, mặc được cả bốn mùa." },
    { "id": "vi-du-ban-than",
      "speak": "Mình đang mặc bản xanh navy, lưng cao, ly ép thẳng từ cạp xuống, đứng lên nhìn rất gọn. Ống quần đứng dáng nên mặc lên trẻ trung mà vẫn đứng đắn." },
    { "id": "form",
      "speak": "Có hai form: Slim Fit ôm gọn cho anh em thích gọn gàng, Regular Fit thoải mái cho anh em thích rộng rãi. Phía sau có túi khuy cài, kèm thẻ treo của hãng." },
    { "id": "chi-tiet",
      "speak": "Lật cạp ra là thấy dải đai bên trong in chữ T-MAX Luxury, hàng có thương hiệu đàng hoàng." },
    { "id": "phoi-do",
      "speak": "Phối với sơ mi, thắt lưng da và giày tây hay giày lười là đi làm hay gặp đối tác đều lịch sự. Trời lạnh thì mặc cùng áo len cũng rất hợp." },
    { "id": "dan-chon-size",
      "speak": "Có bảy màu: đen, trắng, navy, be, xám đậm, xám nhạt và xanh rêu. Anh em để lại chiều cao cân nặng, mình tư vấn size cho vừa." },
    { "id": "cta",
      "speak": "Ưng màu nào thì anh em bấm giỏ hàng góc trái chọn size luôn nha.",
      "overlay": { "type": "cta", "arrow": [190, 1420], "delay": 0.2 } }
  ],
  "visual": [
    { "src": 3.2,  "zoom": 1.1,  "focus": [0.5, 0.45] },
    { "src": 10.5, "at": "Quần mỏng",        "zoom": 1.15, "focus": [0.5, 0.35] },
    { "src": 40.5, "at": "ngồi cả ngày",     "zoom": 1.05, "focus": [0.5, 0.5] },
    { "src": 5.0,  "at": "Đây là dòng",      "zoom": 1.05, "focus": [0.5, 0.5] },
    { "src": 26.5, "at": "Vải chéo tám mốt", "zoom": 1.3,  "focus": [0.5, 0.45] },
    { "src": 42.0, "at": "Mình đang mặc",    "zoom": 1.05, "focus": [0.5, 0.5] },
    { "src": 28.5, "at": "ly ép thẳng",      "zoom": 1.25, "focus": [0.5, 0.4], "trans": "dissolve" },
    { "src": 6.5,  "at": "Có hai form",      "zoom": 1.0,  "focus": [0.5, 0.5] },
    { "src": 33.0, "at": "túi khuy cài",     "zoom": 1.2,  "focus": [0.4, 0.45] },
    { "src": 53.0, "at": "Lật cạp",          "zoom": 1.2,  "focus": [0.5, 0.35] },
    { "src": 22.5, "at": "Phối với",         "zoom": 1.1,  "focus": [0.5, 0.65], "trans": "dissolve" },
    { "src": 12.5, "at": "Có bảy màu",       "zoom": 1.1,  "focus": [0.5, 0.4] },
    { "src": 68.5, "at": "để lại chiều cao", "zoom": 1.05, "focus": [0.5, 0.5] },
    { "src": 44.0, "at_line": "cta",         "zoom": 1.1,  "focus": [0.5, 0.5] }
  ],
  "hf": [
    { "template": "the-san-pham-3d", "start": 0.0,
      "vars": { "image": "@product", "headline": "VẢI CHÉO 81", "sub": "Slim Fit · Regular Fit" } },
    { "template": "the-uu-dai", "start": 22.0,
      "vars": { "big": "7 MÀU", "label": "size 28 – 36", "y": 560 } }
  ],
  "tiktok_caption": "Ngoài 30 đi làm nên có 1 chiếc quần âu chuẩn 👖 Vải chéo 81 dày mà mềm, Slim Fit / Regular Fit, size 28–36, 7 màu.",
  "hashtags": ["#quanau", "#quanaunam", "#quanaucongso", "#outfitcongso", "#thoitrangnam", "#tmaxluxury"]
}
```

## Vì sao đúng (đối chiếu khi tự viết)

| Điểm | Trong ví dụ |
|---|---|
| Hook ≤ 16 âm tiết, không chào | "Ngoài ba mươi đi làm, anh em nên có…" (15) |
| Hình đầu khớp hook | src 3.2 = toàn thân quần |
| Mỗi ý có dữ kiện + cảnh | "túi khuy cài" → src 33.0 (đoạn túi sau) |
| Cắt giữa câu, vào danh từ | "ly ép thẳng", "túi khuy cài", "Lật cạp" |
| Mỗi đoạn gốc ≤ 2 lần | đoạn 26–31,5 dùng 2 lần (26.5 và 28.5) |
| `dissolve` ≤ 1/2 điểm cắt, chỉ khi đề bài cho | 2/13, đề bài "cut+dissolve" |
| Số bằng chữ trong `speak` | "tám mốt", "hai tám đến ba sáu"; caption được giữ số |
| Tiếng Anh giữ chính tả | "Slim Fit", "Regular Fit", "T-MAX Luxury" |
| CTA | "giỏ hàng góc trái" + overlay cta; không tên nền tảng |
| Thẻ `hf` theo đề bài | 3d-mo-dau (start 0) + the-uu-dai giữa video (≤ 2 nhãn cả video) |
| Không có trường `out_dir`/`source` | máy tự lấy từ `clip.json` |

## Khung trống để chép

```json
{
  "product": "<tên thư mục SanPham>",
  "style": "<plan.json style>",
  "voice": { "engine": "clonevoice", "voice": "Giọng Shop", "speed": 1.34, "steps": 16 },
  "nguyen_lieu": [ { "tu": 0.0, "den": 0.0, "thay": "<thấy gì>" } ],
  "lines": [
    { "id": "<frame_lines[0]>", "speak": "<hook ≤ 16 âm tiết>" },
    { "id": "<frame_lines[…]>", "speak": "<…>" },
    { "id": "cta", "speak": "<… giỏ hàng góc trái …>",
      "overlay": { "type": "cta", "arrow": [190, 1420], "delay": 0.2 } }
  ],
  "visual": [
    { "src": 0.0, "zoom": 1.1, "focus": [0.5, 0.5] },
    { "src": 0.0, "at": "<cụm chép y nguyên từ speak>", "zoom": 1.2, "focus": [0.5, 0.4] },
    { "src": 0.0, "at_line": "cta", "zoom": 1.1, "focus": [0.5, 0.5] }
  ],
  "hf": [],
  "tiktok_caption": "<1–2 câu + emoji>",
  "hashtags": ["#…", "#…", "#…", "#…"]
}
```
