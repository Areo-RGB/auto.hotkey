# Reload hotkeys.ahk script
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'hotkeys.ahk'

# Find and stop the running instance of hotkeys.ahk
$processes = Get-CimInstance Win32_Process -Filter "Name like 'AutoHotkey%'" | Where-Object { $_.CommandLine -like "*hotkeys.ahk*" }
foreach ($p in $processes) {
    Stop-Process -Id $p.ProcessId -Force
}

# Wait a brief moment
Start-Sleep -Milliseconds 200

# Start the script again
Start-Process -FilePath "C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" -ArgumentList "`"$scriptPath`""
