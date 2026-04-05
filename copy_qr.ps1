# Copy QR code files - Verbose version
$ErrorActionPreference = "Continue"

$desktopPath = "E:\360MoveData\Users\CaoYun\Desktop"
$assetsPath = "C:\Users\CaoYun\lobsterai\project\tdx-loster-ai\assets"

Write-Host "=== Copy QR Code Files ===" -ForegroundColor Cyan
Write-Host "Source: $desktopPath"
Write-Host "Destination: $assetsPath"
Write-Host ""

# List source files
Write-Host "Source files on desktop:" -ForegroundColor Yellow
$files = Get-ChildItem -Path $desktopPath -Filter "*.png"
foreach ($file in $files) {
    Write-Host "  - $($file.Name) ($($file.Length) bytes)"
}
Write-Host ""

# Copy Alipay QR
Write-Host "Copying Alipay QR..." -ForegroundColor Yellow
$alipayFile = $files | Where-Object { $_.Name.Contains("支付宝") }
if ($alipayFile) {
    Write-Host "  Found: $($alipayFile.Name)"
    $destPath = Join-Path $assetsPath "alipay_qr.png"
    Write-Host "  Copying to: $destPath"
    Copy-Item -Path $alipayFile.FullName -Destination $destPath -Force -Verbose
    Write-Host "  Done!" -ForegroundColor Green
} else {
    Write-Host "  Not found!" -ForegroundColor Red
}
Write-Host ""

# Copy WeChat QR
Write-Host "Copying WeChat QR..." -ForegroundColor Yellow
$wechatFile = $files | Where-Object { $_.Name.Contains("微信") }
if ($wechatFile) {
    Write-Host "  Found: $($wechatFile.Name)"
    $destPath = Join-Path $assetsPath "wechat_qr.png"
    Write-Host "  Copying to: $destPath"
    Copy-Item -Path $wechatFile.FullName -Destination $destPath -Force -Verbose
    Write-Host "  Done!" -ForegroundColor Green
} else {
    Write-Host "  Not found!" -ForegroundColor Red
}
Write-Host ""

# Verify
Write-Host "Verification:" -ForegroundColor Cyan
$verifyFiles = Get-ChildItem -Path $assetsPath -Filter "*_qr.png"
if ($verifyFiles) {
    foreach ($f in $verifyFiles) {
        Write-Host "  OK: $($f.Name) ($($f.Length) bytes)" -ForegroundColor Green
    }
} else {
    Write-Host "  No QR files found in assets!" -ForegroundColor Red
}
