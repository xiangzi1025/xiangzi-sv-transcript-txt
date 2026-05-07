# Findings: 语音转文字 Skill 研究

## 用户需求总结 (Original)

### 核心功能
1. **音频输入** → 直接转文字
2. **视频输入** → 自动提取音频 → 转文字
3. **命令行工具** - 输入文件路径
4. **双重输出** - 终端显示 + 保存本地文件

### 输出文件规范
- **带时间戳版本**: `[原文件名]_timestamped_YYYYMMDD_HHMMSS.txt`
  - 段落级时间戳
  - 格式: `[00:00 - 02:30] 内容`
- **纯文本排版版本**: `[原文件名]_clean_YYYYMMDD_HHMMSS.txt`
  - 移除时间戳
  - 保留段落格式排版
  - 不修改文字内容

### 技术选型 (Original)
- **语音识别 API**: 火山引擎 豆包录音文件识别模型2.0-标准版
- **视频音频提取**: ffmpeg
- **编程语言**: Python

---

## 新需求：迁移到 SenseVoice 本地部署

### 决策 (2026-03-17 Brainstorming)
| 项目 | 选择 |
|------|------|
| 模型 | SenseVoice-Large (7B参数) |
| 语言 | 中英双语 |
| 运行方式 | CPU 模式 |
| 调用方式 | Python 脚本直接调用 |

### SenseVoice 模型信息

#### 模型版本
- **SenseVoice-Small**: ~1B 参数，轻量快速
- **SenseVoice-Large**: ~7B 参数，精度更高

#### FunAudioLLM 仓库
- GitHub: https://github.com/FunAudioLLM/SenseVoice

#### 环境要求
- Python 3.8+
- PyTorch
- Transformers
- CUDA (可选，用于GPU加速)

### 变更范围

#### 需要删除的代码
- submit_transcription() - 豆包API提交
- get_transcription_result() - 豆包API查询
- get_credentials() - 凭证管理
- save_credentials_to_config() - 保存凭证
- load_credentials_from_config() - 加载凭证
- start_local_server() - 本地服务器
- API配置常量 (SUBMIT_URL, QUERY_URL等)
- config.py 相关逻辑

#### 需要保留的代码
- check_ffmpeg() - 检查 ffmpeg
- extract_audio() - 视频提取音频
- process_result() - 结果处理
- save_output_files() - 保存文件
- 命令行参数解析

#### 需要新增的代码
- transcribe_with_sensevoice() - 本地模型推理
- 模型下载和加载逻辑

### SenseVoice 实际使用方法

#### 依赖安装
```bash
pip install funasr>=1.3.0
```

#### Python API 调用方式
```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

# 初始化模型 (CPU 模式，长音频)
model = AutoModel(
    model="iic/SenseVoiceSmall",
    trust_remote_code=True,
    device="cpu",
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000},
)

# 推理
res = model.generate(
    input="path/to/audio.mp3",
    language="auto",  # 自动检测中英
    use_itn=True,    # 包含标点
)

# 获取结果
text = rich_transcription_postprocess(res[0]["text"])
```

#### 时间戳支持
使用 `output_timestamp=True` 参数可以获取时间戳信息。

#### ⚠️ 重要说明
目前 HuggingFace 和 ModelScope 上主要开源的是 **SenseVoice-Small** 版本，Large 版本需要申请或特殊渠道获取。

实际使用建议：SenseVoice-Small 已经具有很高的准确率，足以满足大多数场景需求。

## 火山引擎豆包 API 信息 (保留参考)

### API 特点
- 支持长音频识别
- 提供时间戳信息
- 国内访问速度快
- 需要方舟 API Key 和 Project ID

### 调用流程
1. 上传音频文件到方舟
2. 调用语音识别接口
3. 获取识别结果（含时间戳）
4. 处理并输出文件

## 注意事项
- 需要用户配置火山引擎 API 密钥
- 需要系统安装 ffmpeg
- 视频文件需要先提取音频再识别
