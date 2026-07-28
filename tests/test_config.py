from pathlib import Path

from musicclean.config import AppPaths


def test_app_paths_are_kept_under_project_root(tmp_path: Path) -> None:
    paths = AppPaths(
        root=tmp_path,
        models=tmp_path / "models",
        cache=tmp_path / "cache",
        temp=tmp_path / "temp",
        output=tmp_path / "output",
        runtime=tmp_path / "runtime",
    )
    paths.ensure()
    for directory in (paths.models, paths.cache, paths.temp, paths.output, paths.runtime):
        assert directory.is_dir()
        assert directory.is_relative_to(tmp_path)


def test_environment_redirects_all_caches(tmp_path: Path) -> None:
    paths = AppPaths(
        root=tmp_path,
        models=tmp_path / "models",
        cache=tmp_path / "cache",
        temp=tmp_path / "temp",
        output=tmp_path / "output",
        runtime=tmp_path / "runtime",
    )
    environment = paths.environment()
    assert environment["TEMP"] == str(tmp_path / "temp")
    assert environment["TORCH_HOME"].startswith(str(tmp_path))
    assert environment["PIP_CACHE_DIR"].startswith(str(tmp_path))
