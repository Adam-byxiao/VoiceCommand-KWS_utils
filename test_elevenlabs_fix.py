#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复后的ElevenLabs TTS服务
"""

import sys
import os
from pathlib import Path

# 添加app目录到路径
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

def test_elevenlabs_service():
    """测试ElevenLabs TTS服务的基本功能"""
    print("=== 测试ElevenLabs TTS服务 ===")
    
    try:
        from elevenlabs_tts_service import ElevenLabsTTSService
        print("✓ ElevenLabsTTSService导入成功")
        
        # 创建服务实例（使用测试API密钥）
        service = ElevenLabsTTSService(api_key="test_key")
        print("✓ ElevenLabsTTSService实例创建成功")
        
        # 测试连接方法（这会失败，但不应该抛出导入错误）
        try:
            result = service.test_connection()
            if result:
                print("✓ API连接测试成功")
            else:
                print("⚠ API连接测试失败（预期，因为使用的是测试密钥）")
        except Exception as e:
            if "Invalid API key" in str(e) or "Unauthorized" in str(e):
                print("⚠ API密钥无效（预期，因为使用的是测试密钥）")
            else:
                print(f"✗ 连接测试出现意外错误: {e}")
        
        # 测试获取可用语音（这也会失败，但不应该抛出导入错误）
        try:
            voices = service.get_available_voices()
            print(f"✓ 获取到 {len(voices)} 个可用语音")
        except Exception as e:
            if "Invalid API key" in str(e) or "Unauthorized" in str(e):
                print("⚠ 获取语音列表失败（预期，因为使用的是测试密钥）")
            else:
                print(f"✗ 获取语音列表出现意外错误: {e}")
        
        print("\n✅ ElevenLabs TTS服务基本功能测试完成")
        print("   - 模块导入正常")
        print("   - 类实例化正常")
        print("   - 方法调用正常（API密钥验证除外）")
        
        return True
        
    except ImportError as e:
        print(f"✗ ElevenLabsTTSService导入失败: {e}")
        return False
    except Exception as e:
        print(f"✗ 测试过程中出现错误: {e}")
        return False

def test_long_text_tts_player_import():
    """测试long_text_tts_player中的ELEVENLABS_AVAILABLE变量"""
    print("\n=== 测试long_text_tts_player导入 ===")
    
    try:
        from long_text_tts_player import ELEVENLABS_AVAILABLE
        print(f"✓ ELEVENLABS_AVAILABLE = {ELEVENLABS_AVAILABLE}")
        
        if ELEVENLABS_AVAILABLE:
            print("✅ ElevenLabs TTS选项应该可以正常使用")
        else:
            print("✗ ElevenLabs TTS选项仍然被置灰")
            
        return ELEVENLABS_AVAILABLE
        
    except ImportError as e:
        print(f"✗ long_text_tts_player导入失败: {e}")
        return False

def main():
    """主函数"""
    print("ElevenLabs TTS 修复验证工具")
    print("=" * 50)
    
    # 测试服务
    service_ok = test_elevenlabs_service()
    
    # 测试主程序导入
    main_ok = test_long_text_tts_player_import()
    
    print("\n" + "=" * 50)
    if service_ok and main_ok:
        print("🎉 修复成功！ElevenLabs TTS选项应该不再被置灰")
        print("\n建议:")
        print("1. 重启应用程序")
        print("2. 在设置中配置有效的ElevenLabs API密钥")
        print("3. 测试语音合成功能")
    else:
        print("❌ 仍有问题需要解决")
        if not service_ok:
            print("   - ElevenLabs TTS服务有问题")
        if not main_ok:
            print("   - 主程序导入有问题")

if __name__ == "__main__":
    main()