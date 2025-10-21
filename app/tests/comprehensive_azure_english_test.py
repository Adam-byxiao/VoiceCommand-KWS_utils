#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Azure TTS 英文功能全面测试
测试范围：基础功能、英文口音、语音参数、SSML、情感风格、应用场景
"""

import json
import os
import time
import logging
from datetime import datetime
from pathlib import Path
import azure.cognitiveservices.speech as speechsdk

class AzureEnglishTTSComprehensiveTest:
    def __init__(self):
        self.config_file = "configs/azure_config.json"
        self.output_dir = Path("output/english_tests")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.output_dir / 'test_log.txt', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self.config = self.load_config()
        self.test_results = {
            "test_time": datetime.now().isoformat(),
            "basic_tests": {},
            "accent_tests": {},
            "parameter_tests": {},
            "ssml_tests": {},
            "emotion_style_tests": {},
            "scenario_tests": {},
            "summary": {}
        }
        
        # 测试文本
        self.test_texts = {
            "basic": "Hello, this is a basic Azure TTS test in English.",
            "news": "Breaking news: Scientists have discovered a new method for renewable energy production that could revolutionize the industry.",
            "story": "Once upon a time, in a land far away, there lived a brave knight who embarked on an extraordinary adventure.",
            "business": "Good morning, welcome to our quarterly business review meeting. Today we'll discuss our performance metrics and strategic initiatives.",
            "assistant": "I'm here to help you with your questions. How can I assist you today?",
            "numbers": "The temperature is 25.5 degrees Celsius, and the time is 3:45 PM on December 15th, 2024.",
            "pronunciation": "The word 'schedule' can be pronounced as either 'SHED-yool' or 'SKED-yool' depending on the region."
        }
        
    def load_config(self):
        """加载Azure配置"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 检查必要的配置
            if not config.get('SubscriptionKey') or not config.get('Region'):
                self.logger.error("Azure配置不完整，请检查SubscriptionKey和Region")
                return None
                
            return config
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return None
    
    def create_speech_config(self):
        """创建语音配置"""
        if not self.config:
            return None
            
        try:
            speech_config = speechsdk.SpeechConfig(
                subscription=self.config['SubscriptionKey'],
                region=self.config['Region']
            )
            return speech_config
        except Exception as e:
            self.logger.error(f"创建语音配置失败: {e}")
            return None
    
    def test_basic_functionality(self):
        """1. 基础功能测试"""
        self.logger.info("🔧 开始基础功能测试...")
        
        # 测试连接
        speech_config = self.create_speech_config()
        if not speech_config:
            self.test_results["basic_tests"]["connection"] = {"status": "failed", "error": "无法创建语音配置"}
            return False
        
        self.test_results["basic_tests"]["connection"] = {"status": "success"}
        
        # 测试基本合成
        try:
            synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
            result = synthesizer.speak_text_async(self.test_texts["basic"]).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                self.test_results["basic_tests"]["synthesis"] = {"status": "success"}
                self.logger.info("✅ 基本语音合成测试通过")
                return True
            else:
                self.test_results["basic_tests"]["synthesis"] = {
                    "status": "failed", 
                    "error": f"合成失败: {result.reason}"
                }
                return False
                
        except Exception as e:
            self.test_results["basic_tests"]["synthesis"] = {"status": "failed", "error": str(e)}
            self.logger.error(f"❌ 基本合成测试失败: {e}")
            return False
    
    def test_english_accents(self):
        """2. 英文口音测试"""
        self.logger.info("🌍 开始英文口音测试...")
        
        # 从配置中获取英文语音
        english_voices = {}
        for lang_code, lang_data in self.config.get('SupportedVoices', {}).items():
            if lang_code.startswith('en-'):
                # 配置文件中的结构是直接按语音名称组织的
                voices_list = []
                for voice_key, voice_info in lang_data.items():
                    voices_list.append({
                        'name': voice_info.get('voice_name', voice_key),
                        'display_name': voice_info.get('display_name', voice_key),
                        'gender': voice_info.get('gender', ''),
                        'description': voice_info.get('description', '')
                    })
                english_voices[lang_code] = voices_list
        
        if not english_voices:
            self.logger.warning("⚠️ 配置中未找到英文语音")
            return False
        
        speech_config = self.create_speech_config()
        if not speech_config:
            return False
        
        # 测试每种英文口音
        for region, voices in english_voices.items():
            self.logger.info(f"测试 {region} 口音...")
            region_results = []
            
            for voice_info in voices[:2]:  # 每个地区测试前2个语音
                voice_name = voice_info.get('name', '')
                display_name = voice_info.get('display_name', voice_name)
                
                try:
                    speech_config.speech_synthesis_voice_name = voice_name
                    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
                    
                    # 使用特定的测试文本
                    test_text = f"Hello, I'm {display_name}. This is a test of {region} English accent."
                    result = synthesizer.speak_text_async(test_text).get()
                    
                    if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                        # 保存音频文件
                        audio_file = self.output_dir / f"{region}_{voice_name.replace('Neural', '')}_accent_test.wav"
                        with open(audio_file, 'wb') as f:
                            f.write(result.audio_data)
                        
                        region_results.append({
                            "voice": voice_name,
                            "display_name": display_name,
                            "status": "success",
                            "audio_file": str(audio_file)
                        })
                        self.logger.info(f"✅ {display_name} 测试成功")
                    else:
                        region_results.append({
                            "voice": voice_name,
                            "display_name": display_name,
                            "status": "failed",
                            "error": str(result.reason)
                        })
                        self.logger.error(f"❌ {display_name} 测试失败")
                        
                except Exception as e:
                    region_results.append({
                        "voice": voice_name,
                        "display_name": display_name,
                        "status": "failed",
                        "error": str(e)
                    })
                    self.logger.error(f"❌ {display_name} 测试异常: {e}")
            
            self.test_results["accent_tests"][region] = region_results
        
        return True
    
    def test_voice_parameters(self):
        """3. 语音参数调节测试"""
        self.logger.info("🎛️ 开始语音参数测试...")
        
        speech_config = self.create_speech_config()
        if not speech_config:
            return False
        
        # 使用美式英语的Aria语音进行参数测试
        speech_config.speech_synthesis_voice_name = "en-US-AriaNeural"
        
        parameter_tests = [
            {"name": "normal", "rate": "1.0", "pitch": "+0Hz", "volume": "+0%"},
            {"name": "fast_speech", "rate": "1.5", "pitch": "+0Hz", "volume": "+0%"},
            {"name": "slow_speech", "rate": "0.7", "pitch": "+0Hz", "volume": "+0%"},
            {"name": "high_pitch", "rate": "1.0", "pitch": "+20Hz", "volume": "+0%"},
            {"name": "low_pitch", "rate": "1.0", "pitch": "-20Hz", "volume": "+0%"},
            {"name": "loud_volume", "rate": "1.0", "pitch": "+0Hz", "volume": "+30%"},
            {"name": "soft_volume", "rate": "1.0", "pitch": "+0Hz", "volume": "-30%"}
        ]
        
        for test in parameter_tests:
            try:
                ssml = f"""
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
                    <voice name="en-US-AriaNeural">
                        <prosody rate="{test['rate']}" pitch="{test['pitch']}" volume="{test['volume']}">
                            This is a test of voice parameters. The rate is {test['rate']}, 
                            pitch is {test['pitch']}, and volume is {test['volume']}.
                        </prosody>
                    </voice>
                </speak>
                """
                
                synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
                result = synthesizer.speak_ssml_async(ssml).get()
                
                if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                    # 保存音频文件
                    audio_file = self.output_dir / f"parameter_{test['name']}.wav"
                    with open(audio_file, 'wb') as f:
                        f.write(result.audio_data)
                    
                    self.test_results["parameter_tests"][test['name']] = {
                        "status": "success",
                        "parameters": test,
                        "audio_file": str(audio_file)
                    }
                    self.logger.info(f"✅ 参数测试 {test['name']} 成功")
                else:
                    self.test_results["parameter_tests"][test['name']] = {
                        "status": "failed",
                        "parameters": test,
                        "error": str(result.reason)
                    }
                    
            except Exception as e:
                self.test_results["parameter_tests"][test['name']] = {
                    "status": "failed",
                    "parameters": test,
                    "error": str(e)
                }
                self.logger.error(f"❌ 参数测试 {test['name']} 失败: {e}")
        
        return True
    
    def test_ssml_features(self):
        """4. SSML高级功能测试"""
        self.logger.info("📝 开始SSML功能测试...")
        
        speech_config = self.create_speech_config()
        if not speech_config:
            return False
        
        ssml_tests = [
            {
                "name": "basic_ssml",
                "description": "基本SSML标记",
                "ssml": """
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
                    <voice name="en-US-AriaNeural">
                        This is a <emphasis level="strong">strong emphasis</emphasis> test.
                        <break time="500ms"/>
                        And this is after a pause.
                    </voice>
                </speak>
                """
            },
            {
                "name": "prosody_control",
                "description": "韵律控制",
                "ssml": """
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
                    <voice name="en-US-AriaNeural">
                        <prosody rate="slow" pitch="low">This is slow and low.</prosody>
                        <break time="300ms"/>
                        <prosody rate="fast" pitch="high">This is fast and high!</prosody>
                    </voice>
                </speak>
                """
            },
            {
                "name": "phoneme_test",
                "description": "音素控制",
                "ssml": """
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
                    <voice name="en-US-AriaNeural">
                        The word <phoneme alphabet="ipa" ph="təˈmeɪtoʊ">tomato</phoneme> 
                        can be pronounced differently.
                        <break time="300ms"/>
                        You can also say <sub alias="to-may-to">tomato</sub>.
                    </voice>
                </speak>
                """
            },
            {
                "name": "say_as_test",
                "description": "数字和日期处理",
                "ssml": """
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
                    <voice name="en-US-AriaNeural">
                        Today is <say-as interpret-as="date" format="mdy">12/15/2024</say-as>.
                        <break time="300ms"/>
                        The price is <say-as interpret-as="currency" language="en-US">$123.45</say-as>.
                        <break time="300ms"/>
                        Call me at <say-as interpret-as="telephone">555-123-4567</say-as>.
                    </voice>
                </speak>
                """
            }
        ]
        
        for test in ssml_tests:
            try:
                synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
                result = synthesizer.speak_ssml_async(test['ssml']).get()
                
                if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                    # 保存音频文件
                    audio_file = self.output_dir / f"ssml_{test['name']}.wav"
                    with open(audio_file, 'wb') as f:
                        f.write(result.audio_data)
                    
                    self.test_results["ssml_tests"][test['name']] = {
                        "status": "success",
                        "description": test['description'],
                        "audio_file": str(audio_file)
                    }
                    self.logger.info(f"✅ SSML测试 {test['name']} 成功")
                else:
                    self.test_results["ssml_tests"][test['name']] = {
                        "status": "failed",
                        "description": test['description'],
                        "error": str(result.reason)
                    }
                    
            except Exception as e:
                self.test_results["ssml_tests"][test['name']] = {
                    "status": "failed",
                    "description": test['description'],
                    "error": str(e)
                }
                self.logger.error(f"❌ SSML测试 {test['name']} 失败: {e}")
        
        return True
    
    def test_emotions_and_styles(self):
        """5. 情感和风格测试"""
        self.logger.info("🎭 开始情感和风格测试...")
        
        speech_config = self.create_speech_config()
        if not speech_config:
            return False
        
        # 测试支持情感的语音
        emotion_tests = [
            {
                "voice": "en-US-AriaNeural",
                "style": "cheerful",
                "text": "I'm so excited to announce our amazing new product launch!"
            },
            {
                "voice": "en-US-AriaNeural", 
                "style": "sad",
                "text": "Unfortunately, we have to deliver some disappointing news today."
            },
            {
                "voice": "en-US-AriaNeural",
                "style": "angry",
                "text": "This is completely unacceptable and needs to be fixed immediately!"
            },
            {
                "voice": "en-US-AriaNeural",
                "style": "newscast",
                "text": "Good evening, I'm reporting live from the scene of this breaking news story."
            },
            {
                "voice": "en-US-AriaNeural",
                "style": "customerservice",
                "text": "Thank you for calling our customer service. How may I assist you today?"
            },
            {
                "voice": "en-US-DavisNeural",
                "style": "chat",
                "text": "Hey there! How's your day going? I hope everything is awesome!"
            }
        ]
        
        for test in emotion_tests:
            try:
                ssml = f"""
                <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" 
                       xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">
                    <voice name="{test['voice']}">
                        <mstts:express-as style="{test['style']}">
                            {test['text']}
                        </mstts:express-as>
                    </voice>
                </speak>
                """
                
                synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
                result = synthesizer.speak_ssml_async(ssml).get()
                
                if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                    # 保存音频文件
                    audio_file = self.output_dir / f"emotion_{test['voice']}_{test['style']}.wav"
                    with open(audio_file, 'wb') as f:
                        f.write(result.audio_data)
                    
                    self.test_results["emotion_style_tests"][f"{test['voice']}_{test['style']}"] = {
                        "status": "success",
                        "voice": test['voice'],
                        "style": test['style'],
                        "text": test['text'],
                        "audio_file": str(audio_file)
                    }
                    self.logger.info(f"✅ 情感测试 {test['voice']} - {test['style']} 成功")
                else:
                    self.test_results["emotion_style_tests"][f"{test['voice']}_{test['style']}"] = {
                        "status": "failed",
                        "voice": test['voice'],
                        "style": test['style'],
                        "error": str(result.reason)
                    }
                    
            except Exception as e:
                self.test_results["emotion_style_tests"][f"{test['voice']}_{test['style']}"] = {
                    "status": "failed",
                    "voice": test['voice'],
                    "style": test['style'],
                    "error": str(e)
                }
                self.logger.error(f"❌ 情感测试 {test['voice']} - {test['style']} 失败: {e}")
        
        return True
    
    def test_application_scenarios(self):
        """8. 应用场景测试"""
        self.logger.info("🎯 开始应用场景测试...")
        
        speech_config = self.create_speech_config()
        if not speech_config:
            return False
        
        scenario_tests = [
            {
                "name": "news_broadcast",
                "voice": "en-US-AriaNeural",
                "style": "newscast",
                "text": self.test_texts["news"]
            },
            {
                "name": "audiobook_narration",
                "voice": "en-US-GuyNeural",
                "style": "narration-professional",
                "text": self.test_texts["story"]
            },
            {
                "name": "business_meeting",
                "voice": "en-US-JennyNeural",
                "style": "professional",
                "text": self.test_texts["business"]
            },
            {
                "name": "voice_assistant",
                "voice": "en-US-AriaNeural",
                "style": "assistant",
                "text": self.test_texts["assistant"]
            }
        ]
        
        for test in scenario_tests:
            try:
                # 尝试使用风格，如果不支持则使用普通模式
                try:
                    ssml = f"""
                    <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" 
                           xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">
                        <voice name="{test['voice']}">
                            <mstts:express-as style="{test['style']}">
                                {test['text']}
                            </mstts:express-as>
                        </voice>
                    </speak>
                    """
                except:
                    # 如果风格不支持，使用基本语音
                    speech_config.speech_synthesis_voice_name = test['voice']
                    ssml = test['text']
                
                synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config)
                
                if ssml.startswith('<speak'):
                    result = synthesizer.speak_ssml_async(ssml).get()
                else:
                    result = synthesizer.speak_text_async(ssml).get()
                
                if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                    # 保存音频文件
                    audio_file = self.output_dir / f"scenario_{test['name']}.wav"
                    with open(audio_file, 'wb') as f:
                        f.write(result.audio_data)
                    
                    self.test_results["scenario_tests"][test['name']] = {
                        "status": "success",
                        "voice": test['voice'],
                        "style": test['style'],
                        "audio_file": str(audio_file)
                    }
                    self.logger.info(f"✅ 场景测试 {test['name']} 成功")
                else:
                    self.test_results["scenario_tests"][test['name']] = {
                        "status": "failed",
                        "voice": test['voice'],
                        "style": test['style'],
                        "error": str(result.reason)
                    }
                    
            except Exception as e:
                self.test_results["scenario_tests"][test['name']] = {
                    "status": "failed",
                    "voice": test['voice'],
                    "style": test['style'],
                    "error": str(e)
                }
                self.logger.error(f"❌ 场景测试 {test['name']} 失败: {e}")
        
        return True
    
    def generate_summary(self):
        """生成测试总结"""
        self.logger.info("📊 生成测试总结...")
        
        total_tests = 0
        passed_tests = 0
        
        for category, tests in self.test_results.items():
            if category == "summary" or category == "test_time":
                continue
                
            if isinstance(tests, dict):
                for test_name, result in tests.items():
                    total_tests += 1
                    if isinstance(result, dict) and result.get("status") == "success":
                        passed_tests += 1
                    elif isinstance(result, list):
                        for item in result:
                            total_tests += 1
                            if item.get("status") == "success":
                                passed_tests += 1
        
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        self.test_results["summary"] = {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": total_tests - passed_tests,
            "success_rate": f"{success_rate:.1f}%",
            "test_categories": {
                "basic_functionality": len(self.test_results.get("basic_tests", {})),
                "english_accents": sum(len(voices) for voices in self.test_results.get("accent_tests", {}).values()),
                "voice_parameters": len(self.test_results.get("parameter_tests", {})),
                "ssml_features": len(self.test_results.get("ssml_tests", {})),
                "emotions_styles": len(self.test_results.get("emotion_style_tests", {})),
                "application_scenarios": len(self.test_results.get("scenario_tests", {}))
            }
        }
        
        # 保存详细测试结果
        results_file = self.output_dir / "comprehensive_test_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(self.test_results, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"📋 测试完成！总计 {total_tests} 项测试，通过 {passed_tests} 项，成功率 {success_rate:.1f}%")
        self.logger.info(f"📄 详细结果已保存到: {results_file}")
        
        return self.test_results["summary"]
    
    def run_all_tests(self):
        """运行所有测试"""
        self.logger.info("🚀 开始Azure TTS英文功能全面测试...")
        self.logger.info("=" * 60)
        
        if not self.config:
            self.logger.error("❌ 配置加载失败，无法进行测试")
            return False
        
        try:
            # 1. 基础功能测试
            if not self.test_basic_functionality():
                self.logger.error("❌ 基础功能测试失败，停止后续测试")
                return False
            
            # 2. 英文口音测试
            self.test_english_accents()
            
            # 3. 语音参数测试
            self.test_voice_parameters()
            
            # 4. SSML功能测试
            self.test_ssml_features()
            
            # 5. 情感和风格测试
            self.test_emotions_and_styles()
            
            # 8. 应用场景测试
            self.test_application_scenarios()
            
            # 生成总结
            summary = self.generate_summary()
            
            self.logger.info("=" * 60)
            self.logger.info("🎉 所有测试完成！")
            self.logger.info(f"📊 测试总结: {summary['success_rate']} 成功率")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 测试过程中发生异常: {e}")
            return False

def main():
    """主函数"""
    print("🎤 Azure TTS 英文功能全面测试")
    print("=" * 50)
    print("测试范围:")
    print("1️⃣ 基础功能测试")
    print("2️⃣ 英文口音测试")
    print("3️⃣ 语音参数调节测试")
    print("4️⃣ SSML高级功能测试")
    print("5️⃣ 情感和风格测试")
    print("8️⃣ 应用场景测试")
    print("=" * 50)
    
    tester = AzureEnglishTTSComprehensiveTest()
    success = tester.run_all_tests()
    
    if success:
        print("\n✅ 测试完成！请查看 output/english_tests/ 目录中的音频文件和测试报告。")
    else:
        print("\n❌ 测试失败！请检查配置和网络连接。")
    
    return success

if __name__ == "__main__":
    main()