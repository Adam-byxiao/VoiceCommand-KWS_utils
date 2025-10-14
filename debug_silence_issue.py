#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试空白填充问题
"""

import os
import soundfile as sf
from kws_utils.data_generator.tts_generator import TTSGenerator, TTSConfig

def test_silence_padding():
    """测试空白填充功能"""
    print("=== 调试空白填充问题 ===")
    
    # 创建测试目录
    test_dir = "output/silence_test"
    os.makedirs(test_dir, exist_ok=True)
    print(f"测试文件将保存到: {os.path.abspath(test_dir)}")
    
    # 创建TTS配置
    tts_config = TTSConfig(engine="piper")
    tts_generator = TTSGenerator(tts_config)
    
    print("=== 测试1: 直接调用synthesize方法（空文本） ===")
    test_file1 = os.path.join(test_dir, "test1_empty_text_should_be_1.6s.wav")
    success1 = tts_generator.synthesize("", test_file1)
    print(f"直接synthesize结果: {success1}")
    print(f"文件保存为: {test_file1}")
    
    if success1 and os.path.exists(test_file1):
        audio_data, sample_rate = sf.read(test_file1)
        duration1 = len(audio_data) / sample_rate
        print(f"直接synthesize音频时长: {duration1:.3f} 秒")
        print(f"预期时长: 1.6 秒（0.8 + 0.8）")
        print(f"差异: {abs(duration1 - 1.6):.3f} 秒")
    
    print("\n=== 测试2: 直接调用synthesize方法（短文本） ===")
    test_file2 = os.path.join(test_dir, "test2_hi_text_should_be_over_1.6s.wav")
    success2 = tts_generator.synthesize("hi", test_file2)
    print(f"文件保存为: {test_file2}")
    print(f"直接synthesize结果: {success2}")
    
    if success2 and os.path.exists(test_file2):
        audio_data, sample_rate = sf.read(test_file2)
        duration2 = len(audio_data) / sample_rate
        print(f"直接synthesize音频时长: {duration2:.3f} 秒")
        print(f"预期时长: 至少1.6秒 + 语音时长")
    
    print("\n=== 测试3: 使用generate_wake_words方法（空文本） ===")
    results3 = tts_generator.generate_wake_words(
        wake_words=[""],
        output_dir=test_dir,
        speakers=[0],
        variations_per_word=1
    )
    print(f"generate_wake_words结果: {results3}")
    
    # 检查生成的文件
    for sample in results3.get("samples", []):
        if sample["success"] and os.path.exists(sample["output_path"]):
            audio_data, sample_rate = sf.read(sample["output_path"])
            duration = len(audio_data) / sample_rate
            print(f"generate_wake_words音频时长: {duration:.3f} 秒, 文件: {sample['output_path']}")
            print(f"预期时长: 1.6 秒")
            print(f"差异: {abs(duration - 1.6):.3f} 秒")
    
    print("\n=== 测试4: 使用generate_wake_words方法（短文本） ===")
    results4 = tts_generator.generate_wake_words(
        wake_words=["hi"],
        output_dir=test_dir,
        speakers=[0],
        variations_per_word=1
    )
    print(f"generate_wake_words结果: {results4}")
    
    # 检查生成的文件
    for sample in results4.get("samples", []):
        if sample["success"] and os.path.exists(sample["output_path"]):
            audio_data, sample_rate = sf.read(sample["output_path"])
            duration = len(audio_data) / sample_rate
            print(f"generate_wake_words音频时长: {duration:.3f} 秒, 文件: {sample['output_path']}")
            print(f"预期时长: 至少1.6秒 + 语音时长")

if __name__ == "__main__":
    test_silence_padding()