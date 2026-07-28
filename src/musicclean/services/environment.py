from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from musicclean.config import AppPaths


@dataclass(frozen=True)
class GpuStatus:
    available: bool
    name: str = ""
    memory_mb: int = 0
    detail: str = ""


def detect_nvidia_gpu() -> GpuStatus:
    executable = shutil.which("nvidia-smi")
    if not executable:
        return GpuStatus(False, detail="未找到 nvidia-smi")
    try:
        result = subprocess.run(
            [
                executable,
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        first_line = result.stdout.strip().splitlines()[0]
        name, memory = (part.strip() for part in first_line.rsplit(",", 1))
        return GpuStatus(True, name=name, memory_mb=int(memory))
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as exc:
        return GpuStatus(False, detail=str(exc))


def locate_ffmpeg(paths: AppPaths) -> Path | None:
    bundled = paths.runtime / "ffmpeg" / "ffmpeg.exe"
    if bundled.is_file():
        return bundled
    system = shutil.which("ffmpeg")
    return Path(system) if system else None


def child_environment(paths: AppPaths) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(paths.environment())
    ffmpeg = locate_ffmpeg(paths)
    if ffmpeg:
        environment["PATH"] = f"{ffmpeg.parent}{os.pathsep}{environment.get('PATH', '')}"
        environment["FFMPEG_BINARY"] = str(ffmpeg)
    return environment
