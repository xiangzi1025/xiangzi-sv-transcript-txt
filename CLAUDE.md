# CLAUDE.md

## 项目概述

xiangzi-sv-transcript-txt - 将音频或视频文件转换为文字的工具，使用 SenseVoice 本地模型推理，支持中英双语，无需 API 密钥。

## 已知问题

### 2024年发生的问题

1. **误触发不存在的 skill**: 用户输入"转成文字"时，Claude Code 错误地尝试触发 `video-to-text` skill，但实际上该 skill 不存在于配置中。这是一个系统级 bug，不需要修复项目配置。

## 总结

- 用户的 `.skillfish.json` 中只配置了 `audio-to-text` 命令用于音视频转文字
- `video-to-text` 并不存在于项目中，也不需要添加
- 当用户请求视频转文字时，应使用现有的 `audio-to-text` 命令或 `xiangzi-sv-transcript-txt` skill
