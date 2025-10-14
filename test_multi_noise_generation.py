#!/usr/bin/env python3
"""
测试多噪声文件生成功能
验证每个选中的噪声ID是否都能生成独立的增强文件
"""

import sys
import os
from pathlib import Path
import numpy as np
import soundfile as sf

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter

def test_multi_noise_generation():
    """测试多噪声文件生成功能"""
    print("=== 测试多噪声文件生成功能 ===")
    
    # 创建测试音频（1秒的正弦波）
    sample_rate = 22050
    duration = 1.0
    frequency = 440  # A4音符
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    test_audio = 0.3 * np.sin(2 * np.pi * frequency * t).astype(np.float32)
    
    print(f"生成测试音频: {len(test_audio)} 样本, 采样率: {sample_rate}Hz")
    
    # 选择多个噪声ID进行测试
    selected_noise_ids = ["0001", "0010", "0019"]
    print(f"选择的噪声ID: {selected_noise_ids}")
    
    # 初始化音频增强器
    augmenter = ModernAudioAugmenter(
        sample_rate=sample_rate,
        enable_noise=True,
        enable_rir=False,
        enable_distortion=False,
        enable_compression=False,
        enable_filtering=False,
        enable_pitch_shift=False,
        enable_time_stretch=False,
        noise_ids=selected_noise_ids,
        min_noise_amplitude=0.001,
        max_noise_amplitude=0.015
    )
    
    print(f"音频增强器初始化完成")
    print(f"可用的噪声增强器: {list(augmenter.augmenters.get('noise', {}).keys())}")
    
    # 创建输出目录
    output_dir = project_root / "test_output" / "multi_noise"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存原始音频
    original_file = output_dir / "original.wav"
    sf.write(str(original_file), test_audio, sample_rate)
    print(f"保存原始音频: {original_file}")
    
    # 为每个噪声ID生成增强文件
    generated_files = []
    for noise_id in selected_noise_ids:
        try:
            print(f"\n--- 测试噪声ID: {noise_id} ---")
            
            # 应用特定噪声增强
            augmented_audio, params = augmenter.apply_augmentation(
                test_audio.copy(),
                augmentation_type="noise",
                noise_id=noise_id
            )
            
            print(f"增强参数: {params}")
            
            # 生成文件名
            noise_mapping = {
                "0001": "人声噪音",
                "0010": "电话铃声噪音", 
                "0019": "掌声",
                "0040": "手机震动噪音",
                "0042": "雨声"
            }
            noise_desc = noise_mapping.get(noise_id, noise_id)
            
            filename = f"test_noise_{noise_id}_{noise_desc}"
            if "snr_db" in params:
                filename += f"_SNR{params['snr_db']}dB"
            filename += ".wav"
            
            output_file = output_dir / filename
            sf.write(str(output_file), augmented_audio, sample_rate)
            generated_files.append(output_file)
            
            print(f"✓ 成功生成: {filename}")
            print(f"  文件大小: {output_file.stat().st_size} 字节")
            print(f"  音频长度: {len(augmented_audio)} 样本")
            
        except Exception as e:
            print(f"✗ 噪声ID {noise_id} 增强失败: {e}")
    
    # 测试随机噪声增强
    print(f"\n--- 测试随机噪声增强 ---")
    try:
        augmented_audio, params = augmenter.apply_augmentation(
            test_audio.copy(),
            augmentation_type="noise"
        )
        
        print(f"随机增强参数: {params}")
        
        filename = "test_noise_random"
        if "noise_id" in params:
            filename += f"_{params['noise_id']}"
        if "snr_db" in params:
            filename += f"_SNR{params['snr_db']}dB"
        filename += ".wav"
        
        output_file = output_dir / filename
        sf.write(str(output_file), augmented_audio, sample_rate)
        generated_files.append(output_file)
        
        print(f"✓ 成功生成随机噪声: {filename}")
        
    except Exception as e:
        print(f"✗ 随机噪声增强失败: {e}")
    
    # 总结
    print(f"\n=== 测试结果总结 ===")
    print(f"预期生成文件数: {len(selected_noise_ids) + 1} (包括随机噪声)")
    print(f"实际生成文件数: {len(generated_files)}")
    print(f"输出目录: {output_dir}")
    
    print(f"\n生成的文件列表:")
    for i, file_path in enumerate(generated_files, 1):
        print(f"  {i}. {file_path.name}")
    
    if len(generated_files) == len(selected_noise_ids) + 1:
        print(f"\n✓ 多噪声文件生成功能测试通过！")
        return True
    else:
        print(f"\n✗ 多噪声文件生成功能测试失败！")
        return False

if __name__ == "__main__":
    success = test_multi_noise_generation()
    sys.exit(0 if success else 1)