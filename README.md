# xiangzi-sv-transcript-txt (语音转文字 Skill)

一个 Claude Code skill，将音频或视频文件转换为文字。

## 功能

- 音频/视频文件直接转文字
- SenseVoice 本地模型推理，无需 API 密钥
- 输出两个文件：带时间戳版本 + 排版纯文本版本
- 支持中英双语及多语言

## 安装

1. 确保已安装 Python 3.8+ 和 ffmpeg
2. 安装 Python 依赖：
   ```bash
   pip install funasr torchaudio
   ```

## 配置

无需配置 API 密钥，模型会在首次运行时自动下载。

### 音频文件说明

支持本地音频/视频文件直接输入：
- 音频: mp3, wav, m4a, aac, flac, ogg, webm
- 视频: mp4, mov, avi, mkv, webm, flv

## 使用方法

### 方式一：命令行

```bash
python scripts/audio_to_text.py "audio.mp3"
python scripts/audio_to_text.py "video.mp4"
```

### 方式二：在 Claude Code 中使用

```
/audio-to-text /path/to/audio.mp3
```

### 命令行选项

- `--language`: 语言模式
  - `auto` - 自动检测 (默认)
  - `zh` - 中文
  - `en` - 英文
  - `yue` - 粤语
  - `ja` - 日语
  - `ko` - 韩语
- `--device`: 运行设备
  - `cpu` - CPU 模式 (默认)
  - `cuda` - GPU 加速 (需要 NVIDIA 显卡)
- `--output-dir`: 输出目录

## 输出文件

处理完成后，在原文件同级目录生成两个文件：

- `[原文件名]_timestamped_YYYYMMDD_HHMMSS.txt` - 带段落时间戳
- `clean_[原文件名]_YYYYMMDD_HHMMSS.txt` - 纯文本排版

## 支持格式

### 输入
- 音频: mp3, wav, m4a, aac, flac, ogg, webm
- 视频: mp4, mov, avi, mkv, webm, flv

### 输出
- 带时间戳: 段落格式
- 纯文本: 保留段落格式，不含时间戳
