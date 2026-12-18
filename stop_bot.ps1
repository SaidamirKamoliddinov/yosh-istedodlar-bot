$ErrorActionPreference = "SilentlyContinue"
Stop-ScheduledTask -TaskName "YoshIstedodlarBot"
Get-CimInstance Win32_Process | Where-Object {
    $_.CommandLine -like "*yosh-istedodlar-bot*bot_service.ps1*" -or
    $_.CommandLine -like "*yosh-istedodlar-bot*bot.py*"
} | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Write-Host "Bot to'xtatildi."
