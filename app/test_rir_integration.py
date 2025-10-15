#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RIR功能集成测试脚本
测试新的RIR处理器与GUI的完整集成
"""

import sys
import os
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig

def create_test_audio(duration=1.0, sample_rate=16000):
    """创建测试音频信号"""
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    # 创建一个包含多个频率的测试信号
    audio = (np.sin(2 * np.pi * 440 * t) +  # A4音符
             0.5 * np.sin(2 * np.pi * 880 * t) +  # A5音符
             0.3 * np.sin(2 * np.pi * 1320 * t))  # E6音符
    
    # 添加包络以避免突然的开始和结束
    envelope = np.exp(-t * 2)  # 指数衰减
    audio = audio * envelope
    
    # 归一化
    audio = audio / np.max(np.abs(audio)) * 0.8
    return audio.astype(np.float32)

def test_rir_processor():
    """测试RIR处理器"""
    print("=== 测试RIR处理器 ===")
    
    try:
        # 创建RIR配置
        config = RIRConfig(
            rir_dir="data/rir",
            enable_synthetic_rir=True,
            wet_level=0.7
        )
        
        # 初始化RIR处理器
        processor = RIRProcessor(config)
        print(f"✓ RIR处理器初始化成功")
        
        # 显示摘要
        summary = processor.get_summary()
        print(f"✓ RIR摘要: {summary}")
        
        # 创建测试音频
        test_audio = create_test_audio()
        print(f"✓ 创建测试音频: {len(test_audio)} 采样点")
        
        # 测试不同房间大小的RIR
        room_sizes = ['small', 'medium', 'large', 'all']
        
        for room_size in room_sizes:
            try:
                processed_audio = processor.apply_rir(test_audio, room_size)
                print(f"✓ {room_size}房间RIR处理成功: {len(processed_audio)} 采样点")
                
                # 保存测试结果
                output_file = f"test_rir_{room_size}.wav"
                sf.write(output_file, processed_audio, 16000)
                print(f"  保存到: {output_file}")
                
            except Exception as e:
                print(f"✗ {room_size}房间RIR处理失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ RIR处理器测试失败: {e}")
        return False

def test_audio_augmenter_integration():
    """测试音频增强器的RIR集成"""
    print("\n=== 测试音频增强器RIR集成 ===")
    
    try:
        # 创建音频增强器（包含RIR功能）
        augmenter = ModernAudioAugmenter(
            sample_rate=16000,
            enable_rir=True,
            rir_dir="data/rir",
            room_size="all",
            wet_level=0.6,
            enable_synthetic_rir=True,
            # 禁用其他增强功能以专注测试RIR
            enable_noise=False,
            enable_distortion=False,
            enable_compression=False,
            enable_filtering=False,
            enable_pitch_shift=False,
            enable_time_stretch=False
        )
        print(f"✓ 音频增强器初始化成功")
        
        # 获取增强器信息
        info = augmenter.get_augmentation_info()
        print(f"✓ 增强器信息: {info}")
        
        # 创建测试音频
        test_audio = create_test_audio()
        print(f"✓ 创建测试音频: {len(test_audio)} 采样点")
        
        # 应用RIR增强
        augmented_audio, params = augmenter.apply_augmentation(test_audio, "rir")
        print(f"✓ RIR增强成功: {len(augmented_audio)} 采样点")
        print(f"  增强参数: {params}")
        
        # 保存增强结果
        output_file = "test_augmented_rir.wav"
        sf.write(output_file, augmented_audio, 16000)
        print(f"  保存到: {output_file}")
        
        # 保存原始音频用于对比
        sf.write("test_original.wav", test_audio, 16000)
        print(f"  原始音频保存到: test_original.wav")
        
        return True
        
    except Exception as e:
        print(f"✗ 音频增强器RIR集成测试失败: {e}")
        return False

def test_different_configurations():
    """测试不同的RIR配置"""
    print("\n=== 测试不同RIR配置 ===")
    
    configurations = [
        {"room_size": "small", "wet_level": 0.3, "enable_synthetic_rir": True},
        {"room_size": "medium", "wet_level": 0.5, "enable_synthetic_rir": True},
        {"room_size": "large", "wet_level": 0.7, "enable_synthetic_rir": True},
        {"room_size": "all", "wet_level": 0.4, "enable_synthetic_rir": False},
    ]
    
    test_audio = create_test_audio()
    
    for i, config in enumerate(configurations):
        try:
            print(f"\n配置 {i+1}: {config}")
            
            augmenter = ModernAudioAugmenter(
                sample_rate=16000,
                enable_rir=True,
                rir_dir="data/rir",
                enable_noise=False,
                enable_distortion=False,
                enable_compression=False,
                enable_filtering=False,
                enable_pitch_shift=False,
                enable_time_stretch=False,
                **config
            )
            
            augmented_audio, params = augmenter.apply_augmentation(test_audio, "rir")
            
            output_file = f"test_config_{i+1}.wav"
            sf.write(output_file, augmented_audio, 16000)
            
            print(f"✓ 配置 {i+1} 测试成功")
            print(f"  参数: {params}")
            print(f"  保存到: {output_file}")
            
        except Exception as e:
            print(f"✗ 配置 {i+1} 测试失败: {e}")

def main():
    """主测试函数"""
    print("RIR功能集成测试")
    print("=" * 50)
    
    # 切换到输出目录
    output_dir = Path("test_output")
    output_dir.mkdir(exist_ok=True)
    os.chdir(output_dir)
    
    success_count = 0
    total_tests = 3
    
    # 测试1: RIR处理器
    if test_rir_processor():
        success_count += 1
    
    # 测试2: 音频增强器集成
    if test_audio_augmenter_integration():
        success_count += 1
    
    # 测试3: 不同配置
    try:
        test_different_configurations()
        success_count += 1
        print(f"\n✓ 不同配置测试完成")
    except Exception as e:
        print(f"\n✗ 不同配置测试失败: {e}")
    
    # 总结
    print("\n" + "=" * 50)
    print(f"测试完成: {success_count}/{total_tests} 通过")
    
    if success_count == total_tests:
        print("🎉 所有测试通过！RIR功能集成成功！")
    else:
        print("⚠️  部分测试失败，请检查错误信息")
    
    print(f"\n测试文件保存在: {Path.cwd()}")

if __name__ == "__main__":
    main()