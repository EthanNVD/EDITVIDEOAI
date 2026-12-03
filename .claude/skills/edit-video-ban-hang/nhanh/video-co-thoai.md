# Nhánh video có thoại (`has_speech: true`)

Mặc định **giữ thoại gốc, cắt gọn**. Không lồng giọng AI lên người đang nói.

## 1. Đọc lời

- `transcript.txt`: mỗi dòng `[bắt đầu → kết thúc] câu`, có ghi các khoảng lặng. `transcript.json` có mốc từng chữ
  (`words[].start/end`) để cắt chính xác giữa câu.
- Whisper có thể nghe sai tên riêng / số: đối chiếu với thông tin sản phẩm; câu nghi sai mà quan trọng thì bỏ.

## 2. Chọn đoạn

- Bỏ: "ờ", "ừm", "à", nói lặp, câu bỏ dở, chào hỏi dài, câu nói sai sự thật / không có trong thông tin,
  câu chứa từ cấm (cắt cả câu, không bíp).
- Chọn **câu hay nhất** (kết quả, chi tiết đắt giá, câu cảm thán thật) đưa lên đầu làm hook (≤ 4 giây).
- Phần thân giữ thứ tự logic; tổng độ dài theo `target_seconds`, tối đa 49s.
- Cắt ở ranh giới chữ: `start` = `words[i].start − 0.05`, `end` = `words[j].end + 0.08`.

## 2b. Dựng theo kênh mẫu (mặc định, style `review-noi`)

Đọc `edit-library/kenh-mau/README.md` + file cách dựng trong đề bài. Tóm tắt:
- Câu nối sát (gap 0,06). Câu ≤ 4,5 s = 1 cảnh; dài hơn chia 2–3 cảnh (`w`). **Đổi cỡ khung mỗi cảnh**:
  1.0 → 1.12–1.18 → 1.0 … (`"zoom"`, `"focus"`), effect mặc định `static`. Clip nguồn 720p: phóng ≤ 1.35.
- Cắt im: style `review-noi` có `cut_sfx: false` (không whoosh, không chớp).
- Chữ: `title` ở hook (tên sản phẩm ngắn + 1 điểm thật), 2–4 `label` khi người nói nhắc từ khoá có trong thông tin
  sản phẩm, `cta` ở câu cuối. Logo tự chèn nếu thư mục sản phẩm có `logo.png`.
- Bỏ câu hứa hẹn chính sách (đổi trả, hoàn tiền, "giống mô tả") nếu thông tin sản phẩm không ghi.

## 3. Ghi vào script.json

```json
{"id": "hook", "orig": {"start": 18.42, "end": 21.10}},
{"id": "than-1", "orig": {"start": 3.05, "end": 7.80},
 "shots": [{}, {"src": 25.0, "effect": "zoom_in", "w": 0.6}]}
```
- Cảnh không ghi `src` (`{}`) = hình khớp tiếng (đúng khẩu hình). Cảnh có `src` = chèn hình minh hoạ (B-roll)
  trong khi tiếng vẫn chạy; chỉ chèn khi người nói không cần thấy mặt và hình khớp nội dung.
- Không dùng `speed` khác 1.0 cho cảnh khớp tiếng.

## 4. CTA

- Người nói có câu kêu gọi hợp luật (giỏ hàng, không tên nền tảng) → dùng làm câu cuối.
- Không có → câu cuối là đoạn kết đẹp nhất + `overlay` `cta` (mũi tên giỏ hàng) + SFX; **không** chèn giọng AI
  khác giọng người nói. Chỉ chèn câu AI (`speak`) khi video chủ yếu là cảnh sản phẩm, người nói ít xuất hiện.

## 5. Âm thanh

- Lời gốc được lọc ồn + nén nhẹ tự động; nhạc nền tự hạ khi có tiếng nói (ducking).
- Phong cách `sang-trong` / `review-that` hợp video có thoại hơn (nhạc nhẹ, ít va đập).
