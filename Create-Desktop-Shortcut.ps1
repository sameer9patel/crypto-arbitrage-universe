$ErrorActionPreference = "Stop"

$workspace = (Resolve-Path (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
$launcher = Join-Path $workspace "Start-Crypto-Arbitrage.cmd"
$shortcutName = "Crypto Arbitrage Universe.lnk"
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop $shortcutName

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcher
$shortcut.Arguments = ""
$shortcut.WorkingDirectory = $workspace
$shortcut.Description = "Start the Crypto Arbitrage Universe backend and dashboard"
$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,220"
$shortcut.Save()

Write-Host "Desktop shortcut created: $shortcutPath"
