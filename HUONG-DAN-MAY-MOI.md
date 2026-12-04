# Cài dự án sang máy khác (Windows)

Git chứa: mã, skill Claude, thư viện, thông tin sản phẩm, **mẫu giọng** (`assets/voices/`: Minh Quân chính, Giọng Shop, Adam), video thô
mẫu (`VIDEO THO/`), kịch bản (`work/**/*.json`). KHÔNG có (tự tải/tạo lại): `.venv`, `runtime/` (ffmpeg GPU + engine
+ model giọng ~2 GB, tải đúng bản ghim kiểm sha256), `hf/node_modules`, video trung gian, `dau-ra/`, video kênh khác.

## 1. Lấy dự án

```powershell
git clone https://github.com/EthanNVD/EDITVIDEOAI.git D:\EDITVIDEOAI
```

Không có mạng tới GitHub ở máy cũ: tạo bundle (`git bundle create D:\EDITVIDEOAI.bundle --all`), chép qua USB, rồi
`git clone D:\EDITVIDEOAI.bundle D:\EDITVIDEOAI`.

Đặt thư mục khác `D:\EDITVIDEOAI` vẫn chạy: đường dẫn cũ trong `work/*.json` được tự dò lại theo thư mục dự án.

## 2. Cài một lệnh

```powershell
cd D:\EDITVIDEOAI; powershell -ExecutionPolicy Bypass -File .\cai-dat.ps1
```

Làm lần lượt: Git/Python 3.12/Node (cài bằng winget nếu thiếu) → `.venv` + thư viện → HyperFrames → phông/SFX/model dò
mặt (`make.py setup`) → ffmpeg + engine giọng + model OmniVoice (`setup_runtime.py`; NVIDIA tự tải thêm bản CUDA)
→ `make.py kiem-tra`. Lỗi mạng giữa chừng: chạy lại, bước xong rồi được bỏ qua.

## 3. Chọn GPU cho giọng (máy có 2 card)

Engine giọng dùng Vulkan, GPU số 0. Máy vừa có card onboard vừa có card rời thì card rời thường là số 1:

```powershell
vulkaninfo --summary
```

Xem card rời là `GPU0` hay `GPU1`, rồi đặt (một lần, mở lại terminal/Claude sau khi đặt):

```powershell
[Environment]::SetEnvironmentVariable('EDITVIDEO_TTS_DEVICE','1','User')
```

Ép giọng chạy CPU (rất chậm, chỉ để thử): `EDITVIDEO_TTS_BACKEND=cpu`. Ép nén CPU: `EDITVIDEO_ENCODER=x264`.

## 4. Chạy thử với lô mẫu

Mở Claude Code tại `D:\EDITVIDEOAI`, gõ `/lam-video D:\EDITVIDEOAI\VIDEO THO`. Ba video đã có kịch bản nên máy chỉ
lồng giọng + dựng (~7 phút). Thành phẩm: `dau-ra\VIDEO THO\<sản phẩm>\`.

Hoặc không cần Claude:

```powershell
.venv\Scripts\python.exe tools\make.py lo "VIDEO THO"
```

## 5. Đồng bộ giữa các máy

Làm xong trên một máy:

```powershell
git add -A; git commit -m "mô tả thay đổi"; git push
```

Máy kia trước khi làm:

```powershell
git pull
```

Video ra (`dau-ra/`) không lên git — chép bằng USB / Google Drive nếu cần.
