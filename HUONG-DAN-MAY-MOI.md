# Cài dự án sang máy khác (Windows)

Git chỉ chứa mã, skill, thư viện, thông tin sản phẩm, video thô (`VIDEO THO/`) và kịch bản (`work/**/script.json`).
Những thứ nặng / tự tạo lại được thì KHÔNG có trong git: `.venv`, `runtime/` (model giọng ~1,6 GB),
`hf/node_modules`, `work/**` video trung gian, `dau-ra/`, video mẫu tải của kênh khác, `_thamkhao/`.

## 1. Cài phần mềm (một lần)

- Git, Python **3.12**, Node.js ≥ 20, ffmpeg ≥ 7 (bản full có libass, thêm vào PATH).
- Máy có **RX 580**: cài driver AMD Adrenalin mới (có Vulkan). Kiểm tra: `vulkaninfo --summary` phải thấy
  `Radeon RX 580`.

## 2. Lấy dự án

Nên đặt đúng `D:\EDITVIDEOAI` (một số kịch bản ghi đường ra `D:/EDITVIDEOAI/dau-ra/...`).

**Cách A — từ file `EDITVIDEOAI.bundle`** (không cần GitHub ở máy cũ; chép file qua USB / Google Drive / Zalo):
chép file vào `D:\`, rồi:

```powershell
git clone D:\EDITVIDEOAI.bundle D:\EDITVIDEOAI
```

Muốn đưa lên GitHub từ máy mới (đăng nhập GitHub ở máy mới):

```powershell
cd D:\EDITVIDEOAI; gh auth login --web; git remote remove origin; gh repo create EDITVIDEOAI --private --source . --push
```

**Cách B — từ GitHub** (khi repo đã có trên GitHub):

```powershell
git clone <URL repo> D:\EDITVIDEOAI
```

```powershell
cd D:\EDITVIDEOAI; py -3.12 -m venv .venv; .venv\Scripts\pip install -r requirements.txt
```

```powershell
npm install --prefix hf
```

```powershell
.venv\Scripts\python.exe tools\make.py setup; .venv\Scripts\python.exe tools\setup_runtime.py
```

`setup` chép phông Segoe/Arial từ Windows, tạo SFX, tải model dò mặt. `setup_runtime.py` tải engine giọng
(Vulkan + CPU), model OmniVoice và giọng mẫu "Quốc Bảo" vào `runtime/`.

Tuỳ chọn, dự án tham khảo gốc:

```powershell
git clone https://github.com/EthanNVD/edit-video-affiliate2 _thamkhao\edit-video-affiliate2
```

## 3. Cho giọng đọc chạy bằng RX 580

Engine giọng mặc định dùng Vulkan, GPU số 0. Máy vừa có card onboard vừa có RX 580 thì RX 580 thường là số 1:

```powershell
vulkaninfo --summary
```

Xem RX 580 là `GPU0` hay `GPU1`, rồi đặt (một lần, mở lại terminal/Claude sau khi đặt):

```powershell
[Environment]::SetEnvironmentVariable('EDITVIDEO_TTS_DEVICE','1','User')
```

Muốn ép chạy CPU: `EDITVIDEO_TTS_BACKEND=cpu`; số luồng CPU: `EDITVIDEO_TTS_THREADS`.

## 4. Render lại 3 video lồng voice đã có kịch bản

Kịch bản đã nằm sẵn trong `work/.../script.json`; chỉ cần tạo lại `master.mp4` (chuẩn hoá + chỉnh màu) rồi dựng:

```powershell
.venv\Scripts\python.exe tools\make.py scan "VIDEO THO"
```

Với từng video trong `VIDEO THO` (ghép sản phẩm đọc từ `VIDEO THO\ghep-san-pham.json`):

```powershell
.venv\Scripts\python.exe tools\make.py new "VIDEO THO\<tên video>.mp4"
```

```powershell
.venv\Scripts\python.exe tools\make.py render-all "VIDEO THO"
```

Kết quả: `dau-ra\long-voice\<sản phẩm>\<clip>.mp4` + `.txt` (caption, hashtag).

## 5. Đồng bộ giữa hai máy

Làm xong trên một máy:

```powershell
git add -A; git commit -m "mô tả thay đổi"; git push
```

Máy kia trước khi làm:

```powershell
git pull
```

Video ra (`dau-ra/`) không lên git — chép bằng USB / Google Drive nếu cần.
