# HƯỚNG DẪN CHO AGENT — đọc file này trước tiên

Bạn (agent AI: Claude Code, Codex, Cursor, Gemini CLI…) vừa được giao thư mục **EDITVIDEOAI**. Đây là dây chuyền
tự động làm **video bán hàng dọc 9:16 (30–49 s)** cho shop thời trang: từ **link sản phẩm + video thô tắt tiếng** ra
**video có lồng giọng, dựng cắt theo lời, logo hãng, mũi tên giỏ hàng, caption + hashtag**.

Đọc xong file này bạn phải làm được 3 việc:
1. Cài máy và kiểm tra máy chạy được (mục 2).
2. Chạy trọn quy trình từ nghiên cứu sản phẩm đến video cuối (mục 3–5).
3. Tạo **một skill/lệnh** để người dùng chỉ cần đưa thư mục là ra video (mục 7).

Ngôn ngữ làm việc với người dùng: **tiếng Việt**, ngắn gọn.

---

## 1. Phân việc: máy làm gì, agent làm gì

| Máy (lệnh Python, tự động) | Agent (bạn) |
|---|---|
| tải tên + ảnh sản phẩm từ link, chống làm trùng | **viết `thong_tin_san_pham.md`** từ tên + ảnh (không bịa) |
| cắt video thô thành ảnh lưới, dò chỗ cắt gốc, dò có người mặc hay không | **ghép video ↔ sản phẩm** bằng mắt (khi lô có ≥ 2 sản phẩm) |
| bốc đề bài sáng tạo ngẫu nhiên, chống lặp (`plan.json`) | **viết kịch bản `script.json`** theo đề bài |
| soát kịch bản (`make.py soat`), lồng giọng clone (GPU), dựng, nén GPU | **sửa kịch bản đến khi soát sạch**, xem ảnh kiểm tra |
| xuất mp4 + caption + tổng kết | **báo cáo** cho người dùng |

Nguyên tắc vàng: **không bịa**. Mọi chi tiết nói trong video phải có trong thông tin sản phẩm hoặc thấy rõ trên ảnh
lưới. Không có giá thì không nói giá, không có số đã bán thì không nói.

## 2. Cài đặt (Windows 10/11, làm một lần)

Cần: GPU có Vulkan (AMD/NVIDIA/Intel, nên ≥ 4 GB VRAM), ~6 GB ổ trống, mạng (~2 GB tải về).

1. Giải nén zip, nên đặt đúng `D:\EDITVIDEOAI` (đặt chỗ khác vẫn chạy — đường dẫn trong `work/*.json` tự dò lại).
2. Mở PowerShell tại thư mục đó, chạy:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\cai-dat.ps1
   ```
   Tự cài Git/Python 3.12/Node (winget), `.venv`, HyperFrames, phông, model dò mặt, ffmpeg GPU, engine + model
   giọng (bản ghim, kiểm sha256). Lỗi mạng giữa chừng: chạy lại, bước đã xong được bỏ qua.
3. Kiểm tra — dòng cuối phải là `SẴN SÀNG`:
   ```powershell
   .venv\Scripts\python.exe tools\make.py kiem-tra
   ```
   Có dòng `THIẾU` → chạy đúng lệnh ghi sau `→`. Máy 2 card (onboard + rời): xem `HUONG-DAN-MAY-MOI.md` mục 3.
4. Chạy thử lô mẫu (3 video đã có kịch bản, ~7 phút): `.venv\Scripts\python.exe tools\make.py lo "VIDEO THO"`
   → thành phẩm ở `dau-ra\VIDEO THO\`.

Zip KHÔNG chứa (tự tải/tạo khi cài): `runtime/` (model giọng + ffmpeg), `.venv/`, `hf/node_modules/`, `dau-ra/`.
Zip không có lịch sử git; muốn cập nhật bản mới: `git clone https://github.com/EthanNVD/EDITVIDEOAI.git`.

Mọi lệnh chạy từ **thư mục gốc dự án** bằng `.venv\Scripts\python.exe` (gọi tắt `PY`), không dùng python hệ thống.

## 3. Quy trình A → Z (tổng quan)

```
<LÔ>/ (video thô .mp4 + linksanpham.txt)
  │
  ├─ B1  PY tools\make.py kiem-tra                         máy sẵn sàng?
  ├─ B2  PY tools\make.py lo "<LÔ>"                        máy: link → SanPham/, chuẩn bị video, ghép, đề bài
  │        └─ in "VIỆC CHO CLAUDE" → agent làm:
  │             • B3 nghiên cứu sản phẩm: viết SanPham/<sp>/thong_tin_san_pham.md (+ logo.png)
  │             • B4 ghép video ↔ sản phẩm: <LÔ>/ghep-san-pham.json
  │           → chạy lại lệnh B2 đến khi chỉ còn "Viết kịch bản …"
  ├─ B5  PY tools\make.py lo "<LÔ>" --day-chuyen           CHẠY NỀN: script nào soát sạch → lồng giọng → dựng
  ├─ B6  agent viết work/<sp>/<clip>/script.json  →  PY tools\make.py soat "<DA>"  (lặp đến hết LỖI)
  ├─ B7  agent xem work/<sp>/<clip>/check.jpg (8 khung thành phẩm), sai thì sửa script → máy tự dựng lại
  └─ B8  báo cáo từ dau-ra/<LÔ>/tong-ket.md
```

| Bước | Ai | Lệnh / việc | Vào | Ra |
|---|---|---|---|---|
| Nghiên cứu sản phẩm | máy + agent | `make.py lay-sp` (hoặc tự trong `lo`), skill `lay-thong-tin-san-pham` | link trong `.txt` | `SanPham/<NN_slug>/meta.json`, `anh_san_pham.jpg`, `thong_tin_san_pham.md`, `logo.png` |
| Chuẩn bị video | máy | `make.py new` (tự trong `lo`) | video thô | `work/<sp>/<clip>/clip.json`, `sheet*.jpg` (2 ô/giây) |
| Chọn kênh | máy, agent soát | `make.py kenh <DA> nguoi\|khong-nguoi` | sheet | `kenh` trong `clip.json`/`plan.json` |
| Đề bài | máy | `make.py plan <DA>` (tự trong `lo`) | `clip.json` + thư viện | `plan.json` |
| Kịch bản | agent | viết theo `lam-video/SKILL.md` bước 5 | `plan.json`, `clip.json`, sheet | `script.json` |
| Soát | máy | `make.py soat <DA>` | `script.json` | LỖI / CẢNH BÁO / SẠCH |
| Lồng giọng | máy (GPU) | `make.py giong <DA>` (tự trong dây chuyền) | lời `speak` | cache giọng trong `<DA>` |
| Dựng | máy | `make.py render <DA>` (tự trong dây chuyền) | script + giọng + style | mp4 |
| Kiểm tra | agent | `make.py check <DA>` → xem `check.jpg` | mp4 | đạt / sửa |
| Xuất | máy | tự | | `dau-ra/<LÔ>/<sp>/<clip>.mp4` + `.txt` (caption, hashtag), `link_san_pham.txt`, ảnh, thông tin, `dau-ra/<LÔ>/tong-ket.md` |

**Quy trình chi tiết từng bước (bắt buộc làm theo khi chạy thật): `.claude/skills/lam-video/SKILL.md`.**

### Tự học — quy trình càng chạy càng chuẩn
- **Trước khi chạy:** đọc sổ bài học `.claude/skills/lam-video/bai-hoc.md` (lỗi đã gặp, cách xử lý, cách phòng).
- **Trong lúc chạy:** máy tự ghi mọi lỗi / chỗ phải lùi về dự phòng vào `work/_nhat-ky-loi.jsonl` (`tools/nhat_ky.py`).
- **Sau khi chạy, chỉ khi có lỗi:** `make.py bai-hoc` gom lỗi mới → agent thêm bài học (hoặc tăng "Gặp" bài cũ) →
  `make.py bai-hoc xong`. Một lỗi gặp lần 2 → nâng cấp thành thứ máy tự chặn (soát, đề bài, code), hỏi người dùng
  trước khi sửa code. Chạy chuẩn không lỗi thì không ghi gì.
- Sổ bài học đi theo repo/zip: lỗi học được ở một máy, mọi máy dùng chung.
File đó có dòng "✅ Xong khi" cho từng bước, bảng lỗi thường gặp và cách chạy một video lẻ.

## 4. Nghiên cứu sản phẩm (chi tiết ở `.claude/skills/lay-thong-tin-san-pham/SKILL.md`)

- Sản phẩm **đã có** trong `SanPham/DANH-SACH.md` (trùng link, `link_khac` trong `meta.json`, hoặc mã sản phẩm) →
  KHÔNG lấy lại, KHÔNG viết lại thông tin. `make.py lay-sp`/`lo` tự bỏ qua.
- Link mới: `scripts/fetch_products.ps1` lấy tên đầy đủ + ảnh gốc (TikTok Shop đọc `og_info` lúc chuyển hướng,
  không cần đăng nhập; Shopee/Lazada/web shop đọc thẻ og).
- Agent **xem ảnh** (ảnh bìa sàn thường ghi sẵn chất liệu, ưu điểm) rồi viết `thong_tin_san_pham.md` đúng khung
  trong skill. Không chắc → ghi vào mục **"Chưa lấy được"** (mục này = KHÔNG được nói trong video). Banner khuyến mãi
  theo thời gian: ghi rõ "không nói trong video".
- Logo hãng rõ trên ảnh → cắt ra `logo.png` (video tự gắn góc trên trái).

## 5. Viết kịch bản (phần sáng tạo của agent)

Đọc theo thứ tự: `lam-video/SKILL.md` mục 5.1–5.9 → `lam-video/vi-du.md` (khung + ví dụ thật) → `<DA>/plan.json`
→ `<DA>/clip.json` → mọi `<DA>/sheet*.jpg` → file giọng văn `plan.json → script_style_file`.

Tóm tắt luật cứng:
- **Luôn lồng giọng**. Độ dài theo `plan.json → target_seconds` (cửa sổ 6 s ngẫu nhiên trong 30–49 s), không theo độ
  dài video gốc; gốc ngắn thì dùng lại cảnh, đổi `zoom`/`focus`. Không bao giờ quá 49,5 s.
- Ngân sách lời: số âm tiết ≈ số giây × 4,3 (giọng Minh Quân ~4,85 đơn vị/giây).
- Viết `nguyen_lieu` (đoạn video thấy gì, từ giây nào) TRƯỚC, rồi mỗi ý phải có dữ kiện + cảnh khớp.
- Hook ≤ 16 âm tiết, không chào hỏi. Câu cuối có "giỏ hàng góc trái" + overlay `cta`.
- Xưng **"mình"**, gọi **"anh em"** (KHÔNG "các anh" — soát báo LỖI). Số trong `speak` viết bằng chữ. Tiếng Anh giữ
  chính tả gốc. Không tên nền tảng (TikTok, Shopee…). Từ cấm: `playbook/tu-cam.json`.
- Giọng: `{"engine":"clonevoice","voice":"Minh Quân","speed":1.0,"steps":32}` (đặt một chỗ:
  `playbook/thu-vien.json → giong_mac_dinh`).
- **2 kiểu EDIT theo 2 kênh** (chỉ cách edit cố định, giọng văn linh hoạt):

  | Video thô | Kênh | Style | Cách edit |
  |---|---|---|---|
  | KHÔNG có người mặc (bày phẳng, tay sờ vải, mở hộp) | `macarthur` | `voice-quy-ong` | tiêu đề tên hãng, cảnh chậm ≥ 3,4 s, zoom chậm, nhạc sang; chi tiết trước, toàn thân sau |
  | CÓ người mặc / người đứng | `review` | `voice-nang-dong` | chữ in hoa hiện từng từ, cắt nhịp review; cảnh người mặc là chính |

  Máy dò bằng mặt người; người mặc quay từ cổ xuống máy không thấy → xem sheet, sửa bằng `make.py kenh`.
- Ghi `script.json` → `make.py soat "<DA>"` → sửa đến khi không còn `LỖI` và "Ước độ dài" nằm trong `target_seconds`.
- Lô ≥ 6 video và agent có subagent: giao theo nhóm 3, brief mẫu ở `.claude/skills/lam-video/brief-subagent.md`.

## 6. Bản đồ thư mục

| Đường dẫn | Nội dung |
|---|---|
| `CLAUDE.md`, `AGENTS.md` | luật dự án tóm tắt (agent tự đọc khi mở thư mục) |
| `.claude/skills/lam-video/` | **quy trình chạy** (SKILL.md), **sổ bài học** (bai-hoc.md), ví dụ kịch bản (vi-du.md), brief subagent |
| `.claude/skills/lay-thong-tin-san-pham/` | lấy thông tin sản phẩm từ link (+ `scripts/fetch_products.ps1`) |
| `.claude/skills/edit-video-ban-hang/` | bộ luật đầy đủ + nhánh: kịch bản, edit, hàng loạt, học từ video mẫu |
| `ban-giao/` | **skill trọn gói mẫu** + lệnh cài skill (mục 7) |
| `tools/make.py` | lệnh chính (xem docstring đầu file: mọi lệnh con) |
| `tools/lo.py`, `variety.py`, `kenh.py`, `soat_kich_ban.py`, `tts.py`, `render.py`, `gpu.py`, `kiem_tra.py`, `nhat_ky.py` | lô + dây chuyền, bốc đề bài, chọn kênh, soát, giọng, dựng, chọn phần cứng, kiểm tra máy, nhật ký lỗi (tự học) |
| `playbook/thu-vien.json` | hook, khung kịch bản, CTA, kênh, giọng mặc định, độ dài |
| `playbook/kich-ban/`, `edit-library/`, `recipes/`, `styles/`, `hf/templates/` | giọng văn, cách dựng mẫu, công thức, phong cách dựng, thẻ hiệu ứng |
| `assets/` | phông, nhạc, mẫu giọng (`voices/minh-quan` chính), model dò mặt |
| `SanPham/` | mọi sản phẩm đã làm + bảng `DANH-SACH.md` |
| `work/<sp>/<clip>/` | dự án từng video: `clip.json`, `plan.json`, `script.json`, sheet, check |
| `VIDEO THO/` | lô mẫu để chạy thử |
| `mau/` | chỗ thả video/kịch bản mẫu để học phong cách mới |
| `dau-ra/` | thành phẩm (sinh ra khi chạy) |

Thêm nguyên liệu (hook, khung, phong cách) = thêm dữ liệu vào thư viện, không sửa code.

## 7. Tạo skill chạy trọn quy trình

### Claude Code (khuyên dùng)
Skill đã có sẵn trong `.claude/skills/` — mở Claude Code **tại thư mục dự án** là dùng được ngay:
```
/lam-video D:\duong-dan\thu-muc-video
```
Muốn gọi được **từ bất kỳ thư mục nào** (skill cá nhân, gắn cứng đường dẫn cài đặt), chạy một lần:
```powershell
powershell -ExecutionPolicy Bypass -File .\ban-giao\cai-skill.ps1
```
Lệnh chép `ban-giao/skill-tron-goi/SKILL.md` vào `%USERPROFILE%\.claude\skills\lam-video-tron-goi\`, thay `{{GOC}}`
bằng đường dẫn thư mục dự án hiện tại. Sau đó ở bất kỳ đâu: `/lam-video-tron-goi <thư mục video>`. Chuyển thư mục
dự án sang chỗ khác → chạy lại lệnh này.

### Agent khác (Codex, Cursor, Gemini CLI, Copilot…)
Tạo skill/lệnh/rule theo định dạng của agent đó, nội dung lấy từ `ban-giao/skill-tron-goi/SKILL.md` (thay `{{GOC}}`
bằng đường dẫn tuyệt đối của thư mục dự án). Skill phải:
1. Nhận đầu vào là **thư mục** (video thô + file link) — hoặc chỉ link (chỉ làm bước nghiên cứu sản phẩm).
2. Chạy mọi lệnh từ thư mục dự án bằng `.venv\Scripts\python.exe`.
3. Làm đúng thứ tự `.claude/skills/lam-video/SKILL.md` (BƯỚC 1–8), không tự đổi chuẩn shop.
4. Chỉ được coi là xong khi đạt "Tiêu chí hoàn thành" bên dưới.

Agent không xem được ảnh → không tự ghép video ↔ sản phẩm và không soát `check.jpg` được: báo người dùng làm 2 việc đó.

### Tiêu chí hoàn thành (mọi skill đều phải kiểm)
- `dau-ra/<tên lô>/tong-ket.md` có, liệt kê mọi video.
- Mỗi video thô ghép được sản phẩm có `dau-ra/<lô>/<sp>/<clip>.mp4` dài 30–49,5 s + `<clip>.txt` (caption, hashtag).
- Mọi `script.json` của lô soát `SẠCH` hoặc `KHÔNG CÒN LỖI`.
- Đã xem `check.jpg`: khung đầu khớp hook, có logo (nếu sản phẩm có logo), chữ không tràn, khung cuối có mũi tên.
- Báo cáo: bảng video → file ra → độ dài; video lỗi/chưa ghép + lý do; sản phẩm thiếu logo/thông tin.

### Thử skill vừa tạo
Gọi skill với `VIDEO THO` (lô mẫu, đã có kịch bản) → phải ra 3 mp4 trong `dau-ra\VIDEO THO\` mà không cần viết gì.
Sau đó thử một thư mục thật có video mới + file link để đi qua đủ bước nghiên cứu sản phẩm và viết kịch bản.

## 8. Chuẩn của shop — không tự đổi nếu người dùng không bảo

Giọng Minh Quân (speed 1.0, 32 bước, đọc liền theo cụm ~14 s, nhận dạng lời kiểm tra sót chữ) · luôn lồng giọng ·
video 9:16 30–49 s · video thô tắt tiếng · chỉnh màu tắt · có mặt người OK · chữ trên hình ít, không SFX, không phụ
đề lời đọc · CTA "giỏ hàng góc trái" + mũi tên · không tên nền tảng · tiếng Anh viết chính tả gốc. Giọng tùy chọn chỉ
khi shop bảo: `Giọng Shop` (speed 1.34), `Adam`.

## 9. Hiệu năng và giấy phép

Máy tham chiếu (i5-10400F, RX 580 4 GB, 16 GB RAM): giọng ~2 phút/video (một hàng GPU — chỉ một engine giọng một
lúc), dựng ~25 s/video, 30 video ≈ 60 phút. Nén GPU tự chọn (AMD `h264_amf`, NVIDIA `h264_nvenc`), lỗi thì về CPU
(`EDITVIDEO_ENCODER=x264`).

Model giọng OmniVoice: giấy phép **CC-BY-NC (phi thương mại)** — xem điều khoản trước khi dùng thương mại. Mẫu giọng
trong `assets/voices/` phải là giọng có quyền dùng; không dùng để giả giọng người khác.
