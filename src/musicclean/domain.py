from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SeparationResult:
    vocals: Path
    instrumental: Path

    def exists(self) -> bool:
        return all(path.is_file() and path.stat().st_size > 44 for path in (self.vocals, self.instrumental))


@dataclass(frozen=True)
class AudioInfo:
    path: Path
    duration_ms: int = 0

    @property
    def display_duration(self) -> str:
        total_seconds = max(0, self.duration_ms // 1000)
        minutes, seconds = divmod(total_seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"
