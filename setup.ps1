param(
    [string]$BootstrapPython = "C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvRoot = Join-Path $ProjectRoot ".venv"
$VenvPython = Join-Path $VenvRoot "Scripts\python.exe"
$CacheRoot = Join-Path $ProjectRoot "cache"

$env:PIP_CACHE_DIR = Join-Path $CacheRoot "pip"
$env:TORCH_HOME = Join-Path $CacheRoot "torch"
$env:HF_HOME = Join-Path $CacheRoot "huggingface"
$env:XDG_CACHE_HOME = $CacheRoot
$env:TEMP = Join-Path $ProjectRoot "temp"
$env:TMP = $env:TEMP
$env:MUSICCLEAN_HOME = $ProjectRoot
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

@(
    $VenvRoot,
    $CacheRoot,
    $env:TEMP,
    (Join-Path $ProjectRoot "models"),
    (Join-Path $ProjectRoot "output"),
    (Join-Path $ProjectRoot "runtime\ffmpeg")
) | ForEach-Object {
    New-Item -ItemType Directory -Force -Path $_ | Out-Null
}

if (-not (Test-Path -LiteralPath $VenvPython)) {
    if (-not (Test-Path -LiteralPath $BootstrapPython)) {
        throw "Python 3.11+ was not found: $BootstrapPython"
    }
    Write-Host "Creating the Python virtual environment on drive D..."
    & $BootstrapPython -m venv $VenvRoot
}

Write-Host "Updating Python packaging tools..."
& $VenvPython -m pip install --upgrade pip setuptools wheel

Write-Host "Installing MusicClean UI, AI and test dependencies..."
& $VenvPython -m pip install -e "$ProjectRoot[ai,dev]"

Write-Host "Pinning the CUDA 12.8 PyTorch stack for RTX 50 series..."
& $VenvPython -m pip install `
    "torch==2.11.0+cu128" `
    "torchvision==0.26.0+cu128" `
    "torchaudio==2.11.0+cu128" `
    --index-url https://download.pytorch.org/whl/cu128

Write-Host "Preparing the project-local FFmpeg binary on drive D..."
$FfmpegSource = (& $VenvPython -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())").Trim()
$FfmpegTarget = Join-Path $ProjectRoot "runtime\ffmpeg\ffmpeg.exe"
Copy-Item -LiteralPath $FfmpegSource -Destination $FfmpegTarget -Force

Write-Host "Checking the development environment..."
& $VenvPython -m musicclean.doctor
if ($LASTEXITCODE -ne 0) {
    throw "The environment check failed. Review the diagnostics above."
}

Write-Host ""
Write-Host "MusicClean setup is complete. Run: .\run.ps1"
