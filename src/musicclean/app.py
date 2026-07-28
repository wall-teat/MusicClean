from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import (
    QProcess,
    QProcessEnvironment,
    Qt,
    QThread,
    QUrl,
    Signal,
)
from PySide6.QtGui import QCloseEvent, QFont, QFontDatabase, QIcon
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from musicclean.config import APP_NAME, EXPORT_FORMATS, MODEL_FILENAME, SUPPORTED_INPUTS, AppPaths
from musicclean.domain import SeparationResult
from musicclean.services.cleanup import CacheCleanupError, clean_job_cache
from musicclean.services.environment import (
    child_environment,
    detect_nvidia_gpu,
    locate_ffmpeg,
)
from musicclean.services.exporter import export_audio
from musicclean.services.protocol import decode_event
from musicclean.widgets import ClickSlider, DropFrame

STYLE = """
QMainWindow, QWidget {
    background: #090e16;
    color: #e8edf5;
    font-size: 14px;
}
QLabel {
    background: transparent;
}
QLabel#brand {
    color: #79aaff;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 2px;
}
QLabel#title {
    color: #f6f8fb;
    font-size: 28px;
    font-weight: 700;
}
QLabel#subtitle, QLabel#muted {
    color: #91a0b5;
}
QLabel#sectionTitle {
    color: #f3f6fb;
    font-size: 18px;
    font-weight: 600;
}
QLabel#eyebrow {
    color: #7691b3;
    font-size: 12px;
}
QLabel#gpuBadge {
    color: #73ddb0;
    background: #102b25;
    border: 1px solid #1e5b48;
    border-radius: 8px;
    padding: 5px 9px;
    font-size: 12px;
    font-weight: 600;
}
QLabel#footer {
    color: #91a0b5;
    background: #101722;
    border: 1px solid #1d2837;
    border-radius: 9px;
    padding: 9px 12px;
}
QFrame#dropFrame {
    background: #101823;
    border: 1px dashed #355273;
    border-radius: 13px;
}
QFrame#dropFrame:hover {
    background: #142033;
    border-color: #669ce7;
}
QFrame#card {
    background: #101721;
    border: 1px solid #202c3b;
    border-radius: 13px;
}
QFrame#divider {
    background: #202c3b;
    border: 0;
    max-height: 1px;
    min-height: 1px;
}
QPushButton {
    background: #182230;
    border: 1px solid #2a394b;
    border-radius: 8px;
    min-height: 20px;
    padding: 9px 15px;
    font-weight: 600;
}
QPushButton:hover {
    background: #202e40;
    border-color: #4f7098;
}
QPushButton:pressed {
    background: #121c29;
}
QPushButton:disabled {
    color: #566477;
    background: #121924;
    border-color: #202a37;
}
QPushButton#primary {
    background: #377fe8;
    color: white;
    border: 0;
    min-height: 26px;
    padding: 11px 20px;
}
QPushButton#primary:hover {
    background: #4c8df0;
}
QPushButton#success {
    color: #8be0b7;
    background: #123127;
    border: 1px solid #226349;
    min-height: 26px;
    padding: 11px 20px;
}
QPushButton#danger {
    color: #ff9a9a;
}
QPushButton#playButton {
    min-width: 92px;
}
QPushButton#trackButton:checked {
    background: #1e467a;
    color: #d6e7ff;
    border-color: #4b91ef;
}
QComboBox {
    background: #0b121c;
    border: 1px solid #2b3b4e;
    border-radius: 8px;
    min-height: 22px;
    padding: 8px 11px;
    min-width: 120px;
}
QComboBox:hover {
    border-color: #4d6b91;
}
QComboBox::drop-down {
    border: 0;
    width: 24px;
}
QSlider::groove:horizontal {
    background: #263447;
    height: 5px;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #71a8f5;
    width: 15px;
    margin: -6px 0;
    border-radius: 8px;
}
QSlider::handle:horizontal:hover {
    background: #9bc4ff;
}
QProgressBar {
    border: 0;
    background: #202c3a;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: #4f8ef0;
    border-radius: 4px;
}
"""


def format_time(milliseconds: int) -> str:
    seconds = max(0, milliseconds // 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def preferred_ui_font() -> QFont:
    families = set(QFontDatabase.families())
    candidates = (
        "Microsoft YaHei UI",
        "Microsoft YaHei",
        "Segoe UI",
        "Arial",
    )
    family = next((candidate for candidate in candidates if candidate in families), "")
    font = QFont(family, 10) if family else QFont()
    font.setPointSize(10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    return font


def worker_python_executable(executable: str | None = None) -> str:
    path = Path(executable or sys.executable)
    if path.stem.casefold() == "pythonw":
        console_python = path.with_name("python.exe")
        if console_python.is_file():
            return str(console_python)
    return str(path)


class ExportThread(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, ffmpeg: Path, source: Path, destination: Path, output_format: str) -> None:
        super().__init__()
        self.ffmpeg = ffmpeg
        self.source = source
        self.destination = destination
        self.output_format = output_format

    def run(self) -> None:
        try:
            export_audio(self.ffmpeg, self.source, self.destination, self.output_format)
        except Exception as exc:  # noqa: BLE001 - thread boundary must report every failure
            self.failed.emit(str(exc))
        else:
            self.succeeded.emit(self.destination)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.paths = AppPaths.discover()
        self.paths.ensure()
        self.startup_cleanup_warning = ""
        try:
            clean_job_cache(self.paths)
        except CacheCleanupError as exc:
            self.startup_cleanup_warning = str(exc)
        self.input_path: Path | None = None
        self.result: SeparationResult | None = None
        self.current_track = "原始音频"
        self.process: QProcess | None = None
        self.export_thread: ExportThread | None = None
        self.stdout_buffer = ""
        self.job_cancelled = False
        self.pending_position = 0
        self.pending_autoplay = False
        self.active_source: Path | None = None
        self.result_cache: dict[tuple[str, int, int], SeparationResult] = {}

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.8)

        self.setWindowTitle(f"{APP_NAME} · 本地 AI 人声分离")
        self.resize(1040, 720)
        self.setMinimumSize(900, 650)
        self.setStyleSheet(STYLE)
        self._build_ui()
        self._connect_signals()
        self._refresh_gpu_status()
        if self.startup_cleanup_warning:
            self.status_bar_label.setText("上次缓存未能完全清理，将在退出时重试")

    def _build_ui(self) -> None:
        root = QWidget()
        page = QVBoxLayout(root)
        page.setContentsMargins(34, 24, 34, 24)
        page.setSpacing(14)

        brand = QLabel("MUSICCLEAN")
        brand.setObjectName("brand")
        title = QLabel("把声音，分得更清楚")
        title.setObjectName("title")
        subtitle = QLabel("本地 AI 音频分离  |  文件不会上传  |  人声与伴奏二轨输出")
        subtitle.setObjectName("subtitle")
        page.addWidget(brand)
        page.addWidget(title)
        page.addWidget(subtitle)

        self.drop_frame = DropFrame()
        self.drop_frame.setMinimumHeight(82)
        self.drop_frame.setMaximumHeight(92)
        drop_layout = QVBoxLayout(self.drop_frame)
        drop_layout.setContentsMargins(22, 14, 22, 14)
        drop_layout.setSpacing(3)
        self.file_title = QLabel("将 MP3、WAV 或 FLAC 拖到这里")
        self.file_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.file_title.setStyleSheet("font-size: 16px; font-weight: 600;")
        self.file_detail = QLabel("也可以点击此处选择单个音频文件")
        self.file_detail.setObjectName("muted")
        self.file_detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        drop_layout.addWidget(self.file_title)
        drop_layout.addWidget(self.file_detail)
        page.addWidget(self.drop_frame)

        main_row = QHBoxLayout()
        main_row.setSpacing(16)
        main_row.addWidget(self._build_player_card(), 59)
        main_row.addWidget(self._build_action_card(), 41)
        page.addLayout(main_row, 1)

        self.status_bar_label = QLabel("准备就绪")
        self.status_bar_label.setObjectName("footer")
        page.addWidget(self.status_bar_label)
        self.setCentralWidget(root)

    def _build_player_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        heading = QLabel("试听与对比")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)

        helper = QLabel("分离完成后，可在三条音轨间快速切换")
        helper.setObjectName("eyebrow")
        layout.addWidget(helper)

        tracks = QHBoxLayout()
        self.track_buttons: dict[str, QPushButton] = {}
        for name in ("原始音频", "人声", "伴奏"):
            button = QPushButton(name)
            button.setObjectName("trackButton")
            button.setCheckable(True)
            button.setEnabled(name == "原始音频")
            button.clicked.connect(lambda checked=False, selected=name: self._switch_track(selected))
            self.track_buttons[name] = button
            tracks.addWidget(button)
        self.track_buttons["原始音频"].setChecked(True)
        layout.addLayout(tracks)

        self.now_playing = QLabel("尚未选择音频")
        self.now_playing.setStyleSheet("font-size: 16px; font-weight: 600;")
        layout.addWidget(self.now_playing)

        self.position_slider = ClickSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)
        self.position_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.position_slider.setToolTip("点击或拖动可跳转播放进度")
        layout.addWidget(self.position_slider)

        time_row = QHBoxLayout()
        self.position_label = QLabel("00:00")
        self.position_label.setObjectName("muted")
        self.duration_label = QLabel("00:00")
        self.duration_label.setObjectName("muted")
        time_row.addWidget(self.position_label)
        time_row.addStretch()
        time_row.addWidget(self.duration_label)
        layout.addLayout(time_row)

        controls = QHBoxLayout()
        self.play_button = QPushButton("播放")
        self.play_button.setObjectName("playButton")
        self.play_button.setEnabled(False)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        volume_label = QLabel("音量")
        volume_label.setObjectName("muted")
        self.volume_value_label = QLabel("80%")
        self.volume_value_label.setMinimumWidth(38)
        self.volume_value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        controls.addWidget(self.play_button)
        controls.addStretch()
        controls.addWidget(volume_label)
        controls.addWidget(self.volume_slider)
        controls.addWidget(self.volume_value_label)
        layout.addLayout(controls)
        layout.addStretch()
        return card

    def _build_action_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()
        heading = QLabel("AI 分离")
        heading.setObjectName("sectionTitle")
        self.gpu_badge = QLabel("正在检测显卡…")
        self.gpu_badge.setObjectName("gpuBadge")
        header.addWidget(heading)
        header.addStretch()
        header.addWidget(self.gpu_badge)
        layout.addLayout(header)

        mode_label = QLabel("处理模式")
        mode_label.setObjectName("eyebrow")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["歌曲人声分离", "影视对白分离（实验）"])
        layout.addWidget(mode_label)
        layout.addWidget(self.mode_combo)

        quality = QLabel("高质量模型：BS-RoFormer  |  完全本地处理")
        quality.setObjectName("muted")
        quality.setWordWrap(True)
        layout.addWidget(quality)

        self.separate_button = QPushButton("开始分离")
        self.separate_button.setObjectName("primary")
        self.separate_button.setEnabled(False)
        self.cancel_button = QPushButton("取消处理")
        self.cancel_button.setObjectName("danger")
        self.cancel_button.setVisible(False)
        layout.addWidget(self.separate_button)
        layout.addWidget(self.cancel_button)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        self.stage_label = QLabel("")
        self.stage_label.setObjectName("muted")
        self.stage_label.setWordWrap(True)
        layout.addWidget(self.progress)
        layout.addWidget(self.stage_label)

        divider = QFrame()
        divider.setObjectName("divider")
        layout.addWidget(divider)

        export_title = QLabel("导出结果")
        export_title.setObjectName("sectionTitle")
        layout.addWidget(export_title)

        export_row = QHBoxLayout()
        self.export_track = QComboBox()
        self.export_track.addItems(["人声", "伴奏"])
        self.export_format = QComboBox()
        self.export_format.addItems(EXPORT_FORMATS)
        export_row.addWidget(self.export_track)
        export_row.addWidget(self.export_format)
        layout.addLayout(export_row)

        self.export_button = QPushButton("选择位置并导出")
        self.export_button.setEnabled(False)
        layout.addWidget(self.export_button)
        layout.addStretch()
        return card

    def _connect_signals(self) -> None:
        self.drop_frame.clicked.connect(self._choose_file)
        self.drop_frame.file_dropped.connect(self._load_file)
        self.play_button.clicked.connect(self._toggle_playback)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        self.position_slider.sliderMoved.connect(self._seek_to)
        self.position_slider.seek_requested.connect(self._seek_to)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.mediaStatusChanged.connect(self._on_media_status_changed)
        self.player.playbackStateChanged.connect(self._on_playback_state_changed)
        self.player.errorOccurred.connect(self._on_player_error)
        self.separate_button.clicked.connect(self._start_separation)
        self.cancel_button.clicked.connect(self._cancel_separation)
        self.export_button.clicked.connect(self._export_result)

    def _refresh_gpu_status(self) -> None:
        status = detect_nvidia_gpu()
        if status.available:
            memory_gb = status.memory_mb / 1024
            self.gpu_badge.setText(f"GPU  {memory_gb:.0f} GB")
            self.status_bar_label.setText(f"已检测到 {status.name}")
        else:
            self.gpu_badge.setText("未检测到 GPU")
            self.gpu_badge.setStyleSheet("color: #ff9a9a; background: #32181d;")
            self.status_bar_label.setText(f"显卡检测失败：{status.detail}")

    def _choose_file(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "选择一个音频文件",
            str(self.paths.root),
            "音频文件 (*.mp3 *.wav *.flac)",
        )
        if selected:
            self._load_file(Path(selected))

    @staticmethod
    def _cache_key(path: Path) -> tuple[str, int, int]:
        stat = path.stat()
        return (str(path.resolve()).casefold(), stat.st_size, stat.st_mtime_ns)

    def _set_separation_state(self, state: str) -> None:
        if state == "running":
            self.separate_button.setVisible(False)
            self.cancel_button.setEnabled(True)
            self.cancel_button.setVisible(True)
            self.progress.setVisible(True)
            return

        self.cancel_button.setVisible(False)
        self.separate_button.setVisible(True)
        if state == "complete":
            self.separate_button.setText("分离完成")
            self.separate_button.setObjectName("success")
            self.separate_button.setEnabled(False)
            self.progress.setVisible(False)
        else:
            self.separate_button.setText("开始分离")
            self.separate_button.setObjectName("primary")
            self.separate_button.setEnabled(self.input_path is not None)
            self.progress.setVisible(False)
        self.separate_button.style().unpolish(self.separate_button)
        self.separate_button.style().polish(self.separate_button)

    def _load_file(self, path: Path) -> None:
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.information(self, APP_NAME, "请先取消或等待当前分离任务完成。")
            return
        path = path.resolve()
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_INPUTS:
            QMessageBox.warning(self, APP_NAME, "请选择有效的 MP3、WAV 或 FLAC 文件。")
            return
        self.input_path = path
        cached_result = self.result_cache.get(self._cache_key(path))
        if cached_result and not cached_result.exists():
            cached_result = None
        self.result = cached_result
        self.file_title.setText(path.name)
        self.file_detail.setText(f"{path.parent}  |  {path.stat().st_size / 1024 / 1024:.1f} MB")
        self.now_playing.setText(f"原始音频  |  {path.name}")
        self._set_player_source(path)
        self.play_button.setEnabled(True)
        self._check_track_button("原始音频")
        self.current_track = "原始音频"
        if cached_result:
            self.progress.setValue(100)
            self.stage_label.setText("已复用本次运行中生成的人声和伴奏")
            self._set_result_tracks_enabled(True)
            self.export_button.setEnabled(True)
            self._set_separation_state("complete")
            self.status_bar_label.setText("已找到该音频的分离结果，无需再次处理")
        else:
            self.progress.setValue(0)
            self.stage_label.clear()
            self._set_result_tracks_enabled(False)
            self.export_button.setEnabled(False)
            self._set_separation_state("ready")
            self.status_bar_label.setText("音频已载入，可以试听或开始分离")

    def _toggle_playback(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _switch_track(self, name: str) -> None:
        source = self._track_path(name)
        if not source:
            return
        if not source.is_file() or source.stat().st_size <= 44:
            self.status_bar_label.setText(f"{name}文件无效，请重新分离")
            return
        position = self.player.position()
        was_playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        self._set_player_source(source, position, was_playing)
        self.current_track = name
        self.now_playing.setText(f"{name}  |  {source.name}")
        self._check_track_button(name)

    def _set_player_source(self, source: Path, position: int = 0, autoplay: bool = False) -> None:
        self.pending_position = max(0, position)
        self.pending_autoplay = autoplay
        self.active_source = source
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(source)))

    def _track_path(self, name: str) -> Path | None:
        if name == "原始音频":
            return self.input_path
        if not self.result:
            return None
        return self.result.vocals if name == "人声" else self.result.instrumental

    def _check_track_button(self, selected: str) -> None:
        for name, button in self.track_buttons.items():
            button.setChecked(name == selected)

    def _set_result_tracks_enabled(self, enabled: bool) -> None:
        self.track_buttons["人声"].setEnabled(enabled)
        self.track_buttons["伴奏"].setEnabled(enabled)

    def _on_volume_changed(self, value: int) -> None:
        self.audio_output.setVolume(value / 100)
        self.volume_value_label.setText(f"{value}%")

    def _on_position_changed(self, position: int) -> None:
        if not self.position_slider.isSliderDown():
            self.position_slider.setValue(position)
        self.position_label.setText(format_time(position))

    def _on_duration_changed(self, duration: int) -> None:
        self.position_slider.setRange(0, duration)
        self.duration_label.setText(format_time(duration))

    def _seek_to(self, position: int) -> None:
        self.player.setPosition(position)
        self.position_label.setText(format_time(position))

    def _on_media_status_changed(self, status: QMediaPlayer.MediaStatus) -> None:
        ready_states = {
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        }
        if status in ready_states:
            target = min(self.pending_position, max(0, self.player.duration()))
            self.player.setPosition(target)
            should_play = self.pending_autoplay
            self.pending_position = 0
            self.pending_autoplay = False
            if should_play:
                self.player.play()
            if self.status_bar_label.text().startswith("试听失败"):
                self.status_bar_label.setText("音轨已载入，可以试听")
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.status_bar_label.setText("试听失败：音频文件无效或无法解码")

    def _on_playback_state_changed(self, state: QMediaPlayer.PlaybackState) -> None:
        self.play_button.setText("暂停" if state == QMediaPlayer.PlaybackState.PlayingState else "播放")

    def _on_player_error(self, _error, message: str) -> None:  # type: ignore[no-untyped-def]
        if message:
            filename = self.active_source.name if self.active_source else "当前音轨"
            self.status_bar_label.setText(f"试听失败：{filename} 无法打开或内容无效")

    def _start_separation(self) -> None:
        if not self.input_path:
            return
        if self.result and self.result.exists():
            self._set_separation_state("complete")
            self.status_bar_label.setText("该音频已经完成分离，无需重复处理")
            return
        self.player.pause()
        job_id = f"{int(time.time())}-{os.getpid()}"
        job_dir = self.paths.temp / "jobs" / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        self.result = None
        self._set_result_tracks_enabled(False)
        self.export_button.setEnabled(False)
        self.stdout_buffer = ""
        self.job_cancelled = False

        process = QProcess(self)
        process.setProgram(worker_python_executable())
        process.setArguments(
            [
                "-m",
                "musicclean.worker",
                "--input",
                str(self.input_path),
                "--output-dir",
                str(job_dir),
                "--model-dir",
                str(self.paths.models),
                "--model",
                MODEL_FILENAME,
            ]
        )
        process.setWorkingDirectory(str(self.paths.root))
        environment = QProcessEnvironment()
        for key, value in child_environment(self.paths).items():
            environment.insert(key, value)
        process.setProcessEnvironment(environment)
        process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        process.readyReadStandardOutput.connect(self._read_worker_stdout)
        process.readyReadStandardError.connect(self._read_worker_stderr)
        process.finished.connect(self._worker_finished)
        process.errorOccurred.connect(self._worker_process_error)
        self.process = process

        self.progress.setValue(3)
        self.stage_label.setText("正在启动本地 AI 引擎…")
        self._set_separation_state("running")
        self.status_bar_label.setText("处理期间可以继续移动窗口，音频不会上传")
        process.start()

    def _read_worker_stdout(self) -> None:
        if not self.process:
            return
        self.stdout_buffer += bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        lines = self.stdout_buffer.split("\n")
        self.stdout_buffer = lines.pop()
        for line in lines:
            event = decode_event(line.strip())
            if event:
                self._handle_worker_event(event)

    def _read_worker_stderr(self) -> None:
        if not self.process:
            return
        message = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace").strip()
        if message:
            last_line = message.splitlines()[-1]
            self.status_bar_label.setText(last_line[:180])

    def _handle_worker_event(self, event: dict[str, object]) -> None:
        kind = event.get("kind")
        if kind == "stage":
            self.stage_label.setText(str(event.get("message", "正在处理…")))
            self.progress.setValue(int(event.get("progress", self.progress.value())))
        elif kind == "device":
            self.status_bar_label.setText(f"正在使用 {event.get('name', 'NVIDIA GPU')}")
        elif kind == "error":
            self.stage_label.setText(str(event.get("message", "分离失败")))
        elif kind == "complete":
            result = SeparationResult(
                vocals=Path(str(event["vocals"])),
                instrumental=Path(str(event["instrumental"])),
            )
            if result.exists():
                self.result = result
                if self.input_path:
                    self.result_cache[self._cache_key(self.input_path)] = result
                self.progress.setValue(100)
                self.stage_label.setText("分离完成，可以切换试听或导出")
                self._set_result_tracks_enabled(True)
                self.export_button.setEnabled(True)
                self._set_separation_state("complete")
                self._switch_track("人声")

    def _worker_finished(self, exit_code: int, _exit_status: QProcess.ExitStatus) -> None:
        self._read_worker_stdout()
        if self.job_cancelled:
            self.stage_label.setText("处理已取消")
            self.status_bar_label.setText("任务已取消，原始文件没有改变")
            self._set_separation_state("ready")
        elif exit_code == 0 and self.result and self.result.exists():
            self.status_bar_label.setText("分离完成：已生成高质量人声和伴奏")
            self._set_separation_state("complete")
        else:
            message = self.stage_label.text() or f"AI 分离进程异常结束（代码 {exit_code}）"
            self._set_separation_state("ready")
            QMessageBox.critical(self, "分离失败", message)
            self.status_bar_label.setText("分离失败，请检查环境或输入文件")
        if self.process:
            self.process.deleteLater()
        self.process = None

    def _worker_process_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self.stage_label.setText("无法启动 AI 分离进程，请确认开发环境安装完整。")

    def _cancel_separation(self) -> None:
        if not self.process or self.process.state() == QProcess.ProcessState.NotRunning:
            return
        self.job_cancelled = True
        self.process.kill()
        self.cancel_button.setEnabled(False)
        self.stage_label.setText("正在取消…")

    def _export_result(self) -> None:
        if not self.result:
            return
        ffmpeg = locate_ffmpeg(self.paths)
        if not ffmpeg:
            QMessageBox.warning(self, APP_NAME, "尚未找到 FFmpeg，请先运行 setup.ps1 完成环境配置。")
            return
        track_name = self.export_track.currentText()
        output_format = self.export_format.currentText()
        source = self.result.vocals if track_name == "人声" else self.result.instrumental
        extension = output_format.lower()
        default_name = f"{self.input_path.stem if self.input_path else 'audio'}_{track_name}.{extension}"
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "导出分离结果",
            str(self.paths.output / default_name),
            f"{output_format} 音频 (*.{extension})",
        )
        if not destination:
            return
        destination_path = Path(destination)
        if destination_path.suffix.lower() != f".{extension}":
            destination_path = destination_path.with_suffix(f".{extension}")
        self.export_button.setEnabled(False)
        self.export_button.setText("正在导出…")
        self.status_bar_label.setText(f"正在生成 {output_format} 文件…")
        thread = ExportThread(ffmpeg, source, destination_path, output_format)
        thread.succeeded.connect(self._export_succeeded)
        thread.failed.connect(self._export_failed)
        thread.finished.connect(lambda: self.export_button.setEnabled(True))
        self.export_thread = thread
        thread.start()

    def _export_succeeded(self, path: Path) -> None:
        self.export_button.setText("选择位置并导出")
        self.status_bar_label.setText(f"已导出：{path}")
        QMessageBox.information(self, "导出完成", f"文件已保存到：\n{path}")

    def _export_failed(self, message: str) -> None:
        self.export_button.setText("选择位置并导出")
        self.status_bar_label.setText("导出失败")
        QMessageBox.critical(self, "导出失败", message)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            answer = QMessageBox.question(self, APP_NAME, "AI 正在处理音频，确定要退出并取消任务吗？")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.process.kill()
            self.process.waitForFinished(3000)
        if self.export_thread and self.export_thread.isRunning():
            QMessageBox.information(self, APP_NAME, "音频正在导出，请等待导出完成后再退出。")
            event.ignore()
            return
        self.player.stop()
        self.player.setSource(QUrl())
        QApplication.processEvents()
        try:
            clean_job_cache(self.paths)
        except CacheCleanupError as exc:
            QMessageBox.warning(self, "缓存清理失败", f"{exc}\n\n请关闭占用音频的程序后再次退出。")
            event.ignore()
            return
        event.accept()


def main() -> int:
    paths = AppPaths.discover()
    paths.ensure()
    for key, value in paths.environment().items():
        os.environ.setdefault(key, value)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("MusicClean")
    app.setFont(preferred_ui_font())
    icon_path = paths.root / "assets" / "musicclean.ico"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
