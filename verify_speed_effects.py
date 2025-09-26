#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证速度变化效果的脚本

此脚本用于验证生成的速度变化音频文件的质量和正确性
"""

import os
import librosa
import numpy as np
import soundfile as sf
from pathlib import Path

def analyze_audio_speed(file_path):
    """
    分析音频文件的速度特征
    
    Args:
        file_path: 音频文件路径
        
    Returns:
        dict: 包含音频分析结果的字典
    """
    try:
        # 加载音频
        audio, sr = librosa.load(file_path, sr=None)
        
        # 计算音频时长
        duration = len(audio) / sr
        
        # 计算音频能量
        energy = np.mean(audio ** 2)
        
        # 计算零交叉率（可以反映语音的清晰度）
        zcr = librosa.feature.zero_crossing_rate(audio)[0]
        avg_zcr = np.mean(zcr)
        
        # 计算频谱质心（可以反映音频的音调特征）
        spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        avg_spectral_centroid = np.mean(spectral_centroids)
        
        return {
            'duration': duration,
            'energy': energy,
            'avg_zcr': avg_zcr,
            'avg_spectral_centroid': avg_spectral_centroid,
            'sample_rate': sr,
            'file_size': os.path.getsize(file_path)
        }
        
    except Exception as e:
        print(f"分析文件 {file_path} 时出错: {e}")
        return None

def verify_speed_effects():
    """
    验证速度变化效果
    """
    effects_dir = Path("test_output/advanced_effects/effects")
    
    if not effects_dir.exists():
        print("错误: effects目录不存在")
        return
    
    # 查找速度变化文件
    speed_files = list(effects_dir.glob("*speed*.wav"))
    
    if not speed_files:
        print("错误: 没有找到速度变化文件")
        return
    
    print(f"找到 {len(speed_files)} 个速度变化文件")
    print("\n=== 速度变化效果分析 ===")
    
    # 按速度因子分组
    speed_groups = {}
    for file_path in speed_files:
        filename = file_path.name
        # 提取速度因子
        if "speed_" in filename:
            speed_factor = filename.split("speed_")[1].split(".wav")[0]
            if speed_factor not in speed_groups:
                speed_groups[speed_factor] = []
            speed_groups[speed_factor].append(file_path)
    
    # 分析每个速度因子的文件
    for speed_factor in sorted(speed_groups.keys()):
        files = speed_groups[speed_factor]
        print(f"\n--- 速度因子: {speed_factor} ---")
        print(f"文件数量: {len(files)}")
        
        durations = []
        energies = []
        
        for file_path in files[:3]:  # 只分析前3个文件
            analysis = analyze_audio_speed(file_path)
            if analysis:
                durations.append(analysis['duration'])
                energies.append(analysis['energy'])
                print(f"  {file_path.name}:")
                print(f"    时长: {analysis['duration']:.3f}s")
                print(f"    能量: {analysis['energy']:.6f}")
                print(f"    平均零交叉率: {analysis['avg_zcr']:.6f}")
                print(f"    平均频谱质心: {analysis['avg_spectral_centroid']:.2f} Hz")
        
        if durations:
            avg_duration = np.mean(durations)
            avg_energy = np.mean(energies)
            print(f"  平均时长: {avg_duration:.3f}s")
            print(f"  平均能量: {avg_energy:.6f}")
    
    # 比较不同速度因子的效果
    print("\n=== 速度变化效果对比 ===")
    
    # 找到原始文件和变速文件进行对比
    original_files = list(Path("test_output/advanced_effects/positive").glob("wake_word_*.wav"))
    
    if original_files:
        # 分析第一个原始文件
        original_file = original_files[0]
        original_analysis = analyze_audio_speed(original_file)
        
        if original_analysis:
            print(f"原始文件 ({original_file.name}):")
            print(f"  时长: {original_analysis['duration']:.3f}s")
            print(f"  能量: {original_analysis['energy']:.6f}")
            
            # 对比各个速度变化版本
            base_name = original_file.stem
            for speed_factor in sorted(speed_groups.keys()):
                speed_file = effects_dir / f"{base_name}_speed_{speed_factor}.wav"
                if speed_file.exists():
                    speed_analysis = analyze_audio_speed(speed_file)
                    if speed_analysis:
                        duration_ratio = speed_analysis['duration'] / original_analysis['duration']
                        expected_ratio = 1.0 / float(speed_factor)
                        ratio_error = abs(duration_ratio - expected_ratio) / expected_ratio * 100
                        
                        print(f"\n速度 {speed_factor}x:")
                        print(f"  实际时长比例: {duration_ratio:.3f}")
                        print(f"  期望时长比例: {expected_ratio:.3f}")
                        print(f"  误差: {ratio_error:.1f}%")
                        
                        if ratio_error < 5:  # 误差小于5%认为正常
                            print(f"  ✓ 速度变化效果正常")
                        else:
                            print(f"  ⚠ 速度变化效果可能有问题")

def main():
    """
    主函数
    """
    print("开始验证速度变化效果...")
    verify_speed_effects()
    print("\n验证完成！")

if __name__ == "__main__":
    main()