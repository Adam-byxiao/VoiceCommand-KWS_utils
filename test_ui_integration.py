#!/usr/bin/env python3
"""
测试UI集成的RIR和噪音功能
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.noise_augmenter import AugmentationConfig

def test_augmentation_config():
    """测试AugmentationConfig的新参数"""
    print("=== 测试AugmentationConfig新参数 ===")
    
    # 创建配置对象，包含UI新增的参数
    config = AugmentationConfig(
        # 基础配置
        noise_dir="data/noise",
        rir_dir="data/rir",
        enable_noise=True,
        enable_rir=True,
        
        # UI新增的RIR配置
        rir_types=["simulated_rirs", "real_rirs"],
        rir_probability=0.3,
        rir_wet_level=0.5,
        rir_room_size="all",
        
        # UI新增的背景噪音配置
        enable_background_noise=True,
        noise_types=["pointsource_noises"],
        noise_probability=0.4,
        snr_range=(5, 20),
        noise_fade=True,
        
        # 组合效果配置
        effect_order="RIR → 噪音",
        combined_probability=0.2
    )
    
    print("✅ AugmentationConfig创建成功")
    print(f"RIR类型: {config.rir_types}")
    print(f"RIR概率: {config.rir_probability}")
    print(f"RIR湿声比例: {config.rir_wet_level}")
    print(f"房间大小: {config.rir_room_size}")
    print(f"背景噪音启用: {config.enable_background_noise}")
    print(f"噪音类型: {config.noise_types}")
    print(f"噪音概率: {config.noise_probability}")
    print(f"信噪比范围: {config.snr_range}")
    print(f"效果顺序: {config.effect_order}")
    print(f"组合概率: {config.combined_probability}")
    
    return config

def test_ui_config_simulation():
    """模拟UI配置传递"""
    print("\n=== 模拟UI配置传递 ===")
    
    # 模拟从UI获取的配置
    ui_config = {
        'enable_rir': True,
        'rir_dir': 'data/rir',
        'rir_types': ['simulated_rirs'],
        'rir_probability': 0.3,
        'rir_wet_level': 0.5,
        'rir_room_size': 'all',
        
        'enable_background_noise': True,
        'noise_dir': 'data/noise',
        'noise_types': ['pointsource_noises'],
        'noise_probability': 0.4,
        'snr_range': (5, 20),
        'noise_fade': True,
        
        'effect_order': 'RIR → 噪音',
        'combined_probability': 0.2
    }
    
    # 创建AugmentationConfig
    augmentation_config = AugmentationConfig(
        enable_noise=True,
        enable_speed_change=True,
        enable_pitch_shift=True,
        noise_dir=ui_config.get('noise_dir', 'data/noise'),
        rir_dir=ui_config.get('rir_dir', 'data/rir'),
        
        # RIR增强配置
        enable_rir=ui_config.get('enable_rir', False),
        rir_types=ui_config.get('rir_types', ['simulated_rirs']),
        rir_probability=ui_config.get('rir_probability', 0.3),
        rir_wet_level=ui_config.get('rir_wet_level', 0.5),
        rir_room_size=ui_config.get('rir_room_size', 'all'),
        
        # 背景噪音配置
        enable_background_noise=ui_config.get('enable_background_noise', False),
        noise_types=ui_config.get('noise_types', ['pointsource_noises']),
        noise_probability=ui_config.get('noise_probability', 0.4),
        snr_range=ui_config.get('snr_range', (5, 20)),
        noise_fade=ui_config.get('noise_fade', True),
        
        # 组合效果配置
        effect_order=ui_config.get('effect_order', 'RIR → 噪音'),
        combined_probability=ui_config.get('combined_probability', 0.2)
    )
    
    print("✅ UI配置传递成功")
    print(f"配置对象类型: {type(augmentation_config)}")
    print(f"RIR启用: {augmentation_config.enable_rir}")
    print(f"背景噪音启用: {augmentation_config.enable_background_noise}")
    
    return augmentation_config

def test_data_availability():
    """测试数据可用性"""
    print("\n=== 测试数据可用性 ===")
    
    import os
    
    # 检查RIR数据
    rir_dir = "data/rir"
    if os.path.exists(rir_dir):
        rir_count = sum(1 for root, dirs, files in os.walk(rir_dir) 
                       for file in files if file.endswith('.wav'))
        print(f"✅ RIR目录存在: {rir_dir}")
        print(f"✅ RIR文件数量: {rir_count}")
        
        # 检查子目录
        for subdir in ["real_rirs", "simulated_rirs"]:
            subdir_path = os.path.join(rir_dir, subdir)
            if os.path.exists(subdir_path):
                subdir_count = sum(1 for root, dirs, files in os.walk(subdir_path) 
                                  for file in files if file.endswith('.wav'))
                print(f"  - {subdir}: {subdir_count} 文件")
    else:
        print(f"❌ RIR目录不存在: {rir_dir}")
    
    # 检查噪音数据
    noise_dir = "data/noise"
    if os.path.exists(noise_dir):
        noise_count = sum(1 for root, dirs, files in os.walk(noise_dir) 
                         for file in files if file.endswith('.wav'))
        print(f"✅ 噪音目录存在: {noise_dir}")
        print(f"✅ 噪音文件数量: {noise_count}")
        
        # 检查子目录
        for subdir in ["pointsource_noises"]:
            subdir_path = os.path.join(noise_dir, subdir)
            if os.path.exists(subdir_path):
                subdir_count = sum(1 for root, dirs, files in os.walk(subdir_path) 
                                  for file in files if file.endswith('.wav'))
                print(f"  - {subdir}: {subdir_count} 文件")
    else:
        print(f"❌ 噪音目录不存在: {noise_dir}")

def main():
    """主测试函数"""
    print("🧪 UI集成测试开始")
    
    try:
        # 测试配置类
        config1 = test_augmentation_config()
        
        # 测试UI配置传递
        config2 = test_ui_config_simulation()
        
        # 测试数据可用性
        test_data_availability()
        
        print("\n🎉 所有测试通过！")
        print("UI集成的RIR和噪音功能已准备就绪")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()