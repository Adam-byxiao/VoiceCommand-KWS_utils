#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
长句TTS播放器 - wxPython窗口应用
===============================

基于wxPython的长句文本TTS播放器，支持从JSON文件读取长句文本，
逐句转换为语音并提供交互式播放控制功能。
"""

import os
import sys
import json
import threading
import time
import tempfile
import random
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

import wx
import numpy as np
import soundfile as sf
import pygame

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.logger import get_logger

# 尝试导入ElevenLabs
try:
    from elevenlabs_tts_service import ElevenLabsTTSService
    ELEVENLABS_AVAILABLE = True
except ImportError:
    ELEVENLABS_AVAILABLE = False

try:
    from azure_tts_service import AzureTTSService
    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False


class ModernTheme:
    """现代UI主题配置"""
    # 主色调
    PRIMARY = "#2563EB"
    PRIMARY_DARK = "#1D4ED8"
    PRIMARY_LIGHT = "#3B82F6"
    
    # 背景色
    BACKGROUND = "#F8FAFC"
    SURFACE = "#FFFFFF"
    SURFACE_VARIANT = "#F1F5F9"
    
    # 文字颜色
    TEXT_PRIMARY = "#0F172A"
    TEXT_SECONDARY = "#64748B"
    TEXT_DISABLED = "#94A3B8"
    
    # 状态色
    SUCCESS = "#10B981"
    WARNING = "#F59E0B"
    ERROR = "#EF4444"
    INFO = "#06B6D4"
    
    # 边框色
    BORDER = "#E2E8F0"
    BORDER_FOCUS = "#3B82F6"


class ModernButton(wx.Button):
    """现代风格按钮"""
    
    def __init__(self, parent, id=wx.ID_ANY, label="", pos=wx.DefaultPosition, 
                 size=wx.DefaultSize, style=0, primary=False):
        super().__init__(parent, id, label, pos, size, style)
        
        self.primary = primary
        self.hover = False
        self.pressed = False
        
        # 设置样式
        self.SetBackgroundColour(wx.Colour(ModernTheme.PRIMARY if primary else ModernTheme.SURFACE))
        self.SetForegroundColour(wx.Colour(ModernTheme.SURFACE if primary else ModernTheme.TEXT_PRIMARY))
        
        # 绑定事件
        self.Bind(wx.EVT_ENTER_WINDOW, self.OnEnter)
        self.Bind(wx.EVT_LEAVE_WINDOW, self.OnLeave)
        self.Bind(wx.EVT_LEFT_DOWN, self.OnLeftDown)
        self.Bind(wx.EVT_LEFT_UP, self.OnLeftUp)
    
    def OnEnter(self, event):
        self.hover = True
        self.SetBackgroundColour(wx.Colour(ModernTheme.PRIMARY_DARK if self.primary else ModernTheme.SURFACE_VARIANT))
        self.Refresh()
    
    def OnLeave(self, event):
        self.hover = False
        self.SetBackgroundColour(wx.Colour(ModernTheme.PRIMARY if self.primary else ModernTheme.SURFACE))
        self.Refresh()
    
    def OnLeftDown(self, event):
        self.pressed = True
        event.Skip()
    
    def OnLeftUp(self, event):
        self.pressed = False
        event.Skip()


class TTSEngine:
    """增强的TTS引擎类，支持模型选择和说话人管理"""
    
    def __init__(self, model_type="standard", engine_type="piper"):
        self.logger = get_logger("TTSEngine")
        self.voice = None
        self.model_type = model_type
        self.engine_type = engine_type  # "piper", "elevenlabs" 或 "azure"
        self.sample_rate = 22050
        self.max_speaker_id = 0
        self.initialization_callbacks = []  # 初始化回调函数列表
        
        # ElevenLabs相关属性
        self.elevenlabs_service = None
        self.elevenlabs_settings = {}
        
        # Azure相关属性
        self.azure_service = None
        self.azure_settings = {}
        
        if engine_type == "piper":
            self._set_model_paths()
        elif engine_type == "elevenlabs":
            self._init_elevenlabs_settings()
        elif engine_type == "azure":
            self._init_azure_settings()
    
    def _set_model_paths(self):
        """设置模型路径"""
        model_configs = self._get_model_configs()
        
        if self.model_type in model_configs:
            config = model_configs[self.model_type]
            self.model_path = config["model_path"]
            self.config_path = config["config_path"]
            self.max_speaker_id = config["max_speaker_id"]
        else:
            # 默认使用标准模型
            self.model_type = "standard"
            config = model_configs["standard"]
            self.model_path = config["model_path"]
            self.config_path = config["config_path"]
            self.max_speaker_id = config["max_speaker_id"]
    
    def _get_model_configs(self):
        """获取模型配置信息"""
        models_dir = project_root / "model"
        return {
            "standard": {
                "name": "VCTK Medium (英式英语)",
                "description": "英式英语中等质量模型，支持109个不同说话人",
                "model_path": models_dir / "piper-standard" / "en_GB-vctk-medium.onnx",
                "config_path": models_dir / "piper-standard" / "en_GB-vctk-medium.onnx.json",
                "speakers": 109,
                "max_speaker_id": 108,
                "quality": "medium",
                "language": "en_GB"
            },
            "libritts_high": {
                "name": "LibriTTS High (美式英语)",
                "description": "美式英语高质量模型，支持904个不同说话人",
                "model_path": models_dir / "vits-piper-en_US-libritts-high" / "en_US-libritts-high.onnx",
                "config_path": models_dir / "vits-piper-en_US-libritts-high" / "en_US-libritts-high.onnx.json",
                "speakers": 904,
                "max_speaker_id": 903,
                "quality": "high",
                "language": "en_US"
            }
        }
    
    def get_available_models(self):
        """获取可用的模型列表"""
        configs = self._get_model_configs()
        available_models = {}
        
        for model_type, config in configs.items():
            if config["model_path"].exists() and config["config_path"].exists():
                available_models[model_type] = {
                    "name": config["name"],
                    "description": config["description"],
                    "speakers": config["speakers"],
                    "quality": config["quality"],
                    "language": config["language"]
                }
        
        return available_models
    
    def _init_elevenlabs_settings(self):
        """初始化ElevenLabs设置"""
        self.elevenlabs_settings = {
            'enabled': False,
            'api_key': '',
            'voice_id': '21m00Tcm4TlvDq8ikWAM',  # Rachel (默认)
            'model': 'eleven_multilingual_v2',
            'stability': 0.5,
            'similarity_boost': 0.8,
            'style': 0.0,
            'use_speaker_boost': True
        }
    
    def _init_azure_settings(self):
        """初始化Azure TTS设置"""
        self.azure_settings = {
            'enabled': False,
            'subscription_key': '',
            'region': 'eastus',
            'endpoint': '',
            'voice_name': 'zh-CN-XiaoxiaoNeural',
            'language': 'zh-CN',
            'speaking_rate': '1.0',
            'speaking_pitch': '0Hz',
            'speaking_volume': '100'
        }

    
    def get_model_info(self, model_type=None):
        """获取模型详细信息"""
        if model_type is None:
            model_type = self.model_type
        
        configs = self._get_model_configs()
        return configs.get(model_type, {})
    
    def add_initialization_callback(self, callback):
        """添加初始化完成回调函数"""
        if callback not in self.initialization_callbacks:
            self.initialization_callbacks.append(callback)
    
    def remove_initialization_callback(self, callback):
        """移除初始化完成回调函数"""
        if callback in self.initialization_callbacks:
            self.initialization_callbacks.remove(callback)
    
    def _notify_initialization_complete(self, success):
        """通知所有回调函数初始化完成"""
        for callback in self.initialization_callbacks:
            try:
                callback(success)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
    
    def set_model_type(self, model_type):
        """设置模型类型并触发重新初始化"""
        model_configs = self._get_model_configs()
        if model_type in model_configs:
            old_model = self.model_type
            self.model_type = model_type
            self._set_model_paths()
            self.logger.info(f"模型类型从 {old_model} 切换到 {model_type}")
            
            # 异步重新初始化
            def reinitialize():
                success = self.initialize()
                wx.CallAfter(self._notify_initialization_complete, success)
            
            threading.Thread(target=reinitialize, daemon=True).start()
            return True
        return False
    
    def get_speaker_range(self):
        """获取说话人ID范围"""
        return (0, self.max_speaker_id)
    
    def validate_speaker_id(self, speaker_id):
        """验证说话人ID是否有效"""
        return 0 <= speaker_id <= self.max_speaker_id
        
    def initialize(self) -> bool:
        """初始化TTS引擎"""
        try:
            if self.engine_type == "piper":
                return self._initialize_piper()
            elif self.engine_type == "elevenlabs":
                return self._initialize_elevenlabs()
            elif self.engine_type == "azure":
                return self._initialize_azure()
            else:
                self.logger.error(f"不支持的引擎类型: {self.engine_type}")
                return False
        except Exception as e:
            self.logger.error(f"TTS引擎初始化失败: {e}")
            return False
    
    def _initialize_piper(self) -> bool:
        """初始化Piper TTS引擎"""
        try:
            # 检查文件是否存在
            if not self.model_path.exists():
                self.logger.error(f"模型文件不存在: {self.model_path}")
                return False
            
            if not self.config_path.exists():
                self.logger.error(f"配置文件不存在: {self.config_path}")
                return False
            
            # 导入piper
            from piper import PiperVoice
            
            # 加载模型
            self.logger.info(f"加载Piper模型: {self.model_path.name} (类型: {self.model_type})")
            self.voice = PiperVoice.load(str(self.model_path), str(self.config_path))
            
            # 读取采样率和说话人信息
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                self.sample_rate = int(cfg.get('audio', {}).get('sample_rate', 22050))
                
                # 更新最大说话人ID
                num_speakers = cfg.get('num_speakers', 1)
                if num_speakers > 1:
                    self.max_speaker_id = num_speakers - 1  # 说话人ID从0开始
                    self.logger.info(f"检测到多说话人模型，说话人范围: 0-{self.max_speaker_id}")
                else:
                    self.max_speaker_id = 0
                    
            except Exception as e:
                self.logger.warning(f"读取模型配置失败，使用默认值: {e}")
            
            self.logger.info(f"Piper TTS引擎初始化成功 - 模型: {self.model_type}, 采样率: {self.sample_rate}, 说话人: 0-{self.max_speaker_id}")
            return True
            
        except ImportError:
            self.logger.error("Piper TTS未安装，请运行: pip install piper-tts")
            return False
        except Exception as e:
            self.logger.error(f"Piper TTS引擎初始化失败: {e}")
            return False
    
    def _initialize_elevenlabs(self) -> bool:
        """初始化ElevenLabs TTS引擎"""
        try:
            if not ELEVENLABS_AVAILABLE:
                self.logger.error("ElevenLabs服务不可用，请检查elevenlabs_tts_service.py文件")
                return False
            
            if not self.elevenlabs_settings.get('api_key'):
                self.logger.error("ElevenLabs API密钥未设置")
                return False
            
            # 创建ElevenLabs服务实例
            self.elevenlabs_service = ElevenLabsTTSService(
                api_key=self.elevenlabs_settings['api_key']
            )
            
            # 测试连接
            if not self.elevenlabs_service.test_connection():
                self.logger.error("ElevenLabs API连接测试失败")
                return False
            
            # 设置为已初始化状态
            self.voice = True  # 用于兼容性检查
            self.sample_rate = 44100  # ElevenLabs默认采样率
            
            self.logger.info("ElevenLabs TTS引擎初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"ElevenLabs TTS引擎初始化失败: {e}")
            return False
    
    def _initialize_azure(self) -> bool:
        """初始化Azure TTS引擎"""
        try:
            if not AZURE_AVAILABLE:
                self.logger.error("Azure TTS服务不可用，请检查azure_tts_service模块")
                return False
            
            # 检查订阅密钥
            if not self.azure_settings.get('subscription_key'):
                self.logger.error("Azure订阅密钥未设置")
                return False
            
            # 创建Azure TTS服务实例，传递配置文件路径
            config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
            self.azure_service = AzureTTSService(config_path)
            
            # 测试连接
            if not self.azure_service.is_available():
                self.logger.error("Azure TTS服务连接测试失败")
                return False
            
            # 设置语音
            voice_name = self.azure_settings.get('voice_name', 'zh-CN-XiaoxiaoNeural')
            self.azure_service.set_voice(voice_name)
            
            # 设置为已初始化状态
            self.voice = True  # 用于兼容性检查
            self.sample_rate = 24000  # Azure TTS默认采样率
            
            self.logger.info("Azure TTS引擎初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"Azure TTS引擎初始化失败: {e}")
            return False

    
    def synthesize(self, text: str, speaker_id: int = 0, output_file: str = None) -> bool:
        """合成语音"""
        if not self.voice:
            self.logger.error("TTS引擎未初始化")
            return False
        
        try:
            if self.engine_type == "piper":
                return self._synthesize_piper(text, speaker_id, output_file)
            elif self.engine_type == "elevenlabs":
                return self._synthesize_elevenlabs(text, speaker_id, output_file)
            elif self.engine_type == "azure":
                return self._synthesize_azure(text, speaker_id, output_file)
            else:
                self.logger.error(f"不支持的引擎类型: {self.engine_type}")
                return False
        except Exception as e:
            self.logger.error(f"语音合成失败: {e}")
            return False
    
    def _synthesize_piper(self, text: str, speaker_id: int = 0, output_file: str = None) -> bool:
        """使用Piper合成语音"""
        try:
            from piper.config import SynthesisConfig
            
            self.logger.info(f"Piper合成文本: {text[:50]}...")
            self.logger.info(f"说话人ID: {speaker_id}")
            
            # 创建输出目录
            if output_file:
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
            else:
                output_dir = project_root / "output"
                output_dir.mkdir(exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = output_dir / f"tts_{timestamp}.wav"
            
            # 合成语音
            syn_config = SynthesisConfig(speaker_id=int(speaker_id))
            audio_chunks = self.voice.synthesize(text, syn_config=syn_config)
            
            # 拼接音频数据
            audio_data = b""
            for chunk in audio_chunks:
                audio_data += chunk.audio_int16_bytes
            
            if not audio_data:
                self.logger.error("未生成音频数据")
                return False
            
            # 保存音频文件（添加空白填充）
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # 在音频头尾各增加0.8秒空白（与核心数据生成器保持一致）
            silence_duration = 0.8  # 秒
            silence_samples = int(self.sample_rate * silence_duration)
            silence_array = np.zeros(silence_samples, dtype=np.int16)
            
            # 拼接：空白 + 原音频 + 空白
            final_audio_array = np.concatenate([silence_array, audio_array, silence_array])
            
            self.logger.debug(f"添加空白后音频长度: {len(final_audio_array)} samples ({len(final_audio_array)/self.sample_rate:.2f}s)")
            
            sf.write(str(output_path), final_audio_array, self.sample_rate)
            
            # 验证输出文件
            if output_path.exists():
                file_size = output_path.stat().st_size
                self.logger.info(f"✓ Piper语音合成完成: {output_path} ({file_size:,} 字节)")
                return True
            else:
                self.logger.error("音频文件未生成")
                return False
                
        except Exception as e:
            self.logger.error(f"Piper语音合成失败: {e}")
            return False
    
    def _synthesize_elevenlabs(self, text: str, speaker_id: int = 0, output_file: str = None) -> bool:
        """使用ElevenLabs合成语音"""
        try:
            if not self.elevenlabs_service:
                self.logger.error("ElevenLabs服务未初始化")
                return False
            
            self.logger.info(f"ElevenLabs合成文本: {text[:50]}...")
            
            # 创建输出目录
            if output_file:
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
            else:
                output_dir = project_root / "output"
                output_dir.mkdir(exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = output_dir / f"elevenlabs_tts_{timestamp}.wav"
            
            # 创建语音设置
            from elevenlabs import VoiceSettings
            voice_settings = VoiceSettings(
                stability=self.elevenlabs_settings['stability'],
                similarity_boost=self.elevenlabs_settings['similarity_boost'],
                style=self.elevenlabs_settings['style'],
                use_speaker_boost=self.elevenlabs_settings['use_speaker_boost']
            )
            
            # 使用ElevenLabs服务合成语音
            audio_file = self.elevenlabs_service.synthesize_text(
                text=text,
                voice_id=self.elevenlabs_settings['voice_id'],
                model=self.elevenlabs_settings['model'],
                voice_settings=voice_settings,
                output_file=str(output_path)
            )
            
            success = audio_file is not None
            
            if success and output_path.exists():
                file_size = output_path.stat().st_size
                self.logger.info(f"✓ ElevenLabs语音合成完成: {output_path} ({file_size:,} 字节)")
                return True
            else:
                self.logger.error("ElevenLabs语音合成失败")
                return False
                
        except Exception as e:
            self.logger.error(f"ElevenLabs语音合成失败: {e}")
            return False
    
    def _synthesize_azure(self, text: str, speaker_id: int = 0, output_file: str = None) -> bool:
        """使用Azure TTS合成语音"""
        try:
            if not self.azure_service:
                self.logger.error("Azure TTS服务未初始化")
                return False
            
            # 确定输出文件路径
            if output_file is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                output_file = f"azure_tts_{timestamp}.wav"
            
            output_path = Path(output_file)
            
            # 创建输出目录
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            self.logger.info(f"开始Azure语音合成: {text[:50]}...")
            
            # 获取当前Azure设置
            azure_settings = self.azure_settings
            voice_name = azure_settings.get('voice_name')
            style = azure_settings.get('style')
            
            # 调用Azure TTS服务进行合成
            success = self.azure_service.synthesize_to_file(
                text=text,
                output_path=str(output_path),
                voice_name=voice_name,
                style=style
            )
            
            if success and output_path.exists():
                file_size = output_path.stat().st_size
                self.logger.info(f"✓ Azure语音合成完成: {output_path} ({file_size:,} 字节)")
                return True
            else:
                self.logger.error("Azure语音合成失败")
                return False
                
        except Exception as e:
            self.logger.error(f"Azure语音合成失败: {e}")
            return False



class LongTextTTSPlayerFrame(wx.Frame):
    """长句TTS播放器主窗口"""
    
    def __init__(self):
        """初始化主窗口"""
        super().__init__(None, title="长句TTS播放器", size=(1200, 800))
        
        # 初始化组件
        self.logger = get_logger("LongTextTTSPlayer")
        self.engine_type = "piper"  # 默认使用Piper引擎
        self.tts_engine = TTSEngine("standard", self.engine_type)
        self.sentences = []
        self.dialogue_data = []  # 保存原始对话数据（包含ID）
        self.current_sentence_index = 0
        self.selected_sentence_index = 0
        self.is_playing = False
        self.audio_cache = {}
        
        # 说话人选择相关属性
        self.current_speaker_id = 0
        
        # 初始化pygame音频，添加错误处理
        self.audio_initialized = False
        self._init_audio_system()
        
        # 创建UI
        self.create_ui()
        self.create_menu()
        self.create_status_bar()
        
        # 绑定事件
        self.bind_events()
        
        # 初始化TTS引擎
        self.init_tts()
        
        # 居中显示窗口
        self.Center()
        
        self.logger.info("长句TTS播放器初始化完成")
    
    def create_ui(self):
        """创建用户界面"""
        # 创建主面板
        main_panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 创建工具栏
        toolbar_panel = wx.Panel(main_panel)
        toolbar_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 文件操作按钮
        self.load_btn = wx.Button(toolbar_panel, label="📁 加载JSON文件")
        self.config_btn = wx.Button(toolbar_panel, label="⚙️ TTS配置")
        
        toolbar_sizer.Add(self.load_btn, 0, wx.ALL, 5)
        toolbar_sizer.Add(self.config_btn, 0, wx.ALL, 5)
        toolbar_sizer.AddStretchSpacer()
        
        # TTS状态显示
        self.tts_status_label = wx.StaticText(toolbar_panel, label="TTS状态: 初始化中...")
        toolbar_sizer.Add(self.tts_status_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        
        toolbar_panel.SetSizer(toolbar_sizer)
        
        # 创建主内容区域
        content_panel = wx.Panel(main_panel)
        content_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 左侧：句子列表
        left_panel = wx.Panel(content_panel)
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 句子列表标题
        sentences_label = wx.StaticText(left_panel, label="📖 句子列表")
        sentences_label.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        # 句子列表控件
        self.sentences_listctrl = wx.ListCtrl(left_panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.sentences_listctrl.AppendColumn("序号", width=60)
        self.sentences_listctrl.AppendColumn("ID", width=50)
        self.sentences_listctrl.AppendColumn("句子内容", width=350)
        
        # 进度信息
        self.progress_label = wx.StaticText(left_panel, label="进度: 0 / 0 (0.0%)")
        
        left_sizer.Add(sentences_label, 0, wx.ALL, 5)
        left_sizer.Add(self.sentences_listctrl, 1, wx.EXPAND | wx.ALL, 5)
        left_sizer.Add(self.progress_label, 0, wx.ALL, 5)
        
        left_panel.SetSizer(left_sizer)
        
        # 右侧：播放控制
        right_panel = wx.Panel(content_panel)
        right_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 播放控制标题
        control_label = wx.StaticText(right_panel, label="🎮 播放控制")
        control_label.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        # 播放控制按钮
        control_buttons_panel = wx.Panel(right_panel)
        control_buttons_sizer = wx.GridSizer(2, 2, 10, 10)
        
        self.play_btn = wx.Button(control_buttons_panel, label="▶️ 播放")
        self.pause_btn = wx.Button(control_buttons_panel, label="⏸️ 暂停")
        self.stop_btn = wx.Button(control_buttons_panel, label="⏹️ 停止")
        self.next_btn = wx.Button(control_buttons_panel, label="⏭️ 下一句")
        
        control_buttons_sizer.Add(self.play_btn, 0, wx.EXPAND)
        control_buttons_sizer.Add(self.pause_btn, 0, wx.EXPAND)
        control_buttons_sizer.Add(self.stop_btn, 0, wx.EXPAND)
        control_buttons_sizer.Add(self.next_btn, 0, wx.EXPAND)
        
        control_buttons_panel.SetSizer(control_buttons_sizer)
        
        # 当前播放信息
        current_info_panel = wx.Panel(right_panel)
        current_info_sizer = wx.BoxSizer(wx.VERTICAL)
        
        current_label = wx.StaticText(current_info_panel, label="📝 当前句子")
        current_label.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.current_text = wx.TextCtrl(current_info_panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self.current_text.SetValue("请先加载JSON文件...")
        
        current_info_sizer.Add(current_label, 0, wx.ALL, 5)
        current_info_sizer.Add(self.current_text, 1, wx.EXPAND | wx.ALL, 5)
        
        current_info_panel.SetSizer(current_info_sizer)
        
        # 状态信息
        status_panel = wx.Panel(right_panel)
        status_sizer = wx.BoxSizer(wx.VERTICAL)
        
        status_label = wx.StaticText(status_panel, label="📊 播放状态")
        status_label.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        
        self.status_text = wx.StaticText(status_panel, label="就绪")
        self.status_text.SetForegroundColour(wx.Colour(0, 128, 0))
        
        status_sizer.Add(status_label, 0, wx.ALL, 5)
        status_sizer.Add(self.status_text, 0, wx.ALL, 5)
        
        status_panel.SetSizer(status_sizer)
        
        # 组装右侧面板
        right_sizer.Add(control_label, 0, wx.ALL, 5)
        right_sizer.Add(control_buttons_panel, 0, wx.EXPAND | wx.ALL, 5)
        right_sizer.Add(current_info_panel, 1, wx.EXPAND | wx.ALL, 5)
        right_sizer.Add(status_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        right_panel.SetSizer(right_sizer)
        
        # 组装主内容区域
        content_sizer.Add(left_panel, 2, wx.EXPAND | wx.ALL, 5)
        content_sizer.Add(right_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        content_panel.SetSizer(content_sizer)
        
        # 组装主面板
        main_sizer.Add(toolbar_panel, 0, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(content_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        main_panel.SetSizer(main_sizer)
        
        # 初始状态设置
        self.update_button_states()
    
    def create_menu(self):
        """创建菜单栏"""
        menubar = wx.MenuBar()
        
        # 文件菜单
        file_menu = wx.Menu()
        file_menu.Append(wx.ID_OPEN, "打开JSON文件\tCtrl+O")
        file_menu.AppendSeparator()
        file_menu.Append(wx.ID_EXIT, "退出\tCtrl+Q")
        
        # 工具菜单
        tools_menu = wx.Menu()
        
        # 模型选择子菜单
        model_menu = wx.Menu()
        self.model_menu_items = {}  # 存储模型菜单项
        
        # 动态生成模型菜单项
        available_models = self.tts_engine.get_available_models()
        for model_key, model_info in available_models.items():
            model_name = f"{model_info['name']} ({model_info['speakers']}个说话人)"
            menu_item = model_menu.AppendRadioItem(wx.ID_ANY, model_name)
            self.model_menu_items[model_key] = menu_item
            
            # 默认选择当前模型
            if model_key == self.tts_engine.model_type:
                menu_item.Check(True)
        
        tools_menu.AppendSubMenu(model_menu, "模型选择")
        tools_menu.AppendSeparator()
        tts_settings_item = tools_menu.Append(wx.ID_PREFERENCES, "TTS设置\tCtrl+,")
        
        # 确保TTS设置菜单项是启用的
        tts_settings_item.Enable(True)
        self.logger.info("TTS设置菜单项已创建并启用")
        
        # 帮助菜单
        help_menu = wx.Menu()
        help_menu.Append(wx.ID_ABOUT, "关于")
        
        menubar.Append(file_menu, "文件")
        menubar.Append(tools_menu, "工具")
        menubar.Append(help_menu, "帮助")
        
        self.SetMenuBar(menubar)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.statusbar = self.CreateStatusBar()
        self.statusbar.SetStatusText("就绪")
    
    def _init_audio_system(self):
        """初始化音频系统，包含错误处理和备用方案"""
        try:
            # 尝试使用默认设置初始化pygame音频
            pygame.mixer.init()
            self.audio_initialized = True
            self.logger.info("音频系统初始化成功")
        except pygame.error as e:
            self.logger.warning(f"默认音频初始化失败: {e}")
            
            # 尝试备用音频设置
            audio_configs = [
                # 配置1: 降低采样率和缓冲区大小
                {'frequency': 22050, 'size': -16, 'channels': 2, 'buffer': 512},
                # 配置2: 更低的采样率
                {'frequency': 16000, 'size': -16, 'channels': 2, 'buffer': 1024},
                # 配置3: 单声道
                {'frequency': 22050, 'size': -16, 'channels': 1, 'buffer': 512},
                # 配置4: 最基本配置
                {'frequency': 11025, 'size': -16, 'channels': 1, 'buffer': 2048}
            ]
            
            for i, config in enumerate(audio_configs):
                try:
                    pygame.mixer.quit()  # 清理之前的初始化
                    pygame.mixer.init(**config)
                    self.audio_initialized = True
                    self.logger.info(f"音频系统使用备用配置{i+1}初始化成功: {config}")
                    break
                except pygame.error as e:
                    self.logger.warning(f"备用音频配置{i+1}失败: {e}")
                    continue
            
            if not self.audio_initialized:
                # 所有音频配置都失败，使用无音频模式
                self.logger.error("所有音频配置都失败，将以无音频模式运行")
                wx.MessageBox(
                    "音频系统初始化失败，应用程序将以无音频模式运行。\n"
                    "您仍然可以生成音频文件，但无法直接播放。\n\n"
                    "建议检查音频设备设置或重启应用程序。",
                    "音频初始化警告",
                    wx.OK | wx.ICON_WARNING
                )
    
    def bind_events(self):
        """绑定事件"""
        # 按钮事件
        self.load_btn.Bind(wx.EVT_BUTTON, self.on_load_file)
        self.config_btn.Bind(wx.EVT_BUTTON, self.on_tts_settings)
        
        self.play_btn.Bind(wx.EVT_BUTTON, self.on_play)
        self.pause_btn.Bind(wx.EVT_BUTTON, self.on_pause)
        self.stop_btn.Bind(wx.EVT_BUTTON, self.on_stop)
        self.next_btn.Bind(wx.EVT_BUTTON, self.on_next)
        

        
        # 列表选择事件
        self.sentences_listctrl.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_sentence_selected)
        
        # 菜单事件
        self.Bind(wx.EVT_MENU, self.on_load_file, id=wx.ID_OPEN)
        self.Bind(wx.EVT_MENU, self.on_exit, id=wx.ID_EXIT)
        self.Bind(wx.EVT_MENU, self.on_about, id=wx.ID_ABOUT)
        self.Bind(wx.EVT_MENU, self.on_tts_settings, id=wx.ID_PREFERENCES)
        
        # 模型选择菜单事件
        for model_key, menu_item in self.model_menu_items.items():
            self.Bind(wx.EVT_MENU, lambda event, key=model_key: self.on_model_changed(event, key), menu_item)
        
        # 窗口关闭事件
        self.Bind(wx.EVT_CLOSE, self.on_close)
    
    def init_tts(self):
        """初始化TTS引擎"""
        try:
            # 在后台线程中初始化TTS引擎
            def init_tts_thread():
                try:
                    success = self.tts_engine.initialize()
                    wx.CallAfter(self.on_tts_init_complete, success)
                except Exception as e:
                    wx.CallAfter(self.on_tts_init_complete, False, str(e))
            
            # 启动初始化线程
            threading.Thread(target=init_tts_thread, daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"启动TTS初始化失败: {e}")
    
    def on_tts_init_complete(self, success, error_msg=None):
        """TTS初始化完成回调"""
        if success:
            self.logger.info("TTS引擎初始化成功")
            self.tts_status_label.SetLabel("TTS状态: 已就绪")
            self.tts_status_label.SetForegroundColour(wx.Colour(0, 128, 0))  # 绿色
            
            self.update_button_states()
        else:
            error_text = f"TTS引擎初始化失败: {error_msg}" if error_msg else "TTS引擎初始化失败"
            self.logger.error(error_text)
            self.tts_status_label.SetLabel("TTS状态: 初始化失败")
            self.tts_status_label.SetForegroundColour(wx.Colour(255, 0, 0))  # 红色
            wx.MessageBox(error_text, "TTS初始化失败", wx.OK | wx.ICON_ERROR)
    
    def on_load_file(self, event):
        """加载JSON文件"""
        with wx.FileDialog(self, "选择JSON文件",
                          wildcard="JSON files (*.json)|*.json",
                          style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as fileDialog:
            
            if fileDialog.ShowModal() == wx.ID_CANCEL:
                return
            
            pathname = fileDialog.GetPath()
            try:
                self.load_json_text(pathname)
            except Exception as e:
                wx.MessageBox(f"加载文件失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def load_json_text(self, file_path: str) -> bool:
        """
        从JSON文件加载长句文本
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            bool: 加载是否成功
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 解析句子列表
            sentences = []
            dialogue_data = []
            
            if isinstance(data, list):
                # 检查是否是对话格式（包含id和text字段的对象数组）
                if data and isinstance(data[0], dict) and 'text' in data[0]:
                    # 对话格式：[{"id": 1, "text": "..."}, ...]
                    for item in data:
                        if 'text' in item and item['text'].strip():
                            sentences.append(str(item['text']))
                            dialogue_data.append({
                                'id': item.get('id', len(dialogue_data) + 1),
                                'text': str(item['text'])
                            })
                elif data and isinstance(data[0], dict) and 'content' in data[0]:
                    # 内容格式：[{"id": 1, "content": "..."}, ...]
                    for item in data:
                        if 'content' in item and item['content'].strip():
                            sentences.append(str(item['content']))
                            dialogue_data.append({
                                'id': item.get('id', len(dialogue_data) + 1),
                                'text': str(item['content'])
                            })
                else:
                    # 简单字符串数组
                    for i, item in enumerate(data):
                        if str(item).strip():
                            sentences.append(str(item))
                            dialogue_data.append({
                                'id': i + 1,
                                'text': str(item)
                            })
            elif isinstance(data, dict):
                # 如果是字典，尝试从常见字段提取句子
                if 'sentences' in data:
                    for i, item in enumerate(data['sentences']):
                        sentences.append(str(item))
                        dialogue_data.append({
                            'id': i + 1,
                            'text': str(item)
                        })
                elif 'dialogues' in data:
                    # 对话数据格式
                    dialogues = data['dialogues']
                    if isinstance(dialogues, list):
                        for item in dialogues:
                            if isinstance(item, dict):
                                text = str(item.get('text', item.get('content', '')))
                                if text.strip():
                                    sentences.append(text)
                                    dialogue_data.append({
                                        'id': item.get('id', len(dialogue_data) + 1),
                                        'text': text
                                    })
                elif 'text' in data:
                    # 如果是单个文本，按句号分割
                    text = str(data['text'])
                    split_sentences = [s.strip() for s in text.split('.') if s.strip()]
                    for i, s in enumerate(split_sentences):
                        sentences.append(s)
                        dialogue_data.append({
                            'id': i + 1,
                            'text': s
                        })
                elif 'content' in data:
                    content = str(data['content'])
                    split_sentences = [s.strip() for s in content.split('.') if s.strip()]
                    for i, s in enumerate(split_sentences):
                        sentences.append(s)
                        dialogue_data.append({
                            'id': i + 1,
                            'text': s
                        })
                else:
                    # 尝试提取所有字符串值
                    for i, v in enumerate(data.values()):
                        if isinstance(v, str) and len(str(v).strip()) > 0:
                            sentences.append(str(v))
                            dialogue_data.append({
                                'id': i + 1,
                                'text': str(v)
                            })
            
            if not sentences:
                wx.MessageBox("JSON文件中未找到有效的句子内容", "错误", wx.OK | wx.ICON_ERROR)
                return False
            
            # 更新句子列表
            self.sentences = sentences
            self.dialogue_data = dialogue_data
            self.current_sentence_index = 0
            self.selected_sentence_index = 0
            self.audio_cache = {}

            # 更新UI
            self.update_sentences_list()
            self.update_current_text()
            self.update_progress()
            self.update_button_states()

            self.statusbar.SetStatusText(f"已加载 {len(sentences)} 个句子")
            self.logger.info(f"成功加载 {len(sentences)} 个句子")
            
            # 询问是否进行预合成
            if len(sentences) > 1:
                dlg = wx.MessageDialog(
                    self,
                    f"已加载 {len(sentences)} 个句子。\n\n是否要预合成所有对话的语音？\n这将提前生成所有音频文件，播放时更加流畅。",
                    "预合成语音",
                    wx.YES_NO | wx.ICON_QUESTION
                )
                
                if dlg.ShowModal() == wx.ID_YES:
                    wx.CallAfter(self.start_presynthesize_all)
                dlg.Destroy()
            
            return True
            
        except json.JSONDecodeError as e:
            wx.MessageBox(f"JSON文件格式错误: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
            return False
        except Exception as e:
            wx.MessageBox(f"加载文件时出错: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
            self.logger.error(f"加载JSON文件失败: {str(e)}")
            return False
    
    def update_sentences_list(self):
        """更新句子列表显示"""
        self.sentences_listctrl.DeleteAllItems()
        
        for i, sentence in enumerate(self.sentences):
            index = self.sentences_listctrl.InsertItem(i, str(i + 1))
            
            # 显示ID（如果有对话数据）
            if i < len(self.dialogue_data):
                dialogue_id = str(self.dialogue_data[i].get('id', i + 1))
            else:
                dialogue_id = str(i + 1)
            self.sentences_listctrl.SetItem(index, 1, dialogue_id)
            
            # 显示句子内容（截断长句子）
            display_text = sentence[:80] + '...' if len(sentence) > 80 else sentence
            self.sentences_listctrl.SetItem(index, 2, display_text)
            
            # 高亮当前播放的句子
            if i == self.current_sentence_index:
                self.sentences_listctrl.SetItemBackgroundColour(index, wx.Colour(173, 216, 230))  # 浅蓝色
            else:
                self.sentences_listctrl.SetItemBackgroundColour(index, wx.Colour(255, 255, 255))  # 白色
    
    def update_current_text(self):
        """更新当前句子显示"""
        if self.sentences and 0 <= self.selected_sentence_index < len(self.sentences):
            current_sentence = self.sentences[self.selected_sentence_index]
            self.current_text.SetValue(f"第 {self.selected_sentence_index + 1} 句:\n\n{current_sentence}")
        else:
            self.current_text.SetValue("请先加载JSON文件...")
    
    def update_progress(self):
        """更新进度显示"""
        if self.sentences:
            total = len(self.sentences)
            current = self.current_sentence_index + 1
            progress = (current / total) * 100 if total > 0 else 0
            self.progress_label.SetLabel(f"进度: {current} / {total} ({progress:.1f}%)")
        else:
            self.progress_label.SetLabel("进度: 0 / 0 (0.0%)")
    
    def update_button_states(self):
        """更新按钮状态"""
        has_sentences = bool(self.sentences)
        has_tts = self.tts_engine.voice is not None
        
        # TTS配置按钮在TTS引擎存在时就可以使用
        self.config_btn.Enable(hasattr(self, 'tts_engine') and self.tts_engine is not None)
        
        self.play_btn.Enable(has_sentences and has_tts and not self.is_playing)
        self.pause_btn.Enable(self.is_playing)
        self.stop_btn.Enable(self.is_playing)
        self.next_btn.Enable(has_sentences and has_tts)
    
    def on_sentence_selected(self, event):
        """句子选择事件"""
        self.selected_sentence_index = event.GetIndex()
        self.update_current_text()
    
    def on_play(self, event):
        """播放按钮事件"""
        if not self.sentences or not hasattr(self.tts_engine, 'voice') or not self.tts_engine.voice:
            return
        
        # 从选中的句子开始播放
        self.current_sentence_index = self.selected_sentence_index
        self.is_playing = True
        self.update_button_states()
        self.update_sentences_list()
        
        # 在后台线程中播放
        thread = threading.Thread(target=self.play_current_sentence)
        thread.daemon = True
        thread.start()
    
    def play_current_sentence(self):
        """播放当前句子"""
        if self.current_sentence_index >= len(self.sentences):
            wx.CallAfter(self.on_playback_finished)
            return
        
        current_sentence = self.sentences[self.current_sentence_index]
        wx.CallAfter(self.update_status, f"正在播放第 {self.current_sentence_index + 1} 句")
        
        try:
            # 生成音频
            audio_path = self.generate_sentence_audio(current_sentence, self.current_sentence_index)
            
            if audio_path:
                # 检查音频系统是否初始化
                if not self.audio_initialized:
                    wx.CallAfter(self.update_status, f"音频已生成: {audio_path} (无音频播放)")
                    wx.CallAfter(self.on_sentence_finished)
                    return
                
                # 播放音频
                try:
                    pygame.mixer.music.load(audio_path)
                    pygame.mixer.music.play()
                except Exception as e:
                    print(f"直接播放失败: {e}，尝试格式转换...")
                    try:
                        converted_file = self._convert_audio_for_playback(audio_path)
                        if converted_file:
                            pygame.mixer.music.load(converted_file)
                            pygame.mixer.music.play()
                            print("音频格式转换后播放成功")
                        else:
                            print("音频格式转换失败")
                            return
                    except Exception as e2:
                        print(f"音频播放失败: {e2}")
                        return
                
                # 等待播放完成
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                    if not self.is_playing:  # 检查是否被停止
                        pygame.mixer.music.stop()
                        return
                
                # 播放完成后自动暂停
                wx.CallAfter(self.on_sentence_finished)
            else:
                wx.CallAfter(self.on_playback_error, f"第 {self.current_sentence_index + 1} 句音频生成失败")
                
        except Exception as e:
            wx.CallAfter(self.on_playback_error, f"播放出错: {str(e)}")
    
    def generate_sentence_audio(self, sentence: str, sentence_index: int) -> Optional[str]:
        """
        为单个句子生成音频
        
        Args:
            sentence: 句子文本
            sentence_index: 句子索引
            
        Returns:
            str: 音频文件路径，失败返回None
        """
        try:
            # 使用当前选择的说话人
            speaker_id = self.current_speaker_id
            
            # 检查缓存（包含说话人ID）
            cache_key = f"sentence_{sentence_index}_speaker_{speaker_id}"
            if cache_key in self.audio_cache:
                return self.audio_cache[cache_key]
            
            # 生成音频
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                output_path = temp_file.name
            
            success = self.tts_engine.synthesize(
                text=sentence,
                speaker_id=speaker_id,
                output_file=output_path
            )
            
            if success and os.path.exists(output_path):
                # 缓存音频文件路径
                self.audio_cache[cache_key] = output_path
                self.logger.info(f"句子 {sentence_index + 1} 音频生成成功 (说话人: {speaker_id})")
                return output_path
            else:
                self.logger.error(f"句子 {sentence_index + 1} 音频生成失败")
                return None
                
        except Exception as e:
            self.logger.error(f"生成句子音频失败: {str(e)}")
            return None
    
    def on_sentence_finished(self):
        """单句播放完成"""
        self.is_playing = False
        self.update_button_states()
        self.update_status(f"第 {self.current_sentence_index + 1} 句播放完成，点击播放继续")
    
    def on_playback_finished(self):
        """全部播放完成"""
        self.is_playing = False
        self.update_button_states()
        self.update_status("所有句子播放完成")
        wx.MessageBox("🎉 所有句子播放完成！", "完成", wx.OK | wx.ICON_INFORMATION)
    
    def on_playback_error(self, error_msg):
        """播放错误"""
        self.is_playing = False
        self.update_button_states()
        self.update_status(f"播放错误: {error_msg}")
        wx.MessageBox(f"播放错误: {error_msg}", "错误", wx.OK | wx.ICON_ERROR)
    
    def _convert_audio_for_playback(self, file_path):
        """转换音频文件为pygame兼容的格式"""
        try:
            from pydub import AudioSegment
            import tempfile
            import os
            
            # 检测文件格式
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.mp3':
                # 转换MP3到WAV
                audio = AudioSegment.from_mp3(file_path)
                temp_fd, temp_wav = tempfile.mkstemp(suffix='.wav', prefix='converted_')
                os.close(temp_fd)
                audio.export(temp_wav, format="wav")
                return temp_wav
            elif file_ext in ['.m4a', '.aac']:
                # 转换其他格式到WAV
                audio = AudioSegment.from_file(file_path)
                temp_fd, temp_wav = tempfile.mkstemp(suffix='.wav', prefix='converted_')
                os.close(temp_fd)
                audio.export(temp_wav, format="wav")
                return temp_wav
            else:
                # 已经是WAV或其他pygame支持的格式
                return None
                
        except Exception as e:
            print(f"音频格式转换失败: {str(e)}")
            return None
    
    def update_status(self, message):
        """更新状态显示"""
        self.status_text.SetLabel(message)
        self.statusbar.SetStatusText(message)
    
    def start_presynthesize_all(self):
        """开始预合成所有句子的语音"""
        if not self.sentences:
            return
        
        # 创建进度对话框
        self.presynth_progress = wx.ProgressDialog(
            "预合成语音",
            "正在预合成语音文件，请稍候...",
            maximum=len(self.sentences),
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE | wx.PD_CAN_ABORT
        )
        
        # 在后台线程中执行预合成
        import threading
        self.presynth_thread = threading.Thread(target=self._presynthesize_worker)
        self.presynth_thread.daemon = True
        self.presynth_thread.start()
    
    def _presynthesize_worker(self):
        """预合成工作线程"""
        try:
            total_sentences = len(self.sentences)
            success_count = 0
            
            for i, sentence in enumerate(self.sentences):
                # 检查是否被取消
                if hasattr(self, 'presynth_cancelled') and self.presynth_cancelled:
                    break
                
                # 更新进度
                wx.CallAfter(self._update_presynth_progress, i, sentence)
                
                # 生成音频（如果缓存中没有）
                cache_key = f"sentence_{i}_speaker_{self.current_speaker_id}"
                if cache_key not in self.audio_cache:
                    audio_path = self.generate_sentence_audio(sentence, i)
                    if audio_path:
                        success_count += 1
                        self.logger.info(f"预合成完成: 第{i+1}句")
                    else:
                        self.logger.warning(f"预合成失败: 第{i+1}句")
                else:
                    success_count += 1
                    self.logger.info(f"使用缓存: 第{i+1}句")
            
            # 预合成完成
            wx.CallAfter(self._on_presynthesize_completed, success_count, total_sentences)
            
        except Exception as e:
            self.logger.error(f"预合成过程出错: {str(e)}")
            wx.CallAfter(self._on_presynthesize_error, str(e))
    
    def _update_presynth_progress(self, current_index, current_sentence):
        """更新预合成进度"""
        if hasattr(self, 'presynth_progress'):
            message = f"正在合成第 {current_index + 1} 句: {current_sentence[:30]}..."
            keep_going, skip = self.presynth_progress.Update(current_index, message)
            
            if not keep_going:
                # 用户点击了取消
                self.presynth_cancelled = True
    
    def _on_presynthesize_completed(self, success_count, total_count):
        """预合成完成回调"""
        if hasattr(self, 'presynth_progress'):
            self.presynth_progress.Destroy()
            delattr(self, 'presynth_progress')
        
        if hasattr(self, 'presynth_cancelled') and self.presynth_cancelled:
            wx.MessageBox("预合成已取消", "提示", wx.OK | wx.ICON_INFORMATION)
            delattr(self, 'presynth_cancelled')
        else:
            wx.MessageBox(
                f"预合成完成！\n\n成功: {success_count}/{total_count} 个句子\n现在可以开始播放对话了。",
                "预合成完成",
                wx.OK | wx.ICON_INFORMATION
            )
        
        self.update_status(f"预合成完成: {success_count}/{total_count} 个句子")
        self.logger.info(f"预合成完成: {success_count}/{total_count}")
    
    def _on_presynthesize_error(self, error_msg):
        """预合成错误回调"""
        if hasattr(self, 'presynth_progress'):
            self.presynth_progress.Destroy()
            delattr(self, 'presynth_progress')
        
        wx.MessageBox(f"预合成过程中出现错误:\n{error_msg}", "错误", wx.OK | wx.ICON_ERROR)
        self.update_status("预合成失败")
    
    def on_pause(self, event):
        """暂停按钮事件"""
        self.is_playing = False
        if self.audio_initialized:
            pygame.mixer.music.stop()
        self.update_button_states()
        self.update_status("已暂停")
    
    def on_stop(self, event):
        """停止按钮事件"""
        self.is_playing = False
        if self.audio_initialized:
            pygame.mixer.music.stop()
        self.current_sentence_index = self.selected_sentence_index
        self.update_button_states()
        self.update_sentences_list()
        self.update_progress()
        self.update_status("已停止")
    
    def on_next(self, event):
        """下一句按钮事件"""
        if self.current_sentence_index < len(self.sentences) - 1:
            self.current_sentence_index += 1
            self.selected_sentence_index = self.current_sentence_index
            
            # 更新选择
            self.sentences_listctrl.Select(self.selected_sentence_index)
            self.update_current_text()
            self.update_sentences_list()
            self.update_progress()
            
            if self.is_playing:
                # 如果正在播放，继续播放下一句
                thread = threading.Thread(target=self.play_current_sentence)
                thread.daemon = True
                thread.start()
        else:
            # 播放完所有句子
            self.on_playback_finished()
    
    def on_about(self, event):
        """关于对话框"""
        info = wx.adv.AboutDialogInfo()
        info.SetName("长句TTS播放器")
        info.SetVersion("1.0.0")
        info.SetDescription("专业的长句文本TTS播放工具\n支持JSON文件导入，逐句播放和交互式控制")
        info.SetCopyright("(C) 2024")
        info.AddDeveloper("VoiceCommand-KWS工具集")
        
        wx.adv.AboutBox(info)
    
    def on_exit(self, event):
        """退出程序"""
        self.Close()
    
    def on_model_changed(self, event, model_key):
        """模型切换事件处理"""
        # 获取模型信息
        available_models = self.tts_engine.get_available_models()
        if model_key not in available_models:
            self.logger.error(f"未知的模型类型: {model_key}")
            return
        
        model_info = available_models[model_key]
        model_name = model_info['name']
        
        self.logger.info(f"切换到模型: {model_name}")
        self.update_status(f"正在切换到 {model_name}...")
        
        def switch_model():
            try:
                success = self.tts_engine.set_model_type(model_key)
                if success:
                    # 重新初始化TTS引擎
                    if self.tts_engine.voice is not None:
                        self.tts_engine.voice = None
                        init_success = self.tts_engine.initialize()
                        if init_success:
                            wx.CallAfter(self.update_status, f"已切换到 {model_name}")
                        else:
                            wx.CallAfter(self.update_status, f"模型切换失败: 初始化失败")
                    else:
                        wx.CallAfter(self.update_status, f"已切换到 {model_name}")
                else:
                    wx.CallAfter(self.update_status, f"模型切换失败: 设置失败")
            except Exception as e:
                wx.CallAfter(self.update_status, f"模型切换失败: {str(e)}")
                self.logger.error(f"模型切换失败: {str(e)}")
        
        threading.Thread(target=switch_model, daemon=True).start()
    
    def on_tts_settings(self, event):
        """打开TTS设置对话框"""
        self.logger.info("TTS设置菜单被点击")
        
        if not hasattr(self, 'tts_engine'):
            self.logger.warning("TTS引擎未初始化")
            wx.MessageBox("TTS引擎未初始化", "警告", wx.OK | wx.ICON_WARNING)
            return
        
        self.logger.info("TTS引擎已初始化，创建配置对话框")
        try:
            dialog = TTSConfigDialog(self, self.tts_engine)
            self.logger.info("配置对话框创建成功，显示对话框")
            if dialog.ShowModal() == wx.ID_OK:
                self.logger.info(f"TTS配置已更新: 说话人ID={self.current_speaker_id}")
            dialog.Destroy()
        except Exception as e:
            self.logger.error(f"创建或显示TTS配置对话框时出错: {str(e)}")
            wx.MessageBox(f"打开TTS设置时出错: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_close(self, event):
        """窗口关闭事件"""
        # 停止播放
        if self.is_playing and self.audio_initialized:
            pygame.mixer.music.stop()
        
        # 清理临时音频文件
        for audio_path in self.audio_cache.values():
            try:
                if os.path.exists(audio_path):
                    os.unlink(audio_path)
            except Exception as e:
                self.logger.warning(f"清理临时文件失败: {str(e)}")
        
        # 关闭pygame
        if self.audio_initialized:
            pygame.mixer.quit()
        
        self.Destroy()

class TTSConfigDialog(wx.Dialog):
    """TTS配置对话框"""
    
    def __init__(self, parent, tts_engine):
        super().__init__(parent, title="TTS配置", size=(650, 600))  # 增加默认尺寸以容纳所有内容
        self.tts_engine = tts_engine
        self.parent_frame = parent
        
        # 初始化配置
        # 优先从tts_engine获取engine_type，如果没有则从parent获取，最后默认为piper
        self.engine_type = getattr(tts_engine, 'engine_type', getattr(parent, 'engine_type', 'piper'))
        
        # 初始化当前说话人ID，从父窗口获取
        self.current_speaker_id = getattr(parent, 'current_speaker_id', 0)
        
        # 设置最小尺寸，确保所有内容都能正常显示
        self.SetMinSize((550, 500))
        
        # 设置最大尺寸，防止对话框过大
        self.SetMaxSize((800, 700))
        
        self.create_ui()
        self.bind_events()
        self.init_ui_state()
        
        # 居中显示
        self.CenterOnParent()
    
    def create_ui(self):
        """创建UI"""
        # 使用滚动面板确保所有内容可见
        from wx.lib.scrolledpanel import ScrolledPanel
        panel = ScrolledPanel(self)
        panel.SetupScrolling(scroll_x=False, scroll_y=True)  # 只允许垂直滚动
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title_label = wx.StaticText(panel, label="🔧 TTS配置")
        title_font = wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        
        # TTS引擎选择
        engine_box = wx.StaticBox(panel, label="TTS引擎")
        engine_sizer = wx.StaticBoxSizer(engine_box, wx.VERTICAL)
        
        engine_panel = wx.Panel(panel)
        engine_panel_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.piper_radio = wx.RadioButton(engine_panel, label="Piper TTS", style=wx.RB_GROUP)
        self.elevenlabs_radio = wx.RadioButton(engine_panel, label="ElevenLabs TTS")
        self.azure_radio = wx.RadioButton(engine_panel, label="Azure TTS")
        
        # 根据ElevenLabs可用性设置状态
        if not ELEVENLABS_AVAILABLE:
            self.elevenlabs_radio.Enable(False)
            self.elevenlabs_radio.SetToolTip("ElevenLabs TTS 不可用")
        
        # 根据Azure可用性设置状态
        if not AZURE_AVAILABLE:
            self.azure_radio.Enable(False)
            self.azure_radio.SetToolTip("Azure TTS 不可用")
        
        engine_panel_sizer.Add(self.piper_radio, 0, wx.ALL, 5)
        engine_panel_sizer.Add(self.elevenlabs_radio, 0, wx.ALL, 5)
        engine_panel_sizer.Add(self.azure_radio, 0, wx.ALL, 5)
        engine_panel.SetSizer(engine_panel_sizer)
        
        engine_sizer.Add(engine_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # Piper TTS配置
        self.piper_panel = wx.Panel(panel)
        self.piper_box = wx.StaticBox(self.piper_panel, label="Piper TTS配置")
        piper_sizer = wx.StaticBoxSizer(self.piper_box, wx.VERTICAL)
        
        # 说话人ID选择
        speaker_panel = wx.Panel(self.piper_panel)
        speaker_sizer = wx.BoxSizer(wx.HORIZONTAL)
        speaker_sizer.Add(wx.StaticText(speaker_panel, label="说话人ID:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        
        # 获取说话人范围
        min_speaker, max_speaker = self.tts_engine.get_speaker_range()
        self.speaker_spin = wx.SpinCtrl(speaker_panel, value=str(self.current_speaker_id), 
                                       min=min_speaker, max=max_speaker, size=(100, -1))
        speaker_sizer.Add(self.speaker_spin, 0, wx.ALL, 5)
        
        # 说话人范围信息
        range_info = wx.StaticText(speaker_panel, label=f"(范围: {min_speaker}-{max_speaker})")
        speaker_sizer.Add(range_info, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        
        speaker_panel.SetSizer(speaker_sizer)
        piper_sizer.Add(speaker_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 设置Piper面板的布局器
        self.piper_panel.SetSizer(piper_sizer)
        
        # ElevenLabs配置（将在后面添加到布局中）
        self.elevenlabs_panel = wx.Panel(panel)
        self.elevenlabs_box = wx.StaticBox(self.elevenlabs_panel, label="ElevenLabs配置")
        elevenlabs_sizer = wx.StaticBoxSizer(self.elevenlabs_box, wx.VERTICAL)
        
        # API密钥配置
        api_panel = wx.Panel(self.elevenlabs_panel)
        api_panel_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # API密钥标签
        api_label_panel = wx.Panel(api_panel)
        api_label_sizer = wx.BoxSizer(wx.HORIZONTAL)
        api_label_sizer.Add(wx.StaticText(api_label_panel, label="API密钥:"), 0, wx.ALIGN_CENTER_VERTICAL)
        api_label_panel.SetSizer(api_label_sizer)
        api_panel_sizer.Add(api_label_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # API密钥输入和测试按钮
        api_input_panel = wx.Panel(api_panel)
        api_input_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.api_key_text = wx.TextCtrl(api_input_panel, style=wx.TE_PASSWORD)
        self.api_key_text.SetMinSize((200, -1))  # 设置最小宽度而不是固定宽度
        api_input_sizer.Add(self.api_key_text, 1, wx.EXPAND | wx.RIGHT, 10)
        
        self.test_api_btn = wx.Button(api_input_panel, label="测试连接")
        api_input_sizer.Add(self.test_api_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        
        api_input_panel.SetSizer(api_input_sizer)
        api_panel_sizer.Add(api_input_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        api_panel.SetSizer(api_panel_sizer)
        elevenlabs_sizer.Add(api_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 说话人选择配置
        voice_panel = wx.Panel(self.elevenlabs_panel)
        voice_panel_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 说话人标签
        voice_label_panel = wx.Panel(voice_panel)
        voice_label_sizer = wx.BoxSizer(wx.HORIZONTAL)
        voice_label_sizer.Add(wx.StaticText(voice_label_panel, label="说话人:"), 0, wx.ALIGN_CENTER_VERTICAL)
        voice_label_panel.SetSizer(voice_label_sizer)
        voice_panel_sizer.Add(voice_label_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 说话人选择下拉框
        voice_choice_panel = wx.Panel(voice_panel)
        voice_choice_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.voice_choice = wx.Choice(voice_choice_panel)
        self.voice_choice.SetMinSize((200, -1))  # 设置最小宽度
        voice_choice_sizer.Add(self.voice_choice, 1, wx.EXPAND)
        
        voice_choice_panel.SetSizer(voice_choice_sizer)
        voice_panel_sizer.Add(voice_choice_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        # 操作按钮区域
        voice_buttons_panel = wx.Panel(voice_panel)
        voice_buttons_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.refresh_voices_btn = wx.Button(voice_buttons_panel, label="刷新列表")
        voice_buttons_sizer.Add(self.refresh_voices_btn, 0, wx.RIGHT, 10)
        
        self.preview_voice_btn = wx.Button(voice_buttons_panel, label="预览")
        voice_buttons_sizer.Add(self.preview_voice_btn, 0)
        
        # 添加弹性空间，让按钮居左对齐
        voice_buttons_sizer.AddStretchSpacer()
        
        voice_buttons_panel.SetSizer(voice_buttons_sizer)
        voice_panel_sizer.Add(voice_buttons_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        # 说话人信息显示
        self.voice_info_label = wx.StaticText(voice_panel, label="请先设置API密钥并刷新说话人列表")
        voice_panel_sizer.Add(self.voice_info_label, 0, wx.ALL, 5)
        
        voice_panel.SetSizer(voice_panel_sizer)
        elevenlabs_sizer.Add(voice_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 设置ElevenLabs面板的布局器
        self.elevenlabs_panel.SetSizer(elevenlabs_sizer)
        
        # Azure TTS配置
        self.azure_panel = wx.Panel(panel)
        self.azure_box = wx.StaticBox(self.azure_panel, label="Azure TTS配置")
        azure_sizer = wx.StaticBoxSizer(self.azure_box, wx.VERTICAL)
        
        # 订阅密钥配置
        key_panel = wx.Panel(self.azure_panel)
        key_sizer = wx.BoxSizer(wx.HORIZONTAL)
        key_sizer.Add(wx.StaticText(key_panel, label="订阅密钥:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.azure_subscription_key = wx.TextCtrl(key_panel, style=wx.TE_PASSWORD, size=(200, -1))
        key_sizer.Add(self.azure_subscription_key, 1, wx.EXPAND | wx.ALL, 5)
        key_panel.SetSizer(key_sizer)
        azure_sizer.Add(key_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 区域配置
        region_panel = wx.Panel(self.azure_panel)
        region_sizer = wx.BoxSizer(wx.HORIZONTAL)
        region_sizer.Add(wx.StaticText(region_panel, label="区域:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.azure_region = wx.TextCtrl(region_panel, size=(200, -1))
        region_sizer.Add(self.azure_region, 1, wx.EXPAND | wx.ALL, 5)
        region_panel.SetSizer(region_sizer)
        azure_sizer.Add(region_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 语音选择
        azure_voice_panel = wx.Panel(self.azure_panel)
        azure_voice_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 语音选择标题
        azure_voice_sizer.Add(wx.StaticText(azure_voice_panel, label="语音选择:"), 0, wx.ALL, 5)
        
        # 语音列表
        self.azure_voice_choice = wx.Choice(azure_voice_panel, size=(300, -1))
        azure_voice_sizer.Add(self.azure_voice_choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        # 语音操作按钮
        azure_voice_buttons_panel = wx.Panel(azure_voice_panel)
        azure_voice_buttons_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.azure_test_btn = wx.Button(azure_voice_buttons_panel, label="测试连接")
        azure_voice_buttons_sizer.Add(self.azure_test_btn, 0, wx.RIGHT, 10)
        
        self.azure_refresh_voices_btn = wx.Button(azure_voice_buttons_panel, label="刷新语音")
        azure_voice_buttons_sizer.Add(self.azure_refresh_voices_btn, 0, wx.RIGHT, 10)
        
        self.azure_preview_voice_btn = wx.Button(azure_voice_buttons_panel, label="预览语音")
        azure_voice_buttons_sizer.Add(self.azure_preview_voice_btn, 0)
        
        # 添加弹性空间，让按钮居左对齐
        azure_voice_buttons_sizer.AddStretchSpacer()
        
        azure_voice_buttons_panel.SetSizer(azure_voice_buttons_sizer)
        azure_voice_sizer.Add(azure_voice_buttons_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        # Azure语音信息显示
        self.azure_voice_info = wx.TextCtrl(azure_voice_panel, value="请先设置订阅密钥和区域并测试连接", 
                                          style=wx.TE_MULTILINE | wx.TE_READONLY, size=(300, 80))
        azure_voice_sizer.Add(self.azure_voice_info, 0, wx.EXPAND | wx.ALL, 5)
        
        # 语音风格选择
        style_panel = wx.Panel(azure_voice_panel)
        style_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 风格选择标题
        style_sizer.Add(wx.StaticText(style_panel, label="语音风格:"), 0, wx.ALL, 5)
        
        # 风格列表
        self.azure_style_choice = wx.Choice(style_panel, size=(300, -1))
        style_sizer.Add(self.azure_style_choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 5)
        
        # 风格描述
        self.azure_style_info = wx.StaticText(style_panel, label="选择语音后将显示可用风格")
        style_sizer.Add(self.azure_style_info, 0, wx.ALL, 5)
        
        style_panel.SetSizer(style_sizer)
        azure_voice_sizer.Add(style_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 语音个性化标签显示
        personality_panel = wx.Panel(azure_voice_panel)
        personality_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 个性化标签标题
        personality_sizer.Add(wx.StaticText(personality_panel, label="语音特性:"), 0, wx.ALL, 5)
        
        # 适用场景
        self.azure_scenarios_label = wx.StaticText(personality_panel, label="适用场景: 未选择语音")
        personality_sizer.Add(self.azure_scenarios_label, 0, wx.ALL, 5)
        
        # 语音个性
        self.azure_personalities_label = wx.StaticText(personality_panel, label="语音个性: 未选择语音")
        personality_sizer.Add(self.azure_personalities_label, 0, wx.ALL, 5)
        
        # 语音详细信息
        self.azure_voice_details = wx.StaticText(personality_panel, label="语音详情: 未选择语音")
        personality_sizer.Add(self.azure_voice_details, 0, wx.ALL, 5)
        
        personality_panel.SetSizer(personality_sizer)
        azure_voice_sizer.Add(personality_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        azure_voice_panel.SetSizer(azure_voice_sizer)
        azure_sizer.Add(azure_voice_panel, 0, wx.EXPAND | wx.ALL, 5)
        
        # 设置Azure面板的布局器
        self.azure_panel.SetSizer(azure_sizer)
        
        # 按钮
        button_panel = wx.Panel(panel)
        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.ok_btn = wx.Button(button_panel, wx.ID_OK, "确定")
        self.cancel_btn = wx.Button(button_panel, wx.ID_CANCEL, "取消")
        
        button_sizer.Add(self.ok_btn, 0, wx.ALL, 5)
        button_sizer.Add(self.cancel_btn, 0, wx.ALL, 5)
        button_panel.SetSizer(button_sizer)
        
        # 主布局
        main_sizer.Add(title_label, 0, wx.ALL | wx.ALIGN_CENTER, 10)
        main_sizer.Add(engine_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        # Piper TTS配置（只在选择Piper引擎时显示）
        main_sizer.Add(self.piper_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        # ElevenLabs配置（只在选择ElevenLabs引擎时显示）
        main_sizer.Add(self.elevenlabs_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        # Azure TTS配置（只在选择Azure引擎时显示）
        main_sizer.Add(self.azure_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        main_sizer.Add(button_panel, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        
        panel.SetSizer(main_sizer)
        
        # 设置对话框的主布局
        dialog_sizer = wx.BoxSizer(wx.VERTICAL)
        dialog_sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(dialog_sizer)
        
        # 设置初始状态
        self.update_mode_display()
    
    def bind_events(self):
        """绑定事件"""
        self.piper_radio.Bind(wx.EVT_RADIOBUTTON, self.on_engine_changed)
        self.elevenlabs_radio.Bind(wx.EVT_RADIOBUTTON, self.on_engine_changed)
        self.azure_radio.Bind(wx.EVT_RADIOBUTTON, self.on_engine_changed)
        self.test_api_btn.Bind(wx.EVT_BUTTON, self.on_test_api)
        self.refresh_voices_btn.Bind(wx.EVT_BUTTON, self.on_refresh_voices)
        self.preview_voice_btn.Bind(wx.EVT_BUTTON, self.on_preview_voice)
        self.voice_choice.Bind(wx.EVT_CHOICE, self.on_voice_changed)
        # Azure事件绑定
        self.azure_test_btn.Bind(wx.EVT_BUTTON, self.on_azure_test)
        self.azure_refresh_voices_btn.Bind(wx.EVT_BUTTON, self.on_azure_refresh_voices)
        self.azure_preview_voice_btn.Bind(wx.EVT_BUTTON, self.on_azure_preview_voice)
        self.azure_voice_choice.Bind(wx.EVT_CHOICE, self.on_azure_voice_changed)
        self.azure_style_choice.Bind(wx.EVT_CHOICE, self.on_azure_style_changed)
        self.ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
        self.cancel_btn.Bind(wx.EVT_BUTTON, self.on_cancel)
    

    
    def init_ui_state(self):
        """初始化UI状态"""
        # 设置引擎选择
        if self.engine_type == "elevenlabs":
            self.elevenlabs_radio.SetValue(True)
        elif self.engine_type == "azure":
            self.azure_radio.SetValue(True)
        else:
            self.piper_radio.SetValue(True)
        
        # 设置API密钥
        if hasattr(self.tts_engine, 'elevenlabs_settings') and self.tts_engine.elevenlabs_settings:
            api_key = self.tts_engine.elevenlabs_settings.get('api_key', '')
            self.api_key_text.SetValue(api_key)
        
        # 初始化ElevenLabs说话人选择
        self.voices_data = []  # 存储说话人数据
        if hasattr(self.tts_engine, 'elevenlabs_settings') and self.tts_engine.elevenlabs_settings:
            selected_voice_id = self.tts_engine.elevenlabs_settings.get('voice_id', '')
            api_key = self.tts_engine.elevenlabs_settings.get('api_key', '')
            if api_key and selected_voice_id:
                # 如果有API密钥和选中的说话人，尝试加载说话人列表
                wx.CallAfter(self.load_voices_list)
        
        # 初始化Azure配置
        if hasattr(self.tts_engine, 'azure_settings'):
            subscription_key = self.tts_engine.azure_settings.get('subscription_key', '')
            region = self.tts_engine.azure_settings.get('region', 'eastus')
            self.azure_subscription_key.SetValue(subscription_key)
            self.azure_region.SetValue(region)
        
        # 更新显示
        self.update_mode_display()
    
    def on_engine_changed(self, event):
        """引擎切换事件"""
        if self.piper_radio.GetValue():
            new_engine_type = "piper"
        elif self.elevenlabs_radio.GetValue():
            new_engine_type = "elevenlabs"
        elif self.azure_radio.GetValue():
            new_engine_type = "azure"
        else:
            # 默认使用piper
            new_engine_type = "piper"
        
        if new_engine_type != self.engine_type:
            self.engine_type = new_engine_type
            
            # 重新创建TTS引擎
            try:
                self.tts_engine = TTSEngine("standard", self.engine_type)
                self.tts_engine.initialize()
                self.update_mode_display()
            except Exception as e:
                wx.MessageBox(f"切换引擎失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
                # 恢复到之前的选择
                if self.engine_type == "piper":
                    self.piper_radio.SetValue(True)
                elif self.engine_type == "elevenlabs":
                    self.elevenlabs_radio.SetValue(True)
                elif self.engine_type == "azure":
                    self.azure_radio.SetValue(True)
        else:
            # 即使引擎类型没有改变，也要更新显示
            self.update_mode_display()
    
    def update_mode_display(self):
        """更新模式显示"""
        # 首先隐藏所有引擎配置区域，避免重叠
        # Piper配置区域
        self.piper_panel.Show(False)
        self.piper_panel.Enable(False)
        self._set_controls_enabled(self.piper_panel, False)
        
        # ElevenLabs配置区域
        self.elevenlabs_panel.Show(False)
        self.elevenlabs_panel.Enable(False)
        self._set_controls_enabled(self.elevenlabs_panel, False)
        
        # Azure配置区域
        self.azure_panel.Show(False)
        self.azure_panel.Enable(False)
        self._set_controls_enabled(self.azure_panel, False)
        
        # 强制刷新布局，确保隐藏的控件完全消失
        self.Layout()
        self.Refresh()
        
        # 然后根据选中的引擎显示对应的配置区域
        if self.piper_radio.GetValue():
            # 显示Piper配置
            self.piper_panel.Show(True)
            self.piper_panel.Enable(True)
            self._set_controls_enabled(self.piper_panel, True)
            
        elif self.elevenlabs_radio.GetValue():
            # 显示ElevenLabs配置
            self.elevenlabs_panel.Show(True)
            self.elevenlabs_panel.Enable(True)
            self._set_controls_enabled(self.elevenlabs_panel, True)
            
        elif self.azure_radio.GetValue():
            # 显示Azure配置
            self.azure_panel.Show(True)
            self.azure_panel.Enable(True)
            self._set_controls_enabled(self.azure_panel, True)
        
        # 再次强制刷新布局，确保新显示的控件正确布局
        self.Layout()
        self.Refresh()
        
        # 调整对话框大小以适应内容
        self.Fit()
        
        # 强制更新显示
        self.Update()
    
    def _set_controls_enabled(self, parent, enabled):
        """递归设置控件及其子控件的启用状态"""
        if not parent:
            return
            
        # 设置父控件状态（但不影响引擎选择单选按钮）
        if hasattr(parent, 'Enable') and parent not in [self.piper_radio, self.elevenlabs_radio, self.azure_radio]:
            parent.Enable(enabled)
        
        # 递归设置所有子控件
        if hasattr(parent, 'GetChildren'):
            for child in parent.GetChildren():
                # 确保引擎选择的单选按钮始终保持可用
                if child in [self.piper_radio, self.elevenlabs_radio, self.azure_radio]:
                    continue
                    
                if hasattr(child, 'Enable'):
                    child.Enable(enabled)
                # 递归处理子控件的子控件
                self._set_controls_enabled(child, enabled)
    

    
    def play_preview_audio(self, audio_path):
        """播放预览音频"""
        try:
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
            
            def cleanup():
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                try:
                    os.remove(audio_path)
                except:
                    pass
            
            threading.Thread(target=cleanup, daemon=True).start()
            
        except Exception as e:
            wx.MessageBox(f"播放预览失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_test_api(self, event):
        """测试API连接"""
        api_key = self.api_key_text.GetValue().strip()
        if not api_key:
            wx.MessageBox("请输入API密钥", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        # 显示测试进度
        progress_dialog = wx.ProgressDialog(
            "测试连接",
            "正在测试ElevenLabs API连接...",
            maximum=100,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE
        )
        progress_dialog.Pulse()
        
        try:
            # 创建临时的ElevenLabs服务进行测试
            from elevenlabs_tts_service import ElevenLabsTTSService
            test_service = ElevenLabsTTSService(api_key)
            
            # 测试连接
            if test_service.test_connection():
                progress_dialog.Destroy()
                wx.MessageBox("API连接测试成功！", "成功", wx.OK | wx.ICON_INFORMATION)
            else:
                progress_dialog.Destroy()
                wx.MessageBox("API连接测试失败，请检查API密钥是否正确", "失败", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            progress_dialog.Destroy()
            wx.MessageBox(f"API连接测试失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def load_voices_list(self):
        """加载ElevenLabs说话人列表"""
        api_key = self.api_key_text.GetValue().strip()
        if not api_key:
            self.voice_info_label.SetLabel("请先设置API密钥")
            return
        
        try:
            from elevenlabs_tts_service import ElevenLabsTTSService
            service = ElevenLabsTTSService(api_key)
            
            # 获取说话人列表
            voices = service.get_available_voices()
            if voices:
                self.voices_data = voices
                
                # 更新下拉框
                self.voice_choice.Clear()
                for voice in voices:
                    self.voice_choice.Append(f"{voice['name']} ({voice['voice_id'][:8]}...)")
                
                # 选择当前配置的说话人
                if hasattr(self.tts_engine, 'elevenlabs_settings'):
                    current_voice_id = self.tts_engine.elevenlabs_settings.get('voice_id', '')
                    if current_voice_id:
                        for i, voice in enumerate(voices):
                            if voice['voice_id'] == current_voice_id:
                                self.voice_choice.SetSelection(i)
                                break
                
                self.voice_info_label.SetLabel(f"已加载 {len(voices)} 个说话人")
            else:
                self.voice_info_label.SetLabel("未找到可用的说话人")
        except Exception as e:
            self.voice_info_label.SetLabel(f"加载说话人列表失败: {str(e)}")
    
    def on_refresh_voices(self, event):
        """刷新说话人列表"""
        self.load_voices_list()
    
    def on_voice_changed(self, event):
        """说话人选择改变"""
        selection = self.voice_choice.GetSelection()
        if selection != wx.NOT_FOUND and self.voices_data:
            selected_voice = self.voices_data[selection]
            self.voice_info_label.SetLabel(f"已选择: {selected_voice['name']}")
    
    def on_preview_voice(self, event):
        """预览选中的说话人"""
        selection = self.voice_choice.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("请先选择一个说话人", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        if not self.voices_data:
            wx.MessageBox("说话人列表为空，请先刷新列表", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        api_key = self.api_key_text.GetValue().strip()
        if not api_key:
            wx.MessageBox("请先设置API密钥", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        try:
            selected_voice = self.voices_data[selection]
            
            # 显示进度对话框
            progress_dialog = wx.ProgressDialog(
                "生成预览",
                f"正在生成 {selected_voice['name']} 的语音预览...",
                maximum=100,
                parent=self,
                style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE
            )
            progress_dialog.Pulse()
            
            def generate_preview():
                try:
                    from elevenlabs_tts_service import ElevenLabsTTSService
                    service = ElevenLabsTTSService(api_key)
                    
                    # 生成预览音频
                    preview_text = "Hello, this is a voice preview. 你好，这是语音预览。"
                    audio_data = service.generate_speech(preview_text, selected_voice['voice_id'])
                    
                    if audio_data:
                        # 保存临时文件并播放
                        import tempfile
                        import os
                        import pygame
                        
                        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
                            temp_file.write(audio_data)
                            temp_file_path = temp_file.name
                        
                        wx.CallAfter(progress_dialog.Destroy)
                        
                        # 播放音频
                        pygame.mixer.init()
                        pygame.mixer.music.load(temp_file_path)
                        pygame.mixer.music.play()
                        
                        wx.CallAfter(wx.MessageBox, f"正在播放 {selected_voice['name']} 的预览", "预览", wx.OK | wx.ICON_INFORMATION)
                        
                        # 清理临时文件
                        def cleanup():
                            try:
                                while pygame.mixer.music.get_busy():
                                    time.sleep(0.1)
                                pygame.mixer.quit()
                                os.unlink(temp_file_path)
                            except:
                                pass
                        
                        threading.Thread(target=cleanup, daemon=True).start()
                    else:
                        wx.CallAfter(progress_dialog.Destroy)
                        wx.CallAfter(wx.MessageBox, "生成预览失败", "错误", wx.OK | wx.ICON_ERROR)
                        
                except Exception as e:
                    wx.CallAfter(progress_dialog.Destroy)
                    wx.CallAfter(wx.MessageBox, f"预览失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
            
            threading.Thread(target=generate_preview, daemon=True).start()
            
        except Exception as e:
            progress_dialog.Destroy()
            wx.MessageBox(f"预览失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_azure_test(self, event):
        """测试Azure TTS连接"""
        subscription_key = self.azure_subscription_key.GetValue().strip()
        region = self.azure_region.GetValue().strip()
        
        if not subscription_key:
            wx.MessageBox("请输入订阅密钥", "错误", wx.OK | wx.ICON_ERROR)
            return
            
        if not region:
            wx.MessageBox("请输入区域", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        # 创建进度对话框
        progress_dialog = wx.ProgressDialog(
            "测试连接",
            "正在测试Azure TTS连接...",
            maximum=100,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE
        )
        progress_dialog.Pulse()
        
        def test_connection():
            try:
                # 创建临时Azure TTS服务实例，传递配置文件路径
                config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
                azure_service = AzureTTSService(config_path)
                
                # 测试连接
                voices = azure_service.get_available_voices()
                
                wx.CallAfter(progress_dialog.Destroy)
                if voices:
                    wx.CallAfter(wx.MessageBox, f"连接成功！找到 {len(voices)} 个语音", "成功", wx.OK | wx.ICON_INFORMATION)
                    # 更新语音列表
                    wx.CallAfter(self.update_azure_voices, voices)
                else:
                    wx.CallAfter(wx.MessageBox, "连接成功，但未找到可用语音", "警告", wx.OK | wx.ICON_WARNING)
                    
            except Exception as e:
                wx.CallAfter(progress_dialog.Destroy)
                wx.CallAfter(wx.MessageBox, f"连接失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
        
        threading.Thread(target=test_connection, daemon=True).start()
    
    def on_azure_refresh_voices(self, event):
        """刷新Azure语音列表"""
        subscription_key = self.azure_subscription_key.GetValue().strip()
        region = self.azure_region.GetValue().strip()
        
        if not subscription_key or not region:
            wx.MessageBox("请先输入订阅密钥和区域", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        # 创建进度对话框
        progress_dialog = wx.ProgressDialog(
            "刷新语音",
            "正在获取Azure语音列表...",
            maximum=100,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE
        )
        progress_dialog.Pulse()
        
        def refresh_voices():
            try:
                config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
                azure_service = AzureTTSService(config_path)
                voices = azure_service.get_available_voices()
                
                wx.CallAfter(progress_dialog.Destroy)
                if voices:
                    wx.CallAfter(self.update_azure_voices, voices)
                    wx.CallAfter(wx.MessageBox, f"成功获取 {len(voices)} 个语音", "成功", wx.OK | wx.ICON_INFORMATION)
                else:
                    wx.CallAfter(wx.MessageBox, "未找到可用语音", "警告", wx.OK | wx.ICON_WARNING)
                    
            except Exception as e:
                wx.CallAfter(progress_dialog.Destroy)
                wx.CallAfter(wx.MessageBox, f"获取语音失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
        
        threading.Thread(target=refresh_voices, daemon=True).start()
    
    def update_azure_voices(self, voices):
        """更新Azure语音选择框"""
        self.azure_voice_choice.Clear()
        
        # 加载Azure API配置文件以获取完整的语音信息
        api_config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_voices_api.json")
        api_voices = {}
        try:
            if os.path.exists(api_config_path):
                with open(api_config_path, 'r', encoding='utf-8') as f:
                    api_data = json.load(f)
                    # 将API数据转换为以ShortName为键的字典
                    for voice in api_data:
                        short_name = voice.get('ShortName', '')
                        if short_name:
                            api_voices[short_name] = voice
        except Exception as e:
            print(f"加载API配置文件失败: {e}")
        
        # 加载本地配置文件以获取基本信息
        config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
        voice_config = {}
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    voice_config = config_data.get('SupportedVoices', {})
        except Exception as e:
            print(f"加载配置文件失败: {e}")
        
        # 处理嵌套字典格式的语音数据
        voice_list = []
        if isinstance(voices, dict):
            for language, voice_dict in voices.items():
                if isinstance(voice_dict, dict):
                    for voice_key, voice_name in voice_dict.items():
                        # 从本地配置文件中获取基本信息
                        voice_details = voice_config.get(language, {}).get(voice_key, {})
                        
                        # 从API配置文件中获取完整信息
                        api_voice_info = api_voices.get(voice_name, {})
                        
                        # 创建语音对象，优先使用API信息
                        voice_obj = {
                            'locale': api_voice_info.get('Locale', language),
                            'name': voice_key,
                            'shortName': voice_name,
                            'displayName': api_voice_info.get('DisplayName', voice_details.get('display_name', voice_key)),
                            'localName': api_voice_info.get('LocalName', ''),
                            'fullName': api_voice_info.get('Name', voice_name),
                            'gender': api_voice_info.get('Gender', voice_details.get('gender', 'Unknown')),
                            'description': voice_details.get('description', ''),
                            'styleList': api_voice_info.get('StyleList', voice_details.get('styleList', voice_details.get('styles', []))),
                            'voiceTag': api_voice_info.get('VoiceTag', {}),
                            'rolePlayList': api_voice_info.get('RolePlayList', []),
                            'wordsPerMinute': api_voice_info.get('WordsPerMinute', ''),
                            'sampleRate': api_voice_info.get('SampleRateHertz', ''),
                            'voiceType': api_voice_info.get('VoiceType', 'Neural')
                        }
                        
                        voice_list.append(voice_obj)
        else:
            # 如果已经是列表格式，直接使用
            voice_list = voices if isinstance(voices, list) else []
        
        # 按语言和性别分组
        voice_groups = {}
        for voice in voice_list:
            lang = voice.get('locale', 'Unknown')
            gender = voice.get('gender', 'Unknown')
            group_key = f"{lang} - {gender}"
            
            if group_key not in voice_groups:
                voice_groups[group_key] = []
            voice_groups[group_key].append(voice)
        
        # 添加到选择框
        for group_key in sorted(voice_groups.keys()):
            for voice in voice_groups[group_key]:
                display_name = f"{voice.get('displayName', voice.get('name', 'Unknown'))} ({voice.get('locale', 'Unknown')})"
                self.azure_voice_choice.Append(display_name, voice)
        
        # 选择第一个语音
        if self.azure_voice_choice.GetCount() > 0:
            self.azure_voice_choice.SetSelection(0)
            self.on_azure_voice_changed(None)
    
    def on_azure_voice_changed(self, event):
        """Azure语音选择改变"""
        selection = self.azure_voice_choice.GetSelection()
        if selection != wx.NOT_FOUND:
            voice_data = self.azure_voice_choice.GetClientData(selection)
            if voice_data:
                # 更新语音信息显示
                info_text = f"语音名称: {voice_data.get('displayName', 'Unknown')}\n"
                info_text += f"本地名称: {voice_data.get('localName', '')}\n"
                info_text += f"语言: {voice_data.get('locale', 'Unknown')}\n"
                info_text += f"性别: {voice_data.get('gender', 'Unknown')}\n"
                info_text += f"语音类型: {voice_data.get('voiceType', 'Neural')}\n"
                
                # 添加语速信息
                wpm = voice_data.get('wordsPerMinute', '')
                if wpm:
                    info_text += f"语速: {wpm} 词/分钟\n"
                
                # 添加采样率信息
                sample_rate = voice_data.get('sampleRate', '')
                if sample_rate:
                    info_text += f"采样率: {sample_rate} Hz\n"
                
                self.azure_voice_info.SetValue(info_text)
                
                # 更新风格选择框
                style_list = voice_data.get('styleList', [])
                self.azure_style_choice.Clear()
                self.azure_style_choice.Append("默认", "")  # 添加默认选项
                
                # 过滤和验证风格列表
                valid_styles = []
                for style in style_list:
                    if style and isinstance(style, str) and style.strip():
                        valid_styles.append(style.strip())
                
                for style in valid_styles:
                    self.azure_style_choice.Append(style, style)
                
                if self.azure_style_choice.GetCount() > 0:
                    self.azure_style_choice.SetSelection(0)
                    self.on_azure_style_changed(None)
                
                # 更新个性化标签显示
                voice_tag = voice_data.get('voiceTag', {})
                
                # 显示适应场景，处理可能的异常情况
                scenarios = voice_tag.get('TailoredScenarios', [])
                try:
                    if scenarios and isinstance(scenarios, list):
                        # 过滤无效的场景
                        valid_scenarios = [s for s in scenarios if s and isinstance(s, str) and s.strip()]
                        if valid_scenarios:
                            scenarios_text = "适应场景: " + ", ".join(valid_scenarios)
                            self.azure_scenarios_label.SetLabel(scenarios_text)
                        else:
                            self.azure_scenarios_label.SetLabel("适应场景: 无")
                    else:
                        self.azure_scenarios_label.SetLabel("适应场景: 无")
                except Exception as e:
                    self.logger.warning(f"处理适应场景时出错: {e}")
                    self.azure_scenarios_label.SetLabel("适应场景: 数据异常")
                
                # 显示个性化标签，处理可能的异常情况
                personalities = voice_tag.get('VoicePersonalities', [])
                try:
                    if personalities and isinstance(personalities, list):
                        # 过滤无效的个性标签
                        valid_personalities = [p for p in personalities if p and isinstance(p, str) and p.strip()]
                        if valid_personalities:
                            personalities_text = "个性标签: " + ", ".join(valid_personalities)
                            self.azure_personalities_label.SetLabel(personalities_text)
                        else:
                            self.azure_personalities_label.SetLabel("个性标签: 无")
                    else:
                        self.azure_personalities_label.SetLabel("个性标签: 无")
                except Exception as e:
                    self.logger.warning(f"处理个性标签时出错: {e}")
                    self.azure_personalities_label.SetLabel("个性标签: 数据异常")
                
                # 显示详细信息，处理可能的异常情况
                details_text = ""
                try:
                    # 处理内容类别
                    content_categories = voice_tag.get('ContentCategories', [])
                    if content_categories and isinstance(content_categories, list):
                        valid_categories = [c for c in content_categories if c and isinstance(c, str) and c.strip()]
                        if valid_categories:
                            details_text += f"内容类别: {', '.join(valid_categories)}\n"
                    
                    # 处理声音特点
                    voice_personalities = voice_tag.get('VoicePersonalities', [])
                    if voice_personalities and isinstance(voice_personalities, list):
                        valid_personalities = [p for p in voice_personalities if p and isinstance(p, str) and p.strip()]
                        if valid_personalities:
                            details_text += f"声音特点: {', '.join(valid_personalities)}\n"
                    
                    # 处理推荐场景
                    tailored_scenarios = voice_tag.get('TailoredScenarios', [])
                    if tailored_scenarios and isinstance(tailored_scenarios, list):
                        valid_scenarios = [s for s in tailored_scenarios if s and isinstance(s, str) and s.strip()]
                        if valid_scenarios:
                            details_text += f"推荐场景: {', '.join(valid_scenarios)}\n"
                    
                    # 添加角色扮演信息
                    role_play_list = voice_data.get('rolePlayList', [])
                    if role_play_list and isinstance(role_play_list, list):
                        valid_roles = [r for r in role_play_list if r and isinstance(r, str) and r.strip()]
                        if valid_roles:
                            details_text += f"角色扮演: {', '.join(valid_roles)}\n"
                    
                    self.azure_voice_details.SetLabel(details_text.strip() if details_text else "无详细信息")
                except Exception as e:
                    self.logger.warning(f"处理语音详细信息时出错: {e}")
                    self.azure_voice_details.SetLabel("详细信息: 数据异常")
                
                # 刷新布局
                self.azure_panel.Layout()
     
    def on_azure_style_changed(self, event):
        """Azure风格选择改变"""
        selection = self.azure_style_choice.GetSelection()
        if selection != wx.NOT_FOUND:
            style = self.azure_style_choice.GetClientData(selection)
            if style:
                # 显示风格描述
                style_descriptions = {
                    "chat": "聊天风格 - 轻松随意的对话语调",
                    "customerservice": "客服风格 - 友好专业的服务语调",
                    "newscast": "新闻播报 - 正式清晰的播报语调",
                    "newscast-casual": "轻松新闻 - 相对轻松的新闻语调",
                    "newscast-formal": "正式新闻 - 严肃正式的新闻语调",
                    "assistant": "助手风格 - 友好有用的助手语调",
                    "cheerful": "愉快风格 - 积极开朗的语调",
                    "sad": "悲伤风格 - 低沉忧郁的语调",
                    "angry": "愤怒风格 - 激动愤怒的语调",
                    "fearful": "恐惧风格 - 紧张害怕的语调",
                    "disgruntled": "不满风格 - 抱怨不满的语调",
                    "serious": "严肃风格 - 庄重严肃的语调",
                    "affectionate": "亲切风格 - 温暖亲切的语调",
                    "gentle": "温和风格 - 柔和温和的语调",
                    "lyrical": "抒情风格 - 富有感情的语调",
                    "narration-professional": "专业叙述 - 专业的叙述语调",
                    "poetry-reading": "诗歌朗读 - 适合诗歌朗读的语调",
                    "sports_commentary": "体育解说 - 激动的体育解说语调",
                    "sports_commentary_excited": "激动体育解说 - 非常激动的体育解说",
                    "whispering": "耳语风格 - 轻声细语的语调",
                    "terrified": "恐惧风格 - 极度恐惧的语调",
                    "shouting": "呼喊风格 - 大声呼喊的语调"
                }
                
                description = style_descriptions.get(style, f"{style} 风格")
                self.azure_style_info.SetLabel(f"风格说明: {description}")
            else:
                self.azure_style_info.SetLabel("风格说明: 默认语调，自然流畅")
     
    def on_azure_preview_voice(self, event):
        """预览Azure语音"""
        subscription_key = self.azure_subscription_key.GetValue().strip()
        region = self.azure_region.GetValue().strip()
        
        if not subscription_key or not region:
            wx.MessageBox("请先输入订阅密钥和区域", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        selection = self.azure_voice_choice.GetSelection()
        if selection == wx.NOT_FOUND:
            wx.MessageBox("请先选择一个语音", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        voice_data = self.azure_voice_choice.GetClientData(selection)
        if not voice_data:
            wx.MessageBox("语音数据无效", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        # 创建进度对话框
        progress_dialog = wx.ProgressDialog(
            "语音预览",
            "正在生成预览音频...",
            maximum=100,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE
        )
        progress_dialog.Pulse()
        
        def generate_preview():
            try:
                config_path = os.path.join(os.path.dirname(__file__), "configs", "azure_config.json")
                azure_service = AzureTTSService(config_path)
                
                # 获取语音信息
                voice_name = voice_data.get('shortName', voice_data.get('name', ''))
                language = voice_data.get('locale', 'zh-CN')
                
                # 获取选中的风格
                style = None
                style_selection = self.azure_style_choice.GetSelection()
                if style_selection != wx.NOT_FOUND:
                    style = self.azure_style_choice.GetClientData(style_selection)
                
                # 设置语音
                azure_service.set_voice(voice_name, language)
                
                # 生成预览文本
                if style:
                    preview_text = f"你好，这是{style}风格的Azure语音合成预览。Hello, this is a preview of Azure speech synthesis with {style} style."
                else:
                    preview_text = "你好，这是Azure语音合成的预览。Hello, this is a preview of Azure speech synthesis."
                
                # 创建临时文件
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                    temp_path = temp_file.name
                
                # 合成语音（使用风格参数）
                success = azure_service.synthesize_to_file(
                    text=preview_text, 
                    output_path=temp_path,
                    voice_name=voice_name,
                    style=style
                )
                
                wx.CallAfter(progress_dialog.Destroy)
                
                if success and os.path.exists(temp_path):
                    # 播放预览音频
                    wx.CallAfter(self.play_preview_audio, temp_path)
                else:
                    wx.CallAfter(wx.MessageBox, "预览生成失败", "错误", wx.OK | wx.ICON_ERROR)
                        
            except Exception as e:
                wx.CallAfter(progress_dialog.Destroy)
                wx.CallAfter(wx.MessageBox, f"预览失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
        
        threading.Thread(target=generate_preview, daemon=True).start()
    
    def on_ok(self, event):
        """确定按钮"""
        # 保存Piper TTS说话人ID
        if hasattr(self, 'speaker_spin'):
            self.parent_frame.current_speaker_id = self.speaker_spin.GetValue()
        else:
            self.parent_frame.current_speaker_id = self.current_speaker_id
        
        # 保存ElevenLabs配置
        api_key = self.api_key_text.GetValue().strip()
        if hasattr(self.parent_frame.tts_engine, 'elevenlabs_settings'):
            self.parent_frame.tts_engine.elevenlabs_settings['api_key'] = api_key
            
            # 保存选中的说话人
            selected_voice_index = self.voice_choice.GetSelection()
            if selected_voice_index != wx.NOT_FOUND and self.voices_data:
                selected_voice = self.voices_data[selected_voice_index]
                self.parent_frame.tts_engine.elevenlabs_settings['voice_id'] = selected_voice['voice_id']
                self.parent_frame.tts_engine.elevenlabs_settings['voice_name'] = selected_voice['name']
        
        # 保存Azure配置
        if hasattr(self.parent_frame.tts_engine, 'azure_settings'):
            azure_key = self.azure_subscription_key.GetValue().strip()
            azure_region = self.azure_region.GetValue().strip()
            
            self.parent_frame.tts_engine.azure_settings['subscription_key'] = azure_key
            self.parent_frame.tts_engine.azure_settings['region'] = azure_region
            
            # 保存选中的语音
            selected_voice_index = self.azure_voice_choice.GetSelection()
            if selected_voice_index != wx.NOT_FOUND:
                voice_data = self.azure_voice_choice.GetClientData(selected_voice_index)
                if voice_data:
                    # 优先使用完整的语音名称（name），而非短名称（shortName）
                    voice_name = voice_data.get('name', voice_data.get('shortName', ''))
                    self.parent_frame.tts_engine.azure_settings['voice_name'] = voice_name
                    self.parent_frame.tts_engine.azure_settings['language'] = voice_data.get('locale', 'zh-CN')
            
            # 保存选中的风格
            selected_style_index = self.azure_style_choice.GetSelection()
            if selected_style_index != wx.NOT_FOUND:
                style_data = self.azure_style_choice.GetClientData(selected_style_index)
                self.parent_frame.tts_engine.azure_settings['style'] = style_data if style_data else None
            else:
                self.parent_frame.tts_engine.azure_settings['style'] = None
        
        # 如果引擎类型改变，需要重新创建TTS引擎
        if self.engine_type != self.parent_frame.engine_type:
            self.parent_frame.engine_type = self.engine_type
            try:
                self.parent_frame.tts_engine = TTSEngine("standard", self.engine_type)
                
                # 设置ElevenLabs API密钥
                if hasattr(self.parent_frame.tts_engine, 'elevenlabs_settings'):
                    self.parent_frame.tts_engine.elevenlabs_settings['api_key'] = api_key
                
                # 设置Azure配置
                if hasattr(self.parent_frame.tts_engine, 'azure_settings'):
                    azure_key = self.azure_subscription_key.GetValue().strip()
                    azure_region = self.azure_region.GetValue().strip()
                    self.parent_frame.tts_engine.azure_settings['subscription_key'] = azure_key
                    self.parent_frame.tts_engine.azure_settings['region'] = azure_region
                    
                    # 设置选中的语音
                    selected_voice_index = self.azure_voice_choice.GetSelection()
                    if selected_voice_index != wx.NOT_FOUND:
                        voice_data = self.azure_voice_choice.GetClientData(selected_voice_index)
                        if voice_data:
                            # 优先使用完整的语音名称（name），而非短名称（shortName）
                            voice_name = voice_data.get('name', voice_data.get('shortName', ''))
                            self.parent_frame.tts_engine.azure_settings['voice_name'] = voice_name
                            self.parent_frame.tts_engine.azure_settings['language'] = voice_data.get('locale', 'zh-CN')
                
                self.parent_frame.tts_engine.initialize()
            except Exception as e:
                wx.MessageBox(f"切换引擎失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
                return
        
        self.EndModal(wx.ID_OK)
    
    def on_cancel(self, event):
        """取消按钮"""
        self.EndModal(wx.ID_CANCEL)


class LongTextTTSPlayerApp(wx.App):
    """长句TTS播放器应用"""
    
    def OnInit(self):
        """应用初始化"""
        frame = LongTextTTSPlayerFrame()
        frame.Show()
        return True

def main():
    """主函数"""
    app = LongTextTTSPlayerApp()
    app.MainLoop()

if __name__ == "__main__":
    main()