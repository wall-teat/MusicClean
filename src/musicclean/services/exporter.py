from __future__ import annotations

import subprocess
from pathlib import Path


class ExportError(RuntimeError):
    pass


def export_audio(ffmpeg: Path, source: Path, destination: Path, output_format: str) -> None:
    output_format = output_format.upper()
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error", "-i", str(source)]
    if output_format == "WAV":
        command.extend(["-c:a", "pcm_s24le"])
    elif output_format == "FLAC":
        command.extend(["-c:a", "flac", "-compression_level", "8"])
    elif output_format == "MP3":
        command.extend(["-c:a", "libmp3lame", "-b:a", "320k"])
    else:
        raise ValueError(f"不支持的导出格式：{output_format}")
    command.append(str(destination))
    result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
    if result.returncode != 0:
        raise ExportError(result.stderr.strip() or "FFmpeg 导出失败")
