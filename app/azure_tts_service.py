"""
Azure TTS服务类
提供Microsoft Azure认知服务的文本转语音功能
"""

import os
import json
import logging
import time
from typing import Optional, Dict, Any
import azure.cognitiveservices.speech as speechsdk


class AzureTTSService:
    """Azure TTS服务类"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化Azure TTS服务
        
        Args:
            config_path: 配置文件路径，如果为None则从环境变量读取
        """
        self.logger = logging.getLogger(__name__)
        self.speech_config = None
        self.speech_synthesizer = None
        
        # 默认配置
        self.default_voice = "zh-CN-XiaoxiaoNeural"  # 中文女声
        self.default_language = "zh-CN"
        self.supported_voices = {}  # 将从配置文件加载
        
        # 初始化配置
        self._load_config(config_path)
    
    def _load_config(self, config_path: Optional[str] = None):
        """加载Azure配置"""
        try:
            config = {}
            if config_path and os.path.exists(config_path):
                # 从配置文件加载
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                subscription_key = config.get("SubscriptionKey")
                endpoint = config.get("Endpoint")
                region = config.get("Region")
            else:
                # 从环境变量加载
                subscription_key = os.getenv("AZURE_SPEECH_KEY")
                endpoint = os.getenv("AZURE_SPEECH_ENDPOINT")
                region = os.getenv("AZURE_SPEECH_REGION")
            
            # 加载支持的语音列表（无论是否有订阅密钥都要加载）
            self._load_supported_voices(config)
            
            if not subscription_key:
                self.logger.warning("Azure Speech订阅密钥未设置")
                return False
            
            # 创建语音配置
            if endpoint:
                self.speech_config = speechsdk.SpeechConfig(
                    subscription=subscription_key, 
                    endpoint=endpoint
                )
            elif region:
                self.speech_config = speechsdk.SpeechConfig(
                    subscription=subscription_key, 
                    region=region
                )
            else:
                self.logger.error("需要设置Azure Speech端点或区域")
                return False
            
            # 设置默认语音
            self.speech_config.speech_synthesis_voice_name = self.default_voice
            
            # 创建语音合成器
            self.speech_synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config
            )
            
            self.logger.info("Azure TTS服务初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"Azure TTS配置加载失败: {str(e)}")
            return False
    
    def _load_supported_voices(self, config: Dict[str, Any]):
        """从配置文件加载支持的语音列表"""
        try:
            supported_voices_config = config.get("SupportedVoices", {})
            
            if supported_voices_config:
                # 从配置文件加载语音列表
                self.supported_voices = {}
                for language, voices in supported_voices_config.items():
                    self.supported_voices[language] = {}
                    for voice_key, voice_info in voices.items():
                        # 兼容新格式（包含详细信息）和旧格式（只有voice_name）
                        if isinstance(voice_info, dict):
                            self.supported_voices[language][voice_key] = voice_info.get("voice_name", voice_info)
                        else:
                            self.supported_voices[language][voice_key] = voice_info
                
                self.logger.info(f"从配置文件加载了 {len(self.supported_voices)} 种语言的语音")
            else:
                # 如果配置文件中没有语音列表，使用默认的
                self.supported_voices = {
                    "zh-CN": {
                        "XiaoxiaoNeural": "zh-CN-XiaoxiaoNeural",  # 晓晓 - 女声
                        "YunxiNeural": "zh-CN-YunxiNeural",        # 云希 - 男声
                    },
                    "en-US": {
                        "AriaNeural": "en-US-AriaNeural",          # Aria - 女声
                        "GuyNeural": "en-US-GuyNeural",            # Guy - 男声
                    }
                }
                self.logger.warning("配置文件中未找到语音列表，使用默认语音")
                
        except Exception as e:
            self.logger.error(f"加载语音列表失败: {str(e)}")
            # 使用最基本的默认语音
            self.supported_voices = {
                "zh-CN": {"XiaoxiaoNeural": "zh-CN-XiaoxiaoNeural"},
                "en-US": {"AriaNeural": "en-US-AriaNeural"}
            }
    
    def is_available(self) -> bool:
        """检查Azure TTS服务是否可用"""
        return self.speech_synthesizer is not None
    
    def set_voice(self, voice_name: str, language: str = "zh-CN"):
        """
        设置语音模型
        
        Args:
            voice_name: 语音名称
            language: 语言代码
        """
        if not self.speech_config:
            return False
        
        try:
            if language in self.supported_voices and voice_name in self.supported_voices[language]:
                full_voice_name = self.supported_voices[language][voice_name]
                self.speech_config.speech_synthesis_voice_name = full_voice_name
                self.logger.info(f"设置语音: {full_voice_name}")
                return True
            else:
                self.logger.warning(f"不支持的语音: {voice_name} ({language})")
                return False
        except Exception as e:
            self.logger.error(f"设置语音失败: {str(e)}")
            return False
    
    def synthesize_to_file(self, text: str, output_path: str, voice_name: str = None, style: str = None) -> bool:
        """
        将文本合成为音频文件
        
        Args:
            text: 要合成的文本
            output_path: 输出文件路径
            voice_name: 语音名称（可选）
            style: 语音风格（可选）
            
        Returns:
            bool: 是否成功
        """
        if not self.is_available():
            self.logger.error("Azure TTS服务不可用")
            return False
        
        try:
            # 创建音频配置
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_path)
            
            # 创建带文件输出的合成器
            file_synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            # 如果指定了语音名称或风格，使用SSML
            if voice_name or style:
                ssml_text = self._create_ssml(text, voice_name, style)
                result = file_synthesizer.speak_ssml_async(ssml_text).get()
            else:
                # 使用普通文本合成
                result = file_synthesizer.speak_text_async(text).get()
            
            # 检查结果
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                self.logger.info(f"音频合成成功: {output_path}")
                return True
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                self.logger.error(f"音频合成被取消: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    if cancellation_details.error_details:
                        self.logger.error(f"错误详情: {cancellation_details.error_details}")
                return False
            else:
                self.logger.error(f"音频合成失败: {result.reason}")
                return False
                
        except Exception as e:
            self.logger.error(f"音频合成异常: {str(e)}")
            return False
    
    def _create_ssml(self, text: str, voice_name: str = None, style: str = None) -> str:
        """
        创建SSML格式的文本
        
        Args:
            text: 原始文本
            voice_name: 语音名称
            style: 语音风格
            
        Returns:
            str: SSML格式的文本
        """
        try:
            # 使用当前配置的语音名称或指定的语音名称
            current_voice = voice_name or self.speech_config.speech_synthesis_voice_name or self.default_voice
            
            # 验证和清理语音名称
            if not current_voice or not isinstance(current_voice, str):
                current_voice = self.default_voice
                self.logger.warning(f"语音名称无效，使用默认语音: {current_voice}")
            
            # 确保语音名称是完整格式（包含语言代码）
            if current_voice and not current_voice.startswith(('zh-', 'en-', 'ja-', 'ko-', 'fr-', 'de-', 'es-', 'it-', 'pt-', 'ru-')):
                # 如果是短名称，尝试从支持的语音列表中找到完整名称
                full_voice_name = None
                for lang, voices in self.supported_voices.items():
                    for short_name, full_name in voices.items():
                        if short_name == current_voice or current_voice in full_name:
                            full_voice_name = full_name
                            break
                    if full_voice_name:
                        break
                
                if full_voice_name:
                    current_voice = full_voice_name
                    self.logger.info(f"转换语音名称: {voice_name} -> {current_voice}")
                else:
                    # 如果找不到，使用默认语音
                    self.logger.warning(f"无法找到语音 {current_voice} 的完整名称，使用默认语音: {self.default_voice}")
                    current_voice = self.default_voice
            
            # 转义XML特殊字符
            escaped_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&apos;")
            
            # 验证和清理风格参数
            valid_style = None
            if style and isinstance(style, str) and style.strip():
                # 定义支持的风格列表
                supported_styles = {
                    "chat", "customerservice", "newscast", "newscast-casual", "newscast-formal",
                    "assistant", "cheerful", "sad", "angry", "fearful", "disgruntled", 
                    "serious", "affectionate", "gentle", "lyrical", "friendly", "hopeful",
                    "shouting", "terrified", "unfriendly", "whispering", "excited", "calm"
                }
                
                style_clean = style.strip().lower()
                if style_clean in supported_styles:
                    valid_style = style_clean
                else:
                    self.logger.warning(f"不支持的风格: {style}，将使用默认风格")
            
            if valid_style:
                # 带风格的SSML
                ssml = f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" 
                           xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="zh-CN">
                    <voice name="{current_voice}">
                        <mstts:express-as style="{valid_style}">
                            {escaped_text}
                        </mstts:express-as>
                    </voice>
                </speak>'''
            else:
                # 普通SSML
                ssml = f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">
                    <voice name="{current_voice}">
                        {escaped_text}
                    </voice>
                </speak>'''
            
            return ssml
            
        except Exception as e:
            self.logger.error(f"创建SSML时出错: {e}")
            # 返回最基本的SSML格式
            escaped_text = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            return f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">
                <voice name="{self.default_voice}">
                    {escaped_text}
                </voice>
            </speak>'''
    
    def synthesize_to_speaker(self, text: str) -> bool:
        """
        将文本合成并直接播放到扬声器
        
        Args:
            text: 要合成的文本
            
        Returns:
            bool: 是否成功
        """
        if not self.is_available():
            self.logger.error("Azure TTS服务不可用")
            return False
        
        try:
            # 执行合成并播放
            result = self.speech_synthesizer.speak_text_async(text).get()
            
            # 检查结果
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                self.logger.info(f"语音播放成功: {text[:50]}...")
                return True
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                self.logger.error(f"语音播放被取消: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    if cancellation_details.error_details:
                        self.logger.error(f"错误详情: {cancellation_details.error_details}")
                return False
            else:
                self.logger.error(f"语音播放失败: {result.reason}")
                return False
                
        except Exception as e:
            self.logger.error(f"语音播放异常: {str(e)}")
            return False
    
    def get_supported_voices(self, language: str = None) -> Dict[str, Any]:
        """
        获取支持的语音列表
        
        Args:
            language: 语言代码，如果为None则返回所有语言
            
        Returns:
            dict: 支持的语音字典
        """
        if language:
            return self.supported_voices.get(language, {})
        return self.supported_voices
    
    def get_available_voices(self, language: str = None) -> Dict[str, Any]:
        """
        获取可用的语音列表（get_supported_voices的别名方法）
        
        Args:
            language: 语言代码，如果为None则返回所有语言
            
        Returns:
            dict: 支持的语音字典
        """
        return self.get_supported_voices(language)
    
    def get_voice_info(self, voice_key: str, language: str = "zh-CN") -> Dict[str, Any]:
        """
        获取语音的详细信息
        
        Args:
            voice_key: 语音键名（如 XiaoxiaoNeural）
            language: 语言代码
            
        Returns:
            dict: 语音详细信息，包含 voice_name, display_name, gender, description
        """
        try:
            # 首先尝试从配置文件加载详细信息
            config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    voices_config = config.get("SupportedVoices", {})
                    if language in voices_config and voice_key in voices_config[language]:
                        voice_info = voices_config[language][voice_key]
                        if isinstance(voice_info, dict):
                            return voice_info
            
            # 如果没有详细信息，返回基本信息
            voice_name = self.supported_voices.get(language, {}).get(voice_key, "")
            return {
                "voice_name": voice_name,
                "display_name": voice_key,
                "gender": "未知",
                "description": f"Azure Neural Voice: {voice_name}"
            }
            
        except Exception as e:
            self.logger.error(f"获取语音信息失败: {str(e)}")
            return {
                "voice_name": "",
                "display_name": voice_key,
                "gender": "未知",
                "description": "信息获取失败"
            }
    
    def test_connection(self) -> bool:
        """测试Azure TTS连接"""
        if not self.is_available():
            return False
        
        try:
            # 使用简短文本测试连接
            test_text = "测试"
            result = self.speech_synthesizer.speak_text_async(test_text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                self.logger.info("Azure TTS连接测试成功")
                return True
            else:
                self.logger.error("Azure TTS连接测试失败")
                return False
                
        except Exception as e:
            self.logger.error(f"Azure TTS连接测试异常: {str(e)}")
            return False


if __name__ == "__main__":
    # 简单测试
    logging.basicConfig(level=logging.INFO)
    
    # 创建Azure TTS服务实例
    azure_tts = AzureTTSService()
    
    if azure_tts.is_available():
        print("Azure TTS服务可用")
        
        # 测试连接
        if azure_tts.test_connection():
            print("连接测试成功")
        else:
            print("连接测试失败")
            
        # 获取支持的语音
        voices = azure_tts.get_supported_voices("zh-CN")
        print(f"支持的中文语音: {list(voices.keys())}")
        
    else:
        print("Azure TTS服务不可用，请检查配置")