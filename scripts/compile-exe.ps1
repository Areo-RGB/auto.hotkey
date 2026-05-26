# Compile hotkeys.ahk to hotkeys.exe
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$sourceScript = Join-Path $projectRoot 'hotkeys.ahk'
$outputExe = Join-Path $projectRoot 'hotkeys.exe'

$compiler = @(
    'C:\Program Files\AutoHotkey\Compiler\Ahk2Exe.exe'
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $compiler) {
    throw 'Ahk2Exe.exe was not found in the standard AutoHotkey install location.'
}

$baseExe = @(
    'C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe',
    'C:\Program Files\AutoHotkey\AutoHotkey64.exe'
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $baseExe) {
    throw 'AutoHotkey64.exe was not found in the standard AutoHotkey install locations.'
}

& $compiler /in $sourceScript /out $outputExe /bin $baseExe

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "Compiled $sourceScript -> $outputExe"