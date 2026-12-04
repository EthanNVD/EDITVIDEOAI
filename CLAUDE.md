# EDITVIDEOAI — edit video bán hàng ngắn tự động

> Agent mới nhận dự án (bàn giao zip): đọc `HUONG-DAN-AGENT.md` trước — cài đặt, quy trình A→Z, tạo skill trọn gói.

- **Làm video: dùng skill `/lam-video`** (`.claude/skills/lam-video/SKILL.md`) — quy trình từng bước từ thư mục video
  thô + file link → video cuối. Luật chi tiết + thư viện: `.claude/skills/edit-video-ban-hang/SKILL.md` (+ `nhanh/`).
- Lệnh: `.venv\Scripts\python.exe tools\make.py <kiem-tra|lo|soat|lay-sp|new|plan|giong|render|render-all|check|setup>`
  từ thư mục gốc. Cả lô: `make.py lo "<thư mục>"`, rồi `lo "<thư mục>" --day-chuyen` (chạy nền) trong lúc viết kịch bản.
- **Soát mọi script.json bằng `make.py soat <work/...>` trước khi lồng giọng** (độ dài, số, cảnh, CTA, từ cấm).
- **Tự học:** đọc sổ bài học `.claude/skills/lam-video/bai-hoc.md` trước khi chạy; có lỗi thì `make.py bai-hoc` rồi
  ghi bài học (lam-video BƯỚC 9). Máy tự ghi lỗi vào `work/_nhat-ky-loi.jsonl` (không lưu git).
- Thông tin sản phẩm: `SanPham/<NN_slug>/thong_tin_san_pham.md` + `anh_san_pham.jpg` (+ `logo.png` nếu có),
  tạo bằng skill `lay-thong-tin-san-pham`. Sản phẩm đã có (bảng `SanPham/DANH-SACH.md`, so link/`link_khac`/mã sản
  phẩm) thì KHÔNG lấy lại, không viết lại thông tin — `make.py lay-sp`/`lo` tự bỏ qua. `SanPham/` được lưu trong git.
- Chuẩn shop (không tự đổi): giọng **Minh Quân** `{"engine":"clonevoice","voice":"Minh Quân","speed":1.0,"steps":32}`
  (shop chọn 04/12/2026; ~4,85 đơn vị/giây, chậm hơn Giọng Shop cũ ~29 % → kịch bản ngắn hơn), ĐỌC LIỀN theo cụm ~14 s
  rồi chia câu theo chỗ ngắt hơi (`tts.say_take`; nhận dạng lời kiểm tra sót chữ, sót thì đọc lại). Không đọc từng câu
  rồi ghép (nghe ngang, cụt); không đọc cả bài 50 s một lần (engine đọc sót cả cụm câu — đo 04/12/2026);
  video thô tắt tiếng (không nhận dạng lời, ghép sản phẩm bằng hình); chỉnh màu TẮT (`thu-vien.json → chinh_mau`);
  có mặt người OK; tiếng Anh viết chính tả gốc; chữ ít, không SFX; không tên nền tảng.
  Giọng mặc định đặt MỘT chỗ: `playbook/thu-vien.json → giong_mac_dinh` (variety ghi vào đề bài, soát coi là chuẩn).
  Giọng tùy chọn (chỉ khi shop bảo): `Giọng Shop` (speed 1.34), `Adam` (`assets/voices/`).
- **Luôn lồng giọng** (không làm video không lời). Độ dài theo GIỌNG ĐỌC: đề bài bốc ngẫu nhiên khoảng 6 s trong
  30–49 s, không theo độ dài video gốc (gốc ngắn thì dùng lại cảnh, đổi zoom/điểm giữ). Không bịa: khung kịch bản cần
  giá / độ bền / trải nghiệm dùng thật chỉ được bốc khi thông tin có dữ kiện đó.
- **2 kiểu EDIT theo 2 kênh** (shop 04/12/2026): video thô KHÔNG có người mặc (bày phẳng, tay sờ vải, mở hộp) →
  **kiểu MAC ARTHUR** (style `voice-quy-ong`); CÓ người mặc/người đứng → **kiểu review** (style `voice-nang-dong`).
  Chỉ cách edit cố định theo kênh; **giọng văn linh hoạt** giữa các giọng văn ở cả 2 kênh, luôn xưng "mình", gọi
  "anh em" (không "các anh"). Máy tự dò bằng mặt người (`tools/kenh.py`); người mặc không lộ mặt thì xem sheet và
  sửa `make.py kenh <work/...> nguoi|khong-nguoi`. Cấu hình: `playbook/thu-vien.json → kenh`.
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
