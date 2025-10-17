#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试简洁音频增强记录格式
"""

import os
import time
from datetime import datetime
from pathlib import Path

def test_simple_recording():
    """测试简洁记录格式"""
    
    # 模拟记录文件路径
    log_file = Path("test_audio_enhancement_simple.log")
    
    # 删除旧的测试文件
    if log_file.exists():
        log_file.unlink()
    
    # 模拟会话开始
    session_start = datetime.now()
    
    # 创建文件头
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write("# 音频增强记录 - 简洁格式\n")
        f.write("# 格式: [时间戳] 记录音频增强参数 #序号: 应用的效果列表\n")
        f.write(f"# 会话开始时间: {session_start.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("# 设置将在第一次记录时写入\n\n")
    
    # 模拟设置信息（只写一次）
    settings = {
        'noise_probability': 0.3,
        'noise_level_min': 0.1,
        'noise_level_max': 0.3,
        'duration_scaling_probability': 0.4,
        'duration_scaling_min': 0.8,
        'duration_scaling_max': 1.2,
        'volume_min': 0.7,
        'volume_max': 1.0
    }
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"# 设置: noise_prob={settings['noise_probability']}")
        f.write(f"({settings['noise_level_min']}-{settings['noise_level_max']}), ")
        f.write(f"duration_prob={settings['duration_scaling_probability']}")
        f.write(f"({settings['duration_scaling_min']}-{settings['duration_scaling_max']}), ")
        f.write(f"volume=({settings['volume_min']}-{settings['volume_max']})\n\n")
    
    # 模拟多次音频增强记录
    test_cases = [
        (1, ["noise_0.25", "duration_1.05", "volume_0.85"]),
        (2, ["noise_0.18", "volume_0.92"]),
        (3, ["duration_0.95", "volume_0.78"]),
        (4, []),  # 无增强
        (5, ["noise_0.30", "duration_1.15", "volume_0.88"]),
        (6, ["noise_0.22", "volume_0.95"]),
        (7, ["duration_1.08"]),
        (8, ["noise_0.28", "duration_0.92", "volume_0.82"]),
        (9, ["volume_0.90"]),
        (10, ["noise_0.35", "duration_1.12", "volume_0.75"])
    ]
    
    print("开始测试简洁记录格式...")
    
    for output_count, effects in test_cases:
        timestamp = datetime.now().strftime('%H:%M:%S')
        effects_str = ', '.join(effects) if effects else '无增强'
        
        # 写入记录
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] 记录音频增强参数 #{output_count}: {effects_str}\n")
        
        print(f"记录 #{output_count}: {effects_str}")
        time.sleep(0.1)  # 模拟时间间隔
    
    print(f"\n测试完成！记录文件: {log_file}")
    
    # 显示文件大小对比
    file_size = log_file.stat().st_size
    print(f"简洁格式文件大小: {file_size} 字节")
    
    # 读取并显示文件内容
    print("\n文件内容预览:")
    print("-" * 50)
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
        print(content)
    print("-" * 50)
    
    # 计算数据密度
    lines = content.split('\n')
    data_lines = [line for line in lines if line.startswith('[')]
    print(f"总行数: {len(lines)}")
    print(f"数据行数: {len(data_lines)}")
    print(f"数据密度: {len(data_lines)/len(lines)*100:.1f}%")
    print(f"平均每条记录字节数: {file_size/len(data_lines):.1f}")

if __name__ == "__main__":
    test_simple_recording()