#!/usr/bin/env python3
"""
测试RIR修复效果的脚本
验证GUI中的RIR处理是否正常工作
"""

import numpy as np
import soundfile as sf
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig

def create_test_audio(duration=2.0, sample_rate=16000, frequency=440):
    """创建测试音频"""
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    # 创建一个简单的正弦波
    audio = 0.3 * np.sin(2 * np.pi * frequency * t)
    return audio.astype(np.float32)

def analyze_audio_rms(audio):
    """分析音频RMS"""
    return np.sqrt(np.mean(audio**2))

def test_rir_processor_directly():
    """直接测试RIR处理器"""
    print("=== 直接测试RIR处理器 ===")
    
    try:
        # 创建RIR配置
        config = RIRConfig(
            rir_dir="data/rir",
            enable_synthetic_rir=True,
            wet_level=0.7,
            rir_probability=1.0  # 确保100%应用
        )
        
        # 初始化处理器
        processor = RIRProcessor(config)
        print("✓ RIR处理器初始化成功")
        
        # 创建测试音频
        test_audio = create_test_audio()
        original_rms = analyze_audio_rms(test_audio)
        print(f"✓ 原始音频RMS: {original_rms:.6f}")
        
        # 应用RIR处理
        processed_audio = processor.apply_rir(test_audio, room_size="all")
        processed_rms = analyze_audio_rms(processed_audio)
        print(f"✓ 处理后音频RMS: {processed_rms:.6f}")
        
        # 计算变化
        rms_ratio = processed_rms / original_rms
        print(f"✓ RMS变化比例: {rms_ratio:.6f}")
        
        # 保存测试文件
        sf.write("test_original_direct.wav", test_audio, 16000)
        sf.write("test_rir_direct.wav", processed_audio, 16000)
        print("✓ 测试文件已保存")
        
        return rms_ratio > 1.01 or rms_ratio < 0.99  # 检查是否有明显变化
        
    except Exception as e:
        print(f"✗ 直接测试失败: {e}")
        return False

def test_modern_audio_augmenter():
    """测试现代音频增强器的RIR功能"""
    print("\n=== 测试现代音频增强器RIR功能 ===")
    
    try:
        # 创建音频增强器
        augmenter = ModernAudioAugmenter(
            sample_rate=16000,
            enable_rir=True,
            rir_dir="data/rir",
            room_size="all",
            wet_level=0.7,
            enable_synthetic_rir=True,
            # 禁用其他增强功能
            enable_noise=False,
            enable_distortion=False,
            enable_compression=False,
            enable_filtering=False,
            enable_pitch_shift=False,
            enable_time_stretch=False
        )
        print("✓ 音频增强器初始化成功")
        
        # 创建测试音频
        test_audio = create_test_audio()
        original_rms = analyze_audio_rms(test_audio)
        print(f"✓ 原始音频RMS: {original_rms:.6f}")
        
        # 应用RIR增强（使用正确的'rir'类型）
        augmented_audio, params = augmenter.apply_augmentation(test_audio, "rir")
        augmented_rms = analyze_audio_rms(augmented_audio)
        print(f"✓ 增强后音频RMS: {augmented_rms:.6f}")
        print(f"✓ 增强参数: {params}")
        
        # 计算变化
        rms_ratio = augmented_rms / original_rms
        print(f"✓ RMS变化比例: {rms_ratio:.6f}")
        
        # 保存测试文件
        sf.write("test_original_augmenter.wav", test_audio, 16000)
        sf.write("test_rir_augmenter.wav", augmented_audio, 16000)
        print("✓ 测试文件已保存")
        
        return rms_ratio > 1.01 or rms_ratio < 0.99  # 检查是否有明显变化
        
    except Exception as e:
        print(f"✗ 增强器测试失败: {e}")
        return False

def test_multiple_applications():
    """测试多次应用RIR的效果"""
    print("\n=== 测试多次RIR应用效果 ===")
    
    try:
        augmenter = ModernAudioAugmenter(
            sample_rate=16000,
            enable_rir=True,
            rir_dir="data/rir",
            room_size="all",
            wet_level=0.7,
            enable_synthetic_rir=True,
            enable_noise=False,
            enable_distortion=False,
            enable_compression=False,
            enable_filtering=False,
            enable_pitch_shift=False,
            enable_time_stretch=False
        )
        
        test_audio = create_test_audio()
        original_rms = analyze_audio_rms(test_audio)
        
        print(f"原始音频RMS: {original_rms:.6f}")
        
        # 多次应用RIR
        different_results = 0
        for i in range(5):
            augmented_audio, params = augmenter.apply_augmentation(test_audio, "rir")
            augmented_rms = analyze_audio_rms(augmented_audio)
            rms_ratio = augmented_rms / original_rms
            
            print(f"第{i+1}次应用 - RMS: {augmented_rms:.6f}, 比例: {rms_ratio:.6f}, 参数: {params}")
            
            if abs(rms_ratio - 1.0) > 0.01:  # 如果有明显变化
                different_results += 1
            
            # 保存每次的结果
            sf.write(f"test_rir_multiple_{i+1}.wav", augmented_audio, 16000)
        
        print(f"✓ {different_results}/5 次应用产生了明显的RMS变化")
        return different_results > 0
        
    except Exception as e:
        print(f"✗ 多次应用测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🔧 开始RIR修复效果测试...")
    print("=" * 50)
    
    # 确保输出目录存在
    os.makedirs("test_output", exist_ok=True)
    os.chdir("test_output")
    
    # 运行测试
    test_results = []
    
    # 测试1: 直接测试RIR处理器
    result1 = test_rir_processor_directly()
    test_results.append(("RIR处理器直接测试", result1))
    
    # 测试2: 测试音频增强器
    result2 = test_modern_audio_augmenter()
    test_results.append(("音频增强器RIR测试", result2))
    
    # 测试3: 测试多次应用
    result3 = test_multiple_applications()
    test_results.append(("多次RIR应用测试", result3))
    
    # 输出测试结果
    print("\n" + "=" * 50)
    print("🎯 测试结果汇总:")
    print("=" * 50)
    
    passed_tests = 0
    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed_tests += 1
    
    print(f"\n总体结果: {passed_tests}/{len(test_results)} 个测试通过")
    
    if passed_tests == len(test_results):
        print("🎉 所有测试通过！RIR功能修复成功！")
        print("\n📋 建议:")
        print("1. 检查生成的测试音频文件，听取混响效果")
        print("2. 重新运行GUI生成音频，验证RIR效果")
        print("3. 使用RMS分析工具检查新生成的音频")
    elif passed_tests > 0:
        print("⚠️  部分测试通过，RIR功能部分正常")
        print("建议检查失败的测试项目")
    else:
        print("❌ 所有测试失败，RIR功能仍有问题")
        print("建议检查RIR目录和配置")
    
    return passed_tests == len(test_results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)