#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Piper TTS 演示脚本
使用标准Piper VCTK模型进行语音合成

使用方法:
    python piper_demo.py "Hello, this is a test."
    python piper_demo.py "你好，这是一个测试。" --speaker 5
"""

import os
import sys
import json
import wave
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='Piper TTS 演示脚本')
    parser.add_argument('text', help='要合成的文本')
    parser.add_argument('--speaker', '-s', type=int, default=0, 
                       help='说话人ID (0-107, 默认: 0)')
    parser.add_argument('--output', '-o', type=str, default='output.wav',
                       help='输出音频文件名 (默认: output.wav)')
    parser.add_argument('--model-dir', type=str, default='model/piper-standard',
                       help='模型目录路径')
    
    args = parser.parse_args()
    
    # 检查模型文件
    model_dir = Path(args.model_dir)
    model_file = model_dir / "en_GB-vctk-medium.onnx"
    config_file = model_dir / "en_GB-vctk-medium.onnx.json"
    
    if not model_file.exists():
        print(f"✗ 模型文件不存在: {model_file}")
        print("请确保已下载标准Piper VCTK模型")
        sys.exit(1)
        
    if not config_file.exists():
        print(f"✗ 配置文件不存在: {config_file}")
        sys.exit(1)
    
    # 导入Piper库
    try:
        from piper import PiperVoice, SynthesisConfig
        print("✓ Piper库导入成功")
    except ImportError as e:
        print(f"✗ Piper库导入失败: {e}")
        print("请安装piper-tts: pip install piper-tts")
        sys.exit(1)
    
    # 读取配置
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"✓ 配置文件读取成功")
    except Exception as e:
        print(f"✗ 配置文件读取失败: {e}")
        sys.exit(1)
    
    # 获取模型信息
    sample_rate = config.get('audio', {}).get('sample_rate', 22050)
    num_speakers = len(config.get('speaker_id_map', {}))
    
    print(f"模型信息:")
    print(f"  - 采样率: {sample_rate} Hz")
    print(f"  - 说话人数量: {num_speakers}")
    
    # 验证说话人ID
    if args.speaker < 0 or args.speaker >= num_speakers:
        print(f"✗ 说话人ID {args.speaker} 超出范围 (0-{num_speakers-1})")
        sys.exit(1)
    
    # 初始化Piper语音
    try:
        voice = PiperVoice.load(str(model_file), str(config_file))
        print(f"✓ Piper语音初始化成功")
    except Exception as e:
        print(f"✗ Piper语音初始化失败: {e}")
        sys.exit(1)
    
    # 合成语音
    try:
        print(f"正在合成语音...")
        print(f"  - 文本: {args.text}")
        print(f"  - 说话人: {args.speaker}")
        
        # 创建合成配置
        syn_config = SynthesisConfig(speaker_id=args.speaker)
        
        # 合成音频
        audio_data = b""
        for audio_chunk in voice.synthesize(args.text, syn_config=syn_config):
            audio_data += audio_chunk.audio_int16_bytes
        
        if not audio_data:
            print("✗ 音频合成失败: 没有生成音频数据")
            sys.exit(1)
            
        print(f"✓ 音频合成成功 ({len(audio_data)} 字节)")
        
    except Exception as e:
        print(f"✗ 音频合成失败: {e}")
        sys.exit(1)
    
    # 保存音频文件
    try:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with wave.open(str(output_path), 'wb') as wav_file:
            wav_file.setnchannels(1)  # 单声道
            wav_file.setsampwidth(2)  # 16位
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data)
        
        print(f"✓ 音频文件保存成功: {output_path}")
        print(f"  - 文件大小: {len(audio_data)} 字节")
        print(f"  - 时长: {len(audio_data) / (sample_rate * 2):.2f} 秒")
        
    except Exception as e:
        print(f"✗ 音频文件保存失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()