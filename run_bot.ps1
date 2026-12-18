$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 1. Python mavjudligini tekshirish
$pyCmd = Get-Command python -ErrorAction SilentlyContinue
$hasPython = $false
if ($pyCmd) {
    try {
        $ver = & python --version 2>&1
        if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3\.") {
            $hasPython = $true
        }
    } catch {}
}

if (-not $hasPython) {
    Write-Host "Kompyuterda Python 3 topilmadi." -ForegroundColor Yellow
    $ans = Read-Host "Winget orqali Python 3.12 avtomatik o'rnatilsinmi? (y/n)"
    if ($ans -eq "y" -or $ans -eq "Y") {
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        Write-Host "Python o'rnatildi. Endi ushbu oynani yopib, PowerShell'ni qayta oching va run_bot.ps1 ni yana ishga tushiring." -ForegroundColor Green
    } else {
        Write-Host "Iltimos, https://www.python.org/downloads/ dan Python 3.11+ o'rnating ('Add Python to PATH' belgisini qo'ying)." -ForegroundColor Cyan
    }
    exit 1
}

# 2. Virtual muhit yaratish va kutubxonalarni o'rnatish
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtual muhit (.venv) yaratilmoqda..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "Kutubxonalar tekshirilmoqda..." -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt

# 3. .env faylini tekshirish
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ".env fayli yaratildi! Iltimos, .env faylini ochib BOT_TOKEN va ADMIN_IDS ni kiriting, so'ng skriptni qayta ishga tushiring." -ForegroundColor Yellow
    notepad .env
    exit 0
}

# 4. Botni ishga tushirish
Write-Host "«Yosh iste'dodlar — Sherobod 2027» boti ishga tushmoqda..." -ForegroundColor Green
& .\.venv\Scripts\python.exe bot.py
