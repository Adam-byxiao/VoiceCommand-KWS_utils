#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从Azure官方语音列表中提取不同口音的英语语音
"""

import json
import re
from collections import defaultdict


def extract_english_voices():
    """从Azure语音列表中提取英语语音并按口音分类"""
    
    print("=== 提取不同口音的英语语音 ===\n")
    
    try:
        # 读取Azure官方语音列表
        with open("configs/azure_voices_api.json", "r", encoding="utf-8") as f:
            all_voices = json.load(f)
        
        # 英语语音分类
        english_voices = defaultdict(list)
        
        # 定义英语地区和对应的口音描述
        english_regions = {
            'en-US': '美式英语',
            'en-GB': '英式英语',
            'en-AU': '澳式英语',
            'en-CA': '加拿大英语',
            'en-IN': '印度英语',
            'en-IE': '爱尔兰英语',
            'en-NZ': '新西兰英语',
            'en-ZA': '南非英语',
            'en-SG': '新加坡英语',
            'en-HK': '香港英语',
            'en-PH': '菲律宾英语',
            'en-KE': '肯尼亚英语',
            'en-NG': '尼日利亚英语',
            'en-TZ': '坦桑尼亚英语'
        }
        
        # 筛选英语语音
        for voice in all_voices:
            locale = voice.get('Locale', '')
            if locale.startswith('en-'):
                english_voices[locale].append(voice)
        
        print(f"找到 {len(english_voices)} 种英语口音:")
        for locale in sorted(english_voices.keys()):
            region_name = english_regions.get(locale, locale)
            count = len(english_voices[locale])
            print(f"  {locale} ({region_name}): {count} 个语音")
        
        print(f"\n总计英语语音数量: {sum(len(voices) for voices in english_voices.values())}")
        
        # 生成配置格式的英语语音
        config_voices = {}
        
        for locale, voices in english_voices.items():
            if locale not in config_voices:
                config_voices[locale] = {}
            
            region_name = english_regions.get(locale, locale)
            print(f"\n=== {region_name} ({locale}) ===")
            
            for voice in voices:
                display_name = voice.get('DisplayName', '')
                short_name = voice.get('ShortName', '')
                gender = voice.get('Gender', '')
                voice_type = voice.get('VoiceType', '')
                
                # 生成配置键名（去掉地区前缀）
                config_key = short_name.replace(f"{locale}-", "") if short_name.startswith(f"{locale}-") else display_name
                
                # 性别翻译
                gender_zh = "女声" if gender == "Female" else "男声" if gender == "Male" else gender
                
                # 生成描述
                description = f"{region_name}{gender_zh}"
                if voice_type == "Neural":
                    description += " (神经语音)"
                
                # 检查是否有特殊标签
                voice_tag = voice.get('VoiceTag', {})
                if voice_tag:
                    personalities = voice_tag.get('VoicePersonalities', [])
                    scenarios = voice_tag.get('TailoredScenarios', [])
                    if personalities:
                        description += f" - {', '.join(personalities[:2])}"
                
                config_voices[locale][config_key] = {
                    "voice_name": short_name,
                    "display_name": display_name,
                    "gender": gender_zh,
                    "description": description,
                    "locale": locale,
                    "voice_type": voice_type
                }
                
                print(f"  {display_name} ({config_key}): {short_name} - {description}")
        
        # 保存提取的英语语音配置
        with open("configs/english_voices_config.json", "w", encoding="utf-8") as f:
            json.dump(config_voices, f, ensure_ascii=False, indent=2)
        
        print(f"\n英语语音配置已保存到: configs/english_voices_config.json")
        
        # 生成推荐的语音列表
        recommended_voices = {
            'en-US': ['AriaNeural', 'DavisNeural', 'JennyNeural', 'GuyNeural'],  # 美式
            'en-GB': ['SoniaNeural', 'RyanNeural', 'LibbyNeural'],  # 英式
            'en-AU': ['NatashaNeural', 'WilliamNeural'],  # 澳式
            'en-CA': ['ClaraNeural', 'LiamNeural'],  # 加拿大
            'en-IN': ['NeerjaNeural', 'PrabhatNeural'],  # 印度
            'en-IE': ['EmilyNeural', 'ConnorNeural'],  # 爱尔兰
        }
        
        print(f"\n=== 推荐的不同口音英语语音 ===")
        for locale, voice_keys in recommended_voices.items():
            if locale in config_voices:
                region_name = english_regions.get(locale, locale)
                print(f"\n{region_name} ({locale}):")
                for voice_key in voice_keys:
                    if voice_key in config_voices[locale]:
                        voice_info = config_voices[locale][voice_key]
                        print(f"  - {voice_info['display_name']}: {voice_info['description']}")
        
        return config_voices
        
    except FileNotFoundError:
        print("错误: 找不到 configs/azure_voices_api.json 文件")
        print("请先运行 azure_voice_discovery.py 来获取语音列表")
        return None
    except Exception as e:
        print(f"提取英语语音时出错: {e}")
        return None


if __name__ == "__main__":
    extract_english_voices()