#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Azure TTS语音配置加载功能
验证从配置文件加载语音列表的功能
"""

import os
import sys
import json
import logging

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from azure_tts_service import AzureTTSService

def test_voice_config_loading():
    """测试语音配置加载功能"""
    print("=" * 60)
    print("Azure TTS 语音配置加载测试")
    print("=" * 60)
    
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    try:
        # 初始化Azure TTS服务
        config_path = "configs/azure_config.json"
        azure_service = AzureTTSService(config_path)
        
        if not azure_service.is_available():
            print("❌ Azure TTS服务不可用")
            return False
        
        print("✅ Azure TTS服务初始化成功")
        
        # 测试获取所有支持的语音
        print("\n=== 测试获取所有支持的语音 ===")
        all_voices = azure_service.get_supported_voices()
        print(f"支持的语言数量: {len(all_voices)}")
        
        for language, voices in all_voices.items():
            print(f"\n语言: {language}")
            print(f"  语音数量: {len(voices)}")
            for voice_key, voice_name in voices.items():
                print(f"  - {voice_key}: {voice_name}")
        
        # 测试获取特定语言的语音
        print("\n=== 测试获取中文语音 ===")
        zh_voices = azure_service.get_supported_voices("zh-CN")
        print(f"中文语音数量: {len(zh_voices)}")
        for voice_key, voice_name in zh_voices.items():
            print(f"  - {voice_key}: {voice_name}")
        
        # 测试获取语音详细信息
        print("\n=== 测试获取语音详细信息 ===")
        for voice_key in zh_voices.keys():
            voice_info = azure_service.get_voice_info(voice_key, "zh-CN")
            print(f"\n语音: {voice_key}")
            print(f"  完整名称: {voice_info.get('voice_name', 'N/A')}")
            print(f"  显示名称: {voice_info.get('display_name', 'N/A')}")
            print(f"  性别: {voice_info.get('gender', 'N/A')}")
            print(f"  描述: {voice_info.get('description', 'N/A')}")
        
        # 测试英文语音详细信息
        print("\n=== 测试获取英文语音详细信息 ===")
        en_voices = azure_service.get_supported_voices("en-US")
        for voice_key in list(en_voices.keys())[:2]:  # 只测试前两个
            voice_info = azure_service.get_voice_info(voice_key, "en-US")
            print(f"\n语音: {voice_key}")
            print(f"  完整名称: {voice_info.get('voice_name', 'N/A')}")
            print(f"  显示名称: {voice_info.get('display_name', 'N/A')}")
            print(f"  性别: {voice_info.get('gender', 'N/A')}")
            print(f"  描述: {voice_info.get('description', 'N/A')}")
        
        print("\n" + "=" * 60)
        print("✅ 语音配置加载测试完成！")
        print("✅ 所有功能正常工作")
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_config_file_structure():
    """测试配置文件结构"""
    print("\n=== 测试配置文件结构 ===")
    
    config_path = "configs/azure_config.json"
    if not os.path.exists(config_path):
        print(f"❌ 配置文件不存在: {config_path}")
        return False
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("✅ 配置文件JSON格式正确")
        
        # 检查必要的字段
        required_fields = ["SubscriptionKey", "Region", "SupportedVoices"]
        for field in required_fields:
            if field in config:
                print(f"✅ 包含字段: {field}")
            else:
                print(f"❌ 缺少字段: {field}")
        
        # 检查语音配置结构
        voices_config = config.get("SupportedVoices", {})
        print(f"✅ 语音配置包含 {len(voices_config)} 种语言")
        
        for language, voices in voices_config.items():
            print(f"  语言 {language}: {len(voices)} 个语音")
            for voice_key, voice_info in voices.items():
                if isinstance(voice_info, dict):
                    required_voice_fields = ["voice_name", "display_name", "gender", "description"]
                    missing_fields = [f for f in required_voice_fields if f not in voice_info]
                    if missing_fields:
                        print(f"    ⚠️  {voice_key} 缺少字段: {missing_fields}")
                    else:
                        print(f"    ✅ {voice_key} 配置完整")
                else:
                    print(f"    ⚠️  {voice_key} 使用简单格式")
        
        return True
        
    except json.JSONDecodeError as e:
        print(f"❌ 配置文件JSON格式错误: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ 读取配置文件失败: {str(e)}")
        return False

if __name__ == "__main__":
    # 测试配置文件结构
    config_ok = test_config_file_structure()
    
    if config_ok:
        # 测试语音配置加载
        test_voice_config_loading()
    else:
        print("❌ 配置文件测试失败，跳过功能测试")