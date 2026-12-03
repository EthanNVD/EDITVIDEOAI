# Nhánh hàng loạt (3 → 100+ video)

Máy hiện tại yếu (2 nhân, 8 GB RAM, không GPU rời): mỗi video mất vài phút chuẩn bị + giọng clone có thể
nhiều phút/câu. Chia việc để chạy lại được bất cứ lúc nào, không làm lại phần đã xong.

## Bước 1 — Kiểm kê

`PY tools/make.py scan "<thư mục vào>"` → trạng thái từng video (CHƯA LÀM / đã chuẩn bị / có kịch bản / XONG)
và sản phẩm đã ghép. Video "CHƯA GHÉP": tự ghép bằng cách so sheet với ảnh sản phẩm; vẫn không được thì gom lại
hỏi người dùng MỘT lần ở cuối, làm các video khác trước.

## Bước 2 — Chuẩn bị (tuần tự, chạy nền)

Với mỗi video chưa có `clip.json`: `PY tools/make.py new "<video>" --product ... --out ...`.
Chạy bằng lệnh nền (run_in_background), từng video một, vì grade + Whisper dùng hết CPU.

## Bước 3 — Đề bài

Với mỗi dự án: `PY tools/make.py plan "work/<...>"`. Đề bài bốc **lần lượt** (không song song) để bộ chống
lặp thấy đề bài trước. Tạm ghi đề bài vào lịch sử ngay sau khi bốc: `PY tools/variety.py log "work/<...>"`
(render sẽ ghi lại lần nữa, không sao).

## Bước 4 — Viết kịch bản (giao subagent)

Mỗi video một subagent (Agent, general-purpose), tối đa 3 chạy cùng lúc. Brief cho subagent:
- đường dẫn dự án, yêu cầu đọc `.claude/skills/edit-video-ban-hang/SKILL.md` mục "Luật bất di bất dịch",
  `nhanh/kich-ban.md`, `nhanh/edit.md` (+ `nhanh/video-co-thoai.md` nếu có thoại), `plan.json`, `clip.json`,
  xem `sheet*.jpg`, rồi ghi `script.json` và chạy `PY tools/policy_check.py <script.json>` đến khi sạch;
- KHÔNG render (render để luồng chính chạy tuần tự);
- trả về: hook đã viết, độ dài ước tính, cảnh báo.

## Bước 5 — Render tuần tự

`PY tools/make.py render-all "<thư mục vào>"` (chạy nền) hoặc từng `render`. Lỗi ở video nào → sửa script.json
video đó (tự sửa theo thông báo lỗi), chạy lại; không chặn các video khác.

## Bước 6 — Kiểm tra mẫu

Chạy `make.py check` và xem `check.jpg` cho mọi video nếu ≤ 10 video; nhiều hơn thì kiểm 1/5 số video (ngẫu nhiên)
+ mọi video có cảnh báo. `PY tools/variety.py stats` để chắc không nguyên liệu nào bị dùng quá dày.

## Bước 7 — Báo cáo

Bảng tổng (video → file ra, độ dài, cách dựng, hook), danh sách lỗi, danh sách sản phẩm thiếu logo/thông tin.
