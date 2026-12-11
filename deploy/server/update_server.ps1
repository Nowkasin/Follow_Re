# อัปเดต rp_followup_03 บนเซิร์ฟเวอร์จากไฟล์เวอร์ชันล่าสุดใน D:\webapps\followup\releases (Run as administrator) -- ลอกจาก CMS
#   1. สำรองโค้ดปัจจุบัน (รวม .env) เป็น releases\backup_<วันเวลา>.zip
#   2. หยุด service แล้วแตกไฟล์เวอร์ชันใหม่ทับโฟลเดอร์โค้ด (ไม่แตะ .env และ venv\)
#   3. ติดตั้ง package, collectstatic, check แล้วเปิด service และตรวจว่าเว็บตอบ
# สคริปต์นี้ไม่แตะ SQL Server -- สคริปต์ใน deploy\2026-* ต้องให้ DBA รันเองก่อนอัปเดตโค้ด
# ย้อนกลับ: รันอีกครั้งพร้อม -Zip <ไฟล์ backup_...zip หรือ followup_...zip เวอร์ชันเก่า>
# โครงเครื่องจริง: D:\webapps\followup\Follow_Reort (โค้ด + venv\)  D:\webapps\followup\releases  D:\webapps\followup\logs
param([string]$Zip = "", [string]$Service = "Python-FollowUp")
$ErrorActionPreference = "Stop"
$app = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$root = Split-Path -Parent $app
$releases = Join-Path $root "releases"

# venv อยู่ในโฟลเดอร์โค้ด (เครื่องจริง) หรือโฟลเดอร์ระดับบน (โครงแบบ royal_web)
$py = @((Join-Path $app "venv\Scripts\python.exe"), (Join-Path $root "venv\Scripts\python.exe")) |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $py) { throw "ไม่พบ venv ทั้งที่ $app\venv และ $root\venv (สร้าง venv ตาม DEPLOY.md ขั้นที่ 2)" }

function Find-Nssm {
    if (Test-Path "C:\Tools\NSSM\nssm.exe") { return "C:\Tools\NSSM\nssm.exe" }
    $cmd = Get-Command nssm -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    # เครื่องที่มี service อื่นสร้างด้วย NSSM แล้ว (เช่น royal_web) แต่ nssm ไม่อยู่ใน PATH
    $svc = Get-CimInstance Win32_Service | Where-Object PathName -like "*nssm*" | Select-Object -First 1
    if ($svc -and $svc.PathName -match '^"?([^"]+?nssm\.exe)') { return $Matches[1] }
    throw "ไม่พบ nssm.exe -- วางไว้ที่ C:\Tools\NSSM\nssm.exe (ดู DEPLOY.md ขั้นที่ 0)"
}
$nssm = Find-Nssm

if (-not $Zip) {
    $latest = Get-ChildItem $releases -Filter "followup_*.zip" | Sort-Object Name | Select-Object -Last 1
    if (-not $latest) { throw "ไม่พบไฟล์ followup_*.zip ใน $releases" }
    $Zip = $latest.FullName
}
Write-Host "เวอร์ชันที่จะติดตั้ง: $Zip"

$stamp = Get-Date -Format "yyyyMMdd_HHmm"
$backup = Join-Path $releases "backup_$stamp.zip"
Write-Host "1/5 สำรองโค้ดปัจจุบัน -> $backup"
# ไม่สำรอง venv (ใหญ่และสร้างใหม่ได้) staticfiles (collectstatic สร้างใหม่) และ var (log/cache)
$items = Get-ChildItem $app -Force | Where-Object { $_.Name -notin @("venv", "staticfiles", "var", "__pycache__", "releases") }
Compress-Archive -Path $items.FullName -DestinationPath $backup -Force

Write-Host "2/5 หยุด service $Service"
& $nssm stop $Service | Out-Null

Write-Host "3/5 แตกไฟล์เวอร์ชันใหม่"
$tmp = Join-Path $env:TEMP "followup_update_$stamp"
Expand-Archive -Path $Zip -DestinationPath $tmp -Force
foreach ($keep in @(".env", "venv")) { Remove-Item -Recurse (Join-Path $tmp $keep) -ErrorAction SilentlyContinue }
robocopy $tmp $app /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { & $nssm start $Service | Out-Null; throw "คัดลอกไฟล์ไม่สำเร็จ ($LASTEXITCODE) เปิด service เวอร์ชันเดิมแล้ว" }
Remove-Item -Recurse -Force $tmp

Write-Host "4/5 ติดตั้ง package / collectstatic / check"
Push-Location $app
try {
    foreach ($cmd in @(
        @("-m", "pip", "install", "-q", "-r", "requirements.txt"),
        @("manage.py", "collectstatic", "--noinput"),
        @("manage.py", "check")
    )) {
        & $py @cmd | Out-Null
        if ($LASTEXITCODE) { throw "คำสั่ง $($cmd -join ' ') ไม่สำเร็จ -- service ยังหยุดอยู่ ย้อนกลับด้วย update_server.bat -Zip `"$backup`"" }
    }
} finally { Pop-Location }

Write-Host "5/5 เปิด service $Service"
& $nssm start $Service | Out-Null
Start-Sleep 5
try {
    $envFile = Join-Path $app ".env"
    $portMatch = Select-String -Path $envFile -Pattern "^\s*WAITRESS_PORT\s*=\s*(\d+)"
    $port = if ($portMatch) { $portMatch.Matches[0].Groups[1].Value } else { "5003" }
    # IIS ตัด /followup ออกก่อนส่งต่อ ไฟล์ static ตอบได้โดยไม่ต้องต่อ SQL Server
    $code = (Invoke-WebRequest "http://127.0.0.1:$port/static/reports/report.css" -UseBasicParsing).StatusCode
    Write-Host "เว็บตอบ $code - อัปเดตเสร็จ ($(Split-Path $Zip -Leaf))"
} catch {
    Write-Host "เว็บยังไม่ตอบ ดู log ที่ $root\logs\waitress-stderr.log  ย้อนกลับ: update_server.bat -Zip `"$backup`""
}
