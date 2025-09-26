#!/usr/bin/env python3
"""
测试标准Piper VCTK模型的功能
"""

import os
import sys
import wave
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    import piper
    from piper import PiperVoice, SynthesisConfig
    print("✓ Piper库导入成功")
except ImportError as e:
    print(f"✗ Piper库导入失败: {e}")
    print("请安装piper-tts: pip install piper-tts")
    sys.exit(1)

def test_standard_piper_model():
    """测试标准Piper VCTK模型"""
    
    # 模型路径
    model_dir = project_root / "model" / "piper-standard"
    model_path = model_dir / "en_GB-vctk-medium.onnx"
    config_path = model_dir / "en_GB-vctk-medium.onnx.json"
    
    # 检查文件是否存在
    if not model_path.exists():
        print(f"✗ 模型文件不存在: {model_path}")
        return False
        
    if not config_path.exists():
        print(f"✗ 配置文件不存在: {config_path}")
        return False
    
    print(f"✓ 模型文件存在: {model_path}")
    print(f"✓ 配置文件存在: {config_path}")
    
    # 读取配置信息
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print(f"✓ 配置文件读取成功")
        print(f"  - 采样率: {config['audio']['sample_rate']}Hz")
        print(f"  - 质量: {config['audio']['quality']}")
        print(f"  - eSpeak语音: {config['espeak']['voice']}")
        print(f"  - 音素类型: {config['phoneme_type']}")
        
        # 检查说话人数量
        if 'speaker_id_map' in config:
            speaker_count = len(config['speaker_id_map'])
            print(f"  - 说话人数量: {speaker_count}")
        else:
            print("  - 单说话人模型")
            
    except Exception as e:
        print(f"✗ 配置文件读取失败: {e}")
        return False
    
    # 初始化Piper语音
    try:
        print("\n正在初始化Piper语音...")
        voice = PiperVoice.load(str(model_path))
        print("✓ Piper语音初始化成功")
        
        # 获取模型信息
        try:
            sample_rate = getattr(voice.config, 'sample_rate', 'Unknown')
            print(f"  - 模型采样率: {sample_rate}Hz")
        except:
            print(f"  - 模型采样率: 从配置文件读取为 {config['audio']['sample_rate']}Hz")
        
        try:
            num_speakers = getattr(voice.config, 'num_speakers', 1)
            print(f"  - 说话人数量: {num_speakers}")
        except:
            # 从配置文件中获取说话人数量
            if 'speaker_id_map' in config:
                num_speakers = len(config['speaker_id_map'])
            else:
                num_speakers = 1
            print(f"  - 说话人数量: {num_speakers}")
        
    except Exception as e:
        print(f"✗ Piper语音初始化失败: {e}")
        return False
    
    # 创建输出目录
    output_dir = project_root / "output" / "standard_piper_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 测试文本
    test_texts = [
        "Hello, this is a test of the standard Piper VCTK model.",
        "The quick brown fox jumps over the lazy dog.",
        "Welcome to the voice command keyword spotting utilities.",
        "This model supports multiple speakers from the VCTK dataset.",
        "Testing text-to-speech synthesis with high quality audio."
    ]
    
    success_count = 0
    total_tests = len(test_texts)
    
    # 测试不同说话人（如果是多说话人模型）
    if num_speakers > 1:
        # 测试前5个说话人
        test_speakers = min(5, num_speakers)
        print(f"\n开始测试多说话人语音合成 (测试前{test_speakers}个说话人)...")
        
        for speaker_id in range(test_speakers):
            for i, text in enumerate(test_texts):
                try:
                    print(f"正在合成: 说话人{speaker_id}, 文本{i+1}")
                    
                    # 创建合成配置
                    syn_config = SynthesisConfig(speaker_id=speaker_id)
                    
                    # 合成语音
                    audio_data = b""
                    for audio_chunk in voice.synthesize(text, syn_config=syn_config):
                        audio_data += audio_chunk.audio_int16_bytes
                    
                    # 保存音频文件
                    output_file = output_dir / f"speaker_{speaker_id:02d}_text_{i+1:02d}.wav"
                    with wave.open(str(output_file), 'wb') as wav_file:
                        wav_file.setnchannels(1)  # 单声道
                        wav_file.setsampwidth(2)  # 16位
                        wav_file.setframerate(config['audio']['sample_rate'])
                        wav_file.writeframes(audio_data)
                    
                    print(f"  ✓ 成功保存: {output_file}")
                    success_count += 1
                    
                except Exception as e:
                    print(f"  ✗ 合成失败: {e}")
    else:
        # 单说话人模型测试
        print(f"\n开始测试单说话人语音合成...")
        
        for i, text in enumerate(test_texts):
            try:
                print(f"正在合成文本{i+1}: {text[:50]}...")
                
                # 合成语音
                audio_data = b""
                for audio_chunk in voice.synthesize(text):
                    audio_data += audio_chunk.audio_int16_bytes
                
                # 保存音频文件
                output_file = output_dir / f"single_speaker_text_{i+1:02d}.wav"
                with wave.open(str(output_file), 'wb') as wav_file:
                    wav_file.setnchannels(1)  # 单声道
                    wav_file.setsampwidth(2)  # 16位
                    wav_file.setframerate(config['audio']['sample_rate'])
                    wav_file.writeframes(audio_data)
                
                print(f"  ✓ 成功保存: {output_file}")
                success_count += 1
                
            except Exception as e:
                print(f"  ✗ 合成失败: {e}")
    
    # 测试总结
    print(f"\n=== 测试总结 ===")
    print(f"成功: {success_count}")
    total_expected = total_tests * (test_speakers if num_speakers > 1 else 1)
    print(f"失败: {total_expected - success_count}")
    print(f"输出目录: {output_dir}")
    
    return success_count > 0

if __name__ == "__main__":
    print("=== 标准Piper VCTK模型测试 ===")
    
    success = test_standard_piper_model()
    
    if success:
        print("\n✓ 标准Piper模型测试成功！")
        sys.exit(0)
    else:
        print("\n✗ 标准Piper模型测试失败！")
        sys.exit(1)