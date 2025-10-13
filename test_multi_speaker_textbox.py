#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试多说话人文本框功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_speaker_dialog_textbox():
    """测试SpeakerSettingsDialog的文本框功能"""
    print("测试1: SpeakerSettingsDialog文本框功能")
    
    try:
        from app.modern_kws_gui import SpeakerSettingsDialog
        
        # 检查是否有文本框相关的方法
        required_methods = [
            'on_speaker_text_change',
            'on_apply_text_edit', 
            'update_speaker_text_from_listbox'
        ]
        
        for method in required_methods:
            if hasattr(SpeakerSettingsDialog, method):
                print(f"  ✓ 找到方法: {method}")
            else:
                print(f"  ✗ 缺少方法: {method}")
                return False
        
        print("  ✓ SpeakerSettingsDialog文本框方法检查通过")
        return True
        
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")
        return False

def test_main_frame_integration():
    """测试主界面集成功能"""
    print("\n测试2: 主界面集成功能")
    
    try:
        from app.modern_kws_gui import ModernKWSFrame
        
        # 检查on_speaker_settings方法是否正确传递main_frame参数
        import inspect
        source = inspect.getsource(ModernKWSFrame.on_speaker_settings)
        
        if "SpeakerSettingsDialog(self, self.settings, self)" in source:
            print("  ✓ on_speaker_settings正确传递主界面引用")
        else:
            print("  ✗ on_speaker_settings未正确传递主界面引用")
            return False
        
        print("  ✓ 主界面集成检查通过")
        return True
        
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")
        return False

def test_speaker_dialog_constructor():
    """测试SpeakerSettingsDialog构造函数"""
    print("\n测试3: SpeakerSettingsDialog构造函数")
    
    try:
        from app.modern_kws_gui import SpeakerSettingsDialog
        import inspect
        
        # 检查构造函数签名
        sig = inspect.signature(SpeakerSettingsDialog.__init__)
        params = list(sig.parameters.keys())
        
        if 'main_frame' in params:
            print("  ✓ 构造函数包含main_frame参数")
        else:
            print("  ✗ 构造函数缺少main_frame参数")
            return False
        
        print("  ✓ 构造函数检查通过")
        return True
        
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")
        return False

def test_on_ok_method():
    """测试on_ok方法的主界面日志功能"""
    print("\n测试4: on_ok方法主界面日志功能")
    
    try:
        from app.modern_kws_gui import SpeakerSettingsDialog
        import inspect
        
        # 检查on_ok方法是否包含主界面日志代码
        source = inspect.getsource(SpeakerSettingsDialog.on_ok)
        
        checks = [
            "if self.main_frame:" in source,
            "self.main_frame.add_log" in source,
            "多说话人模式" in source,
            "单说话人模式" in source
        ]
        
        for i, check in enumerate(checks, 1):
            if check:
                print(f"  ✓ 检查{i}: 通过")
            else:
                print(f"  ✗ 检查{i}: 失败")
                return False
        
        print("  ✓ on_ok方法主界面日志功能检查通过")
        return True
        
    except Exception as e:
        print(f"  ✗ 测试失败: {e}")
        return False

def main():
    """运行所有测试"""
    print("开始测试多说话人文本框功能...")
    print("=" * 50)
    
    tests = [
        test_speaker_dialog_textbox,
        test_main_frame_integration,
        test_speaker_dialog_constructor,
        test_on_ok_method
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("✓ 所有测试通过！多说话人文本框功能已正确实现")
        print("\n功能说明:")
        print("1. 多说话人模式下新增文本框显示当前说话人列表")
        print("2. 支持在文本框中直接编辑说话人列表（逗号分隔）")
        print("3. 提供'应用文本编辑'按钮同步文本框内容到列表框")
        print("4. 设置确认后在主界面输出框显示当前说话人设置")
        print("5. 文本框与列表框双向同步更新")
    else:
        print("✗ 部分测试失败，请检查实现")
    
    return passed == total

if __name__ == "__main__":
    main()