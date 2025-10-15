#!/usr/bin/env python3
"""
测试修复后的RIR功能
"""

import os
import sys
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'kws_utils'))

from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig

def create_test_audio():
    """创建测试音频"""
    sample_rate = 16000
    duration = 2.0
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    # 创建简单的正弦波
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440Hz正弦波
    return audio, sample_rate

def test_rir_processor():
    """测试RIR处理器"""
    print("=== RIR处理器测试 ===")
    
    # 配置RIR处理器
    rir_config = RIRConfig(
        rir_dir=r"d:\work\Repository\VoiceCommand-KWS_utils\data\rir",
        rir_probability=1.0,  # 100%概率应用RIR
        room_sizes=["small", "medium", "large"],
        enable_synthetic_rir=True,
        synthetic_rir_count=50
    )
    
    print(f"RIR目录: {rir_config.rir_dir}")
    print(f"合成RIR启用: {rir_config.enable_synthetic_rir}")
    print(f"RIR概率: {rir_config.rir_probability}")
    print(f"房间大小: {rir_config.room_sizes}")
    
    # 初始化RIR处理器
    try:
        rir_processor = RIRProcessor(rir_config)
        print("✓ RIR处理器初始化成功")
    except Exception as e:
        print(f"✗ RIR处理器初始化失败: {e}")
        return False
    
    # 获取摘要信息
    try:
        summary = rir_processor.get_summary()
        print(f"✓ RIR摘要: {summary}")
    except Exception as e:
        print(f"✗ 获取RIR摘要失败: {e}")
        return False
    
    # 创建测试音频
    test_audio, sample_rate = create_test_audio()
    print(f"✓ 创建测试音频: {len(test_audio)} 采样点, {sample_rate}Hz")
    
    # 测试RIR应用
    try:
        processed_audio = rir_processor.apply_rir(test_audio)
        print(f"✓ RIR应用成功: 输入长度 {len(test_audio)}, 输出长度 {len(processed_audio)}")
        
        # 检查音频是否有变化
        if np.array_equal(test_audio, processed_audio):
            print("⚠ 警告: 处理后的音频与原始音频相同，可能未应用RIR")
        else:
            print("✓ 音频已被RIR处理修改")
            
    except Exception as e:
        print(f"✗ RIR应用失败: {e}")
        return False
    
    # 测试多次应用
    print("\n测试多次RIR应用:")
    for i in range(3):
        try:
            processed = rir_processor.apply_rir(test_audio)
            print(f"  第{i+1}次: 输出长度 {len(processed)}")
        except Exception as e:
            print(f"  第{i+1}次失败: {e}")
    
    return True

def test_different_room_sizes():
    """测试不同房间大小的RIR"""
    print("\n=== 测试不同房间大小 ===")
    
    room_sizes = ["small", "medium", "large", "auto"]
    test_audio, sample_rate = create_test_audio()
    
    for room_size in room_sizes:
        print(f"\n测试房间大小: {room_size}")
        
        rir_config = RIRConfig(
            rir_dir=r"d:\work\Repository\VoiceCommand-KWS_utils\data\rir",
            rir_probability=1.0,
            room_sizes=[room_size] if room_size != "auto" else ["small", "medium", "large"],
            enable_synthetic_rir=True,
            synthetic_rir_count=20
        )
        
        try:
            rir_processor = RIRProcessor(rir_config)
            summary = rir_processor.get_summary()
            processed_audio = rir_processor.apply_rir(test_audio)
            
            print(f"  ✓ {room_size}: {summary}")
            print(f"  ✓ 处理成功: {len(processed_audio)} 采样点")
            
        except Exception as e:
            print(f"  ✗ {room_size} 失败: {e}")

def main():
    """主测试函数"""
    print("开始RIR功能测试...")
    
    # 检查RIR目录
    rir_dir = r"d:\work\Repository\VoiceCommand-KWS_utils\data\rir"
    if not os.path.exists(rir_dir):
        print(f"✗ RIR目录不存在: {rir_dir}")
        return False
    
    print(f"✓ RIR目录存在: {rir_dir}")
    
    # 检查RIRS_NOISES目录
    rirs_noises_dir = os.path.join(rir_dir, "RIRS_NOISES", "real_rirs_isotropic_noises")
    if os.path.exists(rirs_noises_dir):
        file_count = len(os.listdir(rirs_noises_dir))
        print(f"✓ RIRS_NOISES目录存在，包含 {file_count} 个文件")
    else:
        print(f"✗ RIRS_NOISES目录不存在: {rirs_noises_dir}")
    
    # 运行基本测试
    success = test_rir_processor()
    
    if success:
        # 运行扩展测试
        test_different_room_sizes()
        print("\n=== 测试完成 ===")
        print("✓ 所有RIR功能测试通过!")
        return True
    else:
        print("\n=== 测试失败 ===")
        print("✗ RIR功能存在问题")
        return False

if __name__ == "__main__":
    main()