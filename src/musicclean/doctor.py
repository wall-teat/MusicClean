from __future__ import annotations

import importlib.util
import json
import platform
import sys

from musicclean.config import AppPaths
from musicclean.services.environment import detect_nvidia_gpu, locate_ffmpeg


def collect_diagnostics() -> dict[str, object]:
    paths = AppPaths.discover()
    paths.ensure()
    gpu = detect_nvidia_gpu()
    report: dict[str, object] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "workspace": str(paths.root),
        "workspace_on_d_drive": paths.root.drive.upper() == "D:",
        "ffmpeg": str(locate_ffmpeg(paths) or ""),
        "nvidia_gpu": gpu.name if gpu.available else "",
        "nvidia_memory_mb": gpu.memory_mb,
        "pyside6_installed": importlib.util.find_spec("PySide6") is not None,
        "audio_separator_installed": importlib.util.find_spec("audio_separator") is not None,
        "torch_installed": importlib.util.find_spec("torch") is not None,
    }
    if report["torch_installed"]:
        import torch

        report["torch_version"] = torch.__version__
        report["cuda_available"] = torch.cuda.is_available()
        report["torch_cuda_version"] = torch.version.cuda or ""
        if torch.cuda.is_available():
            report["torch_gpu"] = torch.cuda.get_device_name(0)
    else:
        report["cuda_available"] = False
    return report


def main() -> int:
    report = collect_diagnostics()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    required = (
        report["workspace_on_d_drive"],
        report["ffmpeg"],
        report["pyside6_installed"],
        report["audio_separator_installed"],
        report["cuda_available"],
    )
    return 0 if all(required) else 1


if __name__ == "__main__":
    raise SystemExit(main())
