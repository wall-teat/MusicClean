from pathlib import Path

import pytest

from musicclean.config import AppPaths
from musicclean.services.cleanup import CacheCleanupError, clean_job_cache


def make_paths(root: Path) -> AppPaths:
    return AppPaths(
        root=root,
        models=root / "models",
        cache=root / "cache",
        temp=root / "temp",
        output=root / "output",
        runtime=root / "runtime",
    )


def test_clean_job_cache_removes_only_job_outputs(tmp_path: Path) -> None:
    paths = make_paths(tmp_path)
    paths.ensure()
    job = paths.temp / "jobs" / "job-1"
    job.mkdir(parents=True)
    (job / "vocals.wav").write_bytes(b"v" * 100)
    (job / "instrumental.wav").write_bytes(b"i" * 200)
    keep = paths.temp / "keep.txt"
    keep.write_text("keep", encoding="utf-8")

    result = clean_job_cache(paths)

    assert result.files_removed == 2
    assert result.bytes_removed == 300
    assert list((paths.temp / "jobs").iterdir()) == []
    assert keep.read_text(encoding="utf-8") == "keep"


def test_clean_job_cache_rejects_unsafe_jobs_path(tmp_path: Path) -> None:
    paths = make_paths(tmp_path)
    unsafe = AppPaths(
        root=paths.root,
        models=paths.models,
        cache=paths.cache,
        temp=tmp_path / "temp" / "..",
        output=paths.output,
        runtime=paths.runtime,
    )
    with pytest.raises(CacheCleanupError, match="不安全"):
        clean_job_cache(unsafe)
