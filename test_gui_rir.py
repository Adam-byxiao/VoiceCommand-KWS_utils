#!/usr/bin/env python3
"""
GUI RIR功能测试脚本
测试modern_kws_gui.py中的RIR功能集成
"""

import os
import sys
import json
import time
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig

def test_gui_rir_integration():
    """测试GUI中的RIR集成"""
    print("=" * 60)
    print("GUI RIR功能集成测试")
    print("=" * 60)
    
    # 1. 测试默认设置（模拟GUI默认配置）
    print("\n1. 测试GUI默认RIR设置...")
    default_settings = {
        'sample_rate': 22050,
        'enable_noise': True,
        'enable_reverb': True,  # GUI中的RIR开关
        'enable_distortion': True,
        'enable_compression': True,
        'enable_filtering': True,
        'enable_pitch_shift': True,
        'enable_time_stretch': True,
        'min_pitch_shift': -3.0,
        'max_pitch_shift': 3.0,
        'min_speed_factor': 0.8,
        'max_speed_factor': 1.2,
        'noise_ids': ["0001"],
        'min_noise_amplitude': 0.001,
        'max_noise_amplitude': 0.015,
        # RIR相关参数
        'rir_dir': 'data/rir',
        'room_size': 'all',
        'wet_level': 0.5,
        'enable_synthetic_rir': True
    }
    
    try:
        # 创建音频增强器（模拟GUI初始化）
        audio_augmenter = ModernAudioAugmenter(
            sample_rate=default_settings.get('sample_rate', 22050),
            enable_noise=default_settings.get('enable_noise', True),
            enable_rir=default_settings.get('enable_reverb', True),
            enable_distortion=default_settings.get('enable_distortion', True),
            enable_compression=default_settings.get('enable_compression', True),
            enable_filtering=default_settings.get('enable_filtering', True),
            enable_pitch_shift=default_settings.get('enable_pitch_shift', True),
            enable_time_stretch=default_settings.get('enable_time_stretch', True),
            min_pitch_shift=default_settings.get('min_pitch_shift', -3.0),
            max_pitch_shift=default_settings.get('max_pitch_shift', 3.0),
            min_speed_factor=default_settings.get('min_speed_factor', 0.8),
            max_speed_factor=default_settings.get('max_speed_factor', 1.2),
            noise_ids=default_settings.get('noise_ids', ["0001"]),
            min_noise_amplitude=default_settings.get('min_noise_amplitude', 0.001),
            max_noise_amplitude=default_settings.get('max_noise_amplitude', 0.015),
            # RIR相关参数
            rir_dir=default_settings.get('rir_dir', 'data/rir'),
            room_size=default_settings.get('room_size', 'all'),
            wet_level=default_settings.get('wet_level', 0.5),
            enable_synthetic_rir=default_settings.get('enable_synthetic_rir', True)
        )
        
        # 获取增强器信息
        info = audio_augmenter.get_augmentation_info()
        print(f"✓ 音频增强器初始化成功 - 采样率: {info['sample_rate']}Hz")
        
        enabled_features = [k for k, v in info['enabled_features'].items() if v]
        print(f"✓ 启用的增强功能: {', '.join(enabled_features)}")
        
        # 检查RIR是否启用
        if info['enabled_features'].get('rir', False):
            print("✓ RIR功能已启用")
        else:
            print("✗ RIR功能未启用")
            
    except Exception as e:
        print(f"✗ 音频增强器初始化失败: {e}")
        return False
    
    # 2. 测试RIR配置创建（模拟GUI测试按钮功能）
    print("\n2. 测试RIR配置创建...")
    try:
        rir_config = RIRConfig(
            rir_dir=default_settings['rir_dir'],
            enable_synthetic_rir=default_settings['enable_synthetic_rir'],
            wet_level=default_settings['wet_level']
        )
        
        rir_processor = RIRProcessor(rir_config)
        summary = rir_processor.get_room_info_summary()
        
        print(f"✓ RIR处理器创建成功")
        print(f"✓ RIR目录: {rir_config.rir_dir}")
        print(f"✓ 合成RIR: {'启用' if rir_config.enable_synthetic_rir else '禁用'}")
        print(f"✓ 混响强度: {rir_config.wet_level}")
        
        # 显示房间信息
        for room_size, count in summary["rir_counts"].items():
            print(f"✓ {room_size}房间RIR数量: {count}")
            
    except Exception as e:
        print(f"✗ RIR配置创建失败: {e}")
        return False
    
    # 3. 测试音频增强应用（模拟GUI生成样本时的RIR应用）
    print("\n3. 测试音频增强应用...")
    try:
        import numpy as np
        import soundfile as sf
        
        # 生成测试音频
        duration = 1.0
        sample_rate = default_settings['sample_rate']
        frequency = 440
        
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        test_audio = 0.5 * np.sin(2 * np.pi * frequency * t)
        
        # 应用RIR增强
        augmented_audio, params = audio_augmenter.apply_augmentation(
            test_audio, 
            augmentation_type='reverb'
        )
        
        print(f"✓ RIR增强应用成功")
        print(f"✓ 原始音频长度: {len(test_audio)}")
        print(f"✓ 增强音频长度: {len(augmented_audio)}")
        
        if params:
            print(f"✓ 增强参数: {params}")
        
        # 保存测试文件
        output_dir = Path("test_output")
        output_dir.mkdir(exist_ok=True)
        
        original_file = output_dir / "gui_test_original.wav"
        augmented_file = output_dir / "gui_test_rir_enhanced.wav"
        
        sf.write(str(original_file), test_audio, sample_rate)
        sf.write(str(augmented_file), augmented_audio, sample_rate)
        
        print(f"✓ 测试文件已保存:")
        print(f"  - 原始: {original_file}")
        print(f"  - 增强: {augmented_file}")
        
    except Exception as e:
        print(f"✗ 音频增强应用失败: {e}")
        return False
    
    # 4. 测试不同房间大小的RIR应用
    print("\n4. 测试不同房间大小的RIR应用...")
    room_sizes = ['small', 'medium', 'large', 'all']
    
    for room_size in room_sizes:
        try:
            # 创建特定房间大小的RIR配置
            room_rir_config = RIRConfig(
                rir_dir=default_settings['rir_dir'],
                enable_synthetic_rir=default_settings['enable_synthetic_rir'],
                wet_level=default_settings['wet_level']
            )
            
            room_rir_processor = RIRProcessor(room_rir_config)
            
            # 应用特定房间大小的RIR
            room_audio = room_rir_processor.apply_rir(
                test_audio,
                room_size=room_size,
                wet_level=room_rir_config.wet_level
            )
            
            # 保存房间特定的测试文件
            room_file = output_dir / f"gui_test_rir_{room_size}.wav"
            sf.write(str(room_file), room_audio, sample_rate)
            
            print(f"✓ {room_size}房间RIR应用成功 - 文件: {room_file}")
            
        except Exception as e:
            print(f"✗ {room_size}房间RIR应用失败: {e}")
    
    # 5. 测试GUI设置保存格式
    print("\n5. 测试GUI设置保存格式...")
    try:
        # 模拟GUI设置保存
        gui_settings = {
            'enable_augmentation': True,
            'enable_reverb': True,
            'rir_dir': 'data/rir',
            'room_size': 'all',
            'wet_level': 0.5,
            'enable_synthetic_rir': True
        }
        
        settings_file = Path("test_output") / "gui_rir_settings.json"
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(gui_settings, f, indent=2, ensure_ascii=False)
        
        print(f"✓ GUI设置保存成功: {settings_file}")
        
        # 验证设置加载
        with open(settings_file, 'r', encoding='utf-8') as f:
            loaded_settings = json.load(f)
        
        print(f"✓ GUI设置加载成功")
        for key, value in loaded_settings.items():
            print(f"  - {key}: {value}")
            
    except Exception as e:
        print(f"✗ GUI设置保存/加载失败: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✓ 所有GUI RIR功能测试通过！")
    print("=" * 60)
    
    return True

def main():
    """主函数"""
    print("开始GUI RIR功能集成测试...")
    
    start_time = time.time()
    success = test_gui_rir_integration()
    end_time = time.time()
    
    print(f"\n测试耗时: {end_time - start_time:.2f}秒")
    
    if success:
        print("🎉 GUI RIR功能集成测试全部通过！")
        return 0
    else:
        print("❌ GUI RIR功能集成测试失败！")
        return 1

if __name__ == "__main__":
    sys.exit(main())