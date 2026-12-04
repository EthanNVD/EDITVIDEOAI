# EDITVIDEOAI — tự động làm video bán hàng 9:16

Bỏ vào một thư mục **video thô (tắt tiếng) + file link sản phẩm** → ra video bán hàng dọc 30–49 s: kịch bản mới
theo thông tin sản phẩm thật, lồng giọng **Minh Quân** (giọng clone chính của shop), dựng cắt theo lời, logo hãng, mũi tên
giỏ hàng, caption + hashtag. Claude Code viết kịch bản; máy lo phần còn lại.

```
VIDEO THO/                          dau-ra/VIDEO THO/
├─ video1.mp4          /lam-video   ├─ 02_Quan_Au_.../video1.mp4  (+ .txt caption, link, ảnh, thông tin)
├─ video2.mp4        ───────────►   ├─ 03_Ao_So_Mi_.../video2.mp4
└─ linksanpham.txt                  └─ tong-ket.md
```

> **Giao cho agent AI** (Claude Code, Codex, Cursor…): bảo agent đọc [`HUONG-DAN-AGENT.md`](HUONG-DAN-AGENT.md) — cài
> đặt, quy trình từ nghiên cứu sản phẩm đến video cuối, và tạo skill trọn gói (`ban-giao/`).

## Cài trên máy mới (Windows 10/11)

Cần: GPU có Vulkan (AMD/NVIDIA/Intel, ≥ 4 GB VRAM nên có), ~6 GB ổ trống, mạng để tải ~2 GB.

1. Cài [Claude Code](https://claude.com/claude-code) (app desktop hoặc CLI) và Git nếu chưa có.
2. Lấy dự án (nên đặt đúng `D:\EDITVIDEOAI`; đặt chỗ khác vẫn chạy):

```powershell
git clone https://github.com/EthanNVD/EDITVIDEOAI.git D:\EDITVIDEOAI
```

3. Cài mọi thứ bằng một lệnh (Python 3.12, Node, thư viện, ffmpeg GPU, engine + model giọng đã ghim phiên bản):

```powershell
cd D:\EDITVIDEOAI; powershell -ExecutionPolicy Bypass -File .\cai-dat.ps1
```

Cuối lệnh phải thấy `SẴN SÀNG`. Kiểm tra lại bất cứ lúc nào:

```powershell
.venv\Scripts\python.exe tools\make.py kiem-tra
```

Máy có cả card onboard và card rời: xem `HUONG-DAN-MAY-MOI.md` mục 3 để chọn đúng GPU cho giọng.

## Dùng

Mở Claude Code ở thư mục dự án, gõ:

```
/lam-video D:\EDITVIDEOAI\VIDEO THO
```

Claude làm theo `.claude/skills/lam-video/SKILL.md`: kiểm tra máy → lấy thông tin sản phẩm từ link → ghép video với
sản phẩm → mở dây chuyền → viết kịch bản từng video (mỗi bản được `make.py soat` kiểm trước) → máy tự lồng giọng +
dựng → Claude soát ảnh kiểm tra → báo cáo. Quy trình viết từng bước, có ví dụ và lệnh soát tự động, nên các model
nhẹ hơn (Sonnet, Opus effort thấp) cũng làm đúng.

Tốc độ đo trên máy shop (i5-10400F, RX 580 4 GB): lồng giọng ~2 phút/video (nút cổ chai, một hàng GPU), dựng
~25 s/video chạy chồng lên; 30 video ≈ 60 phút.

## Chuẩn của shop (đã cài sẵn)

| | |
|---|---|
| Giọng | Minh Quân (`assets/voices/minh-quan`), speed 1.0, 32 bước, đọc liền theo cụm ~14 s rồi nhận dạng lời kiểm tra sót chữ (đọc lại tối đa 3 lần) — ~4,85 đơn vị/giây, ngân sách ≈ số giây × 4,3 âm tiết. Giọng tùy chọn: Giọng Shop (speed 1.34), Adam |
| Model giọng | OmniVoice Q8 + audio.cpp v0.9.1, tải đúng bản ghim (kiểm sha256) bởi `tools/setup_runtime.py` |
| Kiểu dựng | 2 kiểu theo 2 kênh, máy tự chọn theo video thô: **không có người mặc** (bày phẳng, tay sờ vải, mở hộp) → kiểu **MAC ARTHUR** (`voice-quy-ong`, sang, chậm, tiêu đề tên hãng); **có người mặc** → kiểu **review** (`voice-nang-dong`, chữ hiện từng từ). Chỉ cách edit cố định theo kênh; giọng văn linh hoạt, xưng "mình" – "anh em". Luôn lồng giọng, độ dài ngẫu nhiên 30–49 s theo giọng đọc. Sửa tay: `make.py kenh <work/...> nguoi\|khong-nguoi` |
| Video | 9:16, 30–49 s, nén GPU (AMD AMF / NVIDIA NVENC), tự về CPU khi GPU lỗi |
| Nội dung | không bịa (chỉ thông tin sản phẩm + điều thấy trong video), số đọc bằng chữ, tiếng Anh đúng chính tả, không tên nền tảng, chữ ít, không SFX |
| Chỉnh màu | đang tắt (`playbook/thu-vien.json → chinh_mau: true` để bật) |

## Cấu trúc

| Thư mục | Chứa |
|---|---|
| `.claude/skills/lam-video/` | **quy trình chạy** + **sổ bài học tự học** (`bai-hoc.md`) + ví dụ + brief subagent |
| `.claude/skills/edit-video-ban-hang/` | bộ luật chi tiết, nhánh kịch bản/edit/hàng loạt/học từ mẫu |
| `.claude/skills/lay-thong-tin-san-pham/` | lấy tên + ảnh sản phẩm từ link |
| `tools/` | `make.py` (lệnh chính), `lo.py` (lô + dây chuyền), `kenh.py` (chọn kiểu dựng theo kênh), `render.py`, `tts.py`, `soat_kich_ban.py`, `kiem_tra.py`, `gpu.py`, `nhat_ky.py` (nhật ký lỗi để tự học) |
| `playbook/`, `edit-library/`, `recipes/`, `styles/`, `hf/templates/` | thư viện: hook, khung kịch bản, cách dựng, phong cách, thẻ hiệu ứng |
| `assets/` | phông, nhạc, mẫu giọng (Minh Quân, Giọng Shop, Adam), model dò mặt |
| `SanPham/` | mọi sản phẩm đã làm: thông tin, ảnh, link (`meta.json`), logo — bảng tổng [`SanPham/DANH-SACH.md`](SanPham/DANH-SACH.md). Sản phẩm đã có thì lần sau không lấy lại |
| `VIDEO THO/` | lô video mẫu để chạy thử |
| `work/` | dự án từng video (chỉ json được lưu trong git) |
| `dau-ra/`, `runtime/`, `.venv/` | sinh ra khi chạy — không có trong git |

## Có gì trong repo, cái gì tự tải

Repo chứa **toàn bộ quy trình**: skill Claude (`.claude/skills`), công cụ, thư viện cách dựng/kịch bản/phong cách,
mẫu giọng, mọi sản phẩm đã làm (`SanPham/`), json kịch bản + đề bài + lịch sử chống lặp của mọi video đã làm
(`work/`), lô mẫu `VIDEO THO/` để chạy thử. Clone về + chạy `cai-dat.ps1` là dùng được ngay.

| Không có trong repo | Vì sao | Lấy lại |
|---|---|---|
| `runtime/` (model + engine giọng, ffmpeg, ~2 GB) | quá nặng | `cai-dat.ps1` → `tools/setup_runtime.py` (bản ghim, kiểm sha256) |
| `.venv/`, `hf/node_modules/` | thư viện | `cai-dat.ps1` |
| Phông Segoe UI / Arial | bản quyền Microsoft | `make.py setup` chép từ `C:\Windows\Fonts` |
| `mau/video/`, lời chép video kênh khác | bản quyền của kênh khác | chỉ giữ bản phân tích (`mau/kenh/`, `edit-library/kenh-mau/`) |
| Video thô các lô (vd `LIVESTREAM/`), `dau-ra/` (video thành phẩm), ảnh lưới `work/**/*.jpg` | nặng, máy tự tạo lại | thả thư mục video vào máy mới rồi `/lam-video` |

## Lưu ý giấy phép

Model giọng OmniVoice theo giấy phép **CC-BY-NC** (phi thương mại) — xem điều khoản của model trước khi dùng cho
mục đích thương mại. Mẫu giọng (`assets/voices/*/reference.wav`) phải là giọng shop có quyền dùng; không dùng để giả
giọng người khác.
