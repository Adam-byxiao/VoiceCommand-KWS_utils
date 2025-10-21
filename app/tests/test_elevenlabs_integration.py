#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ElevenLabs TTS集成测试脚本
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from long_text_tts_player import TTSEngine

def test_piper_engine():
    """测试Piper引擎"""
    print("=== 测试Piper TTS引擎 ===")
    try:
        engine = TTSEngine("standard", "piper")
        engine.initialize()
        print(f"✓ Piper引擎初始化成功")
        print(f"  - 采样率: {engine.sample_rate}")
        print(f"  - 说话人范围: {engine.get_speaker_range()}")
        
        # 测试合成
        test_text = "这是一个测试文本。"
        output_path = engine.synthesize(test_text, speaker_id=0)
        if output_path and os.path.exists(output_path):
            print(f"✓ 语音合成成功: {output_path}")
            # 清理测试文件
            try:
                os.remove(output_path)
                print("✓ 测试文件已清理")
            except:
                pass
        else:
            print("✗ 语音合成失败")
            
    except Exception as e:
        print(f"✗ Piper引擎测试失败: {str(e)}")

def test_elevenlabs_engine():
    """测试ElevenLabs引擎"""
    print("\n=== 测试ElevenLabs TTS引擎 ===")
    try:
        engine = TTSEngine("standard", "elevenlabs")
        
        # 设置真实API密钥
        engine.elevenlabs_settings['api_key'] = 'e1716cde360fcae114c23c8c7dc4d4b22e5126861cd7e0989f73f28042e6bd6a'
        
        # 尝试初始化
        success = engine.initialize()
        
        if success:
            print(f"✓ ElevenLabs引擎初始化成功")
            print(f"  - 采样率: {engine.sample_rate}")
            print(f"  - 说话人范围: {engine.get_speaker_range()}")
            
            # 测试合成
            test_text = "This is a test text for ElevenLabs TTS."
            output_path = engine.synthesize(test_text, speaker_id=0)
            if output_path and os.path.exists(output_path):
                print(f"✓ 语音合成成功: {output_path}")
                # 清理测试文件
                try:
                    os.remove(output_path)
                    print("✓ 测试文件已清理")
                except:
                    pass
            else:
                print("✗ 语音合成失败")
        else:
            print("✗ ElevenLabs引擎初始化失败")
            
    except Exception as e:
        print(f"✗ ElevenLabs引擎测试失败: {str(e)}")
        print("  注意: 这可能是因为ElevenLabs服务不可用或API密钥未配置")

def main():
    """主函数"""
    print("开始测试TTS引擎集成...")
    
    # 测试Piper引擎
    test_piper_engine()
    
    # 测试ElevenLabs引擎
    test_elevenlabs_engine()
    
    print("\n测试完成！")

if __name__ == "__main__":
    main()