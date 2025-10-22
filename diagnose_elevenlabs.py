#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ElevenLabs TTS 依赖诊断脚本
用于检查ElevenLabs TTS相关依赖和导入问题
"""

import sys
import os
from pathlib import Path

def check_elevenlabs_library():
    """检查ElevenLabs库安装情况"""
    print("=== 检查ElevenLabs库安装情况 ===")
    
    try:
        import elevenlabs
        print(f"✓ ElevenLabs库已安装，版本: {elevenlabs.__version__}")
        
        # 检查可用的模块
        available_modules = [attr for attr in dir(elevenlabs) if not attr.startswith('_')]
        print(f"✓ 可用模块数量: {len(available_modules)}")
        
        # 检查关键模块
        key_modules = ['text_to_speech', 'voices', 'VoiceSettings']
        for module in key_modules:
            if hasattr(elevenlabs, module):
                print(f"✓ {module} 模块可用")
            else:
                print(f"✗ {module} 模块不可用")
        
        return True
        
    except ImportError as e:
        print(f"✗ ElevenLabs库未安装或导入失败: {e}")
        return False

def check_elevenlabs_service():
    """检查elevenlabs_tts_service模块"""
    print("\n=== 检查elevenlabs_tts_service模块 ===")
    
    # 添加app目录到路径
    app_dir = Path(__file__).parent / "app"
    if app_dir.exists():
        sys.path.insert(0, str(app_dir))
        print(f"✓ 已添加app目录到路径: {app_dir}")
    else:
        print(f"✗ app目录不存在: {app_dir}")
        return False
    
    try:
        from elevenlabs_tts_service import ElevenLabsTTSService
        print("✓ elevenlabs_tts_service模块导入成功")
        print("✓ ElevenLabsTTSService类可用")
        return True
        
    except ImportError as e:
        print(f"✗ elevenlabs_tts_service模块导入失败: {e}")
        
        # 检查文件是否存在
        service_file = app_dir / "elevenlabs_tts_service.py"
        if service_file.exists():
            print(f"✓ elevenlabs_tts_service.py文件存在: {service_file}")
            
            # 尝试分析导入错误
            if "cannot import name 'generate'" in str(e):
                print("✗ 检测到'generate'函数导入错误")
                print("  这是ElevenLabs库版本兼容性问题")
                print("  新版本的ElevenLabs库不再提供'generate'函数")
                return "version_incompatible"
        else:
            print(f"✗ elevenlabs_tts_service.py文件不存在: {service_file}")
        
        return False

def check_new_elevenlabs_api():
    """检查新版ElevenLabs API的使用方式"""
    print("\n=== 检查新版ElevenLabs API ===")
    
    try:
        from elevenlabs.client import ElevenLabs
        from elevenlabs import VoiceSettings
        print("✓ ElevenLabs客户端和VoiceSettings导入成功")
        
        # 测试客户端创建（不需要真实API密钥）
        try:
            client = ElevenLabs(api_key="test_key")
            print("✓ ElevenLabs客户端创建成功")
            
            # 检查text_to_speech方法
            if hasattr(client, 'text_to_speech'):
                print("✓ text_to_speech方法可用")
                if hasattr(client.text_to_speech, 'convert'):
                    print("✓ text_to_speech.convert方法可用")
                else:
                    print("✗ text_to_speech.convert方法不可用")
            else:
                print("✗ text_to_speech方法不可用")
                
        except Exception as e:
            print(f"✗ ElevenLabs客户端创建失败: {e}")
        
        return True
        
    except ImportError as e:
        print(f"✗ 新版ElevenLabs API导入失败: {e}")
        return False

def provide_solution():
    """提供解决方案"""
    print("\n=== 解决方案 ===")
    print("ElevenLabs TTS选项被置灰的原因:")
    print("1. ElevenLabs库版本兼容性问题")
    print("   - 当前版本(2.18.0)不再提供'generate'函数")
    print("   - elevenlabs_tts_service.py使用了旧版API")
    print()
    print("解决方案:")
    print("1. 更新elevenlabs_tts_service.py以使用新版API")
    print("2. 或者降级ElevenLabs库到支持'generate'函数的版本")
    print()
    print("推荐操作:")
    print("pip install elevenlabs==0.2.26  # 使用支持generate函数的版本")
    print("或者")
    print("更新代码以使用新版API (client.text_to_speech.convert)")

def main():
    """主函数"""
    print("ElevenLabs TTS 依赖诊断工具")
    print("=" * 50)
    
    # 检查ElevenLabs库
    elevenlabs_ok = check_elevenlabs_library()
    
    if elevenlabs_ok:
        # 检查服务模块
        service_result = check_elevenlabs_service()
        
        if service_result == "version_incompatible":
            print("\n🔍 检测到版本兼容性问题!")
            check_new_elevenlabs_api()
            provide_solution()
        elif service_result:
            print("\n✅ 所有检查通过，ElevenLabs TTS应该可以正常工作")
        else:
            print("\n❌ elevenlabs_tts_service模块有问题")
    else:
        print("\n❌ ElevenLabs库未正确安装")
        print("请运行: pip install elevenlabs>=2.18.0")

if __name__ == "__main__":
    main()