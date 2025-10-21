#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Azure TTS 语音发现脚本
演示如何从Azure官方获取不同声音的信息

支持的方法：
1. 使用Azure Speech SDK获取语音列表
2. 使用REST API获取语音信息
3. 获取语音的详细属性
"""

import os
import json
import requests
import logging
from typing import List, Dict, Any, Optional
import azure.cognitiveservices.speech as speechsdk

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AzureVoiceDiscovery:
    """Azure语音发现类"""
    
    def __init__(self, config_path: str = "configs/azure_config.json"):
        """
        初始化语音发现服务
        
        Args:
            config_path: Azure配置文件路径
        """
        self.config_path = config_path
        self.subscription_key = None
        self.region = None
        self.endpoint = None
        self._load_config()
    
    def _load_config(self):
        """加载Azure配置"""
        try:
            # 尝试从配置文件加载
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.subscription_key = config.get('SubscriptionKey')
                    self.region = config.get('Region')
                    self.endpoint = config.get('Endpoint')
            
            # 如果配置文件中没有，尝试从环境变量加载
            if not self.subscription_key:
                self.subscription_key = os.getenv('AZURE_SPEECH_KEY')
            if not self.region:
                self.region = os.getenv('AZURE_SPEECH_REGION')
            
            if not self.subscription_key or not self.region:
                raise ValueError("Azure Speech配置不完整，请检查配置文件或环境变量")
                
            logger.info(f"Azure配置加载成功 - 区域: {self.region}")
            
        except Exception as e:
            logger.error(f"加载Azure配置失败: {e}")
            raise
    
    def get_voices_via_sdk(self) -> List[Dict[str, Any]]:
        """
        方法1: 使用Azure Speech SDK获取语音列表
        
        Returns:
            List[Dict]: 语音信息列表
        """
        try:
            logger.info("使用Azure Speech SDK获取语音列表...")
            
            # 创建语音配置
            speech_config = speechsdk.SpeechConfig(
                subscription=self.subscription_key, 
                region=self.region
            )
            
            # 创建语音合成器
            synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
            
            # 获取语音列表
            result = synthesizer.get_voices_async().get()
            
            if result.reason == speechsdk.ResultReason.VoicesListRetrieved:
                voices = []
                for voice in result.voices:
                    voice_info = {
                        "name": voice.name,
                        "display_name": voice.display_name,
                        "local_name": voice.local_name,
                        "short_name": voice.short_name,
                        "gender": voice.gender.name if voice.gender else "Unknown",
                        "locale": voice.locale,
                        "sample_rate_hertz": voice.sample_rate_hertz,
                        "voice_type": voice.voice_type.name if voice.voice_type else "Unknown",
                        "style_list": list(voice.style_list) if voice.style_list else [],
                        "role_play_list": list(voice.role_play_list) if voice.role_play_list else []
                    }
                    voices.append(voice_info)
                
                logger.info(f"通过SDK获取到 {len(voices)} 个语音")
                return voices
            else:
                logger.error(f"获取语音列表失败: {result.reason}")
                return []
                
        except Exception as e:
            logger.error(f"SDK获取语音列表时出错: {e}")
            return []
    
    def get_voices_via_rest_api(self) -> List[Dict[str, Any]]:
        """
        方法2: 使用REST API获取语音列表
        
        Returns:
            List[Dict]: 语音信息列表
        """
        try:
            logger.info("使用REST API获取语音列表...")
            
            # 构建API URL
            url = f"https://{self.region}.tts.speech.microsoft.com/cognitiveservices/voices/list"
            
            # 设置请求头
            headers = {
                'Ocp-Apim-Subscription-Key': self.subscription_key,
                'Content-Type': 'application/json'
            }
            
            # 发送请求
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            voices = response.json()
            logger.info(f"通过REST API获取到 {len(voices)} 个语音")
            
            return voices
            
        except Exception as e:
            logger.error(f"REST API获取语音列表时出错: {e}")
            return []
    
    def filter_voices_by_language(self, voices: List[Dict[str, Any]], language: str) -> List[Dict[str, Any]]:
        """
        按语言过滤语音
        
        Args:
            voices: 语音列表
            language: 语言代码，如 'zh-CN', 'en-US'
            
        Returns:
            List[Dict]: 过滤后的语音列表
        """
        filtered_voices = [voice for voice in voices if voice.get('locale', '').startswith(language)]
        logger.info(f"语言 {language} 的语音数量: {len(filtered_voices)}")
        return filtered_voices
    
    def get_neural_voices(self, voices: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        获取神经语音（Neural voices）
        
        Args:
            voices: 语音列表
            
        Returns:
            List[Dict]: 神经语音列表
        """
        neural_voices = []
        for voice in voices:
            # 检查是否为神经语音
            voice_type = voice.get('voice_type', voice.get('VoiceType', ''))
            if 'Neural' in str(voice_type) or 'Neural' in voice.get('name', ''):
                neural_voices.append(voice)
        
        logger.info(f"神经语音数量: {len(neural_voices)}")
        return neural_voices
    
    def save_voices_to_file(self, voices: List[Dict[str, Any]], filename: str):
        """
        将语音信息保存到文件
        
        Args:
            voices: 语音列表
            filename: 保存的文件名
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(voices, f, ensure_ascii=False, indent=2)
            logger.info(f"语音信息已保存到: {filename}")
        except Exception as e:
            logger.error(f"保存语音信息失败: {e}")
    
    def print_voice_summary(self, voices: List[Dict[str, Any]]):
        """
        打印语音摘要信息
        
        Args:
            voices: 语音列表
        """
        if not voices:
            print("没有找到语音信息")
            return
        
        # 按语言分组
        language_groups = {}
        for voice in voices:
            locale = voice.get('locale', voice.get('Locale', 'Unknown'))
            if locale not in language_groups:
                language_groups[locale] = []
            language_groups[locale].append(voice)
        
        print(f"\n=== 语音摘要 ===")
        print(f"总语音数量: {len(voices)}")
        print(f"支持的语言数量: {len(language_groups)}")
        
        print(f"\n=== 按语言分组 ===")
        for locale, locale_voices in sorted(language_groups.items()):
            print(f"{locale}: {len(locale_voices)} 个语音")
            
            # 显示前3个语音的详细信息
            for i, voice in enumerate(locale_voices[:3]):
                name = voice.get('display_name', voice.get('DisplayName', voice.get('name', 'Unknown')))
                gender = voice.get('gender', voice.get('Gender', 'Unknown'))
                voice_type = voice.get('voice_type', voice.get('VoiceType', 'Unknown'))
                print(f"  {i+1}. {name} ({gender}, {voice_type})")
            
            if len(locale_voices) > 3:
                print(f"  ... 还有 {len(locale_voices) - 3} 个语音")
            print()


def main():
    """主函数"""
    print("=== Azure TTS 语音发现工具 ===\n")
    
    try:
        # 创建语音发现实例
        discovery = AzureVoiceDiscovery()
        
        # 方法1: 使用SDK获取语音
        print("1. 使用Azure Speech SDK获取语音列表...")
        sdk_voices = discovery.get_voices_via_sdk()
        
        if sdk_voices:
            print(f"SDK方法获取到 {len(sdk_voices)} 个语音")
            discovery.save_voices_to_file(sdk_voices, "configs/azure_voices_sdk.json")
            discovery.print_voice_summary(sdk_voices)
            
            # 获取中文语音
            zh_voices = discovery.filter_voices_by_language(sdk_voices, "zh-CN")
            if zh_voices:
                print(f"\n=== 中文语音详情 ===")
                for voice in zh_voices[:5]:  # 显示前5个
                    print(f"名称: {voice['display_name']}")
                    print(f"短名称: {voice['short_name']}")
                    print(f"性别: {voice['gender']}")
                    print(f"语音类型: {voice['voice_type']}")
                    print(f"支持的风格: {voice['style_list']}")
                    print(f"支持的角色: {voice['role_play_list']}")
                    print("-" * 40)
        
        print("\n" + "="*50 + "\n")
        
        # 方法2: 使用REST API获取语音
        print("2. 使用REST API获取语音列表...")
        api_voices = discovery.get_voices_via_rest_api()
        
        if api_voices:
            print(f"REST API方法获取到 {len(api_voices)} 个语音")
            discovery.save_voices_to_file(api_voices, "configs/azure_voices_api.json")
            discovery.print_voice_summary(api_voices)
            
            # 获取神经语音
            neural_voices = discovery.get_neural_voices(api_voices)
            if neural_voices:
                print(f"\n=== 神经语音示例 ===")
                for voice in neural_voices[:3]:  # 显示前3个神经语音
                    print(f"名称: {voice.get('DisplayName', voice.get('display_name', 'Unknown'))}")
                    print(f"短名称: {voice.get('ShortName', voice.get('short_name', 'Unknown'))}")
                    print(f"语言: {voice.get('Locale', voice.get('locale', 'Unknown'))}")
                    print(f"性别: {voice.get('Gender', voice.get('gender', 'Unknown'))}")
                    print("-" * 40)
        
        print("\n=== 获取语音信息的方法总结 ===")
        print("1. Azure Speech SDK (推荐)")
        print("   - 提供完整的语音属性信息")
        print("   - 包含风格和角色信息")
        print("   - 集成度高，易于使用")
        
        print("\n2. REST API")
        print("   - 直接HTTP请求")
        print("   - 适合跨平台集成")
        print("   - 返回JSON格式数据")
        
        print("\n3. 官方文档和在线工具")
        print("   - Azure Speech Studio: https://speech.microsoft.com/portal")
        print("   - 官方文档: https://docs.microsoft.com/azure/cognitive-services/speech-service/")
        
    except Exception as e:
        logger.error(f"程序执行出错: {e}")


if __name__ == "__main__":
    main()