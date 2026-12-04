# EDITVIDEOAI — edit video bán hàng ngắn tự động

- **Làm video: dùng skill `/lam-video`** (`.claude/skills/lam-video/SKILL.md`) — quy trình từng bước từ thư mục video
  thô + file link → video cuối. Luật chi tiết + thư viện: `.claude/skills/edit-video-ban-hang/SKILL.md` (+ `nhanh/`).
- Lệnh: `.venv\Scripts\python.exe tools\make.py <kiem-tra|lo|soat|lay-sp|new|plan|giong|render|render-all|check|setup>`
  từ thư mục gốc. Cả lô: `make.py lo "<thư mục>"`, rồi `lo "<thư mục>" --day-chuyen` (chạy nền) trong lúc viết kịch bản.
- **Soát mọi script.json bằng `make.py soat <work/...>` trước khi lồng giọng** (độ dài, số, cảnh, CTA, từ cấm).
- Thông tin sản phẩm: `SanPham/<NN_slug>/thong_tin_san_pham.md` + `anh_san_pham.jpg` (+ `logo.png` nếu có),
  tạo bằng skill `lay-thong-tin-san-pham`.
- Chuẩn shop (không tự đổi): Giọng Shop `{"engine":"clonevoice","voice":"Giọng Shop","speed":1.34,"steps":16}`;
  video thô tắt tiếng (không nhận dạng lời, ghép sản phẩm bằng hình); chỉnh màu TẮT (`thu-vien.json → chinh_mau`);
  có mặt người OK; tiếng Anh viết chính tả gốc; chữ ít, không SFX; không tên nền tảng; video 30–49 s.
  Giọng tùy chọn để thử dự án mới (chỉ khi shop bảo): `Adam`, `Minh Quân` (`assets/voices/`, tốc độ gốc 1.0).
- Thư viện nguyên liệu (thêm dữ liệu, không sửa code): `playbook/thu-vien.json`, `edit-library/`, `recipes/`,
  `styles/`, `playbook/kich-ban/`, `hf/templates/`, `assets/`. Đồ mẫu để học: `mau/`.
- Dữ liệu sinh ra, không phải mã: `work/` (trừ json), `dau-ra/`, `runtime/` (model giọng, ffmpeg), `.venv/`,
  `hf/node_modules/`, `_test/`.
- Cài máy mới: `cai-dat.ps1` (xem `README.md`); kiểm tra: `make.py kiem-tra`. Phần cứng tự chọn (`tools/gpu.py`):
  nén GPU (AMD `h264_amf`, NVIDIA `h264_nvenc`; `EDITVIDEO_ENCODER=x264` để về CPU), giọng clone chạy GPU
  (Vulkan/CUDA) — MỘT engine giọng một lúc (card 4 GB chạy 2 engine là sập). Zoom chạy CPU nếu nhanh hơn GPU.
- Công cụ: Python 3.12 (.venv), ffmpeg n9.1 đầy đủ trong `runtime/ffmpeg` (dùng `-fps_mode`, không `-vsync`),
  Node ≥ 20 + HyperFrames (`npx --prefix hf hyperframes`), OpenCV (YuNet trong `assets/models`). faster-whisper chỉ
  dùng khi học từ video mẫu của kênh khác.
- Máy shop hiện tại (04/12/2026): i5-10400F, AMD RX 580 4 GB (Vulkan device 0), 16 GB RAM. Đo: giọng ~2 phút/video
  (16 bước), dựng ~25 s/video, 30 video ≈ 60 phút.
