#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试TTS引擎切换时的UI显示逻辑
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_ui_switching():
    """测试UI切换逻辑"""
    print("=== 测试TTS引擎切换UI逻辑 ===")
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        print("1. 创建测试应用...")
        app = wx.App()
        
        print("2. 创建TTS引擎...")
        engine = TTSEngine("standard", "piper")
        
        print("3. 创建配置对话框...")
        dialog = TTSConfigDialog(None, engine)
        
        print("4. 测试初始状态...")
        # 检查初始状态 - 应该只有Piper配置可见
        piper_visible = dialog.speaker_range_label.IsShown()
        elevenlabs_visible = dialog.elevenlabs_box.IsShown()
        azure_visible = dialog.azure_box.IsShown()
        
        print(f"   初始状态 - Piper可见: {piper_visible}, ElevenLabs可见: {elevenlabs_visible}, Azure可见: {azure_visible}")
        
        if not piper_visible or elevenlabs_visible or azure_visible:
            print("   错误: 初始状态不正确")
            return False
        
        print("5. 测试切换到ElevenLabs...")
        dialog.elevenlabs_radio.SetValue(True)
        dialog.piper_radio.SetValue(False)
        dialog.update_mode_display()
        
        # 检查ElevenLabs状态
        piper_visible = dialog.speaker_range_label.IsShown()
        elevenlabs_visible = dialog.elevenlabs_box.IsShown()
        azure_visible = dialog.azure_box.IsShown()
        
        print(f"   ElevenLabs状态 - Piper可见: {piper_visible}, ElevenLabs可见: {elevenlabs_visible}, Azure可见: {azure_visible}")
        
        if piper_visible or not elevenlabs_visible or azure_visible:
            print("   错误: ElevenLabs切换状态不正确")
            return False
        
        print("6. 测试切换到Azure...")
        dialog.azure_radio.SetValue(True)
        dialog.elevenlabs_radio.SetValue(False)
        dialog.update_mode_display()
        
        # 检查Azure状态
        piper_visible = dialog.speaker_range_label.IsShown()
        elevenlabs_visible = dialog.elevenlabs_box.IsShown()
        azure_visible = dialog.azure_box.IsShown()
        
        print(f"   Azure状态 - Piper可见: {piper_visible}, ElevenLabs可见: {elevenlabs_visible}, Azure可见: {azure_visible}")
        
        if piper_visible or elevenlabs_visible or not azure_visible:
            print("   错误: Azure切换状态不正确")
            return False
        
        print("7. 测试切换回Piper...")
        dialog.piper_radio.SetValue(True)
        dialog.azure_radio.SetValue(False)
        dialog.update_mode_display()
        
        # 检查回到Piper状态
        piper_visible = dialog.speaker_range_label.IsShown()
        elevenlabs_visible = dialog.elevenlabs_box.IsShown()
        azure_visible = dialog.azure_box.IsShown()
        
        print(f"   回到Piper状态 - Piper可见: {piper_visible}, ElevenLabs可见: {elevenlabs_visible}, Azure可见: {azure_visible}")
        
        if not piper_visible or elevenlabs_visible or azure_visible:
            print("   错误: 回到Piper状态不正确")
            return False
        
        dialog.Destroy()
        app.Destroy()
        
        print("✓ UI切换逻辑测试通过")
        return True
        
    except Exception as e:
        print(f"✗ UI切换逻辑测试失败: {e}")
        return False

def test_control_states():
    """测试控件启用状态"""
    print("\n=== 测试控件启用状态 ===")
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        print("1. 创建测试应用...")
        app = wx.App()
        
        print("2. 创建TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        print("3. 创建配置对话框...")
        dialog = TTSConfigDialog(None, engine)
        
        print("4. 检查Azure配置控件启用状态...")
        # Azure应该被选中并启用
        azure_enabled = dialog.azure_box.IsEnabled()
        elevenlabs_enabled = dialog.elevenlabs_box.IsEnabled()
        
        print(f"   Azure启用: {azure_enabled}, ElevenLabs启用: {elevenlabs_enabled}")
        
        if not azure_enabled or elevenlabs_enabled:
            print("   错误: Azure控件启用状态不正确")
            return False
        
        print("5. 测试切换到ElevenLabs并检查启用状态...")
        dialog.elevenlabs_radio.SetValue(True)
        dialog.azure_radio.SetValue(False)
        dialog.update_mode_display()
        
        azure_enabled = dialog.azure_box.IsEnabled()
        elevenlabs_enabled = dialog.elevenlabs_box.IsEnabled()
        
        print(f"   切换后 - Azure启用: {azure_enabled}, ElevenLabs启用: {elevenlabs_enabled}")
        
        if azure_enabled or not elevenlabs_enabled:
            print("   错误: 切换后控件启用状态不正确")
            return False
        
        dialog.Destroy()
        app.Destroy()
        
        print("✓ 控件启用状态测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 控件启用状态测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试TTS引擎切换UI逻辑...")
    
    # 测试UI切换逻辑
    ui_switch_test = test_ui_switching()
    
    # 测试控件启用状态
    control_state_test = test_control_states()
    
    # 总结
    print("\n=== 测试总结 ===")
    if ui_switch_test and control_state_test:
        print("✓ 所有UI切换测试通过！页面重叠问题已修复")
        return True
    else:
        print("✗ 部分UI切换测试失败，需要进一步修复")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)