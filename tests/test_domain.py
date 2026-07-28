from pathlib import Path

from musicclean.domain import AudioInfo, SeparationResult


def test_audio_duration_formatting() -> None:
    assert AudioInfo(Path("song.wav"), 65_000).display_duration == "01:05"
    assert AudioInfo(Path("film.wav"), 3_665_000).display_duration == "01:01:05"


def test_separation_result_requires_both_files(tmp_path: Path) -> None:
    vocals = tmp_path / "vocals.wav"
    instrumental = tmp_path / "instrumental.wav"
    result = SeparationResult(vocals, instrumental)
    assert not result.exists()
    vocals.write_bytes(b"v" * 45)
    assert not result.exists()
    instrumental.write_bytes(b"i" * 45)
    assert result.exists()
