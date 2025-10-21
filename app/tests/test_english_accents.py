#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试不同口音的英语语音
"""

import os
from azure_tts_service import AzureTTSService


def test_english_accents():
    """测试不同口音的英语语音"""
    
    print("=== 测试不同口音的英语语音 ===\n")
    
    try:
        # 创建Azure TTS服务实例
        tts_service = AzureTTSService()
        
        if not tts_service.is_available():
            print("❌ Azure TTS服务不可用，请检查配置")
            return
        
        print("✅ Azure TTS服务初始化成功\n")
        
        # 测试文本（针对不同口音）
        test_texts = {
            'en-US': "Hello! I'm from the United States. This is American English with a clear, professional tone.",
            'en-GB': "Good day! I'm speaking with a British accent. Notice the crisp pronunciation and elegant tone.",
            'en-AU': "G'day mate! This is Australian English with its distinctive accent and friendly tone.",
            'en-CA': "Hello there! I'm speaking Canadian English, which is quite similar to American but with subtle differences.",
            'en-IN': "Namaste! This is Indian English, which has its own unique rhythm and pronunciation patterns.",
            'en-IE': "Top of the morning! This is Irish English with its charming and melodic accent.",
            'en-ZA': "Howzit! This is South African English with its distinctive pronunciation and rhythm."
        }
        
        # 获取支持的英语语音
        english_regions = ['en-US', 'en-GB', 'en-AU', 'en-CA', 'en-IN', 'en-IE', 'en-ZA']
        
        print("=== 可用的英语口音语音 ===")
        for region in english_regions:
            voices = tts_service.get_supported_voices(region)
            if voices:
                region_names = {
                    'en-US': '美式英语',
                    'en-GB': '英式英语', 
                    'en-AU': '澳式英语',
                    'en-CA': '加拿大英语',
                    'en-IN': '印度英语',
                    'en-IE': '爱尔兰英语',
                    'en-ZA': '南非英语'
                }
                print(f"\n{region_names.get(region, region)} ({region}):")
                for voice_key, voice_info in voices.items():
                    print(f"  - {voice_info['display_name']}: {voice_info['description']}")
        
        print(f"\n=== 语音合成测试 ===")
        
        # 确保输出目录存在
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 测试每种口音的代表性语音
        test_voices = [
            ('en-US', 'AriaNeural', '美式英语'),
            ('en-GB', 'SoniaNeural', '英式英语'),
            ('en-AU', 'NatashaNeural', '澳式英语'),
            ('en-CA', 'ClaraNeural', '加拿大英语'),
            ('en-IN', 'NeerjaNeural', '印度英语'),
            ('en-IE', 'EmilyNeural', '爱尔兰英语'),
            ('en-ZA', 'LeahNeural', '南非英语')
        ]
        
        successful_tests = 0
        total_tests = len(test_voices)
        
        for region, voice_key, accent_name in test_voices:
            try:
                # 设置语音
                voices = tts_service.get_supported_voices(region)
                if voice_key in voices:
                    voice_info = voices[voice_key]
                    voice_name = voice_info['voice_name']
                    
                    # 设置语音
                    tts_service.set_voice(voice_name, region)
                    
                    # 获取测试文本
                    text = test_texts.get(region, "Hello, this is a test of the text-to-speech system.")
                    
                    # 生成音频文件
                    output_file = f"{output_dir}/test_{region}_{voice_key}.wav"
                    
                    print(f"\n--- 测试 {accent_name} ({voice_info['display_name']}) ---")
                    print(f"语音: {voice_name}")
                    print(f"文本: {text}")
                    
                    if tts_service.synthesize_to_file(text, output_file):
                        file_size = os.path.getsize(output_file)
                        print(f"✅ 合成成功: {output_file} ({file_size} 字节)")
                        successful_tests += 1
                    else:
                        print(f"❌ 合成失败: {output_file}")
                else:
                    print(f"❌ 语音 {voice_key} 在 {region} 中不可用")
                    
            except Exception as e:
                print(f"❌ 测试 {accent_name} 时出错: {e}")
        
        print(f"\n=== 测试结果 ===")
        print(f"成功: {successful_tests}/{total_tests}")
        print(f"成功率: {successful_tests/total_tests*100:.1f}%")
        
        if successful_tests > 0:
            print(f"\n✅ 生成的音频文件位于 '{output_dir}' 目录中")
            print("您可以播放这些文件来体验不同口音的英语语音效果！")
        
        # 显示语音选择建议
        print(f"\n=== 语音选择建议 ===")
        suggestions = [
            ("美式英语", "适合商务、教育、通用场景"),
            ("英式英语", "适合正式场合、文学朗读"),
            ("澳式英语", "适合轻松、友好的场景"),
            ("加拿大英语", "适合北美地区用户"),
            ("印度英语", "适合南亚地区用户"),
            ("爱尔兰英语", "适合文艺、温馨的场景"),
            ("南非英语", "适合多元文化场景")
        ]
        
        for accent, usage in suggestions:
            print(f"• {accent}: {usage}")
            
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")


if __name__ == "__main__":
    test_english_accents()