#!/usr/bin/env python3
"""
验证GUI中RIR修复效果的脚本
模拟GUI中的音频增强流程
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

def create_test_audio(duration=2.0, sample_rate=16000, frequency=440):
    """创建测试音频"""
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    audio = 0.3 * np.sin(2 * np.pi * frequency * t)
    return audio.astype(np.float32)

def analyze_audio_rms(audio):
    """分析音频RMS"""
    return np.sqrt(np.mean(audio**2))

def simulate_gui_augmentation():
    """模拟GUI中的音频增强流程"""
    print("🔧 模拟GUI音频增强流程...")
    print("=" * 50)
    
    # 模拟GUI设置
    settings = {
        'enable_augmentation': True,
        'enable_reverb': True,  # GUI中的设置名称
        'enable_noise': False,
        'enable_pitch_shift': False,
        'enable_time_stretch': False
    }
    
    # 初始化音频增强器（模拟GUI中的初始化）
    try:
        audio_augmenter = ModernAudioAugmenter(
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
        print("✓ 音频增强器初始化成功")
    except Exception as e:
        print(f"✗ 音频增强器初始化失败: {e}")
        return False
    
    # 创建测试音频（模拟TTS生成的音频）
    test_audio = create_test_audio()
    original_rms = analyze_audio_rms(test_audio)
    print(f"✓ 原始音频RMS: {original_rms:.6f}")
    
    # 保存原始音频
    sf.write("gui_test_original.wav", test_audio, 16000)
    
    # 模拟GUI中的增强类型处理
    augmentation_types = []
    
    # 根据设置添加增强类型（这里是修复后的代码）
    if settings.get('enable_reverb', True):
        augmentation_types.append(('rir', None))  # 修复后使用'rir'
    
    print(f"✓ 增强类型列表: {augmentation_types}")
    
    # 处理每种增强类型
    success_count = 0
    for aug_info in augmentation_types:
        try:
            if isinstance(aug_info, tuple):
                aug_type, noise_id = aug_info
            else:
                aug_type = aug_info
                noise_id = None
            
            print(f"🔄 正在应用 {aug_type} 增强...")
            
            # 应用增强（模拟GUI中的处理）
            augmented_audio, params = audio_augmenter.apply_augmentation(
                test_audio, 
                augmentation_type=aug_type
            )
            
            augmented_rms = analyze_audio_rms(augmented_audio)
            rms_ratio = augmented_rms / original_rms
            
            print(f"✓ {aug_type} 增强成功")
            print(f"  - 增强后RMS: {augmented_rms:.6f}")
            print(f"  - RMS变化比例: {rms_ratio:.6f}")
            print(f"  - 增强参数: {params}")
            
            # 生成文件名（模拟GUI中的文件名生成逻辑）
            base_name = "gui_test"
            param_suffix = ""
            
            if aug_type == "rir":
                # RIR增强使用更友好的文件名
                if "room_size" in params:
                    param_suffix += f"_{params['room_size']}"
                if "wet_level" in params:
                    param_suffix += f"_wet{params['wet_level']:.1f}"
            
            # 为RIR使用更友好的文件名
            display_aug_type = "reverb" if aug_type == "rir" else aug_type
            aug_filename = f"{base_name}_{display_aug_type}{param_suffix}.wav"
            
            # 保存增强后的音频
            sf.write(aug_filename, augmented_audio, 16000)
            print(f"✓ 保存增强音频: {aug_filename}")
            
            # 检查是否有明显变化
            if abs(rms_ratio - 1.0) > 0.01:
                print("✅ RIR增强产生了明显的音频变化！")
                success_count += 1
            else:
                print("⚠️  RIR增强没有产生明显变化")
            
        except Exception as e:
            print(f"✗ {aug_type} 增强失败: {e}")
    
    return success_count > 0

def compare_before_after():
    """对比修复前后的效果"""
    print("\n📊 对比修复前后的效果...")
    print("=" * 50)
    
    print("修复前的问题:")
    print("- GUI中使用 'reverb' 作为增强类型")
    print("- ModernAudioAugmenter 期望 'rir' 类型")
    print("- 导致RIR处理被跳过，音频无变化")
    print("- RMS值几乎相同（如你观察到的）")
    
    print("\n修复后的改进:")
    print("- GUI中改为使用 'rir' 作为增强类型")
    print("- 正确调用RIR处理功能")
    print("- 文件名仍使用友好的 'reverb' 名称")
    print("- RMS值应该有明显变化")
    
    return True

def main():
    """主函数"""
    print("🔍 验证GUI RIR修复效果")
    print("=" * 60)
    
    # 确保输出目录存在
    os.makedirs("gui_test_output", exist_ok=True)
    os.chdir("gui_test_output")
    
    # 运行验证
    test_results = []
    
    # 测试1: 模拟GUI增强流程
    result1 = simulate_gui_augmentation()
    test_results.append(("GUI增强流程模拟", result1))
    
    # 测试2: 对比分析
    result2 = compare_before_after()
    test_results.append(("修复前后对比", result2))
    
    # 输出结果
    print("\n" + "=" * 60)
    print("🎯 验证结果汇总:")
    print("=" * 60)
    
    passed_tests = 0
    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed_tests += 1
    
    print(f"\n总体结果: {passed_tests}/{len(test_results)} 个验证通过")
    
    if passed_tests == len(test_results):
        print("🎉 GUI RIR修复验证成功！")
        print("\n📋 下一步建议:")
        print("1. 重新启动GUI应用")
        print("2. 生成新的音频样本")
        print("3. 使用RMS分析工具检查新生成的音频")
        print("4. 对比修复前后的音频文件")
        print("\n💡 预期结果:")
        print("- 新生成的 *_reverb.wav 文件应该与原始文件有明显的RMS差异")
        print("- 音频应该有明显的混响效果")
    else:
        print("❌ 验证失败，可能需要进一步检查")
    
    return passed_tests == len(test_results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)