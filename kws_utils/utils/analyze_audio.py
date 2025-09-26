#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频文件分析脚本
检查生成的音频文件是否包含有效的音频数据
"""

import os
import wave
import numpy as np
from pathlib import Path

def analyze_wav_file(file_path):
    """分析WAV文件的详细信息"""
    try:
        with wave.open(file_path, 'rb') as wav_file:
            # 获取基本信息
            frames = wav_file.getnframes()
            sample_rate = wav_file.getframerate()
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            duration = frames / sample_rate
            
            # 读取音频数据
            audio_data = wav_file.readframes(frames)
            
            # 转换为numpy数组进行分析
            if sample_width == 1:
                audio_array = np.frombuffer(audio_data, dtype=np.uint8)
            elif sample_width == 2:
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
            elif sample_width == 4:
                audio_array = np.frombuffer(audio_data, dtype=np.int32)
            else:
                audio_array = np.frombuffer(audio_data, dtype=np.float32)
            
            # 计算统计信息
            max_amplitude = np.max(np.abs(audio_array))
            rms = np.sqrt(np.mean(audio_array.astype(np.float64) ** 2))
            zero_crossings = np.sum(np.diff(np.signbit(audio_array)))
            
            # 检查是否为静音
            is_silent = max_amplitude < 100  # 对于16位音频，这是一个很小的值
            
            return {
                'file_path': file_path,
                'file_size': os.path.getsize(file_path),
                'duration': duration,
                'sample_rate': sample_rate,
                'channels': channels,
                'sample_width': sample_width,
                'frames': frames,
                'max_amplitude': max_amplitude,
                'rms': rms,
                'zero_crossings': zero_crossings,
                'is_silent': is_silent,
                'valid': True
            }
            
    except Exception as e:
        return {
            'file_path': file_path,
            'file_size': os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            'error': str(e),
            'valid': False
        }

def main():
    """主函数"""
    print("分析Piper TTS生成的音频文件...")
    print("=" * 60)
    
    # 分析piper_tts_example生成的文件
    piper_example_dir = "output/piper_tts_example"
    piper_direct_dir = "output/piper_direct_test"
    
    print(f"\n1. 分析 {piper_example_dir} 中的音频文件:")
    print("-" * 40)
    
    piper_example_files = []
    if os.path.exists(piper_example_dir):
        for root, dirs, files in os.walk(piper_example_dir):
            for file in files:
                if file.endswith('.wav'):
                    file_path = os.path.join(root, file)
                    piper_example_files.append(file_path)
    
    piper_example_results = []
    for file_path in sorted(piper_example_files)[:10]:  # 只分析前10个文件
        result = analyze_wav_file(file_path)
        piper_example_results.append(result)
        
        rel_path = os.path.relpath(file_path, piper_example_dir)
        if result['valid']:
            print(f"✓ {rel_path}")
            print(f"  时长: {result['duration']:.2f}s, 采样率: {result['sample_rate']}Hz")
            print(f"  最大振幅: {result['max_amplitude']}, RMS: {result['rms']:.2f}")
            print(f"  静音: {'是' if result['is_silent'] else '否'}")
        else:
            print(f"✗ {rel_path} - 错误: {result['error']}")
        print()
    
    print(f"\n2. 分析 {piper_direct_dir} 中的音频文件 (对比):")
    print("-" * 40)
    
    piper_direct_files = []
    if os.path.exists(piper_direct_dir):
        for file in os.listdir(piper_direct_dir):
            if file.endswith('.wav'):
                file_path = os.path.join(piper_direct_dir, file)
                piper_direct_files.append(file_path)
    
    piper_direct_results = []
    for file_path in sorted(piper_direct_files):
        result = analyze_wav_file(file_path)
        piper_direct_results.append(result)
        
        rel_path = os.path.relpath(file_path, piper_direct_dir)
        if result['valid']:
            print(f"✓ {rel_path}")
            print(f"  时长: {result['duration']:.2f}s, 采样率: {result['sample_rate']}Hz")
            print(f"  最大振幅: {result['max_amplitude']}, RMS: {result['rms']:.2f}")
            print(f"  静音: {'是' if result['is_silent'] else '否'}")
        else:
            print(f"✗ {rel_path} - 错误: {result['error']}")
        print()
    
    # 生成总结报告
    print("\n3. 总结报告:")
    print("-" * 40)
    
    # piper_tts_example 统计
    valid_example = [r for r in piper_example_results if r['valid']]
    silent_example = [r for r in valid_example if r['is_silent']]
    
    print(f"piper_tts_example 文件:")
    print(f"  总文件数: {len(piper_example_results)}")
    print(f"  有效文件: {len(valid_example)}")
    print(f"  静音文件: {len(silent_example)}")
    
    if valid_example:
        avg_duration = np.mean([r['duration'] for r in valid_example])
        avg_amplitude = np.mean([r['max_amplitude'] for r in valid_example])
        print(f"  平均时长: {avg_duration:.2f}s")
        print(f"  平均最大振幅: {avg_amplitude:.2f}")
    
    # piper_direct_test 统计
    valid_direct = [r for r in piper_direct_results if r['valid']]
    silent_direct = [r for r in valid_direct if r['is_silent']]
    
    print(f"\npiper_direct_test 文件:")
    print(f"  总文件数: {len(piper_direct_results)}")
    print(f"  有效文件: {len(valid_direct)}")
    print(f"  静音文件: {len(silent_direct)}")
    
    if valid_direct:
        avg_duration = np.mean([r['duration'] for r in valid_direct])
        avg_amplitude = np.mean([r['max_amplitude'] for r in valid_direct])
        print(f"  平均时长: {avg_duration:.2f}s")
        print(f"  平均最大振幅: {avg_amplitude:.2f}")
    
    # 问题诊断
    print(f"\n4. 问题诊断:")
    print("-" * 40)
    
    if len(silent_example) > 0:
        print(f"⚠️  发现 {len(silent_example)} 个静音文件在 piper_tts_example 中")
        print("   这可能表明音频生成过程存在问题")
    
    if len(silent_direct) == 0 and len(silent_example) > 0:
        print("✓  piper_direct_test 文件正常，问题可能在 piper_tts_example 的实现中")
    
    if len(valid_example) < len(piper_example_results):
        print(f"⚠️  有 {len(piper_example_results) - len(valid_example)} 个文件无法正确读取")

if __name__ == "__main__":
    main()