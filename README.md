# MusicClean

MusicClean 是一个 Windows 本地 AI 音频分离原型，可将单个 MP3、WAV 或 FLAC 文件分离为：

- 人声
- 伴奏

音频和分离结果只在本机处理，不会上传到云端。

![MusicClean 图标](assets/musicclean-icon.png)

## 当前能力

- 拖放或选择单个 MP3、WAV、FLAC 文件
- 原曲、人声、伴奏切换试听
- RTX 5070 Ti CUDA 加速
- BS-RoFormer 高质量二轨分离
- WAV 24-bit、FLAC、MP3 320 kbps 导出
- 推理运行于独立进程，支持取消
- 模型、缓存、虚拟环境和临时文件全部保存在 `D:\MUSICCLEAN`

“影视对白分离”目前是实验入口。它会把模型识别到的人声放入人声轨，其余音乐、环境声和音效放入伴奏轨，但复杂场景可能有残留或误分。

## 首次配置

在 PowerShell 中进入项目目录：

```powershell
cd D:\MUSICCLEAN
.\setup.ps1
```

该脚本会在 `D:\MUSICCLEAN\.venv` 创建独立 Python 环境，并下载 GPU 依赖。不会在 C 盘安装新软件。

## 启动

安装开发环境后，桌面上的 `MusicClean` 快捷方式会使用蓝紫音符声波图标，并通过 `pythonw.exe` 无控制台启动。

推荐直接双击：

```text
启动MusicClean.cmd
```

这种方式不需要修改 PowerShell 的脚本执行策略。

如需重新创建桌面快捷方式：

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\create_desktop_shortcut.ps1
```

也可以在允许脚本执行的 PowerShell 中运行：

```powershell
.\run.ps1
```

第一次分离时，AI 模型会联网下载到 `D:\MUSICCLEAN\models`。模型下载完成后可以断网运行。

## 开发检查

```powershell
.\.venv\Scripts\python.exe -m musicclean.doctor
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

## 目录

```text
D:\MUSICCLEAN
├─ src\musicclean\   程序代码
├─ tests\            自动化测试
├─ models\           首次使用时下载的 AI 模型
├─ cache\            pip、PyTorch 等缓存
├─ temp\             分离过程文件
├─ output\           默认导出目录
├─ runtime\ffmpeg\   项目内 FFmpeg
└─ .venv\            项目独立 Python 环境
```

## 第三方项目

本原型使用 PySide6、PyTorch、FFmpeg 及 `python-audio-separator`。AI 分离部分基于 UVR 社区模型和实现；未来发布安装包前需要保留相应版权与鸣谢信息。

## 开源许可

MusicClean 以 [MIT License](LICENSE) 开源。
