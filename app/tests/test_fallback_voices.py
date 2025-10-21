#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Azure TTS默认语音回退功能
验证在没有配置文件或配置文件不完整时的回退机制
"""

import os
import sys
import json
import logging
import shutil

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from azure_tts_service import AzureTTSService

def test_fallback_voices():
    """测试默认语音回退功能"""
    print("=" * 60)
    print("Azure TTS 默认语音回退测试")
    print("=" * 60)
    
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    config_path = "configs/azure_config.json"
    backup_path = "configs/azure_config_backup.json"
    
    try:
        # 备份原配置文件
        if os.path.exists(config_path):
            shutil.copy2(config_path, backup_path)
            print(f"✅ 已备份配置文件到: {backup_path}")
        
        # 测试1: 创建没有SupportedVoices字段的配置文件
        print("\n=== 测试1: 配置文件缺少SupportedVoices字段 ===")
        minimal_config = {
            "SubscriptionKey": "693a70ae1bbb42809e1fe789b7f50959",
            "Region": "southeastasia",
            "Endpoint": "https://southeastasia.api.cognitive.microsoft.com/"
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(minimal_config, f, indent=2, ensure_ascii=False)
        
        azure_service = AzureTTSService(config_path)
        if azure_service.is_available():
            voices = azure_service.get_supported_voices()
            print(f"✅ 回退到默认语音，支持 {len(voices)} 种语言")
            for lang, voice_list in voices.items():
                print(f"  {lang}: {list(voice_list.keys())}")
        else:
            print("❌ 服务不可用")
        
        # 测试2: 完全删除配置文件
        print("\n=== 测试2: 完全删除配置文件 ===")
        if os.path.exists(config_path):
            os.remove(config_path)
        
        # 设置环境变量
        os.environ["AZURE_SPEECH_KEY"] = "693a70ae1bbb42809e1fe789b7f50959"
        os.environ["AZURE_SPEECH_REGION"] = "southeastasia"
        
        azure_service2 = AzureTTSService()
        if azure_service2.is_available():
            voices = azure_service2.get_supported_voices()
            print(f"✅ 从环境变量加载，回退到默认语音，支持 {len(voices)} 种语言")
            for lang, voice_list in voices.items():
                print(f"  {lang}: {list(voice_list.keys())}")
        else:
            print("❌ 服务不可用")
        
        print("\n" + "=" * 60)
        print("✅ 默认语音回退测试完成！")
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 恢复原配置文件
        if os.path.exists(backup_path):
            shutil.move(backup_path, config_path)
            print(f"✅ 已恢复原配置文件")
        
        # 清理环境变量
        if "AZURE_SPEECH_KEY" in os.environ:
            del os.environ["AZURE_SPEECH_KEY"]
        if "AZURE_SPEECH_REGION" in os.environ:
            del os.environ["AZURE_SPEECH_REGION"]

if __name__ == "__main__":
    test_fallback_voices()