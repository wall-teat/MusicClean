param(
    [string]$ProjectRoot = "D:\MUSICCLEAN"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$TargetPath = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
$IconPath = Join-Path $ProjectRoot "assets\musicclean.ico"

if (-not (Test-Path -LiteralPath $TargetPath)) {
    throw "pythonw.exe was not found: $TargetPath"
}
if (-not (Test-Path -LiteralPath $IconPath)) {
    throw "MusicClean icon was not found: $IconPath"
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "MusicClean.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.Arguments = "-m musicclean"
$Shortcut.WorkingDirectory = $ProjectRoot
$Shortcut.IconLocation = "$IconPath,0"
$Shortcut.Description = "MusicClean local AI vocal and instrumental separator"
$Shortcut.Save()

Write-Output $ShortcutPath
