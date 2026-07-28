@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "VENV_PYTHON=%PROJECT_ROOT%.venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" (
    echo MusicClean environment was not found.
    echo Please run setup.ps1 with PowerShell ExecutionPolicy Bypass first.
    pause
    exit /b 1
)

set "MUSICCLEAN_HOME=%PROJECT_ROOT%"
set "PIP_CACHE_DIR=%PROJECT_ROOT%cache\pip"
set "TORCH_HOME=%PROJECT_ROOT%cache\torch"
set "HF_HOME=%PROJECT_ROOT%cache\huggingface"
set "XDG_CACHE_HOME=%PROJECT_ROOT%cache"
set "TEMP=%PROJECT_ROOT%temp"
set "TMP=%PROJECT_ROOT%temp"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PATH=%PROJECT_ROOT%runtime\ffmpeg;%PATH%"

if /i "%~1"=="--doctor" (
    "%VENV_PYTHON%" -m musicclean.doctor
) else (
    "%VENV_PYTHON%" -m musicclean
)

if errorlevel 1 (
    echo.
    echo MusicClean exited with an error.
    pause
    exit /b 1
)

endlocal
