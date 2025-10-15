#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试RIR路径修复效果
验证GUI中的RIR路径问题是否已解决
"""

import os
import sys
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "kws_utils"))

def test_path_resolution():
    """测试路径解析"""
    print("🔍 测试路径解析...")
    print("=" * 50)
    
    # 模拟从app目录运行的情况
    original_cwd = os.getcwd()
    app_dir = project_root / "app"
    
    try:
        # 切换到app目录（模拟GUI运行环境）
        os.chdir(app_dir)
        print(f"当前工作目录: {os.getcwd()}")
        
        # 测试旧的相对路径（应该失败）
        old_path = "data/rir"
        old_path_exists = os.path.exists(old_path)
        print(f"旧路径 '{old_path}' 存在: {old_path_exists}")
        if old_path_exists:
            print(f"  -> 绝对路径: {os.path.abspath(old_path)}")
        
        # 测试新的相对路径（应该成功）
        new_path = "../data/rir"
        new_path_exists = os.path.exists(new_path)
        print(f"新路径 '{new_path}' 存在: {new_path_exists}")
        if new_path_exists:
            print(f"  -> 绝对路径: {os.path.abspath(new_path)}")
            
            # 检查RIR文件
            rir_dirs = ["smallroom", "mediumroom", "largeroom"]
            for room_dir in rir_dirs:
                room_path = os.path.join(new_path, room_dir)
                if os.path.exists(room_path):
                    room_count = len([d for d in os.listdir(room_path) 
                                    if os.path.isdir(os.path.join(room_path, d))])
                    print(f"  -> {room_dir}: {room_count} 个房间目录")
        
        return new_path_exists
        
    finally:
        # 恢复原始工作目录
        os.chdir(original_cwd)

def test_gui_rir_initialization():
    """测试GUI RIR初始化"""
    print("\n🔧 测试GUI RIR初始化...")
    print("=" * 50)
    
    # 模拟从app目录运行
    original_cwd = os.getcwd()
    app_dir = project_root / "app"
    
    try:
        os.chdir(app_dir)
        
        # 导入现代音频增强器
        from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
        
        # 使用修复后的路径初始化
        print("正在初始化音频增强器...")
        audio_augmenter = ModernAudioAugmenter(
            sample_rate=16000,
            enable_rir=True,
            rir_dir="../data/rir",  # 修复后的路径
            room_size="all",
            wet_level=0.5,
            enable_synthetic_rir=True,
            enable_noise=False,
            enable_distortion=False,
            enable_compression=False,
            enable_filtering=False,
            enable_pitch_shift=False,
            enable_time_stretch=False
        )
        
        # 检查RIR处理器状态
        if audio_augmenter.rir_processor:
            print("✓ RIR处理器初始化成功")
            print(f"✓ RIR目录: {audio_augmenter.rir_dir}")
            
            # 检查RIR处理器的配置
            if hasattr(audio_augmenter.rir_processor, 'config'):
                config = audio_augmenter.rir_processor.config
                print(f"✓ RIR配置目录: {config.rir_dir}")
                print(f"✓ 启用合成RIR: {config.enable_synthetic_rir}")
                print(f"✓ 湿声比例: {config.wet_level}")
            
            # 测试RIR应用
            print("\n测试RIR应用...")
            test_audio = np.random.randn(16000).astype(np.float32) * 0.1
            
            try:
                enhanced_audio, params = audio_augmenter.apply_augmentation(
                    test_audio, 'rir', None
                )
                
                if enhanced_audio is not None:
                    original_rms = np.sqrt(np.mean(test_audio**2))
                    enhanced_rms = np.sqrt(np.mean(enhanced_audio**2))
                    rms_ratio = enhanced_rms / original_rms if original_rms > 0 else 0
                    
                    print(f"✓ RIR应用成功")
                    print(f"  原始RMS: {original_rms:.6f}")
                    print(f"  增强RMS: {enhanced_rms:.6f}")
                    print(f"  RMS比值: {rms_ratio:.4f}")
                    print(f"  参数: {params}")
                    
                    # 保存测试音频
                    sf.write("test_rir_path_fix_original.wav", test_audio, 16000)
                    sf.write("test_rir_path_fix_enhanced.wav", enhanced_audio, 16000)
                    print("✓ 测试音频已保存")
                    
                    return True
                else:
                    print("✗ RIR应用失败 - 返回None")
                    return False
                    
            except Exception as e:
                print(f"✗ RIR应用过程中出错: {e}")
                return False
        else:
            print("✗ RIR处理器初始化失败")
            return False
            
    except Exception as e:
        print(f"✗ 音频增强器初始化失败: {e}")
        return False
    finally:
        os.chdir(original_cwd)

def main():
    """主测试函数"""
    print("🚀 RIR路径修复测试")
    print("=" * 60)
    
    # 测试路径解析
    path_ok = test_path_resolution()
    
    if path_ok:
        # 测试GUI初始化
        gui_ok = test_gui_rir_initialization()
        
        print("\n" + "=" * 60)
        print("📊 测试结果总结")
        print("=" * 60)
        print(f"路径解析: {'✓ 通过' if path_ok else '✗ 失败'}")
        print(f"GUI初始化: {'✓ 通过' if gui_ok else '✗ 失败'}")
        
        if path_ok and gui_ok:
            print("\n🎉 RIR路径修复成功！")
            print("现在可以重新启动GUI应用，RIR功能应该能正常工作了。")
        else:
            print("\n❌ 仍有问题需要解决")
    else:
        print("\n❌ 路径问题未解决，请检查RIR目录结构")

if __name__ == "__main__":
    main()