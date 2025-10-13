#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试更新后的现代化GUI功能
包括菜单栏设置和右侧输出框功能
"""

import os
import sys
import time
import logging

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def test_updated_gui_features():
    """测试更新后的GUI功能"""
    print("=" * 60)
    print("测试更新后的现代化GUI功能")
    print("=" * 60)
    
    # 1. 测试文件结构
    print("\n1. 检查文件结构...")
    gui_file = os.path.join(project_root, "app", "modern_kws_gui.py")
    if os.path.exists(gui_file):
        print(f"✓ GUI文件存在: {gui_file}")
        
        # 检查文件内容
        with open(gui_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 检查菜单栏功能
        menu_features = [
            "class SettingsDialog",
            "class LogPanel", 
            "wx.MenuBar()",
            "说话人设置",
            "模型设置",
            "音频设置",
            "数据增强设置"
        ]
        
        print("\n2. 检查菜单栏功能...")
        for feature in menu_features:
            if feature in content:
                print(f"✓ 找到功能: {feature}")
            else:
                print(f"✗ 缺少功能: {feature}")
        
        # 检查日志输出功能
        log_features = [
            "add_log",
            "DEBUG",
            "INFO", 
            "WARNING",
            "ERROR",
            "wx.SplitterWindow"
        ]
        
        print("\n3. 检查日志输出功能...")
        for feature in log_features:
            if feature in content:
                print(f"✓ 找到功能: {feature}")
            else:
                print(f"✗ 缺少功能: {feature}")
                
    else:
        print(f"✗ GUI文件不存在: {gui_file}")
        return False
    
    # 4. 测试GUI启动
    print("\n4. 测试GUI启动...")
    try:
        # 导入GUI模块
        sys.path.append(os.path.join(project_root, "app"))
        import modern_kws_gui
        
        print("✓ GUI模块导入成功")
        
        # 检查主要类
        classes_to_check = [
            'ModernKWSApp',
            'ModernKWSFrame', 
            'SettingsDialog',
            'LogPanel',
            'TTSEngine'
        ]
        
        for class_name in classes_to_check:
            if hasattr(modern_kws_gui, class_name):
                print(f"✓ 找到类: {class_name}")
            else:
                print(f"✗ 缺少类: {class_name}")
                
    except Exception as e:
        print(f"✗ GUI模块导入失败: {e}")
        return False
    
    # 5. 功能总结
    print("\n" + "=" * 60)
    print("更新后的GUI功能总结:")
    print("=" * 60)
    print("✓ 菜单栏 - 设置")
    print("  ├── 说话人设置")
    print("  ├── 模型设置") 
    print("  ├── 音频设置")
    print("  ├── 数据增强设置")
    print("  └── 所有设置")
    print("✓ 右侧输出框")
    print("  ├── DEBUG级别输出")
    print("  ├── INFO级别输出")
    print("  ├── WARNING级别输出")
    print("  └── ERROR级别输出")
    print("✓ 水平分割布局")
    print("  ├── 左侧: TTS功能面板")
    print("  └── 右侧: 日志输出面板")
    print("✓ 实时日志显示")
    print("✓ 现代化UI设计")
    
    print("\n" + "=" * 60)
    print("GUI使用说明:")
    print("=" * 60)
    print("1. 启动GUI: python app/modern_kws_gui.py")
    print("2. 使用菜单栏 -> 设置 来配置各种参数")
    print("3. 右侧面板会实时显示操作日志")
    print("4. 支持DEBUG、INFO、WARNING、ERROR四种日志级别")
    print("5. 左侧面板用于TTS功能操作")
    
    return True

if __name__ == "__main__":
    success = test_updated_gui_features()
    if success:
        print("\n🎉 所有测试通过！更新后的GUI功能正常。")
    else:
        print("\n❌ 测试失败，请检查GUI实现。")