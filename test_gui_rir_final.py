#!/usr/bin/env python3
"""
GUI RIR功能最终验证测试
测试修复后的RIR功能在GUI中的实际应用
"""

import os
import sys
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'kws_utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig
from kws_utils.data_generator.rir_processor import RIRConfig

def create_test_audio(duration=1.0, sample_rate=22050):
    """创建测试音频"""
    t = np.linspace(0, duration, int(sample_rate * duration))
    # 创建包含多个频率的复合信号
    audio = (np.sin(2 * np.pi * 440 * t) * 0.3 +  # A4音符
             np.sin(2 * np.pi * 880 * t) * 0.2 +  # A5音符
             np.sin(2 * np.pi * 220 * t) * 0.1)   # A3音符
    return audio.astype(np.float32)

def analyze_audio_features(audio, name=""):
    """分析音频特征"""
    print(f"\n=== {name} 音频特征分析 ===")
    print(f"长度: {len(audio)} 样本")
    print(f"最大值: {np.max(audio):.6f}")
    print(f"最小值: {np.min(audio):.6f}")
    print(f"RMS: {np.sqrt(np.mean(audio**2)):.6f}")
    print(f"动态范围: {np.max(audio) - np.min(audio):.6f}")
    
    # 计算能量衰减特征
    frame_size = len(audio) // 10
    energy_frames = []
    for i in range(0, len(audio) - frame_size, frame_size):
        frame = audio[i:i+frame_size]
        energy = np.sum(frame**2)
        energy_frames.append(energy)
    
    if len(energy_frames) > 1:
        energy_trend = np.polyfit(range(len(energy_frames)), energy_frames, 1)[0]
        energy_std = np.std(energy_frames)
        print(f"能量变化趋势: {energy_trend:.8f}")
        print(f"能量衰减标准差: {energy_std:.8f}")
    
    return {
        'length': len(audio),
        'max': np.max(audio),
        'min': np.min(audio),
        'rms': np.sqrt(np.mean(audio**2)),
        'dynamic_range': np.max(audio) - np.min(audio)
    }

def test_gui_rir_integration():
    """测试GUI RIR集成功能"""
    print("🎯 GUI RIR功能最终验证测试")
    print("=" * 50)
    
    # 创建输出目录
    output_dir = Path("test_output")
    output_dir.mkdir(exist_ok=True)
    
    # 创建测试音频
    print("🎵 创建测试音频...")
    test_audio = create_test_audio()
    sample_rate = 22050
    
    # 保存原始音频
    original_path = output_dir / "gui_test_original.wav"
    sf.write(original_path, test_audio, sample_rate)
    print(f"  原始音频已保存: {original_path}")
    
    # 分析原始音频
    original_features = analyze_audio_features(test_audio, "原始")
    
    # 测试不同的GUI RIR配置
    rir_configs = [
        {"enabled": True, "room_size": "small", "reverb_strength": 0.3, "name": "小房间_轻度混响"},
        {"enabled": True, "room_size": "medium", "reverb_strength": 0.5, "name": "中房间_中度混响"},
        {"enabled": True, "room_size": "large", "reverb_strength": 0.7, "name": "大房间_强度混响"},
        {"enabled": True, "room_size": "all", "reverb_strength": 0.8, "name": "随机房间_强混响"},
    ]
    
    print(f"\n🔧 测试 {len(rir_configs)} 种RIR配置...")
    
    results = []
    
    for i, config in enumerate(rir_configs):
        print(f"\n📋 测试配置 {i+1}: {config['name']}")
        
        try:
            # 创建增强配置（模拟GUI配置）
            aug_config = AugmentationConfig(
                rir_dir="data/rir",
                enable_rir=config["enabled"],
                rir_probability=1.0,  # 确保100%应用RIR
                enable_noise=False,   # 不使用噪声
                enable_speed_change=False,  # 不使用速度变化
                enable_pitch_shift=False,   # 不使用音调变化
                sample_rate=sample_rate
            )
            
            # 创建噪声增强器（实际上用于RIR处理）
            augmenter = NoiseAugmenter(aug_config)
            
            print(f"  ✅ 音频增强器初始化成功")
            
            # 应用RIR处理
            enhanced_audio, aug_params = augmenter.apply_specific_augmentation(
                test_audio, 
                sample_rate, 
                {
                    "rir": True,
                    "room_size": config["room_size"],
                    "reverb_strength": config["reverb_strength"]
                }
            )
            
            # 分析处理后的音频
            enhanced_features = analyze_audio_features(enhanced_audio, f"RIR处理后({config['name']})")
            
            # 计算变化比率
            rms_ratio = enhanced_features['rms'] / original_features['rms']
            length_change = enhanced_features['length'] - original_features['length']
            
            print(f"📈 音频变化分析:")
            print(f"  长度变化: {length_change} 样本")
            print(f"  RMS比值: {rms_ratio:.4f}")
            
            # 评估RIR效果
            if abs(rms_ratio - 1.0) > 0.1:
                print(f"  ✅ RIR效果明显 (RMS变化 {abs(rms_ratio - 1.0):.1%})")
                effect_status = "明显"
            elif abs(rms_ratio - 1.0) > 0.05:
                print(f"  ⚠️  RIR效果轻微 (RMS变化 {abs(rms_ratio - 1.0):.1%})")
                effect_status = "轻微"
            else:
                print(f"  ❌ RIR效果不明显 (RMS变化 {abs(rms_ratio - 1.0):.1%})")
                effect_status = "不明显"
            
            # 保存处理后的音频
            output_filename = f"gui_rir_{config['room_size']}_{config['reverb_strength']:.1f}.wav"
            output_path = output_dir / output_filename
            sf.write(output_path, enhanced_audio, sample_rate)
            print(f"  💾 处理后音频已保存: {output_path}")
            
            # 记录结果
            results.append({
                'config': config,
                'rms_ratio': rms_ratio,
                'length_change': length_change,
                'effect_status': effect_status,
                'output_file': output_filename
            })
            
        except Exception as e:
            print(f"  ❌ 配置测试失败: {str(e)}")
            results.append({
                'config': config,
                'error': str(e)
            })
    
    # 生成测试报告
    print(f"\n📊 GUI RIR功能测试报告")
    print("=" * 50)
    
    successful_tests = [r for r in results if 'error' not in r]
    failed_tests = [r for r in results if 'error' in r]
    
    print(f"✅ 成功测试: {len(successful_tests)}/{len(results)}")
    print(f"❌ 失败测试: {len(failed_tests)}/{len(results)}")
    
    if successful_tests:
        print(f"\n🎧 RIR效果分析:")
        for result in successful_tests:
            config = result['config']
            print(f"  {config['name']}: RMS比值 {result['rms_ratio']:.3f}, 效果{result['effect_status']}")
    
    if failed_tests:
        print(f"\n⚠️  失败的测试:")
        for result in failed_tests:
            config = result['config']
            print(f"  {config['name']}: {result['error']}")
    
    print(f"\n📁 生成的文件:")
    print(f"  - gui_test_original.wav: 原始测试音频")
    for result in successful_tests:
        print(f"  - {result['output_file']}: {result['config']['name']}")
    
    print(f"\n🎧 建议用音频播放器对比这些文件，听取混响效果差异")
    print(f"📂 所有文件位于: {output_dir.absolute()}")
    
    return len(successful_tests) == len(results)

if __name__ == "__main__":
    success = test_gui_rir_integration()
    if success:
        print(f"\n🎉 GUI RIR功能验证完全成功!")
    else:
        print(f"\n⚠️  GUI RIR功能验证部分失败，请检查错误信息")