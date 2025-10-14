#!/usr/bin/env python3
"""
测试噪声增强功能
验证每个噪声选项是否能正确对应到噪声文件并生成合理的增强结果
"""

import numpy as np
import logging
from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_noise_augmentation():
    """测试噪声增强功能"""
    print("=" * 60)
    print("测试噪声增强功能")
    print("=" * 60)
    
    # 创建音频增强器，只启用噪声功能
    augmenter = ModernAudioAugmenter(
        sample_rate=16000,
        enable_noise=True,
        enable_rir=False,
        enable_distortion=False,
        enable_compression=False,
        enable_filtering=False,
        enable_pitch_shift=False,
        enable_time_stretch=False,
        noise_ids=["0001", "0010", "0019", "0040", "0042"]  # 测试所有噪声ID
    )
    
    # 创建测试音频信号（1秒的正弦波）
    duration = 1.0
    sample_rate = 16000
    t = np.linspace(0, duration, int(sample_rate * duration))
    test_audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440Hz正弦波
    
    print(f"原始音频信号: 长度={len(test_audio)}, RMS={np.sqrt(np.mean(test_audio**2)):.4f}")
    
    # 测试每个噪声类型
    for noise_id in ["0001", "0010", "0019", "0040", "0042"]:
        print(f"\n测试噪声ID: {noise_id}")
        print("-" * 40)
        
        # 检查噪声增强器是否存在
        if 'noise' in augmenter.augmenters and noise_id in augmenter.augmenters['noise']:
            noise_augmenter = augmenter.augmenters['noise'][noise_id]
            print(f"噪声增强器类型: {type(noise_augmenter).__name__}")
            
            # 应用噪声增强
            try:
                augmented_audio = noise_augmenter(test_audio.copy(), sample_rate)
                
                # 计算增强后的音频特征
                original_rms = np.sqrt(np.mean(test_audio**2))
                augmented_rms = np.sqrt(np.mean(augmented_audio**2))
                
                # 计算信噪比
                noise_signal = augmented_audio - test_audio
                noise_rms = np.sqrt(np.mean(noise_signal**2))
                snr_db = 20 * np.log10(original_rms / noise_rms) if noise_rms > 0 else float('inf')
                
                print(f"原始RMS: {original_rms:.4f}")
                print(f"增强后RMS: {augmented_rms:.4f}")
                print(f"噪声RMS: {noise_rms:.4f}")
                print(f"信噪比: {snr_db:.2f} dB")
                print(f"增强成功: ✓")
                
            except Exception as e:
                print(f"增强失败: ✗ - {e}")
        else:
            print(f"噪声增强器不存在: ✗")
    
    # 测试随机增强
    print(f"\n测试随机噪声增强")
    print("-" * 40)
    try:
        augmented_audio, info = augmenter.apply_augmentation(test_audio.copy(), "noise")
        print(f"随机增强成功: ✓")
        print(f"增强信息: {info}")
        
        # 计算增强效果
        original_rms = np.sqrt(np.mean(test_audio**2))
        augmented_rms = np.sqrt(np.mean(augmented_audio**2))
        print(f"原始RMS: {original_rms:.4f}")
        print(f"增强后RMS: {augmented_rms:.4f}")
        
    except Exception as e:
        print(f"随机增强失败: ✗ - {e}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_noise_augmentation()