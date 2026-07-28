$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    throw "The environment is not configured. Run: .\setup.ps1"
}

$env:MUSICCLEAN_HOME = $ProjectRoot
$env:PIP_CACHE_DIR = Join-Path $ProjectRoot "cache\pip"
$env:TORCH_HOME = Join-Path $ProjectRoot "cache\torch"
$env:HF_HOME = Join-Path $ProjectRoot "cache\huggingface"
$env:XDG_CACHE_HOME = Join-Path $ProjectRoot "cache"
$env:TEMP = Join-Path $ProjectRoot "temp"
$env:TMP = $env:TEMP
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PATH = "$(Join-Path $ProjectRoot 'runtime\ffmpeg');$env:PATH"

& $VenvPython -m musicclean
