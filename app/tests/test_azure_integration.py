#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Azure TTS在long_text_tts_player中的集成
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_azure_tts_engine():
    """测试Azure TTS引擎"""
    print("=== 测试Azure TTS引擎集成 ===")
    
    try:
        # 导入TTSEngine
        from long_text_tts_player import TTSEngine
        
        # 创建Azure TTS引擎
        print("1. 创建Azure TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        # 检查Azure设置是否正确初始化
        print("2. 检查Azure设置...")
        if hasattr(engine, 'azure_settings'):
            print(f"   Azure设置已初始化: {engine.azure_settings}")
        else:
            print("   错误: Azure设置未初始化")
            return False
        
        # 检查Azure服务是否可用
        print("3. 检查Azure服务可用性...")
        try:
            from azure_tts_service import AzureTTSService
            print("   Azure TTS服务模块可用")
        except ImportError as e:
            print(f"   错误: Azure TTS服务模块不可用 - {e}")
            return False
        
        print("✓ Azure TTS引擎集成测试通过")
        return True
        
    except Exception as e:
        print(f"✗ Azure TTS引擎集成测试失败: {e}")
        return False

def test_ui_integration():
    """测试UI集成"""
    print("\n=== 测试UI集成 ===")
    
    try:
        # 导入相关模块
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        print("1. 创建测试应用...")
        app = wx.App()
        
        print("2. 创建TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        print("3. 创建配置对话框...")
        dialog = TTSConfigDialog(None, engine)
        
        # 检查Azure相关的UI控件是否存在
        print("4. 检查Azure UI控件...")
        azure_controls = [
            'azure_radio',
            'azure_subscription_key',
        'azure_region',
            'azure_voice_choice',
            'azure_voice_info'
        ]
        
        missing_controls = []
        for control in azure_controls:
            if not hasattr(dialog, control):
                missing_controls.append(control)
        
        if missing_controls:
            print(f"   错误: 缺少UI控件: {missing_controls}")
            return False
        else:
            print("   所有Azure UI控件都存在")
        
        dialog.Destroy()
        app.Destroy()
        
        print("✓ UI集成测试通过")
        return True
        
    except Exception as e:
        print(f"✗ UI集成测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试Azure TTS集成...")
    
    # 测试引擎集成
    engine_test = test_azure_tts_engine()
    
    # 测试UI集成
    ui_test = test_ui_integration()
    
    # 总结
    print("\n=== 测试总结 ===")
    if engine_test and ui_test:
        print("✓ 所有测试通过！Azure TTS集成成功")
        return True
    else:
        print("✗ 部分测试失败，需要修复")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)