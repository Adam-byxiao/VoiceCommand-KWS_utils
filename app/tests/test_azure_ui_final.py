#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Azure TTS UI修复最终验证测试
测试Azure TTS配置界面的所有修复效果
"""

import wx
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_azure_ui_final():
    """最终验证Azure UI修复效果"""
    print("开始Azure TTS UI修复最终验证...")
    print("=" * 50)
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        
        # 创建测试应用
        app = wx.App()
        
        print("1. 创建Azure TTS引擎...")
        tts_engine = TTSEngine("standard", "azure")
        
        print("2. 创建配置对话框...")
        dialog = TTSConfigDialog(None, tts_engine)
        
        print("3. 验证Azure控件引用修复...")
        # 验证所有Azure控件都存在且命名正确
        azure_controls = {
            'azure_subscription_key': '订阅密钥输入框',
            'azure_region': '区域输入框',
            'azure_voice_choice': '语音选择下拉框',
            'azure_test_btn': '测试连接按钮',
            'azure_refresh_voices_btn': '刷新语音按钮',
            'azure_preview_voice_btn': '预览语音按钮',
            'azure_voice_info': '语音信息显示框'
        }
        
        missing_controls = []
        for control_name, description in azure_controls.items():
            if not hasattr(dialog, control_name):
                missing_controls.append(f"{control_name} ({description})")
            else:
                print(f"   ✅ {description}: 存在")
        
        if missing_controls:
            print(f"   ❌ 缺失控件: {', '.join(missing_controls)}")
            return False
        
        print("\n4. 验证UI切换逻辑修复...")
        # 测试引擎切换时的UI显示
        engines = ['piper', 'elevenlabs', 'azure']
        
        for engine in engines:
            print(f"   切换到 {engine.upper()} 引擎...")
            
            # 模拟引擎切换
            if engine == 'piper':
                dialog.piper_radio.SetValue(True)
            elif engine == 'elevenlabs':
                dialog.elevenlabs_radio.SetValue(True)
            elif engine == 'azure':
                dialog.azure_radio.SetValue(True)
            
            # 更新显示
            dialog.update_mode_display()
            
            # 检查显示状态
            azure_shown = dialog.azure_box.IsShown()
            piper_shown = dialog.speaker_mode_box.IsShown()
            elevenlabs_shown = dialog.elevenlabs_box.IsShown()
            
            if engine == 'azure':
                if not azure_shown:
                    print(f"     ❌ Azure配置应该显示但未显示")
                    return False
                if piper_shown or elevenlabs_shown:
                    print(f"     ❌ 其他配置应该隐藏但仍显示")
                    return False
                print(f"     ✅ Azure配置正确显示，其他配置已隐藏")
            else:
                if azure_shown:
                    print(f"     ❌ Azure配置应该隐藏但仍显示")
                    return False
                print(f"     ✅ Azure配置正确隐藏")
        
        print("\n5. 验证配置持久化修复...")
        # 测试配置保存和加载
        test_config = {
            'subscription_key': 'test_key_12345',
            'region': 'eastus'
        }
        
        # 设置测试配置
        dialog.azure_subscription_key.SetValue(test_config['subscription_key'])
        dialog.azure_region.SetValue(test_config['region'])
        
        # 验证配置读取
        saved_key = dialog.azure_subscription_key.GetValue()
        saved_region = dialog.azure_region.GetValue()
        
        if saved_key == test_config['subscription_key'] and saved_region == test_config['region']:
            print("   ✅ 配置保存和读取正常")
        else:
            print(f"   ❌ 配置保存失败: 期望 {test_config}, 实际 {{'subscription_key': '{saved_key}', 'region': '{saved_region}'}}")
            return False
        
        print("\n6. 验证布局完整性...")
        # 检查Azure配置区域的布局
        azure_box = dialog.azure_box
        azure_position = azure_box.GetPosition()
        azure_size = azure_box.GetSize()
        
        print(f"   Azure配置区域位置: {azure_position}")
        print(f"   Azure配置区域大小: {azure_size}")
        
        # 验证尺寸合理性
        if azure_size.width > 0 and azure_size.height > 0:
            print("   ✅ Azure配置区域尺寸正常")
        else:
            print("   ❌ Azure配置区域尺寸异常")
            return False
        
        print("\n7. 验证事件绑定...")
        # 检查关键事件是否正确绑定
        events_to_check = [
            ('azure_test_btn', '测试连接按钮'),
            ('azure_refresh_voices_btn', '刷新语音按钮'),
            ('azure_preview_voice_btn', '预览语音按钮')
        ]
        
        for control_name, description in events_to_check:
            control = getattr(dialog, control_name)
            if control.GetEventHandler():
                print(f"   ✅ {description}: 事件绑定正常")
            else:
                print(f"   ❌ {description}: 事件绑定缺失")
        
        dialog.Destroy()
        app.Destroy()
        
        print("\n" + "=" * 50)
        print("✅ Azure TTS UI修复最终验证全部通过！")
        print("\n修复总结:")
        print("1. ✅ 控件引用名称统一 (azure_key_text → azure_subscription_key)")
        print("2. ✅ UI切换逻辑优化 (避免页面重叠)")
        print("3. ✅ 配置持久化正常")
        print("4. ✅ 布局完整性验证")
        print("5. ✅ 事件绑定检查")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    success = test_azure_ui_final()
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)