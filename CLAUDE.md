# EDITVIDEOAI — edit video bán hàng ngắn tự động

- Quy trình + luật: `.claude/skills/edit-video-ban-hang/SKILL.md` (đọc trước khi làm video). Các nhánh ở `nhanh/`.
- Lệnh: `.venv\Scripts\python.exe tools\make.py <setup|scan|new|plan|render|render-all|check>` từ thư mục gốc.
- Thông tin sản phẩm: `SanPham/<NN_slug>/thong_tin_san_pham.md` + `anh_san_pham.jpg` (+ `logo.png` nếu có),
  tạo bằng skill `lay-thong-tin-san-pham`.
- Thư viện nguyên liệu (thêm dữ liệu, không sửa code): `playbook/thu-vien.json`, `edit-library/`, `recipes/`,
  `styles/`, `playbook/kich-ban/`, `hf/templates/`, `assets/`. Đồ mẫu để học: `mau/`.
- Dữ liệu sinh ra, không phải mã: `work/`, `dau-ra/`, `runtime/` (model giọng), `.venv/`, `hf/node_modules/`, `_test/`.
- Công cụ: Python 3.12 (.venv), ffmpeg 9.1 (dùng `-fps_mode`, không còn `-vsync`), Node 26 + HyperFrames
  (`hf/`, chạy bằng `npx --prefix hf hyperframes`), faster-whisper, OpenCV (YuNet trong `assets/models`).
- Gốc từ dự án tham khảo `_thamkhao/edit-video-affiliate2` (render, giọng clone, SFX, thư viện cách dựng).
- Máy: i5-7200U, Intel HD 620, 8 GB RAM — render tuần tự, HyperFrames `--workers 1 --low-memory-mode`.
