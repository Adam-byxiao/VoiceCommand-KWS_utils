#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现代化GUI功能测试脚本
"""

import sys
import time
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_tts_engine():
    """测试TTS引擎功能"""
    print("=== 测试TTS引擎功能 ===")
    
    from app.modern_kws_gui import TTSEngine
    
    # 创建TTS引擎实例
    tts_engine = TTSEngine()
    
    # 测试初始化
    print("1. 测试TTS引擎初始化...")
    success = tts_engine.initialize()
    if success:
        print("✅ TTS引擎初始化成功")
    else:
        print("❌ TTS引擎初始化失败")
        return False
    
    # 测试语音合成
    print("2. 测试语音合成...")
    test_text = "Hello, this is a test of the modern GUI."
    speaker_id = 0
    output_file = project_root / "output" / "test_modern_gui.wav"
    
    success = tts_engine.synthesize(test_text, speaker_id, str(output_file))
    if success:
        print(f"✅ 语音合成成功: {output_file}")
        if output_file.exists():
            file_size = output_file.stat().st_size
            print(f"   文件大小: {file_size:,} 字节")
        else:
            print("❌ 输出文件不存在")
            return False
    else:
        print("❌ 语音合成失败")
        return False
    
    print("✅ TTS引擎功能测试通过")
    return True

def test_modern_theme():
    """测试现代化主题"""
    print("\n=== 测试现代化主题 ===")
    
    from app.modern_kws_gui import ModernTheme
    
    # 测试主题颜色
    theme_colors = {
        "PRIMARY": ModernTheme.PRIMARY,
        "BACKGROUND": ModernTheme.BACKGROUND,
        "SURFACE": ModernTheme.SURFACE,
        "TEXT_PRIMARY": ModernTheme.TEXT_PRIMARY,
        "SUCCESS": ModernTheme.SUCCESS,
        "ERROR": ModernTheme.ERROR
    }
    
    print("主题颜色配置:")
    for name, color in theme_colors.items():
        print(f"  {name}: {color}")
    
    # 验证颜色格式
    for name, color in theme_colors.items():
        if not color.startswith("#") or len(color) != 7:
            print(f"❌ 颜色格式错误: {name} = {color}")
            return False
    
    print("✅ 现代化主题配置正确")
    return True

def test_gui_components():
    """测试GUI组件（无需显示界面）"""
    print("\n=== 测试GUI组件 ===")
    
    try:
        import wx
        
        # 创建临时应用
        app = wx.App(False)
        
        from app.modern_kws_gui import ModernButton, ModernTextCtrl
        
        # 创建临时父窗口
        frame = wx.Frame(None)
        
        # 测试现代化按钮
        print("1. 测试ModernButton...")
        btn = ModernButton(frame, label="测试按钮", primary=True)
        if btn.GetLabel() == "测试按钮":
            print("✅ ModernButton创建成功")
        else:
            print("❌ ModernButton创建失败")
            return False
        
        # 测试现代化文本控件
        print("2. 测试ModernTextCtrl...")
        text_ctrl = ModernTextCtrl(frame, placeholder="测试占位符")
        if text_ctrl.placeholder == "测试占位符":
            print("✅ ModernTextCtrl创建成功")
        else:
            print("❌ ModernTextCtrl创建失败")
            return False
        
        # 清理
        frame.Destroy()
        app.Destroy()
        
        print("✅ GUI组件测试通过")
        return True
        
    except Exception as e:
        print(f"❌ GUI组件测试失败: {e}")
        return False

def test_file_structure():
    """测试文件结构"""
    print("\n=== 测试文件结构 ===")
    
    # 检查必要的文件和目录
    required_paths = [
        project_root / "app" / "modern_kws_gui.py",
        project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx",
        project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx.json",
        project_root / "kws_utils" / "utils" / "logger.py"
    ]
    
    for path in required_paths:
        if path.exists():
            print(f"✅ {path.relative_to(project_root)}")
        else:
            print(f"❌ {path.relative_to(project_root)} (不存在)")
            return False
    
    # 检查输出目录
    output_dir = project_root / "output"
    if not output_dir.exists():
        output_dir.mkdir(parents=True)
        print(f"✅ 创建输出目录: {output_dir.relative_to(project_root)}")
    else:
        print(f"✅ 输出目录存在: {output_dir.relative_to(project_root)}")
    
    print("✅ 文件结构检查通过")
    return True

def main():
    """主测试函数"""
    print("现代化GUI功能测试开始...")
    print("=" * 50)
    
    tests = [
        ("文件结构", test_file_structure),
        ("现代化主题", test_modern_theme),
        ("GUI组件", test_gui_components),
        ("TTS引擎", test_tts_engine)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name}测试失败")
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！现代化GUI功能正常")
        print("\n使用说明:")
        print("1. 运行GUI: python app\\modern_kws_gui.py")
        print("2. 在正向提示词区域输入唤醒词（每行一个）")
        print("3. 在逆向提示词区域输入干扰词（每行一个）")
        print("4. 选择说话人ID（0-108）")
        print("5. 点击生成按钮开始TTS合成")
        print("6. 生成的音频文件保存在output目录")
        print("\n特性:")
        print("- 现代化UI设计，使用蓝色主题")
        print("- 自定义按钮和文本控件")
        print("- 多线程TTS处理，不阻塞界面")
        print("- 实时状态更新")
        print("- 功能占位符，便于后续扩展")
    else:
        print("❌ 部分测试失败，请检查配置")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)