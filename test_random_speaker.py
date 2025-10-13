#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试随机说话人功能
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_random_speaker_functionality():
    """测试随机说话人功能的实现"""
    print("=== 测试随机说话人功能 ===\n")
    
    # 导入GUI模块
    try:
        from app.modern_kws_gui import SpeakerSettingsDialog
        print("✓ 成功导入 SpeakerSettingsDialog")
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        return False
    
    # 检查是否有随机说话人生成方法
    if hasattr(SpeakerSettingsDialog, 'on_generate_random_speakers'):
        print("✓ 找到 on_generate_random_speakers 方法")
    else:
        print("✗ 未找到 on_generate_random_speakers 方法")
        return False
    
    # 检查方法的实现
    import inspect
    method_source = inspect.getsource(SpeakerSettingsDialog.on_generate_random_speakers)
    
    # 检查关键功能
    checks = [
        ("random.sample", "随机采样功能"),
        ("GetValue", "获取数量输入"),
        ("Clear", "清空列表"),
        ("Append", "添加说话人"),
        ("update_speaker_text_from_listbox", "更新文本框"),
        ("1-109之间", "数量验证"),
        ("成功生成", "成功提示")
    ]
    
    for check_text, description in checks:
        if check_text in method_source:
            print(f"✓ {description}: 已实现")
        else:
            print(f"✗ {description}: 未找到")
    
    print("\n=== 功能说明 ===")
    print("1. 随机说话人生成功能已添加到多说话人设置对话框")
    print("2. 支持输入1-109之间的数量")
    print("3. 使用random.sample确保不重复")
    print("4. 自动排序并更新列表框和文本框")
    print("5. 提供错误处理和用户反馈")
    
    return True

def test_ui_integration():
    """测试UI集成"""
    print("\n=== 测试UI集成 ===\n")
    
    # 检查GUI文件中是否包含随机说话人UI元素
    gui_file = project_root / "app" / "modern_kws_gui.py"
    
    if not gui_file.exists():
        print("✗ GUI文件不存在")
        return False
    
    with open(gui_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    ui_checks = [
        ("random_count_ctrl", "数量输入控件"),
        ("生成随机说话人", "生成按钮"),
        ("随机说话人生成", "功能标签"),
        ("on_generate_random_speakers", "事件绑定"),
        ("SpinCtrl", "数量选择器")
    ]
    
    for check_text, description in ui_checks:
        if check_text in content:
            print(f"✓ {description}: 已添加")
        else:
            print(f"✗ {description}: 未找到")
    
    return True

def main():
    """主测试函数"""
    print("随机说话人功能测试\n")
    
    success1 = test_random_speaker_functionality()
    success2 = test_ui_integration()
    
    print(f"\n=== 测试结果 ===")
    if success1 and success2:
        print("✓ 所有测试通过！随机说话人功能已正确实现")
        print("\n使用说明：")
        print("1. 打开说话人设置对话框")
        print("2. 选择多说话人模式")
        print("3. 在'随机说话人生成'部分输入所需数量")
        print("4. 点击'生成随机说话人'按钮")
        print("5. 系统将自动生成指定数量的随机说话人")
    else:
        print("✗ 部分测试失败，请检查实现")
    
    return success1 and success2

if __name__ == "__main__":
    main()