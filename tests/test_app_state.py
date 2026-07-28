from pathlib import Path

from PySide6.QtWidgets import QApplication

from musicclean.app import MainWindow, worker_python_executable
from musicclean.domain import SeparationResult


def test_completed_track_is_reused_and_cannot_run_twice(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MUSICCLEAN_HOME", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    input_path = tmp_path / "song.wav"
    input_path.write_bytes(b"input" * 20)
    job = tmp_path / "temp" / "jobs" / "cached-job"
    job.mkdir(parents=True)
    result = SeparationResult(
        vocals=job / "vocals.wav",
        instrumental=job / "instrumental.wav",
    )
    result.vocals.write_bytes(b"v" * 100)
    result.instrumental.write_bytes(b"i" * 100)
    window.result_cache[window._cache_key(input_path)] = result

    window._load_file(input_path)

    assert window.result == result
    assert window.separate_button.text() == "分离完成"
    assert not window.separate_button.isEnabled()
    assert window.export_button.isEnabled()
    window._start_separation()
    assert window.process is None

    window.volume_slider.setValue(37)
    assert window.volume_value_label.text() == "37%"

    window.close()
    app.processEvents()
    assert not job.exists()


def test_pythonw_launcher_uses_console_python_for_worker(tmp_path: Path) -> None:
    pythonw = tmp_path / "pythonw.exe"
    python = tmp_path / "python.exe"
    pythonw.touch()
    python.touch()

    assert worker_python_executable(str(pythonw)) == str(python)
