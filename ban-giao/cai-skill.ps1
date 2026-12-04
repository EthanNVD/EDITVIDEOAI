# Cài skill "lam-video-tron-goi" cho Claude Code (skill cá nhân, gọi được từ mọi thư mục).
# Chạy từ thư mục dự án:  powershell -ExecutionPolicy Bypass -File .\ban-giao\cai-skill.ps1
# Chuyển thư mục dự án sang chỗ khác -> chạy lại lệnh này.
$ErrorActionPreference = 'Stop'
$goc = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$mau = Join-Path $PSScriptRoot 'skill-tron-goi\SKILL.md'
$dich = Join-Path $env:USERPROFILE '.claude\skills\lam-video-tron-goi'
New-Item -ItemType Directory -Force $dich | Out-Null
$noiDung = [IO.File]::ReadAllText($mau, [Text.Encoding]::UTF8).Replace('{{GOC}}', $goc)
[IO.File]::WriteAllText((Join-Path $dich 'SKILL.md'), $noiDung, (New-Object Text.UTF8Encoding $false))
Write-Host "Đã cài skill lam-video-tron-goi -> $dich"
Write-Host "Dự án: $goc"
Write-Host "Dùng trong Claude Code (mở lại phiên): /lam-video-tron-goi <thư mục video>"
