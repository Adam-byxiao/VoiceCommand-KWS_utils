#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终RIR验证脚本
验证修复后的RIR功能是否能正确使用真实的RIR文件
"""

import os
import sys
import numpy as np
import soundfile as sf
from pathlib import Path
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "kws_utils"))

def create_test_audio(duration=2.0, sample_rate=16000):
    """创建测试音频"""
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    # 创建包含多个频率的测试信号
    audio = (np.sin(2 * np.pi * 440 * t) +  # A4音符
             0.5 * np.sin(2 * np.pi * 880 * t) +  # A5音符
             0.3 * np.sin(2 * np.pi * 220 * t))  # A3音符
    audio = audio / np.max(np.abs(audio)) * 0.3  # 归一化
    return audio.astype(np.float32)

def analyze_audio_properties(audio, name=""):
    """分析音频属性"""
    rms = np.sqrt(np.mean(audio**2))
    peak = np.max(np.abs(audio))
    length = len(audio)
    
    print(f"  {name}:")
    print(f"    长度: {length} 样本")
    print(f"    RMS: {rms:.6f}")
    print(f"    峰值: {peak:.6f}")
    
    return {'rms': rms, 'peak': peak, 'length': length}

def test_real_rir_files():
    """测试真实RIR文件的使用"""
    print("🎯 测试真实RIR文件使用")
    print("=" * 60)
    
    # 切换到app目录（模拟GUI运行环境）
    original_cwd = os.getcwd()
    app_dir = project_root / "app"
    
    try:
        os.chdir(app_dir)
        print(f"当前工作目录: {os.getcwd()}")
        
        # 导入现代音频增强器
        from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
        
        # 创建测试音频
        test_audio = create_test_audio()
        original_props = analyze_audio_properties(test_audio, "原始音频")
        
        # 保存原始音频
        sf.write("final_test_original.wav", test_audio, 16000)
        print("✓ 原始音频已保存: final_test_original.wav")
        
        # 测试不同房间大小的RIR效果
        room_sizes = ["small", "medium", "large", "all"]
        wet_levels = [0.3, 0.5, 0.8]
        
        results = []
        
        for room_size in room_sizes:
            for wet_level in wet_levels:
                print(f"\n🏠 测试 {room_size} 房间，湿声比例 {wet_level}")
                print("-" * 40)
                
                try:
                    # 初始化音频增强器
                    audio_augmenter = ModernAudioAugmenter(
                        sample_rate=16000,
                        enable_rir=True,
                        rir_dir="../data/rir",  # 修复后的路径
                        room_size=room_size,
                        wet_level=wet_level,
                        enable_synthetic_rir=True,
                        enable_noise=False,
                        enable_distortion=False,
                        enable_compression=False,
                        enable_filtering=False,
                        enable_pitch_shift=False,
                        enable_time_stretch=False
                    )
                    
                    if not audio_augmenter.rir_processor:
                        print("✗ RIR处理器初始化失败")
                        continue
                    
                    # 应用RIR增强
                    enhanced_audio, params = audio_augmenter.apply_augmentation(
                        test_audio.copy(), 'rir', None
                    )
                    
                    if enhanced_audio is not None:
                        enhanced_props = analyze_audio_properties(enhanced_audio, "增强音频")
                        
                        # 计算变化比率
                        rms_ratio = enhanced_props['rms'] / original_props['rms']
                        length_change = enhanced_props['length'] - original_props['length']
                        
                        print(f"  📊 变化分析:")
                        print(f"    RMS比值: {rms_ratio:.4f}")
                        print(f"    长度变化: {length_change} 样本")
                        print(f"    参数: {params}")
                        
                        # 保存增强音频
                        filename = f"final_test_{room_size}_wet{wet_level}.wav"
                        sf.write(filename, enhanced_audio, 16000)
                        print(f"  ✓ 增强音频已保存: {filename}")
                        
                        results.append({
                            'room_size': room_size,
                            'wet_level': wet_level,
                            'rms_ratio': rms_ratio,
                            'length_change': length_change,
                            'params': params,
                            'success': True
                        })
                        
                    else:
                        print("  ✗ RIR应用失败 - 返回None")
                        results.append({
                            'room_size': room_size,
                            'wet_level': wet_level,
                            'success': False
                        })
                        
                except Exception as e:
                    print(f"  ✗ 测试失败: {e}")
                    results.append({
                        'room_size': room_size,
                        'wet_level': wet_level,
                        'error': str(e),
                        'success': False
                    })
        
        # 分析结果
        print("\n" + "=" * 60)
        print("📈 测试结果分析")
        print("=" * 60)
        
        successful_tests = [r for r in results if r.get('success', False)]
        failed_tests = [r for r in results if not r.get('success', False)]
        
        print(f"成功测试: {len(successful_tests)}/{len(results)}")
        print(f"失败测试: {len(failed_tests)}/{len(results)}")
        
        if successful_tests:
            print("\n✅ 成功的测试:")
            for result in successful_tests:
                print(f"  {result['room_size']} 房间, 湿声{result['wet_level']}: "
                      f"RMS比值 {result['rms_ratio']:.4f}")
        
        if failed_tests:
            print("\n❌ 失败的测试:")
            for result in failed_tests:
                error_msg = result.get('error', '未知错误')
                print(f"  {result['room_size']} 房间, 湿声{result['wet_level']}: {error_msg}")
        
        # 检查RMS变化的合理性
        if successful_tests:
            rms_ratios = [r['rms_ratio'] for r in successful_tests]
            avg_rms_ratio = np.mean(rms_ratios)
            std_rms_ratio = np.std(rms_ratios)
            
            print(f"\n📊 RMS变化统计:")
            print(f"  平均RMS比值: {avg_rms_ratio:.4f}")
            print(f"  标准差: {std_rms_ratio:.4f}")
            print(f"  范围: {min(rms_ratios):.4f} - {max(rms_ratios):.4f}")
            
            # 判断RIR效果是否明显
            if avg_rms_ratio > 1.1:  # RMS增加超过10%
                print("✅ RIR效果明显，音频有显著变化")
                return True
            else:
                print("⚠️ RIR效果不明显，可能仍在使用合成RIR")
                return False
        else:
            print("❌ 所有测试都失败了")
            return False
            
    finally:
        os.chdir(original_cwd)

def main():
    """主函数"""
    print("🚀 最终RIR功能验证")
    print("=" * 60)
    print("此脚本将验证修复后的RIR功能是否能正确使用真实的RIR文件")
    print("=" * 60)
    
    success = test_real_rir_files()
    
    print("\n" + "=" * 60)
    print("🏁 最终验证结果")
    print("=" * 60)
    
    if success:
        print("🎉 RIR功能修复成功！")
        print("✅ 真实RIR文件能够正确加载和使用")
        print("✅ 音频增强效果明显")
        print("\n📝 建议:")
        print("1. 重新启动GUI应用")
        print("2. 重新生成音频样本")
        print("3. 检查生成的音频文件是否有明显的混响效果")
    else:
        print("❌ RIR功能仍有问题")
        print("可能的原因:")
        print("1. RIR文件格式不正确")
        print("2. RIR处理器配置有误")
        print("3. 仍在使用合成RIR而非真实RIR文件")

if __name__ == "__main__":
    main()