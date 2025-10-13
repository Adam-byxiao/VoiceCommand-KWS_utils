#!/usr/bin/env python3
"""
验证生成的音频文件的说话人信息
"""

import json
import os
from pathlib import Path
import librosa
import numpy as np

def analyze_audio_files():
    """分析最新生成的音频文件"""
    
    # 找到最新的生成目录
    temp_gen_dir = Path("temp_gen")
    if not temp_gen_dir.exists():
        print("❌ temp_gen目录不存在")
        return
    
    # 获取最新的生成目录
    gen_dirs = [d for d in temp_gen_dir.iterdir() if d.is_dir()]
    if not gen_dirs:
        print("❌ 没有找到生成目录")
        return
    
    latest_dir = max(gen_dirs, key=lambda x: x.name)
    print(f"📁 分析目录: {latest_dir}")
    
    # 分析每个说话人目录
    for speaker_dir in latest_dir.iterdir():
        if not speaker_dir.is_dir() or not speaker_dir.name.startswith("speaker_"):
            continue
            
        print(f"\n🎤 分析说话人目录: {speaker_dir.name}")
        
        # 检查数据集配置
        dataset_file = speaker_dir / "kws_dataset.json"
        if dataset_file.exists():
            with open(dataset_file, 'r', encoding='utf-8') as f:
                dataset_info = json.load(f)
            
            print(f"  📊 处理分支数量: {len(dataset_info['metadata']['processing_branches'])}")
            print("  🔧 使用的增强分支:")
            for branch in dataset_info['metadata']['processing_branches']:
                print(f"    - {branch['name']}: {branch['description']}")
        
        # 检查positive目录中的音频文件
        positive_dir = speaker_dir / "positive"
        if positive_dir.exists():
            audio_files = list(positive_dir.glob("*.wav"))
            print(f"  🎵 音频文件数量: {len(audio_files)}")
            
            # 分析前几个音频文件
            for i, audio_file in enumerate(audio_files[:3]):
                try:
                    # 加载音频
                    y, sr = librosa.load(audio_file, sr=None)
                    duration = len(y) / sr
                    
                    # 从文件名解析说话人信息
                    filename = audio_file.name
                    parts = filename.split('_')
                    if len(parts) >= 4:
                        speaker_id = parts[2][1:]  # 去掉's'前缀
                        print(f"    📄 {filename}")
                        print(f"      - 说话人ID: {speaker_id}")
                        print(f"      - 时长: {duration:.2f}秒")
                        print(f"      - 采样率: {sr}Hz")
                        print(f"      - 文件大小: {audio_file.stat().st_size} bytes")
                    
                except Exception as e:
                    print(f"    ❌ 分析 {audio_file.name} 失败: {e}")
        
        # 检查synthesis_results.json
        synthesis_file = positive_dir / "synthesis_results.json"
        if synthesis_file.exists():
            with open(synthesis_file, 'r', encoding='utf-8') as f:
                synthesis_results = json.load(f)
            
            print(f"  📋 合成结果记录数量: {len(synthesis_results)}")
            
            # 统计说话人分布
            speaker_counts = {}
            for result in synthesis_results:
                speaker_id = result.get('speaker', 'unknown')
                speaker_counts[speaker_id] = speaker_counts.get(speaker_id, 0) + 1
            
            print("  👥 说话人分布:")
            for speaker_id, count in sorted(speaker_counts.items()):
                print(f"    - 说话人 {speaker_id}: {count} 个样本")

if __name__ == "__main__":
    print("🔍 开始验证音频文件...")
    analyze_audio_files()
    print("\n✅ 验证完成！")