#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示如何使用不同口音的英语语音
"""

import json
import os
from azure_tts_service import AzureTTSService


def demo_english_accents():
    """演示不同口音的英语语音使用方法"""
    
    print("=== 英语口音语音使用演示 ===\n")
    
    try:
        # 读取配置文件
        config_file = "configs/azure_config.json"
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        supported_voices = config['SupportedVoices']
        
        print("📋 可用的英语口音和语音：\n")
        
        # 展示所有英语语音选项
        english_regions = {
            'en-US': '🇺🇸 美式英语',
            'en-GB': '🇬🇧 英式英语', 
            'en-AU': '🇦🇺 澳式英语',
            'en-CA': '🇨🇦 加拿大英语',
            'en-IN': '🇮🇳 印度英语',
            'en-IE': '🇮🇪 爱尔兰英语',
            'en-ZA': '🇿🇦 南非英语'
        }
        
        for region, region_name in english_regions.items():
            if region in supported_voices:
                voices = supported_voices[region]
                print(f"{region_name} ({region}):")
                
                for voice_key, voice_info in voices.items():
                    gender_icon = "👩" if voice_info['gender'] == '女声' else "👨"
                    print(f"  {gender_icon} {voice_info['display_name']} ({voice_key})")
                    print(f"     语音名称: {voice_info['voice_name']}")
                    print(f"     描述: {voice_info['description']}")
                print()
        
        print("💡 使用示例代码：\n")
        
        # 生成使用示例代码
        example_code = '''
# 导入Azure TTS服务
from azure_tts_service import AzureTTSService

# 创建TTS服务实例
tts = AzureTTSService()

# 示例1: 使用美式英语
tts.set_voice("en-US-AriaNeural", "en-US")
tts.synthesize_to_file("Hello from America!", "american_voice.wav")

# 示例2: 使用英式英语
tts.set_voice("en-GB-SoniaNeural", "en-GB") 
tts.synthesize_to_file("Good day from Britain!", "british_voice.wav")

# 示例3: 使用澳式英语
tts.set_voice("en-AU-NatashaNeural", "en-AU")
tts.synthesize_to_file("G'day from Australia!", "australian_voice.wav")

# 示例4: 使用加拿大英语
tts.set_voice("en-CA-ClaraNeural", "en-CA")
tts.synthesize_to_file("Hello from Canada, eh!", "canadian_voice.wav")

# 示例5: 使用印度英语
tts.set_voice("en-IN-NeerjaNeural", "en-IN")
tts.synthesize_to_file("Namaste from India!", "indian_voice.wav")

# 示例6: 使用爱尔兰英语
tts.set_voice("en-IE-EmilyNeural", "en-IE")
tts.synthesize_to_file("Top of the morning from Ireland!", "irish_voice.wav")

# 示例7: 使用南非英语
tts.set_voice("en-ZA-LeahNeural", "en-ZA")
tts.synthesize_to_file("Howzit from South Africa!", "south_african_voice.wav")
'''
        
        print(example_code)
        
        print("🎯 应用场景建议：\n")
        
        scenarios = [
            ("🏢 商务场景", "推荐使用美式英语 (en-US) 或英式英语 (en-GB)"),
            ("📚 教育培训", "推荐使用美式英语 (en-US) 清晰标准"),
            ("🎮 游戏娱乐", "可以使用澳式英语 (en-AU) 增加趣味性"),
            ("🌍 国际化应用", "根据目标用户地区选择对应口音"),
            ("📖 有声读物", "英式英语 (en-GB) 适合文学作品"),
            ("🎵 音乐应用", "爱尔兰英语 (en-IE) 具有音乐性"),
            ("🎭 角色扮演", "不同口音可以表现不同角色背景")
        ]
        
        for scenario, recommendation in scenarios:
            print(f"{scenario}: {recommendation}")
        
        print(f"\n🔧 高级配置选项：\n")
        
        advanced_tips = [
            "• 可以通过 get_supported_voices(language) 获取特定语言的所有语音",
            "• 使用 get_voice_info(voice_name) 获取语音的详细信息",
            "• 支持SSML标记来控制语音的语调、语速等参数",
            "• 可以为不同的应用场景配置不同的默认语音",
            "• 建议为用户提供语音预览功能，让用户选择喜欢的口音"
        ]
        
        for tip in advanced_tips:
            print(tip)
        
        print(f"\n✨ 新增功能总结：")
        print(f"• 支持 7 种不同的英语口音")
        print(f"• 总共 18 个英语语音选项")
        print(f"• 每种口音都有男声和女声选择")
        print(f"• 配置文件结构清晰，易于维护")
        print(f"• 支持智能回退机制，确保系统稳定性")
        
    except Exception as e:
        print(f"❌ 演示过程中出错: {e}")


if __name__ == "__main__":
    demo_english_accents()