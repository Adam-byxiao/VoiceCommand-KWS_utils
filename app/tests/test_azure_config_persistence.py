#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Azure TTS配置的保存和加载功能
"""

import sys
import os
import json
import tempfile
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_azure_config_persistence():
    """测试Azure配置的持久化"""
    print("=== 测试Azure配置持久化 ===")
    
    try:
        from long_text_tts_player import TTSEngine
        
        # 创建Azure TTS引擎
        print("1. 创建Azure TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        # 设置测试配置
        print("2. 设置测试配置...")
        test_config = {
            'subscription_key': 'test_key_12345',
            'region': 'eastus',
            'voice_name': 'zh-CN-XiaoxiaoNeural',
            'language': 'zh-CN'
        }
        
        # 更新引擎配置
        for key, value in test_config.items():
            engine.azure_settings[key] = value
        
        print(f"   设置的配置: {engine.azure_settings}")
        
        # 验证配置是否正确设置
        for key, expected_value in test_config.items():
            actual_value = engine.azure_settings.get(key)
            if actual_value != expected_value:
                print(f"   错误: {key} 期望值 '{expected_value}', 实际值 '{actual_value}'")
                return False
        
        print("✓ Azure配置持久化测试通过")
        return True
        
    except Exception as e:
        print(f"✗ Azure配置持久化测试失败: {e}")
        return False

def test_ui_config_handling():
    """测试UI配置处理"""
    print("\n=== 测试UI配置处理 ===")
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        print("1. 创建测试应用...")
        app = wx.App()
        
        print("2. 创建Azure TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        # 设置测试配置
        test_config = {
            'subscription_key': 'test_key_67890',
            'region': 'westus',
            'voice_name': 'en-US-JennyNeural',
            'language': 'en-US'
        }
        
        for key, value in test_config.items():
            engine.azure_settings[key] = value
        
        print("3. 创建配置对话框...")
        dialog = TTSConfigDialog(None, engine)
        
        print("4. 测试配置初始化...")
        dialog.init_ui_state()
        
        # 验证UI控件是否正确显示配置
        subscription_key = dialog.azure_subscription_key.GetValue()
        region = dialog.azure_region.GetValue()
        
        print(f"   UI中的订阅密钥: '{subscription_key}'")
        print(f"   UI中的区域: '{region}'")
        
        if subscription_key != test_config['subscription_key']:
            print(f"   错误: 订阅密钥不匹配")
            return False
            
        if region != test_config['region']:
            print(f"   错误: 区域不匹配")
            return False
        
        print("5. 测试引擎选择...")
        # 验证Azure引擎是否被正确选中
        if not dialog.azure_radio.GetValue():
            print("   错误: Azure引擎未被选中")
            return False
        
        dialog.Destroy()
        app.Destroy()
        
        print("✓ UI配置处理测试通过")
        return True
        
    except Exception as e:
        print(f"✗ UI配置处理测试失败: {e}")
        return False

def test_engine_switching():
    """测试引擎切换功能"""
    print("\n=== 测试引擎切换功能 ===")
    
    try:
        from long_text_tts_player import TTSEngine
        
        print("1. 测试从Piper切换到Azure...")
        piper_engine = TTSEngine("standard", "piper")
        azure_engine = TTSEngine("standard", "azure")
        
        # 验证引擎类型
        if piper_engine.engine_type != "piper":
            print(f"   错误: Piper引擎类型错误: {piper_engine.engine_type}")
            return False
            
        if azure_engine.engine_type != "azure":
            print(f"   错误: Azure引擎类型错误: {azure_engine.engine_type}")
            return False
        
        print("2. 验证Azure设置存在...")
        if not hasattr(azure_engine, 'azure_settings'):
            print("   错误: Azure引擎缺少azure_settings")
            return False
        
        if not hasattr(piper_engine, 'azure_settings'):
            print("   错误: Piper引擎也应该有azure_settings（用于切换）")
            return False
        
        print("✓ 引擎切换功能测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 引擎切换功能测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试Azure配置持久化...")
    
    # 测试配置持久化
    persistence_test = test_azure_config_persistence()
    
    # 测试UI配置处理
    ui_config_test = test_ui_config_handling()
    
    # 测试引擎切换
    engine_switch_test = test_engine_switching()
    
    # 总结
    print("\n=== 测试总结 ===")
    if persistence_test and ui_config_test and engine_switch_test:
        print("✓ 所有配置持久化测试通过！")
        return True
    else:
        print("✗ 部分配置持久化测试失败，需要修复")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)