"""
ElevenLabs TTS服务类
提供基于ElevenLabs API的在线语音合成功能
"""

import os
import tempfile
import logging
from typing import Optional, List, Dict, Any
from elevenlabs.client import ElevenLabs
from elevenlabs import VoiceSettings, generate
from pydub import AudioSegment

class ElevenLabsTTSService:
    """ElevenLabs TTS服务类"""
    
    def __init__(self, api_key: str):
        """
        初始化ElevenLabs TTS服务
        
        Args:
            api_key: ElevenLabs API密钥
        """
        self.api_key = api_key
        self.client = ElevenLabs(api_key=api_key)
        self.logger = logging.getLogger(__name__)
        
        # 默认设置
        self.default_voice_id = "21m00Tcm4TlvDq8ikWAM"  # Rachel (英文女声)
        self.default_model = "eleven_multilingual_v2"
        self.default_voice_settings = VoiceSettings(
            stability=0.5,
            similarity_boost=0.8,
            style=0.0,
            use_speaker_boost=True
        )
        
        # 缓存可用语音列表
        self._available_voices = None
        
    def get_available_voices(self) -> List[Dict[str, Any]]:
        """
        获取可用的语音列表
        
        Returns:
            语音列表，包含voice_id, name, category等信息
        """
        if self._available_voices is None:
            try:
                voice_list = self.client.voices.get_all()
                self._available_voices = []
                
                for voice in voice_list.voices:
                    voice_info = {
                        'voice_id': voice.voice_id,
                        'name': voice.name,
                        'category': voice.category,
                        'description': getattr(voice, 'description', ''),
                        'labels': getattr(voice, 'labels', {}),
                        'preview_url': getattr(voice, 'preview_url', '')
                    }
                    self._available_voices.append(voice_info)
                    
                self.logger.info(f"获取到 {len(self._available_voices)} 个可用语音")
                
            except Exception as e:
                self.logger.warning(f"获取语音列表失败，使用默认语音列表: {e}")
                # 如果无法获取语音列表（如权限不足），返回预定义的常用语音
                self._available_voices = [
                    {
                        'voice_id': '21m00Tcm4TlvDq8ikWAM',
                        'name': 'Rachel',
                        'category': 'premade',
                        'description': '平静、友好的女声',
                        'labels': {'language': 'English'},
                        'preview_url': ''
                    },
                    {
                        'voice_id': 'pNInz6obpgDQGcFmaJgB',
                        'name': 'Adam',
                        'category': 'premade',
                        'description': '深沉、专业的男声',
                        'labels': {'language': 'English'},
                        'preview_url': ''
                    }
                ]
                
        return self._available_voices
    
    def get_chinese_voices(self) -> List[Dict[str, Any]]:
        """
        获取支持中文的语音列表
        
        Returns:
            支持中文的语音列表
        """
        all_voices = self.get_available_voices()
        chinese_voices = []
        
        for voice in all_voices:
            # 检查是否支持中文（通过标签或描述判断）
            labels = voice.get('labels', {})
            description = voice.get('description', '').lower()
            
            if ('chinese' in description or 
                'mandarin' in description or
                'multilingual' in description or
                any('chinese' in str(v).lower() for v in labels.values())):
                chinese_voices.append(voice)
                
        return chinese_voices
    
    def synthesize_text(self, 
                       text: str, 
                       voice_id: Optional[str] = None,
                       model: Optional[str] = None,
                       voice_settings: Optional[VoiceSettings] = None,
                       output_file: Optional[str] = None) -> str:
        """
        合成语音
        
        Args:
            text: 要合成的文本
            voice_id: 语音ID，默认使用Rachel
            model: 模型名称，默认使用eleven_multilingual_v2
            voice_settings: 语音设置
            output_file: 输出文件路径，如果为None则创建临时文件
            
        Returns:
            生成的音频文件路径
        """
        try:
            # 使用默认值
            voice_id = voice_id or self.default_voice_id
            model = model or self.default_model
            voice_settings = voice_settings or self.default_voice_settings
            
            self.logger.info(f"开始合成语音: {text[:50]}...")
            self.logger.info(f"使用语音ID: {voice_id}, 模型: {model}")
            
            # 生成语音
            audio_generator = self.client.text_to_speech.convert(
                text=text,
                voice_id=voice_id,
                model_id=model,
                voice_settings=voice_settings
            )
            
            # 收集音频数据
            audio_data = b"".join(audio_generator)
            
            # 保存到临时MP3文件
            temp_fd, temp_mp3_file = tempfile.mkstemp(suffix='.mp3', prefix='elevenlabs_')
            os.close(temp_fd)
            
            with open(temp_mp3_file, 'wb') as f:
                f.write(audio_data)
            
            # 转换为WAV格式
            if output_file is None:
                # 创建临时WAV文件
                temp_fd, output_file = tempfile.mkstemp(suffix='.wav', prefix='elevenlabs_')
                os.close(temp_fd)
            
            # 确保输出文件是WAV格式
            if not output_file.lower().endswith('.wav'):
                output_file = os.path.splitext(output_file)[0] + '.wav'
            
            try:
                # 使用pydub转换MP3到WAV
                audio = AudioSegment.from_mp3(temp_mp3_file)
                audio.export(output_file, format="wav")
                
                self.logger.info(f"语音合成完成，已转换为WAV格式: {output_file}")
                
                # 清理临时MP3文件
                try:
                    os.unlink(temp_mp3_file)
                except:
                    pass
                
                return output_file
                
            except Exception as e:
                self.logger.error(f"MP3到WAV转换失败: {e}")
                # 如果转换失败，返回原始MP3文件
                self.logger.warning("返回原始MP3文件")
                return temp_mp3_file
            
        except Exception as e:
            self.logger.error(f"语音合成失败: {e}")
            raise
    
    def synthesize_text_stream(self, 
                              text: str, 
                              voice_id: Optional[str] = None,
                              model: Optional[str] = None,
                              voice_settings: Optional[VoiceSettings] = None):
        """
        流式合成语音（返回音频数据生成器）
        
        Args:
            text: 要合成的文本
            voice_id: 语音ID
            model: 模型名称
            voice_settings: 语音设置
            
        Yields:
            音频数据块
        """
        try:
            voice_id = voice_id or self.default_voice_id
            model = model or self.default_model
            voice_settings = voice_settings or self.default_voice_settings
            
            self.logger.info(f"开始流式合成语音: {text[:50]}...")
            
            audio_generator = generate(
                text=text,
                voice=voice_id,
                model=model,
                voice_settings=voice_settings,
                api_key=self.api_key,
                stream=True
            )
            
            for chunk in audio_generator:
                yield chunk
                
        except Exception as e:
            self.logger.error(f"流式语音合成失败: {e}")
            raise
    
    def test_connection(self) -> bool:
        """
        测试API连接
        
        Returns:
            连接是否成功
        """
        try:
            # 使用简短文本进行语音合成来测试连接
            audio_generator = self.client.text_to_speech.convert(
                text="test",
                voice_id=self.default_voice_id,
                model_id=self.default_model
            )
            # 只获取第一个chunk来测试连接
            next(audio_generator)
            self.logger.info("ElevenLabs API连接测试成功")
            return True
        except Exception as e:
            self.logger.error(f"ElevenLabs API连接测试失败: {e}")
            return False
    
    def get_voice_info(self, voice_id: str) -> Optional[Dict[str, Any]]:
        """
        获取特定语音的详细信息
        
        Args:
            voice_id: 语音ID
            
        Returns:
            语音信息字典，如果未找到则返回None
        """
        all_voices = self.get_available_voices()
        for voice in all_voices:
            if voice['voice_id'] == voice_id:
                return voice
        return None
    
    def create_custom_voice_settings(self, 
                                   stability: float = 0.5,
                                   similarity_boost: float = 0.8,
                                   style: float = 0.0,
                                   use_speaker_boost: bool = True) -> VoiceSettings:
        """
        创建自定义语音设置
        
        Args:
            stability: 稳定性 (0.0-1.0)
            similarity_boost: 相似度增强 (0.0-1.0)
            style: 风格 (0.0-1.0)
            use_speaker_boost: 是否使用说话人增强
            
        Returns:
            VoiceSettings对象
        """
        return VoiceSettings(
            stability=stability,
            similarity_boost=similarity_boost,
            style=style,
            use_speaker_boost=use_speaker_boost
        )

# 预定义的一些常用语音ID和设置
POPULAR_VOICES = {
    'rachel_english': {
        'voice_id': '21m00Tcm4TlvDq8ikWAM',
        'name': 'Rachel',
        'language': 'English',
        'gender': 'Female',
        'description': '平静、友好的女声'
    },
    'adam_english': {
        'voice_id': 'pNInz6obpgDQGcFmaJgB',
        'name': 'Adam',
        'language': 'English', 
        'gender': 'Male',
        'description': '深沉、专业的男声'
    },
    'bella_english': {
        'voice_id': 'EXAVITQu4vr4xnSDxMaL',
        'name': 'Bella',
        'language': 'English',
        'gender': 'Female', 
        'description': '年轻、活泼的女声'
    },
    'antoni_english': {
        'voice_id': 'ErXwobaYiN019PkySvjV',
        'name': 'Antoni',
        'language': 'English',
        'gender': 'Male',
        'description': '温暖、友好的男声'
    }
}

# 预定义的语音设置模板
VOICE_SETTINGS_PRESETS = {
    'natural': VoiceSettings(stability=0.5, similarity_boost=0.8, style=0.0, use_speaker_boost=True),
    'stable': VoiceSettings(stability=0.8, similarity_boost=0.6, style=0.0, use_speaker_boost=True),
    'expressive': VoiceSettings(stability=0.3, similarity_boost=0.9, style=0.5, use_speaker_boost=True),
    'clear': VoiceSettings(stability=0.7, similarity_boost=0.7, style=0.0, use_speaker_boost=False)
}