# Brief giao viết kịch bản cho subagent (lô ≥ 6 video)

Mỗi nhóm 3 video = 3 lần gọi Agent (general-purpose) **trong cùng một tin nhắn** để chạy song song. Thay `<DA>` bằng
đường dẫn dự án thật (vd `work/02_Quan_Au_Nam_Cheo_Day_81_T/2aoborgvgebg4wy084uxgwtl8wbg5mukn1hudgfg`). Chép nguyên
văn khối dưới vào `prompt`:

```
Viết kịch bản video bán hàng cho dự án <DA> trong repo D:\EDITVIDEOAI (thư mục gốc hiện tại).
Python: .venv\Scripts\python.exe. KHÔNG render, KHÔNG sửa file nào ngoài <DA>/script.json.

Đọc theo thứ tự:
1. .claude/skills/lam-video/SKILL.md — mục "LUẬT CHO NGƯỜI CHẠY", "CHUẨN CỐ ĐỊNH" và BƯỚC 5 (5.1–5.9). Làm đúng 5.1–5.9.
2. .claude/skills/lam-video/vi-du.md — ví dụ chuẩn và khung trống.
3. <DA>/plan.json (đề bài), <DA>/clip.json (info = thông tin sản phẩm thật, doan_lien), xem mọi <DA>/sheet*.jpg.
4. Nếu plan.json có script_style_file: đọc file đó.
5. Nếu cùng thư mục sản phẩm (work/<sp>/*) đã có script.json khác: đọc để KHÔNG lặp câu hook/CTA.
6. .claude/skills/lam-video/bai-hoc.md — mục "Đề bài" và "Kịch bản": lỗi đã gặp, tránh lặp lại.

KÊNH (plan.json → kenh): xem sheet. Không người mặc → macarthur; có người mặc/đứng → review. Sai thì chạy
.venv\Scripts\python.exe tools\make.py kenh "<DA>" khong-nguoi|nguoi rồi đọc lại plan.json. Edit đúng kiểu kênh
(bảng ở SKILL.md mục 5.1b); giọng văn theo script_style_file, xưng "mình", gọi "anh em" (không "các anh").
Độ dài theo target_seconds kể cả khi video gốc ngắn hơn (dùng lại cảnh, đổi zoom/focus).

Luật cứng: không bịa (chỉ info + thấy rõ trên sheet), viết "nguyen_lieu" TRƯỚC lời, mỗi ý có dữ kiện + cảnh khớp,
số trong speak viết bằng chữ, tiếng Anh giữ chính tả gốc, không chào hỏi, không tên nền tảng, câu cuối có
"giỏ hàng góc trái" + overlay cta, voice = {"engine":"clonevoice","voice":"Minh Quân","speed":1.0,"steps":32}.

Ghi <DA>/script.json rồi chạy:  .venv\Scripts\python.exe tools\make.py soat "<DA>"
Sửa đến khi không còn dòng "LỖI" và "Ước độ dài" nằm trong target_seconds của plan.json.

Trả về đúng 5 dòng:
KÊNH: <macarthur|review> (<giữ nguyên | đã sửa vì …>)
HOOK: <câu hook>
ĐỘ DÀI: <ước độ dài từ soat> (đề bài <a>–<b>s)
CẢNH BÁO CÒN LẠI: <tóm tắt hoặc "không">
LỖI MỚI: <lỗi gặp mà sổ bài học chưa có (đề bài vô lý, soát báo cùng LỖI ≥ 2 lần…) hoặc "không">
```

## Sau khi nhóm trả về (bạn — Claude chính — làm)

1. Với mỗi dự án: chạy `make.py soat "<DA>"` một lần nữa (đừng tin báo cáo, tự kiểm).
2. Mở `<DA>/script.json`, đọc lướt từng câu `speak`, đối chiếu `clip.json → info`: câu nào nói điều không có trong
   info và không thấy trên sheet → xoá/sửa câu đó, soát lại.
3. Dòng "LỖI MỚI" khác "không" → ghi vào `bai-hoc.md` ở BƯỚC 9.
4. Xong mới gọi nhóm tiếp theo. Dây chuyền tự lồng giọng các script vừa đạt trong lúc nhóm sau viết.
