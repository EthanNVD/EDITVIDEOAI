<#
.SYNOPSIS
  Lay ten + anh san pham tu link (TikTok Shop va cac trang co the og:title/og:image),
  tao moi san pham mot thu muc rieng, luu anh va meta.json.

.PARAMETER Inputs
  Mot hoac nhieu link, hoac duong dan file (.txt/.csv/.md/...) chua link.

.PARAMETER OutDir
  Thu muc goc chua cac thu muc san pham. Mac dinh: <thu muc hien tai>\SanPham

.OUTPUTS
  In ra JSON tom tat: moi link -> status, product_id, folder, title.
  status: ok | da_co (san pham da co thu muc) | thieu_thong_tin | link_video | loi
#>
param(
  [Parameter(Mandatory = $true, ValueFromRemainingArguments = $true)]
  [string[]]$Inputs,
  [string]$OutDir = (Join-Path (Get-Location).Path 'SanPham')
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$TmpDir = Join-Path ([IO.Path]::GetTempPath()) ('fetchprod_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $TmpDir | Out-Null
New-Item -ItemType Directory -Force $OutDir | Out-Null

function Get-UrlsFromInputs([string[]]$items) {
  $urls = New-Object System.Collections.Generic.List[string]
  $rx = 'https?://[^\s"''<>,;|\)\]]+'
  foreach ($it in $items) {
    if ([string]::IsNullOrWhiteSpace($it)) { continue }
    $t = $it.Trim()
    if ($t -notmatch '^https?://' -and (Test-Path -LiteralPath $t -PathType Leaf)) {
      $text = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $t).Path, [Text.Encoding]::UTF8)
      foreach ($m in [regex]::Matches($text, $rx)) { $urls.Add($m.Value.TrimEnd('.')) }
    } else {
      foreach ($m in [regex]::Matches($t, $rx)) { $urls.Add($m.Value.TrimEnd('.')) }
    }
  }
  return @($urls | Select-Object -Unique)
}

function Get-QueryParam([string]$url, [string]$name) {
  $m = [regex]::Match($url, "[?&]$name=([^&#]*)")
  if (-not $m.Success) { return $null }
  return [Uri]::UnescapeDataString($m.Groups[1].Value.Replace('+', ' '))
}

function Get-ProductId([string]$url) {
  foreach ($p in @('/view/product/(\d{8,})', '/product/(\d{8,})', '[?&]product_id=(\d{8,})', '"product_id"\s*:\s*"(\d{8,})"')) {
    $m = [regex]::Match([Uri]::UnescapeDataString($url), $p)
    if ($m.Success) { return $m.Groups[1].Value }
  }
  return $null
}

# Theo redirect tung buoc (khong tu dong follow) de bat duoc URL co og_info truoc khi bi day sang trang login/captcha.
function Resolve-Chain([string]$url) {
  $chain = @($url)
  $cur = $url
  for ($i = 0; $i -lt 6; $i++) {
    $r = & curl.exe -s -o NUL --max-time 20 -A $UA -w '%{http_code}|%{redirect_url}' $cur
    $parts = "$r".Split('|', 2)
    if ($parts.Count -lt 2 -or [string]::IsNullOrEmpty($parts[1])) { break }
    $cur = $parts[1]
    $chain += $cur
    if ($cur -match 'og_info=' -or $cur -match '/login') { break }
  }
  return $chain
}

function Get-OgFromHtml([string]$url) {
  $f = Join-Path $TmpDir ('p_' + [guid]::NewGuid().ToString('N') + '.html')
  & curl.exe -sL --max-time 25 -A $UA -H 'Accept-Language: vi-VN,vi;q=0.9' -o $f $url | Out-Null
  if (-not (Test-Path $f)) { return $null }
  $html = [IO.File]::ReadAllText($f, [Text.Encoding]::UTF8)
  $get = {
    param($prop)
    $m = [regex]::Match($html, "<meta[^>]+(?:property|name)=[""']$prop[""'][^>]*content=[""']([^""']+)[""']", 'IgnoreCase')
    if (-not $m.Success) { $m = [regex]::Match($html, "<meta[^>]+content=[""']([^""']+)[""'][^>]*(?:property|name)=[""']$prop[""']", 'IgnoreCase') }
    if ($m.Success) { return [System.Net.WebUtility]::HtmlDecode($m.Groups[1].Value) } else { return $null }
  }
  $title = & $get 'og:title'
  $image = & $get 'og:image'
  $desc = & $get 'og:description'
  $captcha = ($html -match 'captcha' -and -not $title)
  return [pscustomobject]@{ title = $title; image = $image; description = $desc; captcha = $captcha }
}

function Convert-ToSlug([string]$title) {
  $t = [regex]::Replace($title, '^\s*(\[[^\]]*\]\s*)+', '')
  $t = $t.Replace([char]0x0111, 'd').Replace([char]0x0110, 'D')
  $n = $t.Normalize([Text.NormalizationForm]::FormD)
  $sb = New-Object Text.StringBuilder
  foreach ($c in $n.ToCharArray()) {
    if ([Globalization.CharUnicodeInfo]::GetUnicodeCategory($c) -ne [Globalization.UnicodeCategory]::NonSpacingMark) { [void]$sb.Append($c) }
  }
  $words = ([regex]::Replace($sb.ToString(), '[^A-Za-z0-9]+', ' ')).Trim().Split(' ', [StringSplitOptions]::RemoveEmptyEntries)
  if ($words.Count -eq 0) { return 'San_Pham' }
  return (($words | Select-Object -First 7) -join '_')
}

function Find-ExistingFolder([string]$key) {
  foreach ($d in Get-ChildItem -LiteralPath $OutDir -Directory -ErrorAction SilentlyContinue) {
    $mf = Join-Path $d.FullName 'meta.json'
    if (Test-Path $mf) {
      try { $m = [IO.File]::ReadAllText($mf, [Text.Encoding]::UTF8) | ConvertFrom-Json } catch { continue }
      if ($m.key -eq $key) { return $d.FullName }
    }
  }
  return $null
}

function Get-NextIndex {
  $max = 0
  foreach ($d in Get-ChildItem -LiteralPath $OutDir -Directory -ErrorAction SilentlyContinue) {
    $m = [regex]::Match($d.Name, '^(\d+)_')
    if ($m.Success -and [int]$m.Groups[1].Value -gt $max) { $max = [int]$m.Groups[1].Value }
  }
  return $max + 1
}

function Save-Image([string]$imgUrl, [string]$folder) {
  $candidates = @()
  $m = [regex]::Match($imgUrl, '^(https?://[^~?]+)~tplv-([A-Za-z0-9]+)-')
  if ($m.Success) { $candidates += ($m.Groups[1].Value + '~tplv-' + $m.Groups[2].Value + '-origin-jpeg.jpeg') }
  $candidates += $imgUrl
  foreach ($u in $candidates) {
    $tmp = Join-Path $TmpDir ('img_' + [guid]::NewGuid().ToString('N'))
    $r = & curl.exe -sL --max-time 40 -A $UA -o $tmp -w '%{http_code}|%{content_type}|%{size_download}' $u
    $p = "$r".Split('|')
    if ($p.Count -ge 3 -and $p[0] -eq '200' -and $p[1] -like 'image/*' -and [int64]$p[2] -gt 2000) {
      $ext = switch -Wildcard ($p[1]) { '*webp*' { '.webp' } '*png*' { '.png' } '*gif*' { '.gif' } default { '.jpg' } }
      $dest = Join-Path $folder ('anh_san_pham' + $ext)
      Move-Item -Force $tmp $dest
      return [pscustomobject]@{ file = (Split-Path $dest -Leaf); url = $u }
    }
    Remove-Item -Force $tmp -ErrorAction SilentlyContinue
  }
  return $null
}

$urls = Get-UrlsFromInputs $Inputs
$results = @()
if ($urls.Count -eq 0) {
  $results += [pscustomobject]@{ input = ($Inputs -join ' '); status = 'loi'; note = 'Khong tim thay link nao trong dau vao' }
}

foreach ($url in $urls) {
  $res = [ordered]@{ input = $url; status = 'loi'; product_id = $null; title = $null; folder = $null; image = $null; note = $null }
  try {
    $chain = Resolve-Chain $url
    $final = $chain[-1]
    $all = $chain -join ' '
    $pid_ = $null; foreach ($c in $chain) { if (-not $pid_) { $pid_ = Get-ProductId $c } }
    $title = $null; $image = $null; $desc = $null; $source = $null

    foreach ($c in $chain) {
      $og = Get-QueryParam $c 'og_info'
      if ($og) {
        try { $o = $og | ConvertFrom-Json; $title = $o.title; $image = $o.image; $source = 'og_info trong link chia se' } catch {}
        if ($title) { break }
      }
    }
    if (-not $title) {
      $target = ($chain | Where-Object { $_ -notmatch '/login' } | Select-Object -Last 1)
      $h = Get-OgFromHtml $target
      if ($h -and $h.title) { $title = $h.title; $image = $h.image; $desc = $h.description; $source = 'the og:title/og:image cua trang' }
      elseif ($h -and $h.captcha) { $res.note = 'Trang yeu cau captcha/dang nhap' }
    }

    if (-not $pid_ -and $all -match 'tiktok\.com/@[^/]+/(video|photo)/(\d+)') {
      $res.status = 'link_video'; $res.note = "Link video TikTok (id $($Matches[2])), khong phai link san pham"
      $res.final_url = $final
      $results += [pscustomobject]$res; continue
    }

    $res.product_id = $pid_
    $res.title = $title
    if (-not $title) {
      $res.status = 'thieu_thong_tin'
      if (-not $res.note) { $res.note = 'Khong doc duoc ten/anh san pham tu link' }
      $res.final_url = $final
      $results += [pscustomobject]$res; continue
    }

    $key = if ($pid_) { "pid:$pid_" } else { "title:$title" }
    $existing = Find-ExistingFolder $key
    if ($existing) {
      $res.status = 'da_co'; $res.folder = $existing; $res.note = 'San pham nay da co thu muc, khong tao lai'
      $results += [pscustomobject]$res; continue
    }

    $idx = Get-NextIndex
    $folder = Join-Path $OutDir ('{0:D2}_{1}' -f $idx, (Convert-ToSlug $title))
    New-Item -ItemType Directory -Force $folder | Out-Null
    $img = $null
    if ($image) { $img = Save-Image $image $folder }

    $productUrl = if ($pid_ -and $all -match 'tiktok\.com') { "https://www.tiktok.com/view/product/$pid_" } else { ($chain | Where-Object { $_ -notmatch '/login' } | Select-Object -Last 1) }
    $meta = [ordered]@{
      key = $key
      product_id = $pid_
      title = $title
      description = $desc
      platform = $(if ($all -match 'tiktok\.com') { 'TikTok Shop' } else { ([Uri]$final).Host })
      input_url = $url
      product_url = $productUrl
      image_source_url = $(if ($img) { $img.url } else { $image })
      image_file = $(if ($img) { $img.file } else { $null })
      data_source = $source
      fetched_at = (Get-Date).ToString('yyyy-MM-dd HH:mm')
    }
    [IO.File]::WriteAllText((Join-Path $folder 'meta.json'), ($meta | ConvertTo-Json -Depth 4), $Utf8NoBom)

    $res.status = 'ok'; $res.folder = $folder; $res.image = $meta.image_file
    if (-not $img) { $res.note = 'Khong tai duoc anh' }
  } catch {
    $res.status = 'loi'; $res.note = $_.Exception.Message
  }
  $results += [pscustomobject]$res
}

Remove-Item -Recurse -Force $TmpDir -ErrorAction SilentlyContinue
ConvertTo-Json -InputObject @($results) -Depth 4
