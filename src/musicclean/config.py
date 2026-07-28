from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "MusicClean"
MODEL_FILENAME = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
SUPPORTED_INPUTS = {".mp3", ".wav", ".flac"}
EXPORT_FORMATS = ("WAV", "FLAC", "MP3")


def project_root() -> Path:
    override = os.environ.get("MUSICCLEAN_HOME")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppPaths:
    root: Path
    models: Path
    cache: Path
    temp: Path
    output: Path
    runtime: Path

    @classmethod
    def discover(cls) -> AppPaths:
        root = project_root()
        return cls(
            root=root,
            models=root / "models",
            cache=root / "cache",
            temp=root / "temp",
            output=root / "output",
            runtime=root / "runtime",
        )

    def ensure(self) -> None:
        for directory in (self.models, self.cache, self.temp, self.output, self.runtime):
            directory.mkdir(parents=True, exist_ok=True)

    def environment(self) -> dict[str, str]:
        return {
            "MUSICCLEAN_HOME": str(self.root),
            "PIP_CACHE_DIR": str(self.cache / "pip"),
            "TORCH_HOME": str(self.cache / "torch"),
            "HF_HOME": str(self.cache / "huggingface"),
            "XDG_CACHE_HOME": str(self.cache),
            "TEMP": str(self.temp),
            "TMP": str(self.temp),
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        }
