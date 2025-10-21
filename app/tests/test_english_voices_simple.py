#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试不同口音的英语语音配置
"""

import json
import os


def test_english_voices_config():
    """测试英语语音配置"""
    
    print("=== 测试英语语音配置 ===\n")
    
    try:
        # 读取配置文件
        config_file = "configs/azure_config.json"
        if not os.path.exists(config_file):
            print(f"❌ 配置文件 {config_file} 不存在")
            return
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("✅ 配置文件加载成功\n")
        
        # 检查SupportedVoices配置
        if 'SupportedVoices' not in config:
            print("❌ 配置文件中没有 SupportedVoices 字段")
            return
        
        supported_voices = config['SupportedVoices']
        
        # 统计英语语音
        english_regions = []
        total_english_voices = 0
        
        print("=== 英语语音配置统计 ===")
        
        for region, voices in supported_voices.items():
            if region.startswith('en-'):
                english_regions.append(region)
                voice_count = len(voices)
                total_english_voices += voice_count
                
                region_names = {
                    'en-US': '美式英语',
                    'en-GB': '英式英语', 
                    'en-AU': '澳式英语',
                    'en-CA': '加拿大英语',
                    'en-IN': '印度英语',
                    'en-IE': '爱尔兰英语',
                    'en-ZA': '南非英语'
                }
                
                region_name = region_names.get(region, region)
                print(f"\n{region_name} ({region}): {voice_count} 个语音")
                
                # 显示前3个语音作为示例
                voice_items = list(voices.items())
                for i, (voice_key, voice_info) in enumerate(voice_items[:3]):
                    gender = voice_info.get('gender', 'Unknown')
                    display_name = voice_info.get('display_name', voice_key)
                    description = voice_info.get('description', '')
                    print(f"  {i+1}. {display_name} ({gender})")
                    if description:
                        print(f"     {description}")
                
                if len(voice_items) > 3:
                    print(f"  ... 还有 {len(voice_items) - 3} 个语音")
        
        print(f"\n=== 总结 ===")
        print(f"英语地区数量: {len(english_regions)}")
        print(f"英语语音总数: {total_english_voices}")
        print(f"支持的英语地区: {', '.join(english_regions)}")
        
        # 验证配置结构
        print(f"\n=== 配置验证 ===")
        validation_passed = True
        
        for region in english_regions:
            voices = supported_voices[region]
            for voice_key, voice_info in voices.items():
                required_fields = ['voice_name', 'display_name', 'gender']
                missing_fields = [field for field in required_fields if field not in voice_info]
                
                if missing_fields:
                    print(f"❌ {region}.{voice_key} 缺少字段: {missing_fields}")
                    validation_passed = False
        
        if validation_passed:
            print("✅ 所有英语语音配置验证通过")
        else:
            print("❌ 部分语音配置存在问题")
        
        # 推荐的语音组合
        print(f"\n=== 推荐的语音组合 ===")
        recommendations = [
            ("en-US", "AriaNeural", "美式英语 - 清晰专业"),
            ("en-GB", "SoniaNeural", "英式英语 - 优雅正式"),
            ("en-AU", "NatashaNeural", "澳式英语 - 友好自然"),
            ("en-CA", "ClaraNeural", "加拿大英语 - 温和亲切"),
            ("en-IN", "NeerjaNeural", "印度英语 - 独特韵律"),
            ("en-IE", "EmilyNeural", "爱尔兰英语 - 温馨动听"),
            ("en-ZA", "LeahNeural", "南非英语 - 多元特色")
        ]
        
        for region, voice_key, description in recommendations:
            if region in supported_voices and voice_key in supported_voices[region]:
                voice_info = supported_voices[region][voice_key]
                print(f"✅ {description}")
                print(f"   语音: {voice_info['display_name']} ({voice_info['voice_name']})")
            else:
                print(f"❌ {description} - 语音不可用")
        
        print(f"\n=== 使用建议 ===")
        usage_tips = [
            "• 美式英语适合商务和教育场景",
            "• 英式英语适合正式和文学场景", 
            "• 澳式英语适合轻松友好的场景",
            "• 加拿大英语适合北美地区用户",
            "• 印度英语适合南亚地区用户",
            "• 爱尔兰英语适合文艺温馨的场景",
            "• 南非英语适合多元文化场景"
        ]
        
        for tip in usage_tips:
            print(tip)
            
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")


if __name__ == "__main__":
    test_english_voices_config()