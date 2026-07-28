from __future__ import annotations

import shutil
from dataclasses import dataclass

from musicclean.config import AppPaths


class CacheCleanupError(RuntimeError):
    pass


@dataclass(frozen=True)
class CleanupResult:
    files_removed: int
    bytes_removed: int


def clean_job_cache(paths: AppPaths) -> CleanupResult:
    project_root = paths.root.resolve()
    temp_root = paths.temp.resolve()
    jobs_root = (paths.temp / "jobs").resolve()
    expected_temp = (project_root / "temp").resolve()
    if temp_root != expected_temp or jobs_root.parent != temp_root or jobs_root.name != "jobs":
        raise CacheCleanupError(f"拒绝清理不安全的目录：{jobs_root}")

    jobs_root.mkdir(parents=True, exist_ok=True)
    files_removed = 0
    bytes_removed = 0
    failures: list[str] = []

    for entry in jobs_root.iterdir():
        resolved = entry.resolve()
        if not resolved.is_relative_to(jobs_root):
            failures.append(str(entry))
            continue
        try:
            if entry.is_dir():
                files = [item for item in entry.rglob("*") if item.is_file()]
                files_removed += len(files)
                bytes_removed += sum(item.stat().st_size for item in files)
                shutil.rmtree(entry)
            else:
                files_removed += 1
                bytes_removed += entry.stat().st_size
                entry.unlink()
        except OSError:
            failures.append(str(entry))

    if failures:
        joined = "\n".join(failures)
        raise CacheCleanupError(f"以下缓存暂时无法删除：\n{joined}")
    return CleanupResult(files_removed=files_removed, bytes_removed=bytes_removed)
