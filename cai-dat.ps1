# Cài EDITVIDEOAI trên máy Windows mới (chạy một lần, ~10–20 phút tuỳ mạng; tải ~2 GB).
# Trong PowerShell, tại thư mục dự án:
#   powershell -ExecutionPolicy Bypass -File .\cai-dat.ps1
# Chạy lại bao nhiêu lần cũng được: bước nào đã xong thì bỏ qua.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Buoc($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Co($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Lam-Moi-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Cai-Winget($id, $ten) {
    if (-not (Co 'winget')) {
        throw "Thiếu $ten và máy không có winget. Cài $ten bằng tay rồi chạy lại file này."
    }
    Write-Host "  cài $ten bằng winget ($id) — có thể hỏi đồng ý điều khoản, bấm Y"
    winget install -e --id $id
    Lam-Moi-Path
}

function Tim-Python312 {
    # py launcher: mọi bản 3.12 đã đăng ký (python.org, Astral/uv, StabilityMatrix…)
    if (Co 'py') {
        foreach ($l in (py -0p 2>$null)) {
            if ("$l" -match '3\.12' -and "$l" -match '([A-Za-z]:\\.+?python\.exe)') { return $Matches[1] }
        }
    }
    foreach ($c in 'python3.12', 'python') {
        $g = Get-Command $c -ErrorAction SilentlyContinue
        if ($g -and ("$(& $g.Source --version 2>&1)" -match '3\.12')) { return $g.Source }
    }
    return $null
}

Buoc '1/6 Phần mềm nền: Git, Python 3.12, Node.js'
if (-not (Co 'git')) { Cai-Winget 'Git.Git' 'Git' }
$PY = Tim-Python312
if (-not $PY) { Cai-Winget 'Python.Python.3.12' 'Python 3.12'; $PY = Tim-Python312 }
if (-not $PY) { throw 'Không tìm thấy Python 3.12 sau khi cài — mở lại PowerShell rồi chạy lại file này.' }
if (-not (Co 'node')) { Cai-Winget 'OpenJS.NodeJS.LTS' 'Node.js LTS' }
Write-Host "  git: $(git --version)"; Write-Host "  python: $(& $PY --version) ($PY)"; Write-Host "  node: $(node --version)"

Buoc '2/6 Môi trường Python (.venv) + thư viện'
if (-not (Test-Path '.venv\Scripts\python.exe')) { & $PY -m venv .venv }
& .venv\Scripts\python.exe -m pip install --upgrade pip --quiet
& .venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'pip install lỗi — xem dòng lỗi ở trên' }

Buoc '3/6 HyperFrames (thẻ hiệu ứng, Node)'
if (Test-Path 'hf\package-lock.json') { npm ci --prefix hf } else { npm install --prefix hf }
if ($LASTEXITCODE -ne 0) { throw 'npm lỗi — xem dòng lỗi ở trên' }

Buoc '4/6 Phông, nhạc/SFX, model dò mặt'
& .venv\Scripts\python.exe tools\make.py setup

Buoc '5/6 ffmpeg GPU + engine giọng + model OmniVoice (bản ghim, kiểm sha256) — tải ~2 GB'
& .venv\Scripts\python.exe tools\setup_runtime.py
if ($LASTEXITCODE -ne 0) { throw 'setup_runtime lỗi (thường do mạng) — chạy lại file này' }

Buoc '6/6 Kiểm tra'
& .venv\Scripts\python.exe tools\make.py kiem-tra
if ($LASTEXITCODE -eq 0) {
    Write-Host "`nXONG. Mở Claude Code tại thư mục này và gõ:  /lam-video <thư mục video thô>" -ForegroundColor Green
} else {
    Write-Host "`nCòn thiếu — làm theo các dòng THIẾU ở trên rồi chạy lại file này." -ForegroundColor Yellow
}
