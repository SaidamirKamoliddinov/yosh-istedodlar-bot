$ErrorActionPreference = "Continue"
$BotDir = $PSScriptRoot
Set-Location $BotDir

$PythonExe = Join-Path $BotDir ".venv\Scripts\python.exe"
$BotPy = Join-Path $BotDir "bot.py"
$LogFile = Join-Path $BotDir "bot.log"

$existing = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*yosh-istedodlar-bot*bot.py*" }
if ($existing) {
    exit 0
}

while ($true) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$ts] Bot ishga tushirilmoqda..." -Encoding UTF8
    cmd /c "`"$PythonExe`" -u `"$BotPy`" >> `"$LogFile`" 2>&1"
    $code = $LASTEXITCODE
    $ts2 = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$ts2] Bot to'xtadi (kod=$code). 5 soniyadan keyin qayta ishga tushiriladi..." -Encoding UTF8
    Start-Sleep -Seconds 5
}
