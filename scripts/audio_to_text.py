#!/usr/bin/env python3
"""
语音转文字工具
使用 FunAudioLLM/SenseVoice 本地模型
"""

import os
import sys
import argparse
import subprocess
import tempfile
import math
from datetime import datetime
from pathlib import Path

# tqdm 进度条
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("提示: 安装 tqdm 可显示进度条 (pip install tqdm)")


def check_ffmpeg():
    """检查 ffmpeg 是否已安装"""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def extract_audio(video_path, output_path):
    """从视频中提取音频"""
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"提取音频失败: {result.stderr}")
    return output_path


def get_video_duration(video_path):
    """获取视频/音频总时长（秒）"""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"获取时长失败: {result.stderr}")
    try:
        return float(result.stdout.strip())
    except ValueError:
        raise Exception(f"无法解析时长: {result.stdout}")


def split_video(video_path, output_dir, duration_minutes=10):
    """
    将视频分割成多个片段

    Args:
        video_path: 视频文件路径
        output_dir: 输出目录
        duration_minutes: 每个片段的时长（分钟）

    Returns:
        分片文件列表
    """
    total_duration = get_video_duration(video_path)
    duration_seconds = duration_minutes * 60

    num_segments = math.ceil(total_duration / duration_seconds)

    print(f"总时长: {total_duration / 60:.1f} 分钟")
    print(f"分片时长: {duration_minutes} 分钟")
    print(f"分片数量: {num_segments}")

    video_name = Path(video_path).stem
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    segment_files = []

    # 使用 tqdm 显示分片进度
    if HAS_TQDM:
        progress_bar = tqdm(total=num_segments, desc="分片进度", unit="片段")
    else:
        progress_bar = None

    for i in range(num_segments):
        start_time = i * duration_seconds
        segment_filename = f"{video_name}_part{i+1:03d}.mp4"
        segment_path = output_dir / segment_filename

        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-ss", str(start_time),
            "-t", str(duration_seconds),
            "-c", "copy",
            "-y",
            str(segment_path)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            # 如果 copy 编码失败，使用重新编码
            cmd = [
                "ffmpeg",
                "-i", video_path,
                "-ss", str(start_time),
                "-t", str(duration_seconds),
                "-c:v", "libx264",
                "-c:a", "aac",
                "-y",
                str(segment_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            raise Exception(f"分片失败: {result.stderr}")

        segment_files.append({
            "path": str(segment_path),
            "start": start_time,
            "end": min((i + 1) * duration_seconds, total_duration),
            "index": i + 1,
            "total": num_segments
        })

        if progress_bar:
            progress_bar.update(1)
            progress_bar.set_postfix({
                "当前": f"{i+1}/{num_segments}",
                "时段": f"{start_time/60:.0f}-{min((i+1)*duration_seconds, total_duration)/60:.0f}分钟"
            })

    if progress_bar:
        progress_bar.close()

    print(f"✓ 视频已分割为 {num_segments} 个片段")

    return segment_files


# 全局模型缓存
_model = None


def get_model(device="cpu"):
    """获取或初始化 SenseVoice 模型"""
    global _model
    if _model is None:
        from funasr import AutoModel
        print("首次运行，正在下载模型...")
        print("这可能需要几分钟时间，请耐心等待...")
        _model = AutoModel(
            model="iic/SenseVoiceSmall",
            trust_remote_code=True,
            device=device,
            vad_model="fsmn-vad",
            vad_kwargs={"max_single_segment_time": 30000},
        )
        print("模型加载完成！")
    return _model


def transcribe_with_sensevoice(audio_file, language="auto", device="cpu"):
    """使用 SenseVoice 进行语音转写，返回文本和时间戳信息"""
    from funasr.utils.postprocess_utils import rich_transcription_postprocess

    model = get_model(device=device)

    print(f"正在转写: {audio_file}")
    print(f"语言模式: {language}")

    # 使用 inference 方法并启用时间戳输出
    res = model.inference(
        input=audio_file,
        language=language,
        use_itn=True,
        output_timestamp=True,
    )

    # 获取纯文本
    text = rich_transcription_postprocess(res[0]["text"])

    # 获取时间戳信息
    timestamp_data = res[0].get("timestamp", [])
    words = res[0].get("words", [])

    return text, timestamp_data, words


def format_timestamp(ms):
    """将毫秒转换为 [MM:SS] 格式"""
    seconds = ms / 1000
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def process_result(text, timestamp_data=None, words=None):
    """处理转写结果，生成带时间戳和纯文本版本"""
    timestamped_lines = []
    clean_lines = []

    if timestamp_data and words:
        # 按句子分组（根据标点符号）
        sentences = []
        current_sentence = {"words": [], "start": None, "end": None}

        for i, (ts, word) in enumerate(zip(timestamp_data, words)):
            start, end = ts

            if current_sentence["start"] is None:
                current_sentence["start"] = start

            current_sentence["words"].append(word)
            current_sentence["end"] = end

            # 遇到句末标点或最后一个词时，结束当前句子
            if word in "。！？；,.!?;:":
                if current_sentence["words"]:
                    sentences.append(current_sentence)
                    current_sentence = {"words": [], "start": None, "end": None}

        # 生成带时间戳的文本
        for sent in sentences:
            start_time = format_timestamp(sent["start"])
            end_time = format_timestamp(sent["end"])
            content = "".join(sent["words"])
            timestamped_lines.append(f"[{start_time} - {end_time}] {content}")
            clean_lines.append(content)
    else:
        # 没有时间戳时，按段落分割
        paragraphs = text.split("\n\n")
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            timestamped_lines.append(para)
            clean_lines.append(para)

    timestamped_content = "\n\n".join(timestamped_lines)
    clean_content = "\n\n".join(clean_lines)

    return timestamped_content, clean_content


def save_output_files(original_path, timestamped_content, clean_content, output_dir=None):
    """保存输出文件"""
    original_name = Path(original_path).stem

    if output_dir:
        base_dir = Path(output_dir)
    else:
        base_dir = Path(original_path).parent

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    timestamped_filename = f"{original_name}_timestamped_{timestamp}.txt"
    timestamped_path = base_dir / timestamped_filename

    clean_filename = f"clean_{original_name}_{timestamp}.txt"
    clean_path = base_dir / clean_filename

    with open(timestamped_path, "w", encoding="utf-8") as f:
        f.write(timestamped_content)

    with open(clean_path, "w", encoding="utf-8") as f:
        f.write(clean_content)

    return timestamped_path, clean_path


def main():
    parser = argparse.ArgumentParser(description="语音/视频转文字工具 (SenseVoice)")
    parser.add_argument("input_file", help="输入的音频/视频文件路径")
    parser.add_argument("--language", default="auto",
                        help="语言: auto, zh, en, yue, ja, ko (默认: auto)")
    parser.add_argument("--device", default="cpu",
                        help="设备: cpu, cuda (默认: cpu)")
    parser.add_argument("--output-dir", help="输出目录 (默认: 当前目录)")
    parser.add_argument("--split-duration", type=int, default=0,
                        help="分片时长（分钟），0=不分片 (默认: 0)")
    parser.add_argument("--merge-output", action="store_true",
                        help="是否合并分片输出文件 (默认: False)")

    args = parser.parse_args()

    input_file = args.input_file
    output_dir = args.output_dir
    language = args.language
    device = args.device
    split_duration = args.split_duration
    merge_output = args.merge_output

    if not check_ffmpeg():
        print("错误: ffmpeg 未安装")
        print("请通过以下方式安装:")
        print("  macOS: brew install ffmpeg")
        print("  Ubuntu: sudo apt install ffmpeg")
        sys.exit(1)

    # 检测输入类型
    file_ext = Path(input_file).suffix.lower()
    video_exts = [".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv"]
    audio_exts = [".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".webm"]

    print(f"正在处理: {input_file}")

    temp_files = []
    temp_dir = None

    try:
        if not os.path.exists(input_file):
            print(f"错误: 文件不存在: {input_file}")
            sys.exit(1)

        # 自动分片检测：时长 > 10 分钟时自动启用分片
        if split_duration == 0:
            try:
                duration = get_video_duration(input_file)
                if duration > 600:  # 10 分钟 = 600 秒
                    split_duration = 10
                    merge_output = True
                    print(f"检测到文件时长 {duration/60:.1f} 分钟，自动启用分片模式（每10分钟）")
            except Exception as e:
                print(f"警告: 无法获取文件时长，将使用不分片模式: {e}")

        # 确定是否需要分片处理（视频或音频，时长超过分片阈值）
        need_split = split_duration > 0

        if need_split:
            # 分片处理模式
            print(f"\n启用分片模式: 每 {split_duration} 分钟一个片段")
            temp_dir = tempfile.mkdtemp(prefix="sv_split_")

            # 分片视频
            print("\n开始分片...")
            segment_files = split_video(input_file, temp_dir, duration_minutes=split_duration)

            # 收集所有转写结果
            all_timestamped = []
            all_clean = []
            all_text = []

            # 使用进度条显示整体进度
            if HAS_TQDM:
                overall_progress = tqdm(total=len(segment_files), desc="整体进度", unit="片段")
            else:
                overall_progress = None

            for segment in segment_files:
                seg = segment["path"]
                seg_idx = segment["index"]
                seg_total = segment["total"]
                seg_start = segment["start"]
                seg_end = segment["end"]

                # 更新进度条显示当前正在处理的片段
                if overall_progress:
                    overall_progress.set_postfix({
                        "当前": f"{seg_idx}/{seg_total}",
                        "进度": f"{seg_end/60:.1f}分钟"
                    })

                print(f"\n处理片段 {seg_idx}/{seg_total} ({seg_start/60:.0f}-{seg_end/60:.0f} 分钟)...")

                if file_ext in video_exts:
                    # 为每个片段提取音频
                    temp_audio = tempfile.mktemp(suffix=".wav", dir=temp_dir)
                    temp_files.append(temp_audio)
                    extract_audio(seg, temp_audio)
                    audio_file = temp_audio
                else:
                    audio_file = seg

                # 使用 SenseVoice 转写
                text, timestamp_data, words = transcribe_with_sensevoice(
                    audio_file, language=language, device=device
                )

                # 处理结果（调整时间戳）
                print("正在处理结果...")
                timestamped_content, clean_content = process_result(text, timestamp_data, words)

                # 调整时间戳（加上片段起始时间）
                adjusted_timestamped = []
                for line in timestamped_content.split("\n"):
                    if line.startswith("["):
                        # 解析并调整时间戳
                        try:
                            time_part = line.split("]")[0][1:]
                            start_str, end_str = time_part.split(" - ")
                            start_parts = start_str.split(":")
                            end_parts = end_str.split(":")

                            start_ms = (int(start_parts[0]) * 60 + int(start_parts[1])) * 1000 + int(seg_start * 1000)
                            end_ms = (int(end_parts[0]) * 60 + int(end_parts[1])) * 1000 + int(seg_start * 1000)

                            new_start = format_timestamp(start_ms)
                            new_end = format_timestamp(end_ms)
                            content = line.split("] ", 1)[1] if "] " in line else line
                            adjusted_timestamped.append(f"[{new_start} - {new_end}] {content}")
                        except:
                            adjusted_timestamped.append(line)
                    else:
                        adjusted_timestamped.append(line)

                all_timestamped.append("\n".join(adjusted_timestamped))
                all_clean.append(clean_content)
                all_text.append(text)

                if overall_progress:
                    overall_progress.update(1)
                    overall_progress.set_postfix({
                        "当前": f"{seg_idx}/{seg_total}",
                        "进度": f"{seg_end/60:.1f}分钟"
                    })

            if overall_progress:
                overall_progress.close()

            # 合并或分别保存结果
            if merge_output:
                # 合并所有结果
                final_timestamped = "\n\n".join(all_timestamped)
                final_clean = "\n\n".join(all_clean)
                final_text = "\n\n".join(all_text)

                timestamped_path, clean_path = save_output_files(
                    input_file, final_timestamped, final_clean, output_dir
                )
            else:
                # 分别保存每个片段的结果
                timestamped_paths = []
                clean_paths = []
                for i, (ts, cl) in enumerate(zip(all_timestamped, all_clean)):
                    ts_path, cl_path = save_output_files(
                        segment_files[i]["path"], ts, cl, output_dir
                    )
                    timestamped_paths.append(ts_path)
                    clean_paths.append(cl_path)

                timestamped_path = timestamped_paths
                clean_path = clean_paths

        else:
            # 非分片处理模式
            if file_ext in video_exts:
                print("检测到视频文件，正在提取音频...")
                temp_audio = tempfile.mktemp(suffix=".wav")
                temp_files.append(temp_audio)
                extract_audio(input_file, temp_audio)
                audio_file = temp_audio
            elif file_ext in audio_exts:
                audio_file = input_file
            else:
                print(f"错误: 不支持的文件格式: {file_ext}")
                sys.exit(1)

            # 使用 SenseVoice 转写
            text, timestamp_data, words = transcribe_with_sensevoice(audio_file, language=language, device=device)

            # 处理结果
            print("正在处理结果...")
            timestamped_content, clean_content = process_result(text, timestamp_data, words)

            # 保存文件
            timestamped_path, clean_path = save_output_files(
                input_file, timestamped_content, clean_content, output_dir
            )

        # 显示结果
        print("\n" + "=" * 50)
        print("转写完成!")
        print("=" * 50)

        if need_split and not merge_output:
            print(f"\n生成了 {len(timestamped_path)} 个文件:")
            print("-" * 50)
            for i, (ts, cl) in enumerate(zip(timestamped_path, clean_path)):
                print(f"片段 {i+1}:")
                print(f"  带时间戳: {ts}")
                print(f"  纯文本: {cl}")
        else:
            print(f"\n带时间戳版本: {timestamped_path}")
            print(f"纯文本版本: {clean_path}")

        print("\n" + "-" * 50)
        print("转写内容预览:")
        print("-" * 50)

        if need_split:
            preview_text = "\n\n".join(all_text) if merge_output else all_text[0]
        else:
            preview_text = text

        print(preview_text[:1000] if preview_text else "(无内容)")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    finally:
        # 清理临时文件
        for temp_file in temp_files:
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except:
                    pass

        # 清理临时目录
        if temp_dir and os.path.exists(temp_dir):
            import shutil
            try:
                shutil.rmtree(temp_dir)
            except:
                pass


if __name__ == "__main__":
    main()
