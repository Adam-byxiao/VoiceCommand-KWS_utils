#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取Azure TTS中文语音信息的简化脚本
"""

import json
import azure.cognitiveservices.speech as speechsdk
from azure_tts_service import AzureTTSService


def get_chinese_voices_detailed():
    """获取中文语音的详细信息"""
    
    print("=== 获取Azure TTS中文语音信息 ===\n")
    
    try:
        # 使用现有的Azure TTS服务
        tts_service = AzureTTSService()
        
        if not tts_service.is_available():
            print("Azure TTS服务不可用，请检查配置")
            return
        
        # 创建语音合成器来获取语音列表
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=tts_service.speech_config)
        result = synthesizer.get_voices_async().get()
        
        if result.reason == speechsdk.ResultReason.VoicesListRetrieved:
            # 过滤中文语音
            chinese_voices = []
            for voice in result.voices:
                if voice.locale.startswith('zh-'):
                    chinese_voices.append(voice)
            
            print(f"找到 {len(chinese_voices)} 个中文语音\n")
            
            # 按地区分组
            regions = {
                'zh-CN': '中国大陆',
                'zh-TW': '中国台湾',
                'zh-HK': '中国香港',
                'zh-CN-guangxi': '广西方言',
                'zh-CN-henan': '河南方言',
                'zh-CN-liaoning': '辽宁方言',
                'zh-CN-shaanxi': '陕西方言',
                'zh-CN-shandong': '山东方言',
                'zh-CN-sichuan': '四川方言'
            }
            
            for region_code, region_name in regions.items():
                region_voices = [v for v in chinese_voices if v.locale == region_code]
                if region_voices:
                    print(f"=== {region_name} ({region_code}) - {len(region_voices)} 个语音 ===")
                    
                    for voice in region_voices:
                        print(f"语音名称: {voice.display_name}")
                        print(f"短名称: {voice.short_name}")
                        print(f"性别: {voice.gender.name}")
                        print(f"语音类型: {voice.voice_type.name}")
                        print(f"采样率: {voice.sample_rate_hertz} Hz")
                        
                        # 显示支持的风格
                        if voice.style_list:
                            styles = list(voice.style_list)
                            print(f"支持的风格: {', '.join(styles)}")
                        
                        # 显示支持的角色
                        if voice.role_play_list:
                            roles = list(voice.role_play_list)
                            print(f"支持的角色: {', '.join(roles)}")
                        
                        print("-" * 50)
                    print()
            
            # 保存详细信息到文件
            chinese_voices_data = []
            for voice in chinese_voices:
                voice_data = {
                    "display_name": voice.display_name,
                    "short_name": voice.short_name,
                    "locale": voice.locale,
                    "gender": voice.gender.name,
                    "voice_type": voice.voice_type.name,
                    "sample_rate_hertz": voice.sample_rate_hertz,
                    "styles": list(voice.style_list) if voice.style_list else [],
                    "roles": list(voice.role_play_list) if voice.role_play_list else []
                }
                chinese_voices_data.append(voice_data)
            
            with open("configs/chinese_voices_detailed.json", "w", encoding="utf-8") as f:
                json.dump(chinese_voices_data, f, ensure_ascii=False, indent=2)
            
            print(f"详细信息已保存到: configs/chinese_voices_detailed.json")
            
            # 显示一些推荐的语音
            print("\n=== 推荐的中文语音 ===")
            recommended = [
                ("zh-CN-XiaoxiaoNeural", "晓晓 - 温暖亲切的女声"),
                ("zh-CN-YunxiNeural", "云希 - 活泼开朗的男声"),
                ("zh-CN-XiaoyiNeural", "晓伊 - 甜美可爱的女声"),
                ("zh-CN-YunjianNeural", "云健 - 稳重成熟的男声"),
                ("zh-CN-XiaochenNeural", "晓辰 - 知性优雅的女声"),
                ("zh-CN-YunyangNeural", "云扬 - 阳光活力的男声")
            ]
            
            for short_name, description in recommended:
                # 查找对应的语音
                for voice in chinese_voices:
                    if voice.short_name == short_name:
                        print(f"{description}")
                        print(f"  短名称: {voice.short_name}")
                        if voice.style_list:
                            print(f"  支持风格: {', '.join(list(voice.style_list))}")
                        break
            
        else:
            print(f"获取语音列表失败: {result.reason}")
            
    except Exception as e:
        print(f"获取语音信息时出错: {e}")


if __name__ == "__main__":
    get_chinese_voices_detailed()