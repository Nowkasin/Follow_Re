# แพ็กโค้ด rp_followup_03 เป็น zip หนึ่งเวอร์ชัน (บนเครื่องพัฒนา) เก็บไว้ที่ Follow_Reort\releases -- ลอกจาก CMS
# ใช้ git archive: zip มีเฉพาะไฟล์ที่ commit แล้ว จึงไม่มี .env และ venv ติดไปแน่นอน
# ใช้: deploy\server\publish.bat  แล้วนำ zip ไปวางที่ D:\webapps\followup\releases บนเซิร์ฟเวอร์ แล้วรัน update_server.bat
param([string]$Note = "")
$ErrorActionPreference = "Stop"
$app = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Push-Location $app
try {
    $branch = git rev-parse --abbrev-ref HEAD
    $commit = git rev-parse --short HEAD
    if (git status --porcelain --untracked-files=no) {
        Write-Host "คำเตือน: มีไฟล์ที่แก้แต่ยังไม่ commit -- zip จะมีเฉพาะสิ่งที่ commit แล้ว ($commit)" -ForegroundColor Yellow
    }
    $releases = Join-Path $app "releases"
    New-Item -ItemType Directory -Force $releases | Out-Null
    $stamp = Get-Date -Format "yyyyMMdd_HHmm"
    $name = "followup_$stamp.zip"
    # ASCII เท่านั้น: PowerShell 5.1 ส่งอาร์กิวเมนต์ภาษาไทยให้ git เพี้ยน
    $version = "rp_followup_03 $stamp branch $branch commit $commit built on $env:COMPUTERNAME $Note"
    # ไม่เอาเครื่องมือฝั่งพัฒนา (.claude)
    # path ของ zip แบบ relative: PowerShell 5.1 ส่ง path ภาษาไทย (ไฟล์นาว\ทำงาน_มศว) ให้ git เพี้ยน
    git archive --format=zip -o "releases/$name" "--add-virtual-file=VERSION.txt:$version" HEAD -- . ":(exclude).claude"
    if ($LASTEXITCODE) { throw "git archive ล้มเหลว ($LASTEXITCODE)" }
} finally { Pop-Location }
$size = [math]::Round((Get-Item (Join-Path $releases $name)).Length / 1KB)
Write-Host "สร้างเวอร์ชัน $name ($size KB) จาก $branch@$commit ที่ $releases"
Write-Host "ขั้นถัดไป: คัดลอกไฟล์นี้ไปที่ D:\webapps\followup\releases บนเซิร์ฟเวอร์ แล้วรัน D:\webapps\followup\Follow_Reort\deploy\server\update_server.bat (Run as administrator)"
