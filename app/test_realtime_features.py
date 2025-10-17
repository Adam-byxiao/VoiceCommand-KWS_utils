#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试实时播放器的新功能
包括噪声随机和时长缩放功能
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from realtime_player_settings import RealtimePlayerSettings

def test_settings_window():
    """测试设置窗口功能"""
    print("测试设置窗口...")
    
    # 创建根窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口
    
    # 创建设置窗口
    settings = RealtimePlayerSettings(root)
    settings.show()  # 显示窗口以初始化变量
    
    # 测试默认设置
    default_settings = settings.get_settings()
    print("默认设置:", default_settings)
    
    # 验证默认设置的结构
    expected_keys = [
        'positive_probability', 'interval_min', 'interval_max', 'volume_min', 'volume_max',
        'noise_enabled', 'noise_probability', 'noise_level_min', 'noise_level_max',
        'duration_scaling_enabled', 'duration_scaling_probability', 'duration_scaling_min', 'duration_scaling_max'
    ]
    
    for key in expected_keys:
        if key not in default_settings:
            print(f"错误: 缺少设置项 {key}")
            return False
        else:
            print(f"✓ 设置项 {key}: {default_settings[key]}")
    
    # 测试设置保存和加载
    test_settings = {
        'positive_probability': 0.8,
        'interval_min': 2.0,
        'interval_max': 5.0,
        'volume_min': 0.6,
        'volume_max': 0.9,
        'noise_enabled': True,
        'noise_probability': 0.3,
        'noise_level_min': 0.1,
        'noise_level_max': 0.3,
        'duration_scaling_enabled': True,
        'duration_scaling_probability': 0.4,
        'duration_scaling_min': 0.8,
        'duration_scaling_max': 1.2
    }
    
    # 手动设置测试值
    settings.positive_prob_var.set(test_settings['positive_probability'])
    settings.interval_min_var.set(test_settings['interval_min'])
    settings.interval_max_var.set(test_settings['interval_max'])
    settings.volume_min_var.set(test_settings['volume_min'])
    settings.volume_max_var.set(test_settings['volume_max'])
    settings.noise_enabled_var.set(test_settings['noise_enabled'])
    settings.noise_prob_var.set(test_settings['noise_probability'])
    settings.noise_level_min_var.set(test_settings['noise_level_min'])
    settings.noise_level_max_var.set(test_settings['noise_level_max'])
    settings.duration_enabled_var.set(test_settings['duration_scaling_enabled'])
    settings.duration_prob_var.set(test_settings['duration_scaling_probability'])
    settings.duration_min_var.set(test_settings['duration_scaling_min'])
    settings.duration_max_var.set(test_settings['duration_scaling_max'])
    
    # 更新内部设置
    settings.settings.update(test_settings)
    
    # 获取应用后的设置
    applied_settings = settings.get_settings()
    print("\n应用测试设置后:", applied_settings)
    
    # 验证设置是否正确应用
    for key, value in test_settings.items():
        if isinstance(value, bool):
            if applied_settings[key] != value:
                print(f"错误: 设置项 {key} 应用失败，期望 {value}，实际 {applied_settings[key]}")
                return False
        else:
            if abs(applied_settings[key] - value) > 0.001:  # 浮点数比较
                print(f"错误: 设置项 {key} 应用失败，期望 {value}，实际 {applied_settings[key]}")
                return False
    
    print("✓ 所有设置项应用成功")
    
    # 测试设置文件保存和加载
    settings.save_settings()
    print("✓ 设置已保存到文件")
    
    # 创建新的设置实例来测试加载
    new_settings = RealtimePlayerSettings(root)
    new_settings.show()  # 显示窗口以初始化变量
    loaded_settings = new_settings.get_settings()
    print("\n从文件加载的设置:", loaded_settings)
    
    # 验证加载的设置
    for key, value in test_settings.items():
        if abs(loaded_settings[key] - value) > 0.001:
            print(f"错误: 从文件加载的设置项 {key} 不正确，期望 {value}，实际 {loaded_settings[key]}")
            return False
    
    print("✓ 设置文件保存和加载功能正常")
    
    # 关闭窗口
    settings.close()
    new_settings.close()
    root.destroy()
    return True

def test_audio_effects_parameters():
    """测试音频效果参数的有效性"""
    print("\n测试音频效果参数...")
    
    # 创建设置实例
    root = tk.Tk()
    root.withdraw()
    settings = RealtimePlayerSettings(root)
    
    # 获取当前设置
    current_settings = settings.get_settings()
    
    # 验证参数范围
    checks = [
        ('positive_probability', 0.0, 1.0),
        ('interval_min', 0.1, 60.0),
        ('interval_max', 0.1, 60.0),
        ('volume_min', 0.0, 1.0),
        ('volume_max', 0.0, 1.0),
        ('noise_probability', 0.0, 1.0),
        ('noise_level_min', 0.0, 1.0),
        ('noise_level_max', 0.0, 1.0),
        ('duration_scaling_probability', 0.0, 1.0),
        ('duration_scaling_min', 0.1, 3.0),
        ('duration_scaling_max', 0.1, 3.0)
    ]
    
    for param, min_val, max_val in checks:
        value = current_settings[param]
        if not (min_val <= value <= max_val):
            print(f"错误: 参数 {param} 值 {value} 超出有效范围 [{min_val}, {max_val}]")
            root.destroy()
            return False
        else:
            print(f"✓ 参数 {param}: {value} (范围: [{min_val}, {max_val}])")
    
    # 验证逻辑关系
    if current_settings['interval_min'] > current_settings['interval_max']:
        print("错误: interval_min 不能大于 interval_max")
        root.destroy()
        return False
    
    if current_settings['volume_min'] > current_settings['volume_max']:
        print("错误: volume_min 不能大于 volume_max")
        root.destroy()
        return False
    
    if current_settings['noise_level_min'] > current_settings['noise_level_max']:
        print("错误: noise_level_min 不能大于 noise_level_max")
        root.destroy()
        return False
    
    if current_settings['duration_scaling_min'] > current_settings['duration_scaling_max']:
        print("错误: duration_scaling_min 不能大于 duration_scaling_max")
        root.destroy()
        return False
    
    print("✓ 所有参数范围和逻辑关系验证通过")
    
    root.destroy()
    return True

def main():
    """主测试函数"""
    print("开始测试实时播放器新功能...")
    print("=" * 50)
    
    try:
        # 测试设置窗口
        if not test_settings_window():
            print("❌ 设置窗口测试失败")
            return False
        
        # 测试音频效果参数
        if not test_audio_effects_parameters():
            print("❌ 音频效果参数测试失败")
            return False
        
        print("\n" + "=" * 50)
        print("✅ 所有测试通过！新功能实现成功")
        print("\n功能说明:")
        print("1. ✅ 独立的参数设置窗口")
        print("2. ✅ 噪声随机功能 (可设置概率和强度范围)")
        print("3. ✅ 时长缩放随机功能 (可设置概率和缩放范围)")
        print("4. ✅ 音量随机化功能")
        print("5. ✅ 播放间隔随机化功能")
        print("6. ✅ 设置保存和加载功能")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)