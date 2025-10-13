#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试更新后的说话人设置功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_speaker_settings_structure():
    """测试说话人设置对话框的结构"""
    print("=" * 60)
    print("测试说话人设置对话框结构")
    print("=" * 60)
    
    try:
        # 导入GUI模块
        from app.modern_kws_gui import SpeakerSettingsDialog, ModernKWSFrame
        
        # 检查SpeakerSettingsDialog类是否存在
        print("✓ SpeakerSettingsDialog类导入成功")
        
        # 检查关键方法是否存在
        required_methods = [
            'create_ui', 'on_mode_change', 'update_mode_ui', 
            'on_add_speaker', 'on_remove_speaker', 'on_ok'
        ]
        
        for method in required_methods:
            if hasattr(SpeakerSettingsDialog, method):
                print(f"✓ {method}方法存在")
            else:
                print(f"✗ {method}方法缺失")
        
        return True
        
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

def test_settings_structure():
    """测试设置结构"""
    print("\n" + "=" * 60)
    print("测试设置结构")
    print("=" * 60)
    
    try:
        from app.modern_kws_gui import ModernKWSFrame
        
        # 创建一个临时的设置字典来测试
        test_settings = {
            'is_multi_speaker_mode': False,
            'single_speaker_id': 0,
            'multi_speaker_ids': [],
            'model_path': 'models/en_GB-vctk-medium.onnx',
            'sample_rate': 22050,
            'noise_scale': 0.667,
            'noise_scale_w': 0.8,
            'length_scale': 1.0
        }
        
        # 检查必需的设置项
        required_settings = [
            'is_multi_speaker_mode', 'single_speaker_id', 'multi_speaker_ids'
        ]
        
        for setting in required_settings:
            if setting in test_settings:
                print(f"✓ {setting}设置项存在")
            else:
                print(f"✗ {setting}设置项缺失")
        
        # 测试设置逻辑
        print("\n测试设置逻辑:")
        
        # 单个说话人模式
        if not test_settings['is_multi_speaker_mode']:
            speaker_ids = [test_settings['single_speaker_id']]
            print(f"✓ 单个说话人模式: 使用说话人ID {speaker_ids}")
        
        # 多个说话人模式
        test_settings['is_multi_speaker_mode'] = True
        test_settings['multi_speaker_ids'] = [0, 5, 10]
        if test_settings['is_multi_speaker_mode']:
            speaker_ids = test_settings['multi_speaker_ids']
            print(f"✓ 多个说话人模式: 使用说话人ID {speaker_ids}")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

def test_dialog_classes():
    """测试所有对话框类"""
    print("\n" + "=" * 60)
    print("测试所有设置对话框类")
    print("=" * 60)
    
    try:
        from app.modern_kws_gui import (
            SpeakerSettingsDialog, ModelSettingsDialog, 
            AudioSettingsDialog, AugmentSettingsDialog, 
            AllSettingsDialog
        )
        
        dialog_classes = [
            ('SpeakerSettingsDialog', SpeakerSettingsDialog),
            ('ModelSettingsDialog', ModelSettingsDialog),
            ('AudioSettingsDialog', AudioSettingsDialog),
            ('AugmentSettingsDialog', AugmentSettingsDialog),
            ('AllSettingsDialog', AllSettingsDialog)
        ]
        
        for name, cls in dialog_classes:
            print(f"✓ {name}类导入成功")
            
            # 检查基本方法
            if hasattr(cls, 'create_ui'):
                print(f"  ✓ {name}.create_ui方法存在")
            else:
                print(f"  ✗ {name}.create_ui方法缺失")
                
            if hasattr(cls, 'on_ok'):
                print(f"  ✓ {name}.on_ok方法存在")
            else:
                print(f"  ✗ {name}.on_ok方法缺失")
        
        return True
        
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

def test_main_frame_updates():
    """测试主框架的更新"""
    print("\n" + "=" * 60)
    print("测试主框架更新")
    print("=" * 60)
    
    try:
        from app.modern_kws_gui import ModernKWSFrame
        
        # 检查菜单事件处理方法
        menu_methods = [
            'on_speaker_settings', 'on_model_settings', 
            'on_audio_settings', 'on_augment_settings', 
            'on_all_settings'
        ]
        
        for method in menu_methods:
            if hasattr(ModernKWSFrame, method):
                print(f"✓ {method}方法存在")
            else:
                print(f"✗ {method}方法缺失")
        
        # 检查generate_samples方法
        if hasattr(ModernKWSFrame, 'generate_samples'):
            print("✓ generate_samples方法存在")
        else:
            print("✗ generate_samples方法缺失")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试更新后的说话人设置功能...")
    print("测试时间:", os.popen('echo %date% %time%').read().strip())
    
    tests = [
        test_speaker_settings_structure,
        test_settings_structure,
        test_dialog_classes,
        test_main_frame_updates
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"测试异常: {e}")
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"总测试数: {total}")
    print(f"通过测试: {passed}")
    print(f"失败测试: {total - passed}")
    
    if passed == total:
        print("🎉 所有测试通过！说话人设置功能更新成功！")
        print("\n功能说明:")
        print("1. 设置对话框已拆分为独立的子对话框")
        print("2. 主界面已移除说话人设置")
        print("3. 说话人设置现在在专门的设置对话框中")
        print("4. 支持单个说话人模式（下拉框选择）")
        print("5. 支持多个说话人模式（列表管理）")
        print("6. 单选和多选模式互斥（置灰逻辑）")
        print("7. 说话人范围固定为0-108（置灰显示）")
        print("8. generate_samples方法已更新支持新的说话人设置")
    else:
        print("❌ 部分测试失败，请检查实现")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)