# 101 · Nói thẳng, cắt nhảy đổi khung

**Ý tưởng:** người nói là trung tâm. Giữ nguyên giọng, bỏ hết khoảng lặng, câu lặp, câu nói hỏng, chào hỏi;
nối các câu sát nhau (gap 0,06 s). Mỗi điểm cắt đổi cỡ khung (toàn 1.0 ↔ cận 1.12–1.18) để người xem không thấy
"giật" — đây là cách dựng chính của kênh review cá nhân.

**Khi dùng:** mọi video có người nói trước máy.

(a) **Hook (2–4 s):** câu mạnh nhất về kết quả/tình huống. Không có câu mạnh thì dùng câu mở đầu gốc nếu nó nêu
tình huống. Tiêu đề `title` 1–2 dòng: tên sản phẩm ngắn + 1 điểm nổi bật (lấy từ thông tin sản phẩm).

(b) **Thân:** giữ thứ tự logic của người nói: giới thiệu → chất liệu → form/dáng → chi tiết → phối đồ/dịp mặc.
Bỏ câu không có trong thông tin sản phẩm hoặc khẳng định không kiểm chứng được (cam kết, hoàn tiền…).

(c) **Kết:** câu mời bấm giỏ hàng của chính người nói + `overlay` `cta`. Người nói không có câu đó → `cta` trên
câu cuối đẹp nhất.

(d) **Nhịp cảnh:** câu ≤ 4,5 s = 1 cảnh; câu dài hơn chia 2–3 cảnh bằng nhau (w), đổi cỡ khung mỗi cảnh.
Thứ tự cỡ khung: 1.0 → 1.14 → 1.0 → 1.18 … Không zoom động (effect `static`).

(e) Chuyển cảnh: chỉ cắt cứng, không SFX. Dùng: `cut`

(f) **Chữ:** logo góc trái cả video; `title` ở hook; 2–4 `label` từ khoá khi người nói nhắc tới (tên vải, form,
số màu/size thật); `cta` cuối. Không phụ đề.

(g) **Âm thanh:** lời gốc (lọc ồn tự động); nhạc nền `review.wav` 0,05–0,07, tự hạ khi nói; `pop` nhỏ khi hiện nhãn.

(h) **Mẫu script.json (một câu):**
```json
{"id": "than-2", "orig": {"start": 13.55, "end": 20.05},
 "shots": [{"zoom": 1.0, "w": 1}, {"zoom": 1.15, "focus": [0.5, 0.35], "w": 1}],
 "overlays": [{"type": "label", "text": "Vải chéo 81", "delay": 0.4, "dur": 2.2}]}
```
`focus` [x, y] = điểm giữ khi phóng (0–1): mặt người ≈ [0.5, 0.3]; cạp quần ≈ [0.5, 0.45]; giữa khung [0.5, 0.5].
