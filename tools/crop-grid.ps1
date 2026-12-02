# 9칸(3x3) 사진 한 장을 9장으로 잘라 저장합니다.
# 사용법:  powershell -File tools\crop-grid.ps1 -In images\ev\bday-grid.jpg -Out images\ev\bday
#   -> images\ev\bday-1.jpg ... bday-9.jpg (왼쪽 위부터 오른쪽으로, 줄 순서)
param(
  [Parameter(Mandatory)][string]$In,
  [Parameter(Mandatory)][string]$Out,
  [int]$Rows = 3,
  [int]$Cols = 3,
  [double]$Trim = 0.03,   # 칸 사이 여백/경계선을 깎아내는 비율 (칸 크기의 3%)
  [int]$Quality = 85,
  [switch]$Force          # 같은 이름의 파일이 있어도 덮어쓰기
)
$ErrorActionPreference = 'Stop'
# 사이트에서 쓰는 사진을 실수로 덮어쓰지 않도록, 결과 파일이 이미 있으면 멈춤
if (-not $Force) {
  $exist = 1..($Rows * $Cols) | ForEach-Object { "$Out-$_.jpg" } | Where-Object { Test-Path -LiteralPath $_ }
  if ($exist) { throw "이미 있는 파일: $($exist -join ', ')  (다른 -Out 이름을 쓰거나 -Force 로 덮어쓰기)" }
}
# 저장할 폴더가 없으면 만들기
$dir = Split-Path -Parent ([System.IO.Path]::Combine((Get-Location).Path, $Out))
if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $In).ProviderPath)
try {
  $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
  $ep = New-Object System.Drawing.Imaging.EncoderParameters 1
  $ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]$Quality)
  $cw = $src.Width / $Cols; $ch = $src.Height / $Rows
  # 저장을 시작하기 전에 모든 칸의 크기가 정상인지 먼저 확인 (중간에 실패해 일부 파일만 남지 않도록)
  if ($Rows -lt 1 -or $Cols -lt 1 -or $Trim -lt 0 -or $Trim -ge 0.5) { throw "Rows/Cols는 1 이상, Trim은 0 이상 0.5 미만이어야 해요" }
  # 칸마다 시작·끝 경계를 먼저 정한 뒤 크기를 계산 (반올림으로 픽셀이 빠지거나 겹치지 않게)
  $cells = @()
  for ($r = 0; $r -lt $Rows; $r++) {
    for ($c = 0; $c -lt $Cols; $c++) {
      $cx0 = [int][math]::Round($c * $cw); $cx1 = [int][math]::Round(($c + 1) * $cw)
      $cy0 = [int][math]::Round($r * $ch); $cy1 = [int][math]::Round(($r + 1) * $ch)
      $tx = [int](($cx1 - $cx0) * $Trim); $ty = [int](($cy1 - $cy0) * $Trim)
      $cell = [pscustomobject]@{ x = $cx0 + $tx; y = $cy0 + $ty; w = ($cx1 - $cx0) - 2 * $tx; h = ($cy1 - $cy0) - 2 * $ty }
      if ($cell.w -lt 1 -or $cell.h -lt 1) { throw "사진이 너무 작아서 $Rows x $Cols 칸으로 자를 수 없어요" }
      $cells += $cell
    }
  }
  $n = 0
  foreach ($cell in $cells) {
    $n++
    $x = $cell.x; $y = $cell.y; $w = $cell.w; $h = $cell.h
      $bmp = New-Object System.Drawing.Bitmap $w, $h
      $g = [System.Drawing.Graphics]::FromImage($bmp)
      $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
      $g.DrawImage($src, (New-Object System.Drawing.Rectangle 0, 0, $w, $h), (New-Object System.Drawing.Rectangle $x, $y, $w, $h), [System.Drawing.GraphicsUnit]::Pixel)
      $g.Dispose()
      $file = "$Out-$n.jpg"
      $bmp.Save([System.IO.Path]::Combine((Get-Location).Path, $file), $enc, $ep)
      $bmp.Dispose()
      Write-Output "$file  ${w}x${h}"
  }
} finally { $src.Dispose() }
