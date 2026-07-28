from __future__ import annotations

import argparse
import logging
import sys
import traceback
from pathlib import Path

from musicclean.config import MODEL_FILENAME
from musicclean.services.protocol import encode_event


def emit(kind: str, **payload: object) -> None:
    print(encode_event(kind, **payload), flush=True)


def validate_audio_output(path: Path) -> None:
    if not path.is_file() or path.stat().st_size <= 44:
        raise RuntimeError(f"输出文件为空：{path.name}")
    try:
        import soundfile

        info = soundfile.info(str(path))
    except RuntimeError as exc:
        raise RuntimeError(f"输出文件无法解码：{path.name}") from exc
    if info.frames <= 0 or info.duration <= 0:
        raise RuntimeError(f"输出文件不包含有效音频：{path.name}")


def run(input_path: Path, output_dir: Path, model_dir: Path, model: str) -> int:
    try:
        import soundfile
        import torch
        from audio_separator.separator import Separator
    except ImportError as exc:
        emit("error", message=f"AI 依赖尚未安装：{exc}")
        return 2

    if not torch.cuda.is_available():
        emit("error", message="PyTorch 未检测到可用的 NVIDIA CUDA 显卡。")
        return 3

    try:
        audio_info = soundfile.info(str(input_path))
        if audio_info.duration < 10:
            emit("error", message="测试版暂不处理短于 10 秒的音频，请选择更长的文件。")
            return 4
    except RuntimeError:
        # Some MP3 variants cannot be probed by libsndfile; FFmpeg in the
        # separator can still decode them, so let the normal path continue.
        pass

    output_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    emit(
        "device",
        name=torch.cuda.get_device_name(0),
        memory=int(torch.cuda.get_device_properties(0).total_memory),
    )
    emit("stage", message="正在加载或下载高质量分离模型…", progress=10)

    separator = Separator(
        log_level=logging.INFO,
        model_file_dir=str(model_dir),
        output_dir=str(output_dir),
        output_format="WAV",
        # Let audio-separator use FFmpeg/Pydub for output. Its soundfile path
        # may incorrectly reuse an MP3 input subtype for WAV and create a
        # zero-byte file ("unsupported encoding").
        use_soundfile=False,
        use_autocast=True,
        mdxc_params={
            "segment_size": 256,
            "override_model_segment_size": False,
            "batch_size": 1,
            "overlap": 8,
            "pitch_shift": 0,
        },
    )
    separator.load_model(model_filename=model)
    emit("stage", message="正在分离人声与伴奏…", progress=35)
    names = {"Vocals": "vocals", "Instrumental": "instrumental"}
    output_files = separator.separate(str(input_path), names)
    resolved = []
    for item in output_files:
        path = Path(item)
        if not path.is_absolute():
            path = output_dir / path
        resolved.append(path.resolve())
    vocals = next((path for path in resolved if path.stem.lower() == "vocals"), output_dir / "vocals.wav")
    instrumental = next(
        (path for path in resolved if path.stem.lower() == "instrumental"),
        output_dir / "instrumental.wav",
    )
    if not vocals.is_file() or not instrumental.is_file():
        raise RuntimeError(f"分离后未找到完整的两条音轨：{output_files}")
    validate_audio_output(vocals)
    validate_audio_output(instrumental)
    emit("complete", vocals=str(vocals), instrumental=str(instrumental), progress=100)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="MusicClean isolated AI worker")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--model", default=MODEL_FILENAME)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return run(args.input.resolve(), args.output_dir.resolve(), args.model_dir.resolve(), args.model)
    except Exception as exc:  # noqa: BLE001 - process boundary must report every failure
        emit("error", message=str(exc), detail=traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
