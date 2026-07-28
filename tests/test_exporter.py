from pathlib import Path
from unittest.mock import patch

import pytest

from musicclean.services.exporter import export_audio


@pytest.mark.parametrize(
    ("output_format", "expected"),
    [
        ("WAV", ["-c:a", "pcm_s24le"]),
        ("FLAC", ["-c:a", "flac", "-compression_level", "8"]),
        ("MP3", ["-c:a", "libmp3lame", "-b:a", "320k"]),
    ],
)
def test_export_builds_expected_ffmpeg_codec(tmp_path: Path, output_format: str, expected: list[str]) -> None:
    source = tmp_path / "source.wav"
    destination = tmp_path / f"result.{output_format.lower()}"
    with patch("musicclean.services.exporter.subprocess.run") as run:
        run.return_value.returncode = 0
        export_audio(Path("ffmpeg.exe"), source, destination, output_format)
    command = run.call_args.args[0]
    for argument in expected:
        assert argument in command


def test_export_rejects_unknown_format(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="不支持"):
        export_audio(Path("ffmpeg.exe"), tmp_path / "in.wav", tmp_path / "out.aac", "AAC")
