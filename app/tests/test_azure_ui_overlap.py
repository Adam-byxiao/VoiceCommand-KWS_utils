#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
专门测试Azure TTS配置界面的UI重叠问题
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_azure_ui_overlap():
    """测试Azure UI重叠问题"""
    print("=== 检查Azure TTS配置界面UI重叠问题 ===")
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        print("1. 创建测试应用...")
        app = wx.App()
        
        print("2. 创建Azure TTS引擎...")
        engine = TTSEngine("standard", "azure")
        
        print("3. 创建配置对话框...")
        dialog = TTSConfigDialog(None, engine)
        
        print("4. 检查Azure配置区域的初始状态...")
        # 检查Azure相关控件的显示状态
        azure_box_shown = dialog.azure_box.IsShown()
        azure_box_enabled = dialog.azure_box.IsEnabled()
        piper_shown = dialog.speaker_range_label.IsShown()
        elevenlabs_shown = dialog.elevenlabs_box.IsShown()
        
        print(f"   Azure配置区域显示: {azure_box_shown}")
        print(f"   Azure配置区域启用: {azure_box_enabled}")
        print(f"   Piper配置显示: {piper_shown}")
        print(f"   ElevenLabs配置显示: {elevenlabs_shown}")
        
        # 检查Azure单选按钮状态
        azure_radio_selected = dialog.azure_radio.GetValue()
        piper_radio_selected = dialog.piper_radio.GetValue()
        elevenlabs_radio_selected = dialog.elevenlabs_radio.GetValue()
        
        print(f"   Azure单选按钮选中: {azure_radio_selected}")
        print(f"   Piper单选按钮选中: {piper_radio_selected}")
        print(f"   ElevenLabs单选按钮选中: {elevenlabs_radio_selected}")
        
        # 检查是否有重叠问题
        overlap_issues = []
        
        if azure_box_shown and (piper_shown or elevenlabs_shown):
            overlap_issues.append("Azure配置与其他配置同时显示")
        
        if not azure_radio_selected and azure_box_shown:
            overlap_issues.append("Azure配置显示但单选按钮未选中")
        
        if azure_radio_selected and not azure_box_shown:
            overlap_issues.append("Azure单选按钮选中但配置未显示")
        
        print("\n5. 检查Azure配置内部控件...")
        # 检查Azure内部控件
        try:
            subscription_key_ctrl = dialog.azure_subscription_key
            region_ctrl = dialog.azure_region
            voice_info_ctrl = dialog.azure_voice_info
            test_btn = dialog.azure_test_btn
            preview_btn = dialog.azure_preview_voice_btn
            
            print(f"   订阅密钥控件存在: {subscription_key_ctrl is not None}")
            print(f"   区域控件存在: {region_ctrl is not None}")
            print(f"   语音信息控件存在: {voice_info_ctrl is not None}")
            print(f"   测试按钮存在: {test_btn is not None}")
            print(f"   预览按钮存在: {preview_btn is not None}")
            
            # 检查控件位置是否合理
            if azure_box_shown:
                azure_box_pos = dialog.azure_box.GetPosition()
                azure_box_size = dialog.azure_box.GetSize()
                print(f"   Azure配置区域位置: {azure_box_pos}")
                print(f"   Azure配置区域大小: {azure_box_size}")
                
        except AttributeError as e:
            overlap_issues.append(f"Azure控件缺失: {e}")
        
        print("\n6. 测试切换到其他引擎...")
        # 切换到Piper
        dialog.piper_radio.SetValue(True)
        dialog.azure_radio.SetValue(False)
        dialog.update_mode_display()
        
        azure_box_shown_after = dialog.azure_box.IsShown()
        piper_shown_after = dialog.speaker_range_label.IsShown()
        
        print(f"   切换到Piper后 - Azure显示: {azure_box_shown_after}, Piper显示: {piper_shown_after}")
        
        if azure_box_shown_after:
            overlap_issues.append("切换到Piper后Azure配置仍然显示")
        
        # 切换回Azure
        dialog.azure_radio.SetValue(True)
        dialog.piper_radio.SetValue(False)
        dialog.update_mode_display()
        
        azure_box_shown_back = dialog.azure_box.IsShown()
        piper_shown_back = dialog.speaker_range_label.IsShown()
        
        print(f"   切换回Azure后 - Azure显示: {azure_box_shown_back}, Piper显示: {piper_shown_back}")
        
        if not azure_box_shown_back or piper_shown_back:
            overlap_issues.append("切换回Azure后显示状态不正确")
        
        dialog.Destroy()
        app.Destroy()
        
        print("\n=== 检查结果 ===")
        if overlap_issues:
            print("❌ 发现UI重叠问题:")
            for issue in overlap_issues:
                print(f"   - {issue}")
            return False
        else:
            print("✅ 未发现UI重叠问题")
            return True
        
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_azure_layout_details():
    """详细测试Azure布局"""
    print("\n=== 详细检查Azure布局 ===")
    
    try:
        from long_text_tts_player import TTSConfigDialog, TTSEngine
        import wx
        
        app = wx.App()
        engine = TTSEngine("standard", "azure")
        dialog = TTSConfigDialog(None, engine)
        
        print("1. 检查Azure配置区域的子控件布局...")
        
        if dialog.azure_box.IsShown():
            # 获取所有子控件
            children = dialog.azure_box.GetChildren()
            print(f"   Azure配置区域子控件数量: {len(children)}")
            
            for i, child in enumerate(children):
                pos = child.GetPosition()
                size = child.GetSize()
                label = getattr(child, 'GetLabel', lambda: 'N/A')()
                print(f"   子控件{i}: 位置{pos}, 大小{size}, 标签: {label}")
        
        print("\n2. 检查控件重叠...")
        # 检查是否有控件位置重叠
        if dialog.azure_box.IsShown():
            children = dialog.azure_box.GetChildren()
            positions = []
            for child in children:
                if child.IsShown():
                    pos = child.GetPosition()
                    size = child.GetSize()
                    rect = wx.Rect(pos.x, pos.y, size.width, size.height)
                    positions.append((child, rect))
            
            overlaps = []
            for i, (child1, rect1) in enumerate(positions):
                for j, (child2, rect2) in enumerate(positions[i+1:], i+1):
                    if rect1.Intersects(rect2):
                        overlaps.append((i, j))
            
            if overlaps:
                print(f"   发现{len(overlaps)}个控件重叠")
                for i, j in overlaps:
                    print(f"   控件{i}与控件{j}重叠")
            else:
                print("   未发现控件重叠")
        
        dialog.Destroy()
        app.Destroy()
        
        return len(overlaps) == 0 if 'overlaps' in locals() else True
        
    except Exception as e:
        print(f"❌ 布局检查失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始检查Azure TTS配置界面UI重叠问题...")
    
    # 基本UI重叠测试
    basic_test = test_azure_ui_overlap()
    
    # 详细布局测试
    layout_test = test_azure_layout_details()
    
    # 总结
    print("\n=== 总体测试结果 ===")
    if basic_test and layout_test:
        print("✅ Azure UI测试全部通过，无重叠问题")
        return True
    else:
        print("❌ Azure UI存在问题，需要修复")
        if not basic_test:
            print("   - 基本UI重叠测试失败")
        if not layout_test:
            print("   - 详细布局测试失败")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)