---
name: xiangzi-sv-transcript-txt
description: 将音频或视频文件转换为文字。使用 SenseVoice 本地模型推理，支持中英双语，无需 API 密钥。当用户提到语音转文字、音频转文字、视频转文字、转写、识别语音时触发。
---

# xiangzi-sv-transcript-txt (语音转文字)

## Overview

将音频或视频文件转换为文字。支持：
- 音频文件直接转文字
- 视频文件自动提取音频后转文字
- 输出两个文件：带时间戳版本 + 排版纯文本版本

## Trigger

用户说以下关键词时触发：
- "语音转文字"
- "音频转文字"
- "视频转文字"
- "转写"
- "识别语音"
- 或直接提供文件路径

## Usage

```
/audio-to-text <文件路径>
```

或直接在对话中提供文件路径，skill 会自动处理。

## Requirements

### 环境依赖
- Python 3.8+
- ffmpeg（系统依赖，用于提取视频音频）
- PyTorch
- funasr

### 安装依赖

```bash
# 安装 ffmpeg (如未安装)
brew install ffmpeg

# 安装 Python 依赖
pip install funasr torchaudio
```

## Supported Formats

### 输入格式
- **音频**: mp3, wav, m4a, aac, flac, ogg, webm
- **视频**: mp4, mov, avi, mkv, webm, flv

### 输出格式
- **带时间戳**: 段落格式
- **纯文本**: 保留段落格式，不含时间戳

## Model

使用 **FunAudioLLM/SenseVoice** 本地模型：
- 模型: SenseVoice-Small (约 1B 参数)
- 语言支持: 中文、英文、粤语、日语、韩语
- 运行方式: CPU 本地推理

## Output

处理完成后：
1. 在终端显示转写结果
2. 在原文件同级目录生成两个文件：
   - `[原文件名]_timestamped_YYYYMMDD_HHMMSS.txt` - 带时间戳
   - `clean_[原文件名]_YYYYMMDD_HHMMSS.txt` - 纯文本排版

## Process

1. 接收音频/视频文件路径
2. 如是视频，提取音频
3. 调用 SenseVoice 本地模型推理
4. 处理返回结果，生成两个输出文件
5. 在终端显示结果

## Options

- `--language`: 语言模式 (auto, zh, en, yue, ja, ko, 默认: auto)
- `--device`: 设备 (cpu, cuda, 默认: cpu)
- `--output-dir`: 输出目录

## Error Handling

- ffmpeg 未安装: 显示安装说明
- 不支持的格式: 列出支持的格式
- 模型下载失败: 检查网络连接
- 推理失败: 显示错误信息
