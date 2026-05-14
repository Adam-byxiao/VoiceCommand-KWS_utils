#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现代化的关键词唤醒系统GUI
基于wxPython构建，具有现代UI风格
"""

import os
import sys
import json
import threading
import time
import random
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

import wx
import wx.lib.scrolledpanel as scrolled
import wx.lib.agw.aui as aui
import numpy as np
import soundfile as sf
import pygame
import scipy.signal

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.logger import get_logger
from kws_utils.data_generator.modern_audio_augmenter import ModernAudioAugmenter
from kws_utils.data_generator.noise_augmenter import AugmentationConfig
from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig
from realtime_player_settings import RealtimePlayerSettings

# 现代化颜色主题
class ModernTheme:
    # 主色调 - 深蓝色系
    PRIMARY = "#2563EB"
    PRIMARY_DARK = "#1D4ED8"
    PRIMARY_LIGHT = "#3B82F6"
    
    # 背景色
    BACKGROUND = "#F8FAFC"
    SURFACE = "#FFFFFF"
    SURFACE_VARIANT = "#F1F5F9"
    
    # 文本色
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
    """现代化按钮控件"""
    
    def __init__(self, parent, id=wx.ID_ANY, label="", pos=wx.DefaultPosition, 
                 size=wx.DefaultSize, style=0, primary=False):
        super().__init__(parent, id, label, pos, size, style | wx.BORDER_NONE)
        
        self.primary = primary
        self.hover = False
        self.pressed = False
        
        # 设置字体
        font = self.GetFont()
        font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        self.SetFont(font)
        
        # 绑定事件
        self.Bind(wx.EVT_PAINT, self.OnPaint)
        self.Bind(wx.EVT_ENTER_WINDOW, self.OnEnter)
        self.Bind(wx.EVT_LEAVE_WINDOW, self.OnLeave)
        self.Bind(wx.EVT_LEFT_DOWN, self.OnLeftDown)
        self.Bind(wx.EVT_LEFT_UP, self.OnLeftUp)
        
    def OnPaint(self, event):
        dc = wx.PaintDC(self)
        size = self.GetSize()
        
        # 选择颜色
        if self.primary:
            if self.pressed:
                bg_color = ModernTheme.PRIMARY_DARK
            elif self.hover:
                bg_color = ModernTheme.PRIMARY_LIGHT
            else:
                bg_color = ModernTheme.PRIMARY
            text_color = wx.Colour(255, 255, 255)
        else:
            if self.pressed:
                bg_color = ModernTheme.BORDER
            elif self.hover:
                bg_color = ModernTheme.SURFACE_VARIANT
            else:
                bg_color = ModernTheme.SURFACE
            text_color = wx.Colour(ModernTheme.TEXT_PRIMARY)
        
        # 绘制背景
        dc.SetBrush(wx.Brush(wx.Colour(bg_color)))
        dc.SetPen(wx.Pen(wx.Colour(ModernTheme.BORDER), 1))
        dc.DrawRoundedRectangle(0, 0, size.width, size.height, 6)
        
        # 绘制文本
        dc.SetTextForeground(text_color)
        text_size = dc.GetTextExtent(self.GetLabel())
        text_x = (size.width - text_size.width) // 2
        text_y = (size.height - text_size.height) // 2
        dc.DrawText(self.GetLabel(), text_x, text_y)
    
    def OnEnter(self, event):
        self.hover = True
        self.Refresh()
    
    def OnLeave(self, event):
        self.hover = False
        self.pressed = False
        self.Refresh()
    
    def OnLeftDown(self, event):
        self.pressed = True
        self.Refresh()
        event.Skip()
    
    def OnLeftUp(self, event):
        self.pressed = False
        self.Refresh()
        event.Skip()


class ModernTextCtrl(wx.TextCtrl):
    """现代化文本输入控件"""
    
    def __init__(self, parent, id=wx.ID_ANY, value="", pos=wx.DefaultPosition,
                 size=wx.DefaultSize, style=0, placeholder=""):
        super().__init__(parent, id, value, pos, size, style | wx.BORDER_SIMPLE)
        
        self.placeholder = placeholder
        self.has_focus = False
        
        # 设置样式
        self.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        self.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        # 绑定事件
        self.Bind(wx.EVT_SET_FOCUS, self.OnSetFocus)
        self.Bind(wx.EVT_KILL_FOCUS, self.OnKillFocus)
        
        # 显示占位符
        if not value and placeholder:
            self.SetValue(placeholder)
            self.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
    
    def OnSetFocus(self, event):
        self.has_focus = True
        if self.GetValue() == self.placeholder:
            self.SetValue("")
            self.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        event.Skip()
    
    def OnKillFocus(self, event):
        self.has_focus = False
        if not self.GetValue() and self.placeholder:
            self.SetValue(self.placeholder)
            self.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
        event.Skip()
    
    def GetRealValue(self):
        """获取真实值（排除占位符）"""
        value = self.GetValue()
        return "" if value == self.placeholder else value


class TTSEngine:
    """TTS引擎封装类"""
    
    def __init__(self, model_type="standard"):
        self.logger = get_logger("TTS_Engine")
        self.model_type = model_type
        self.voice = None
        self.sample_rate = 22050
        self.max_speaker_id = 108  # 默认值，会根据模型动态更新
        self.model_info = {}  # 存储当前模型的详细信息
        self.initialization_callbacks = []  # 初始化完成回调函数列表
        
        # 根据模型类型设置路径
        self._set_model_paths()
        
    def _set_model_paths(self):
        """根据模型类型设置模型路径"""
        model_configs = self._get_model_configs()
        
        if self.model_type in model_configs:
            config = model_configs[self.model_type]
            self.model_path = config["model_path"]
            self.config_path = config["config_path"]
            self.max_speaker_id = config["max_speaker_id"]
            self.model_info = config.copy()
        else:
            # 默认使用标准模型
            self.model_type = "standard"
            config = model_configs["standard"]
            self.model_path = config["model_path"]
            self.config_path = config["config_path"]
            self.max_speaker_id = config["max_speaker_id"]
            self.model_info = config.copy()
    
    def _get_model_configs(self):
        """获取所有模型配置"""
        return {
            "standard": {
                "name": "VCTK Medium (英式英语)",
                "model_path": project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx",
                "config_path": project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx.json",
                "max_speaker_id": 108,
                "speakers": 109,
                "quality": "medium",
                "language": "en_GB",
                "description": "英式英语中等质量模型，支持109个不同说话人"
            },
            "libritts_high": {
                "name": "LibriTTS High (美式英语)",
                "model_path": project_root / "model" / "vits-piper-en_US-libritts-high" / "en_US-libritts-high.onnx",
                "config_path": project_root / "model" / "vits-piper-en_US-libritts-high" / "en_US-libritts-high.onnx.json",
                "max_speaker_id": 903,
                "speakers": 904,
                "quality": "high",
                "language": "en_US",
                "description": "美式英语高质量模型，支持904个不同说话人"
            }
        }
    
    def get_available_models(self):
        """获取可用的模型列表"""
        models = {}
        model_configs = self._get_model_configs()
        
        for model_key, config in model_configs.items():
            if config["model_path"].exists() and config["config_path"].exists():
                models[model_key] = {
                    "name": config["name"],
                    "speakers": config["speakers"],
                    "quality": config["quality"],
                    "language": config["language"],
                    "description": config["description"]
                }
        
        return models
    
    def get_model_info(self, model_type=None):
        """获取指定模型的详细信息"""
        if model_type is None:
            model_type = self.model_type
        
        model_configs = self._get_model_configs()
        return model_configs.get(model_type, {})
    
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
                callback(success, self.model_type, self.model_info)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
    
    def set_model_type(self, model_type):
        """设置模型类型"""
        if model_type != self.model_type:
            old_model_type = self.model_type
            self.model_type = model_type
            self._set_model_paths()
            
            self.logger.info(f"切换模型: {old_model_type} -> {model_type}")
            
            # 如果已经初始化过，需要重新初始化
            if self.voice is not None:
                self.voice = None
                return self.initialize()
        return True
    
    def get_speaker_range(self):
        """获取说话人ID范围"""
        return (0, self.max_speaker_id)
    
    def validate_speaker_id(self, speaker_id):
        """验证说话人ID是否有效"""
        return 0 <= speaker_id <= self.max_speaker_id
        
    def initialize(self) -> bool:
        """初始化TTS引擎"""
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
            
            self.logger.info(f"TTS引擎初始化成功 - 模型: {self.model_type}, 采样率: {self.sample_rate}, 说话人: 0-{self.max_speaker_id}")
            
            # 通知初始化完成
            self._notify_initialization_complete(True)
            return True
            
        except ImportError:
            self.logger.error("Piper TTS未安装，请运行: pip install piper-tts")
            self._notify_initialization_complete(False)
            return False
        except Exception as e:
            self.logger.error(f"TTS引擎初始化失败: {e}")
            self._notify_initialization_complete(False)
            return False
    
    def synthesize(self, text: str, speaker_id: int = 0, output_file: str = None) -> bool:
        """合成语音"""
        if not self.voice:
            self.logger.error("TTS引擎未初始化")
            return False
        
        try:
            from piper.config import SynthesisConfig
            
            self.logger.info(f"合成文本: {text[:50]}...")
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
                self.logger.info(f"✓ 语音合成完成: {output_path} ({file_size:,} 字节)")
                return True
            else:
                self.logger.error("音频文件未生成")
                return False
                
        except Exception as e:
            self.logger.error(f"语音合成失败: {e}")
            return False


class SpeakerSettingsDialog(wx.Dialog):
    """说话人设置对话框"""
    
    def __init__(self, parent, settings, main_frame=None):
        super().__init__(parent, title="说话人设置", size=(520, 750))
        self.settings = settings
        self.main_frame = main_frame
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建说话人设置界面"""
        # 使用滚动面板确保所有内容可见
        panel = scrolled.ScrolledPanel(self)
        panel.SetupScrolling()
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 说话人范围显示（置灰不可修改）
        range_box = wx.StaticBox(panel, label="说话人范围")
        range_sizer = wx.StaticBoxSizer(range_box, wx.VERTICAL)
        
        range_info_sizer = wx.BoxSizer(wx.HORIZONTAL)
        range_label = wx.StaticText(panel, label="可用说话人ID范围:")
        range_value = wx.StaticText(panel, label="0 - 108")
        range_value.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
        range_info_sizer.Add(range_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        range_info_sizer.Add(range_value, 0, wx.ALIGN_CENTER_VERTICAL)
        range_sizer.Add(range_info_sizer, 0, wx.ALL, 10)
        
        # 选择模式
        mode_box = wx.StaticBox(panel, label="选择模式")
        mode_sizer = wx.StaticBoxSizer(mode_box, wx.VERTICAL)
        
        self.single_mode_radio = wx.RadioButton(panel, label="单个说话人模式", style=wx.RB_GROUP)
        self.multi_mode_radio = wx.RadioButton(panel, label="多个说话人模式")
        
        mode_sizer.Add(self.single_mode_radio, 0, wx.ALL, 5)
        mode_sizer.Add(self.multi_mode_radio, 0, wx.ALL, 5)
        
        # 单个说话人设置
        self.single_box = wx.StaticBox(panel, label="单个说话人设置")
        self.single_sizer = wx.StaticBoxSizer(self.single_box, wx.VERTICAL)
        
        single_speaker_sizer = wx.BoxSizer(wx.HORIZONTAL)
        single_speaker_label = wx.StaticText(panel, label="选择说话人:")
        # 动态获取说话人范围
        max_speaker = 108  # 默认值
        if self.main_frame and hasattr(self.main_frame, 'tts_engine') and self.main_frame.tts_engine:
            _, max_speaker = self.main_frame.tts_engine.get_speaker_range()
        
        self.single_speaker_choice = wx.Choice(panel, choices=[str(i) for i in range(max_speaker + 1)])
        self.single_speaker_choice.SetSelection(self.settings.get('single_speaker_id', 0))
        
        single_speaker_sizer.Add(single_speaker_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        single_speaker_sizer.Add(self.single_speaker_choice, 0, wx.ALIGN_CENTER_VERTICAL)
        self.single_sizer.Add(single_speaker_sizer, 0, wx.ALL, 10)
        
        # 多个说话人设置
        self.multi_box = wx.StaticBox(panel, label="多个说话人设置")
        self.multi_sizer = wx.StaticBoxSizer(self.multi_box, wx.VERTICAL)
        
        # 添加说话人
        add_speaker_sizer = wx.BoxSizer(wx.HORIZONTAL)
        add_speaker_label = wx.StaticText(panel, label="添加说话人:")
        self.add_speaker_choice = wx.Choice(panel, choices=[str(i) for i in range(max_speaker + 1)])
        self.add_speaker_btn = wx.Button(panel, label="添加")
        self.add_speaker_btn.Bind(wx.EVT_BUTTON, self.on_add_speaker)
        
        add_speaker_sizer.Add(add_speaker_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        add_speaker_sizer.Add(self.add_speaker_choice, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        add_speaker_sizer.Add(self.add_speaker_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        self.multi_sizer.Add(add_speaker_sizer, 0, wx.ALL, 10)
        
        # 已选择的说话人列表
        selected_label = wx.StaticText(panel, label="已选择的说话人:")
        self.multi_sizer.Add(selected_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        
        self.speaker_listbox = wx.ListBox(panel, size=(200, 120))
        self.speaker_listbox.Bind(wx.EVT_LISTBOX_DCLICK, self.on_remove_speaker)
        
        # 加载已保存的多说话人列表
        multi_speakers = self.settings.get('multi_speaker_ids', [])
        for speaker_id in multi_speakers:
            self.speaker_listbox.Append(f"说话人 {speaker_id}")
        
        self.multi_sizer.Add(self.speaker_listbox, 0, wx.EXPAND | wx.ALL, 10)
        
        remove_hint = wx.StaticText(panel, label="提示: 双击列表项可删除说话人")
        remove_hint.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        self.multi_sizer.Add(remove_hint, 0, wx.LEFT | wx.RIGHT, 10)
        
        # 说话人文本编辑框
        text_edit_label = wx.StaticText(panel, label="说话人列表 (可直接编辑，用逗号分隔):")
        self.multi_sizer.Add(text_edit_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        
        # 创建文本框显示当前说话人列表
        speaker_text = ','.join(str(sid) for sid in multi_speakers) if multi_speakers else ""
        self.speaker_text_ctrl = wx.TextCtrl(panel, value=speaker_text, size=(300, 60), 
                                           style=wx.TE_MULTILINE | wx.TE_WORDWRAP)
        self.speaker_text_ctrl.Bind(wx.EVT_TEXT, self.on_speaker_text_change)
        self.multi_sizer.Add(self.speaker_text_ctrl, 0, wx.EXPAND | wx.ALL, 10)
        
        # 应用文本编辑按钮
        apply_text_btn = wx.Button(panel, label="应用文本编辑")
        apply_text_btn.Bind(wx.EVT_BUTTON, self.on_apply_text_edit)
        self.multi_sizer.Add(apply_text_btn, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        text_hint = wx.StaticText(panel, label="提示: 在文本框中输入说话人ID，用逗号分隔，如: 0,5,10,25")
        text_hint.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        self.multi_sizer.Add(text_hint, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        # 分隔线
        separator = wx.StaticLine(panel)
        self.multi_sizer.Add(separator, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        
        # 随机说话人功能
        random_label = wx.StaticText(panel, label="随机说话人生成:")
        self.multi_sizer.Add(random_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        
        random_sizer = wx.BoxSizer(wx.HORIZONTAL)
        random_count_label = wx.StaticText(panel, label="说话人数量:")
        self.random_count_ctrl = wx.SpinCtrl(panel, value="5", min=1, max=109, size=(80, -1))
        random_generate_btn = wx.Button(panel, label="生成随机说话人")
        random_generate_btn.Bind(wx.EVT_BUTTON, self.on_generate_random_speakers)
        
        random_sizer.Add(random_count_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        random_sizer.Add(self.random_count_ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        random_sizer.Add(random_generate_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        self.multi_sizer.Add(random_sizer, 0, wx.ALL, 10)
        
        random_hint = wx.StaticText(panel, label="提示: 将随机生成指定数量的不重复说话人ID")
        random_hint.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        self.multi_sizer.Add(random_hint, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        # 按钮
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(panel, wx.ID_OK, "确定")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "取消")
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        
        # 布局
        main_sizer.Add(range_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(mode_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(self.single_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(self.multi_sizer, 1, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(btn_sizer, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        
        panel.SetSizer(main_sizer)
        
        # 绑定事件
        self.single_mode_radio.Bind(wx.EVT_RADIOBUTTON, self.on_mode_change)
        self.multi_mode_radio.Bind(wx.EVT_RADIOBUTTON, self.on_mode_change)
        ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
        
        # 设置初始模式
        is_multi_mode = self.settings.get('is_multi_speaker_mode', False)
        if is_multi_mode:
            self.multi_mode_radio.SetValue(True)
        else:
            self.single_mode_radio.SetValue(True)
        self.update_mode_ui()
    
    def on_mode_change(self, event):
        """模式切换事件"""
        self.update_mode_ui()
    
    def update_mode_ui(self):
        """更新模式UI状态"""
        is_single_mode = self.single_mode_radio.GetValue()
        
        # 启用/禁用相应的控件
        self.enable_sizer_controls(self.single_sizer, is_single_mode)
        self.enable_sizer_controls(self.multi_sizer, not is_single_mode)
        
        # 更新外观
        if is_single_mode:
            self.single_box.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
            self.multi_box.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
        else:
            self.single_box.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
            self.multi_box.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        self.Refresh()
    
    def enable_sizer_controls(self, sizer, enable):
        """启用/禁用sizer中的所有控件"""
        def enable_window(window):
            if hasattr(window, 'Enable'):
                window.Enable(enable)
                if enable:
                    window.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
                else:
                    window.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
        
        for item in sizer.GetChildren():
            if item.IsWindow():
                enable_window(item.GetWindow())
            elif item.IsSizer():
                for sub_item in item.GetSizer().GetChildren():
                    if sub_item.IsWindow():
                        enable_window(sub_item.GetWindow())
    
    def on_add_speaker(self, event):
        """添加说话人"""
        speaker_id = self.add_speaker_choice.GetSelection()
        speaker_text = f"说话人 {speaker_id}"
        
        # 检查是否已存在
        for i in range(self.speaker_listbox.GetCount()):
            if self.speaker_listbox.GetString(i) == speaker_text:
                wx.MessageBox(f"说话人 {speaker_id} 已存在", "提示", wx.OK | wx.ICON_INFORMATION)
                return
        
        self.speaker_listbox.Append(speaker_text)
        # 更新文本框
        self.update_speaker_text_from_listbox()
    
    def on_remove_speaker(self, event):
        """删除说话人"""
        selection = self.speaker_listbox.GetSelection()
        if selection != wx.NOT_FOUND:
            self.speaker_listbox.Delete(selection)
            # 更新文本框
            self.update_speaker_text_from_listbox()
    
    def on_speaker_text_change(self, event):
        """文本框内容变化事件"""
        # 这里可以添加实时验证逻辑
        pass
    
    def on_apply_text_edit(self, event):
        """应用文本编辑"""
        text_content = self.speaker_text_ctrl.GetValue().strip()
        if not text_content:
            # 清空列表
            self.speaker_listbox.Clear()
            return
        
        try:
            # 解析文本内容
            speaker_ids = []
            for item in text_content.split(','):
                item = item.strip()
                if item:
                    speaker_id = int(item)
                    if 0 <= speaker_id <= 108:
                        if speaker_id not in speaker_ids:  # 避免重复
                            speaker_ids.append(speaker_id)
                    else:
                        wx.MessageBox(f"说话人ID {speaker_id} 超出范围 (0-108)", "错误", wx.OK | wx.ICON_ERROR)
                        return
            
            # 更新列表框
            self.speaker_listbox.Clear()
            for speaker_id in sorted(speaker_ids):
                self.speaker_listbox.Append(f"说话人 {speaker_id}")
            
            # 更新文本框显示（排序后的）
            sorted_text = ','.join(str(sid) for sid in sorted(speaker_ids))
            self.speaker_text_ctrl.SetValue(sorted_text)
            
            wx.MessageBox(f"成功应用 {len(speaker_ids)} 个说话人", "成功", wx.OK | wx.ICON_INFORMATION)
            
        except ValueError as e:
            wx.MessageBox(f"文本格式错误: {str(e)}\n请使用逗号分隔的数字，如: 0,5,10,25", "错误", wx.OK | wx.ICON_ERROR)
    
    def update_speaker_text_from_listbox(self):
        """从列表框更新文本框内容"""
        speaker_ids = []
        for i in range(self.speaker_listbox.GetCount()):
            text = self.speaker_listbox.GetString(i)
            speaker_id = int(text.split()[1])  # 提取 "说话人 X" 中的 X
            speaker_ids.append(speaker_id)
        
        speaker_text = ','.join(str(sid) for sid in sorted(speaker_ids))
        self.speaker_text_ctrl.SetValue(speaker_text)
    
    def on_generate_random_speakers(self, event):
        """生成随机说话人"""
        import random
        
        try:
            count = self.random_count_ctrl.GetValue()
            if count <= 0 or count > 109:
                wx.MessageBox("说话人数量必须在1-109之间", "错误", wx.OK | wx.ICON_ERROR)
                return
            
            # 生成随机说话人ID列表（不重复）
            all_speaker_ids = list(range(109))  # 0-108
            random_speakers = random.sample(all_speaker_ids, count)
            random_speakers.sort()  # 排序以便显示
            
            # 清空现有列表
            self.speaker_listbox.Clear()
            
            # 添加随机生成的说话人
            for speaker_id in random_speakers:
                self.speaker_listbox.Append(f"说话人 {speaker_id}")
            
            # 更新文本框
            self.update_speaker_text_from_listbox()
            
            wx.MessageBox(f"成功生成 {count} 个随机说话人", "成功", wx.OK | wx.ICON_INFORMATION)
            
        except Exception as e:
            wx.MessageBox(f"生成随机说话人失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
    
    def update_speaker_controls(self):
        """更新说话人控件的范围"""
        if hasattr(self, 'main_frame') and self.main_frame and hasattr(self.main_frame, 'tts_engine') and self.main_frame.tts_engine:
            min_speaker, max_speaker = self.main_frame.tts_engine.get_speaker_range()
        else:
            min_speaker, max_speaker = 0, 108  # 默认值
        
        # 更新单说话人选择控件
        if hasattr(self, 'single_speaker_choice'):
            current_selection = self.single_speaker_choice.GetSelection()
            self.single_speaker_choice.Clear()
            for i in range(min_speaker, max_speaker + 1):
                self.single_speaker_choice.Append(f"说话人 {i}")
            # 恢复选择，如果超出范围则选择最后一个
            if min_speaker <= current_selection <= max_speaker:
                self.single_speaker_choice.SetSelection(current_selection - min_speaker)
            else:
                self.single_speaker_choice.SetSelection(max_speaker - min_speaker)
        
        # 更新添加说话人选择控件
        if hasattr(self, 'add_speaker_choice'):
            current_selection = self.add_speaker_choice.GetSelection()
            self.add_speaker_choice.Clear()
            for i in range(min_speaker, max_speaker + 1):
                self.add_speaker_choice.Append(f"说话人 {i}")
            # 恢复选择，如果超出范围则选择第一个
            if min_speaker <= current_selection <= max_speaker:
                self.add_speaker_choice.SetSelection(current_selection - min_speaker)
            else:
                self.add_speaker_choice.SetSelection(0)
        
        # 清理说话人列表中超出范围的说话人
        if hasattr(self, 'speaker_listbox'):
            items_to_remove = []
            for i in range(self.speaker_listbox.GetCount()):
                text = self.speaker_listbox.GetString(i)
                speaker_id = int(text.split()[1])  # 提取 "说话人 X" 中的 X
                if speaker_id > max_speaker:
                    items_to_remove.append(i)
            
            # 从后往前删除，避免索引变化
            for i in reversed(items_to_remove):
                self.speaker_listbox.Delete(i)

    def on_ok(self, event):
        """确定按钮事件"""
        # 保存设置
        self.settings['is_multi_speaker_mode'] = self.multi_mode_radio.GetValue()
        self.settings['single_speaker_id'] = self.single_speaker_choice.GetSelection()
        
        # 保存多说话人列表
        multi_speakers = []
        for i in range(self.speaker_listbox.GetCount()):
            text = self.speaker_listbox.GetString(i)
            speaker_id = int(text.split()[1])  # 提取 "说话人 X" 中的 X
            multi_speakers.append(speaker_id)
        self.settings['multi_speaker_ids'] = multi_speakers
        
        # 在主界面显示当前说话人设置
        if self.main_frame:
            if self.settings['is_multi_speaker_mode']:
                if multi_speakers:
                    speaker_list = ', '.join(str(sid) for sid in sorted(multi_speakers))
                    self.main_frame.add_log('INFO', f"说话人设置已更新 - 多说话人模式: [{speaker_list}]")
                else:
                    self.main_frame.add_log('INFO', "说话人设置已更新 - 多说话人模式: 未选择说话人")
            else:
                single_id = self.settings['single_speaker_id']
                self.main_frame.add_log('INFO', f"说话人设置已更新 - 单说话人模式: 说话人 {single_id}")
        
        self.EndModal(wx.ID_OK)


class ModelSettingsDialog(wx.Dialog):
    """模型设置对话框"""
    
    def __init__(self, parent, settings):
        super().__init__(parent, title="模型设置", size=(500, 300))
        self.settings = settings.copy()
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建模型设置界面"""
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 模型路径设置
        model_box = wx.StaticBox(panel, label="模型路径设置")
        model_sizer = wx.StaticBoxSizer(model_box, wx.VERTICAL)
        
        model_path_sizer = wx.BoxSizer(wx.HORIZONTAL)
        model_path_sizer.Add(wx.StaticText(panel, label="模型路径:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.model_path = wx.TextCtrl(panel, value=self.settings.get('model_path', ''), size=(300, -1))
        model_browse_btn = wx.Button(panel, label="浏览...")
        model_browse_btn.Bind(wx.EVT_BUTTON, self.on_browse_model)
        model_path_sizer.Add(self.model_path, 1, wx.EXPAND | wx.RIGHT, 5)
        model_path_sizer.Add(model_browse_btn, 0)
        model_sizer.Add(model_path_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        # 按钮
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(panel, wx.ID_OK, "确定")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "取消")
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        
        # 布局
        sizer.Add(model_sizer, 1, wx.EXPAND | wx.ALL, 10)
        sizer.Add(btn_sizer, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        
        # 绑定事件
        ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
    
    def on_browse_model(self, event):
        """浏览模型文件"""
        wildcard = "ONNX模型文件 (*.onnx)|*.onnx"
        dlg = wx.FileDialog(self, "选择模型文件", wildcard=wildcard, style=wx.FD_OPEN)
        if dlg.ShowModal() == wx.ID_OK:
            self.model_path.SetValue(dlg.GetPath())
        dlg.Destroy()
    
    def on_ok(self, event):
        """确定按钮事件"""
        self.settings['model_path'] = self.model_path.GetValue()
        self.EndModal(wx.ID_OK)


class AudioSettingsDialog(wx.Dialog):
    """音频设置对话框"""
    
    def __init__(self, parent, settings):
        super().__init__(parent, title="音频设置", size=(400, 250))
        self.settings = settings.copy()
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建音频设置界面"""
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 音频设置
        audio_box = wx.StaticBox(panel, label="音频参数设置")
        audio_sizer = wx.StaticBoxSizer(audio_box, wx.VERTICAL)
        
        # 采样率
        sample_rate_sizer = wx.BoxSizer(wx.HORIZONTAL)
        sample_rate_sizer.Add(wx.StaticText(panel, label="采样率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.sample_rate = wx.Choice(panel, choices=["16000", "22050", "44100", "48000"])
        self.sample_rate.SetStringSelection(str(self.settings.get('sample_rate', 22050)))
        sample_rate_sizer.Add(self.sample_rate, 0)
        audio_sizer.Add(sample_rate_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        # 按钮
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(panel, wx.ID_OK, "确定")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "取消")
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        
        # 布局
        sizer.Add(audio_sizer, 1, wx.EXPAND | wx.ALL, 10)
        sizer.Add(btn_sizer, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        
        # 绑定事件
        ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
    
    def on_ok(self, event):
        """确定按钮事件"""
        self.settings['sample_rate'] = int(self.sample_rate.GetStringSelection())
        self.EndModal(wx.ID_OK)


class AugmentSettingsDialog(wx.Dialog):
    """数据增强设置对话框 - 带侧面选项栏"""
    
    def __init__(self, parent, settings):
        super().__init__(parent, title="音频增强设置", size=(700, 500))
        self.settings = settings.copy()
        self.current_panel = None
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建数据增强设置界面"""
        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 左侧选项栏
        self.create_sidebar(panel, main_sizer)
        
        # 右侧设置面板区域
        self.settings_panel = wx.Panel(panel)
        self.settings_panel.SetBackgroundColour(wx.Colour(248, 250, 252))
        self.settings_sizer = wx.BoxSizer(wx.VERTICAL)
        self.settings_panel.SetSizer(self.settings_sizer)
        main_sizer.Add(self.settings_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        # 底部按钮
        btn_panel = wx.Panel(panel)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(btn_panel, wx.ID_OK, "确定")
        cancel_btn = wx.Button(btn_panel, wx.ID_CANCEL, "取消")
        btn_sizer.AddStretchSpacer()
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        btn_panel.SetSizer(btn_sizer)
        
        # 主布局
        outer_sizer = wx.BoxSizer(wx.VERTICAL)
        outer_sizer.Add(main_sizer, 1, wx.EXPAND)
        outer_sizer.Add(btn_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(outer_sizer)
        
        # 绑定事件
        ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
        
        # 默认显示音调设置
        self.show_pitch_settings()
    
    def create_sidebar(self, parent, main_sizer):
        """创建左侧选项栏"""
        sidebar = wx.Panel(parent)
        sidebar.SetBackgroundColour(wx.Colour(241, 245, 249))
        sidebar_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title = wx.StaticText(sidebar, label="增强功能")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sidebar_sizer.Add(title, 0, wx.ALL, 10)
        
        # 总开关
        self.enable_augmentation = wx.CheckBox(sidebar, label="启用音频增强")
        self.enable_augmentation.SetValue(self.settings.get('enable_augmentation', False))
        sidebar_sizer.Add(self.enable_augmentation, 0, wx.ALL, 10)
        
        sidebar_sizer.Add(wx.StaticLine(sidebar), 0, wx.EXPAND | wx.ALL, 5)
        
        # 功能选项按钮
        self.pitch_btn = wx.Button(sidebar, label="音调升降", size=(120, 35))
        self.time_btn = wx.Button(sidebar, label="时间伸缩", size=(120, 35))
        self.noise_btn = wx.Button(sidebar, label="噪声增强", size=(120, 35))
        self.reverb_btn = wx.Button(sidebar, label="混响增强", size=(120, 35))
        
        sidebar_sizer.Add(self.pitch_btn, 0, wx.ALL, 5)
        sidebar_sizer.Add(self.time_btn, 0, wx.ALL, 5)
        sidebar_sizer.Add(self.noise_btn, 0, wx.ALL, 5)
        sidebar_sizer.Add(self.reverb_btn, 0, wx.ALL, 5)
        
        # 绑定事件
        self.pitch_btn.Bind(wx.EVT_BUTTON, self.on_pitch_settings)
        self.time_btn.Bind(wx.EVT_BUTTON, self.on_time_settings)
        self.noise_btn.Bind(wx.EVT_BUTTON, self.on_noise_settings)
        self.reverb_btn.Bind(wx.EVT_BUTTON, self.on_reverb_settings)
        self.enable_augmentation.Bind(wx.EVT_CHECKBOX, self.on_augmentation_toggle)
        
        sidebar.SetSizer(sidebar_sizer)
        main_sizer.Add(sidebar, 0, wx.EXPAND | wx.ALL, 5)
        
        # 初始状态更新
        self.update_controls_state()
    
    def on_pitch_settings(self, event):
        """显示音调设置"""
        self.save_current_page_settings()  # 保存当前页面设置
        self.show_pitch_settings()
        self.update_button_states(self.pitch_btn)
    
    def on_time_settings(self, event):
        """显示时间伸缩设置"""
        self.save_current_page_settings()  # 保存当前页面设置
        self.show_time_settings()
        self.update_button_states(self.time_btn)
    
    def on_noise_settings(self, event):
        """显示噪声设置"""
        self.save_current_page_settings()  # 保存当前页面设置
        self.show_noise_settings()
        self.update_button_states(self.noise_btn)
    
    def on_reverb_settings(self, event):
        """显示混响设置"""
        self.save_current_page_settings()  # 保存当前页面设置
        self.show_reverb_settings()
        self.update_button_states(self.reverb_btn)
    
    def update_button_states(self, active_btn):
        """更新按钮状态"""
        buttons = [self.pitch_btn, self.time_btn, self.noise_btn, self.reverb_btn]
        for btn in buttons:
            if btn == active_btn:
                btn.SetBackgroundColour(wx.Colour(59, 130, 246))
                btn.SetForegroundColour(wx.Colour(255, 255, 255))
            else:
                btn.SetBackgroundColour(wx.NullColour)
                btn.SetForegroundColour(wx.NullColour)
        self.Refresh()
    
    def save_current_page_settings(self):
        """保存当前页面的设置到临时变量"""
        if not self.current_panel:
            return
            
        try:
            # 保存音调设置
            if hasattr(self, 'enable_pitch_shift') and self.enable_pitch_shift and not self.enable_pitch_shift.IsBeingDeleted():
                self.settings['enable_pitch_shift'] = self.enable_pitch_shift.GetValue()
            if hasattr(self, 'min_pitch_shift') and self.min_pitch_shift and not self.min_pitch_shift.IsBeingDeleted():
                self.settings['min_pitch_shift'] = self.min_pitch_shift.GetValue()
            if hasattr(self, 'max_pitch_shift') and self.max_pitch_shift and not self.max_pitch_shift.IsBeingDeleted():
                self.settings['max_pitch_shift'] = self.max_pitch_shift.GetValue()
                
            # 保存时间伸缩设置
            if hasattr(self, 'enable_time_stretch') and self.enable_time_stretch and not self.enable_time_stretch.IsBeingDeleted():
                self.settings['enable_time_stretch'] = self.enable_time_stretch.GetValue()
            if hasattr(self, 'min_speed_factor') and self.min_speed_factor and not self.min_speed_factor.IsBeingDeleted():
                self.settings['min_speed_factor'] = self.min_speed_factor.GetValue()
            if hasattr(self, 'max_speed_factor') and self.max_speed_factor and not self.max_speed_factor.IsBeingDeleted():
                self.settings['max_speed_factor'] = self.max_speed_factor.GetValue()
                
            # 保存噪声设置
            if hasattr(self, 'enable_noise') and self.enable_noise and not self.enable_noise.IsBeingDeleted():
                self.settings['enable_noise'] = self.enable_noise.GetValue()
            if hasattr(self, 'noise_checkboxes') and self.noise_checkboxes:
                selected_noise_ids = []
                for noise_id, checkbox in self.noise_checkboxes.items():
                    if not checkbox.IsBeingDeleted() and checkbox.GetValue():
                        selected_noise_ids.append(noise_id)
                self.settings['noise_ids'] = selected_noise_ids
            if hasattr(self, 'min_noise_amplitude') and self.min_noise_amplitude and not self.min_noise_amplitude.IsBeingDeleted():
                self.settings['min_noise_amplitude'] = self.min_noise_amplitude.GetValue()
            if hasattr(self, 'max_noise_amplitude') and self.max_noise_amplitude and not self.max_noise_amplitude.IsBeingDeleted():
                self.settings['max_noise_amplitude'] = self.max_noise_amplitude.GetValue()
                
            # 保存混响设置
            if hasattr(self, 'enable_reverb') and self.enable_reverb and not self.enable_reverb.IsBeingDeleted():
                self.settings['enable_reverb'] = self.enable_reverb.GetValue()
            if hasattr(self, 'rir_dir_text') and self.rir_dir_text and not self.rir_dir_text.IsBeingDeleted():
                self.settings['rir_dir'] = self.rir_dir_text.GetValue()
            if hasattr(self, 'room_size_choice') and self.room_size_choice and not self.room_size_choice.IsBeingDeleted():
                self.settings['room_size'] = self.room_size_choice.GetStringSelection()
            if hasattr(self, 'wet_level_slider') and self.wet_level_slider and not self.wet_level_slider.IsBeingDeleted():
                self.settings['wet_level'] = self.wet_level_slider.GetValue() / 100.0
            if hasattr(self, 'enable_synthetic') and self.enable_synthetic and not self.enable_synthetic.IsBeingDeleted():
                self.settings['enable_synthetic_rir'] = self.enable_synthetic.GetValue()
                
        except (RuntimeError, AttributeError):
            pass  # 忽略已销毁的控件
    
    def clear_settings_panel(self):
        """清空设置面板"""
        if self.current_panel:
            self.current_panel.Destroy()
            self.current_panel = None
    
    def show_pitch_settings(self):
        """显示音调升降设置面板"""
        self.clear_settings_panel()
        
        self.current_panel = wx.Panel(self.settings_panel)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title = wx.StaticText(self.current_panel, label="音调升降设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sizer.Add(title, 0, wx.ALL, 15)
        
        # 启用开关
        self.enable_pitch_shift = wx.CheckBox(self.current_panel, label="启用音调变换")
        self.enable_pitch_shift.SetValue(self.settings.get('enable_pitch_shift', True))
        sizer.Add(self.enable_pitch_shift, 0, wx.ALL, 10)
        
        # 音调范围设置
        pitch_box = wx.StaticBox(self.current_panel, label="音调变换范围")
        pitch_sizer = wx.StaticBoxSizer(pitch_box, wx.VERTICAL)
        
        # 最小音调偏移
        min_pitch_sizer = wx.BoxSizer(wx.HORIZONTAL)
        min_pitch_sizer.Add(wx.StaticText(self.current_panel, label="最小偏移 (半音):"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.min_pitch_shift = wx.SpinCtrlDouble(self.current_panel, min=-12.0, max=12.0, inc=0.5)
        self.min_pitch_shift.SetValue(self.settings.get('min_pitch_shift', -2.0))
        min_pitch_sizer.Add(self.min_pitch_shift, 0)
        pitch_sizer.Add(min_pitch_sizer, 0, wx.ALL, 5)
        
        # 最大音调偏移
        max_pitch_sizer = wx.BoxSizer(wx.HORIZONTAL)
        max_pitch_sizer.Add(wx.StaticText(self.current_panel, label="最大偏移 (半音):"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.max_pitch_shift = wx.SpinCtrlDouble(self.current_panel, min=-12.0, max=12.0, inc=0.5)
        self.max_pitch_shift.SetValue(self.settings.get('max_pitch_shift', 2.0))
        max_pitch_sizer.Add(self.max_pitch_shift, 0)
        pitch_sizer.Add(max_pitch_sizer, 0, wx.ALL, 5)
        

        
        sizer.Add(pitch_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        # 说明文本
        info_text = wx.StaticText(self.current_panel, 
                                 label="音调变换会改变音频的音高，但保持时长不变。\n正值表示升调，负值表示降调。")
        info_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(info_text, 0, wx.ALL, 10)
        
        self.current_panel.SetSizer(sizer)
        
        # 重新布局
        self.settings_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.settings_panel.Layout()
    
    def show_time_settings(self):
        """显示时间伸缩设置面板"""
        self.clear_settings_panel()
        
        self.current_panel = wx.Panel(self.settings_panel)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title = wx.StaticText(self.current_panel, label="时间伸缩设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sizer.Add(title, 0, wx.ALL, 15)
        
        # 启用开关
        self.enable_time_stretch = wx.CheckBox(self.current_panel, label="启用时间拉伸")
        self.enable_time_stretch.SetValue(self.settings.get('enable_time_stretch', True))
        sizer.Add(self.enable_time_stretch, 0, wx.ALL, 10)
        
        # 时间伸缩范围设置
        time_box = wx.StaticBox(self.current_panel, label="时间伸缩范围")
        time_sizer = wx.StaticBoxSizer(time_box, wx.VERTICAL)
        
        # 最小速度倍率
        min_speed_sizer = wx.BoxSizer(wx.HORIZONTAL)
        min_speed_sizer.Add(wx.StaticText(self.current_panel, label="最小速度倍率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.min_speed_factor = wx.SpinCtrlDouble(self.current_panel, min=0.5, max=2.0, inc=0.1)
        self.min_speed_factor.SetValue(self.settings.get('min_speed_factor', 0.8))
        min_speed_sizer.Add(self.min_speed_factor, 0)
        time_sizer.Add(min_speed_sizer, 0, wx.ALL, 5)
        
        # 最大速度倍率
        max_speed_sizer = wx.BoxSizer(wx.HORIZONTAL)
        max_speed_sizer.Add(wx.StaticText(self.current_panel, label="最大速度倍率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.max_speed_factor = wx.SpinCtrlDouble(self.current_panel, min=0.5, max=2.0, inc=0.1)
        self.max_speed_factor.SetValue(self.settings.get('max_speed_factor', 1.2))
        max_speed_sizer.Add(self.max_speed_factor, 0)
        time_sizer.Add(max_speed_sizer, 0, wx.ALL, 5)
        

        
        sizer.Add(time_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        # 说明文本
        info_text = wx.StaticText(self.current_panel, 
                                 label="时间伸缩会改变音频的播放速度，但保持音高不变。\n小于1.0表示减慢，大于1.0表示加快。")
        info_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(info_text, 0, wx.ALL, 10)
        
        self.current_panel.SetSizer(sizer)
        
        # 重新布局
        self.settings_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.settings_panel.Layout()
    
    def show_noise_settings(self):
        """显示噪声增强设置面板"""
        self.clear_settings_panel()
        
        self.current_panel = wx.Panel(self.settings_panel)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title = wx.StaticText(self.current_panel, label="噪声增强设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sizer.Add(title, 0, wx.ALL, 15)
        
        # 启用开关
        self.enable_noise = wx.CheckBox(self.current_panel, label="启用噪声增强")
        self.enable_noise.SetValue(self.settings.get('enable_noise', True))
        self.enable_noise.Bind(wx.EVT_CHECKBOX, self.on_augmentation_toggle)
        sizer.Add(self.enable_noise, 0, wx.ALL, 10)
        
        # 噪声类型选择（多选）
        noise_type_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "噪声类型选择")
        
        # 噪声ID对照表
        self.noise_id_mapping = {
            "0001": "人声噪音",
            "0010": "电话铃声噪音", 
            "0019": "掌声",
            "0040": "手机震动噪音",
            "0042": "雨声"
        }
        
        # 创建复选框列表
        self.noise_checkboxes = {}
        current_noise_ids = self.settings.get('noise_ids', ["0001"])  # 默认选择人声噪音
        
        for noise_id, description in self.noise_id_mapping.items():
            checkbox = wx.CheckBox(self.current_panel, label=f"{noise_id}: {description}")
            checkbox.SetValue(noise_id in current_noise_ids)
            self.noise_checkboxes[noise_id] = checkbox
            noise_type_box.Add(checkbox, 0, wx.ALL, 3)
        
        sizer.Add(noise_type_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 噪声强度设置
        amplitude_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "噪声强度范围")
        
        # 最小振幅
        min_amp_sizer = wx.BoxSizer(wx.HORIZONTAL)
        min_amp_label = wx.StaticText(self.current_panel, label="最小振幅:")
        min_amp_sizer.Add(min_amp_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        
        self.min_noise_amplitude = wx.SpinCtrlDouble(self.current_panel, 
                                                   value=str(self.settings.get('min_noise_amplitude', 0.001)),
                                                   min=0.0001, max=0.1, inc=0.001)
        self.min_noise_amplitude.SetDigits(4)
        min_amp_sizer.Add(self.min_noise_amplitude, 1, wx.EXPAND)
        amplitude_box.Add(min_amp_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # 最大振幅
        max_amp_sizer = wx.BoxSizer(wx.HORIZONTAL)
        max_amp_label = wx.StaticText(self.current_panel, label="最大振幅:")
        max_amp_sizer.Add(max_amp_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        
        self.max_noise_amplitude = wx.SpinCtrlDouble(self.current_panel,
                                                   value=str(self.settings.get('max_noise_amplitude', 0.015)),
                                                   min=0.0001, max=0.1, inc=0.001)
        self.max_noise_amplitude.SetDigits(4)
        max_amp_sizer.Add(self.max_noise_amplitude, 1, wx.EXPAND)
        amplitude_box.Add(max_amp_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        sizer.Add(amplitude_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 说明文本
        info_text = wx.StaticText(self.current_panel, 
                                label="• 振幅值越大，噪声越明显\n"
                                      "• 可以同时选择多种噪声类型\n"
                                      "• 每种选中的噪声类型都会生成对应的增强音频\n"
                                      "• TTS音频已自动在头尾增加0.8秒空白以适配触发式噪音")
        info_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(info_text, 0, wx.ALL, 10)
        
        self.current_panel.SetSizer(sizer)
        
        # 重新布局
        self.settings_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.settings_panel.Layout()
        
        # 更新控件状态
        self.update_controls_state()
    
    def show_reverb_settings(self):
        """显示混响增强设置面板"""
        self.clear_settings_panel()
        
        # 使用ScrolledPanel替代普通Panel，添加滚动功能
        self.current_panel = scrolled.ScrolledPanel(self.settings_panel)
        self.current_panel.SetupScrolling(scroll_x=False, scroll_y=True)
        self.current_panel.SetScrollRate(5, 20)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题
        title = wx.StaticText(self.current_panel, label="RIR混响增强设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sizer.Add(title, 0, wx.ALL, 15)
        
        # 启用开关
        self.enable_reverb = wx.CheckBox(self.current_panel, label="启用RIR混响增强")
        self.enable_reverb.SetValue(self.settings.get('enable_reverb', True))
        self.enable_reverb.Bind(wx.EVT_CHECKBOX, self.on_reverb_toggle)
        sizer.Add(self.enable_reverb, 0, wx.ALL, 10)
        
        # RIR目录设置
        rir_dir_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "RIR数据目录")
        
        rir_dir_panel = wx.Panel(self.current_panel)
        rir_dir_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.rir_dir_text = wx.TextCtrl(rir_dir_panel, value=self.settings.get('rir_dir', '../data/rir'), size=(300, -1))
        rir_dir_sizer.Add(self.rir_dir_text, 1, wx.EXPAND | wx.RIGHT, 5)
        
        browse_btn = wx.Button(rir_dir_panel, label="浏览")
        browse_btn.Bind(wx.EVT_BUTTON, self.on_browse_rir_dir)
        rir_dir_sizer.Add(browse_btn, 0, wx.EXPAND)
        
        rir_dir_panel.SetSizer(rir_dir_sizer)
        rir_dir_box.Add(rir_dir_panel, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(rir_dir_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 房间大小选择
        room_size_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "房间大小")
        
        self.room_size_choice = wx.Choice(self.current_panel, choices=["all", "small", "medium", "large"])
        self.room_size_choice.SetSelection(0)  # 默认选择"all"
        current_room_size = self.settings.get('room_size', 'all')
        if current_room_size in ["all", "small", "medium", "large"]:
            self.room_size_choice.SetStringSelection(current_room_size)
        
        room_size_box.Add(self.room_size_choice, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(room_size_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 混响强度设置
        wet_level_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "混响强度")
        
        wet_level_panel = wx.Panel(self.current_panel)
        wet_level_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.wet_level_slider = wx.Slider(wet_level_panel, value=int(self.settings.get('wet_level', 0.5) * 100), 
                                         minValue=0, maxValue=100, style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        wet_level_sizer.Add(self.wet_level_slider, 1, wx.EXPAND | wx.RIGHT, 10)
        
        self.wet_level_text = wx.StaticText(wet_level_panel, label=f"{self.settings.get('wet_level', 0.5):.2f}")
        wet_level_sizer.Add(self.wet_level_text, 0, wx.ALIGN_CENTER_VERTICAL)
        
        self.wet_level_slider.Bind(wx.EVT_SLIDER, self.on_wet_level_change)
        
        wet_level_panel.SetSizer(wet_level_sizer)
        wet_level_box.Add(wet_level_panel, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(wet_level_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 合成RIR选项
        synthetic_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "合成RIR选项")
        
        self.enable_synthetic = wx.CheckBox(self.current_panel, label="启用合成RIR（当真实RIR文件不可用时）")
        self.enable_synthetic.SetValue(self.settings.get('enable_synthetic_rir', True))
        synthetic_box.Add(self.enable_synthetic, 0, wx.ALL, 5)
        
        sizer.Add(synthetic_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 状态信息
        self.rir_status_text = wx.StaticText(self.current_panel, label="状态: 未初始化")
        self.rir_status_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(self.rir_status_text, 0, wx.ALL, 10)
        
        # 测试按钮
        test_btn = wx.Button(self.current_panel, label="测试RIR效果")
        test_btn.Bind(wx.EVT_BUTTON, self.on_test_rir)
        sizer.Add(test_btn, 0, wx.ALL, 10)
        
        self.current_panel.SetSizer(sizer)
        
        # 重新布局
        self.settings_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.settings_panel.Layout()
        
        # 更新控件状态
        self.update_reverb_controls()
    
    def on_reverb_toggle(self, event):
        """混响开关切换事件"""
        self.update_reverb_controls()
    
    def update_reverb_controls(self):
        """更新混响控件状态"""
        enabled = self.enable_reverb.GetValue()
        if hasattr(self, 'rir_dir_text'):
            self.rir_dir_text.Enable(enabled)
        if hasattr(self, 'room_size_choice'):
            self.room_size_choice.Enable(enabled)
        if hasattr(self, 'wet_level_slider'):
            self.wet_level_slider.Enable(enabled)
        if hasattr(self, 'enable_synthetic'):
            self.enable_synthetic.Enable(enabled)
    
    def on_browse_rir_dir(self, event):
        """浏览RIR目录"""
        dlg = wx.DirDialog(self, "选择RIR数据目录")
        if dlg.ShowModal() == wx.ID_OK:
            self.rir_dir_text.SetValue(dlg.GetPath())
        dlg.Destroy()
    
    def on_wet_level_change(self, event):
        """混响强度滑块变化事件"""
        value = self.wet_level_slider.GetValue() / 100.0
        self.wet_level_text.SetLabel(f"{value:.2f}")
    
    def on_test_rir(self, event):
        """测试RIR效果"""
        try:
            # 创建RIR配置
            rir_config = RIRConfig(
                rir_dir=self.rir_dir_text.GetValue(),
                enable_synthetic_rir=self.enable_synthetic.GetValue(),
                wet_level=self.wet_level_slider.GetValue() / 100.0
            )
            
            # 创建RIR处理器
            rir_processor = RIRProcessor(rir_config)
            
            # 更新状态
            summary = rir_processor.get_room_info_summary()
            room_size = self.room_size_choice.GetStringSelection()
            rir_count = summary["rir_counts"].get(room_size, 0)
            
            self.rir_status_text.SetLabel(f"状态: 已就绪 - {room_size}房间RIR数量: {rir_count}")
            self.rir_status_text.SetForegroundColour(wx.Colour(0, 150, 0))
            
            # 生成测试音频
            import numpy as np
            duration = 1.0
            sample_rate = 16000
            frequency = 440
            
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            test_audio = 0.5 * np.sin(2 * np.pi * frequency * t)
            
            # 应用RIR
            reverb_audio = rir_processor.apply_rir(
                test_audio, 
                room_size=room_size,
                wet_level=rir_config.wet_level
            )
            
            # 保存测试文件
            import os
            output_dir = "test_output"
            os.makedirs(output_dir, exist_ok=True)
            
            import soundfile as sf
            test_file = os.path.join(output_dir, f"rir_test_{room_size}.wav")
            sf.write(test_file, reverb_audio, sample_rate)
            
            wx.MessageBox(f"RIR测试完成！\n房间大小: {room_size}\n混响强度: {rir_config.wet_level:.2f}\n测试文件: {test_file}", 
                         "测试成功", wx.OK | wx.ICON_INFORMATION)
            
        except Exception as e:
            self.rir_status_text.SetLabel(f"状态: 错误 - {str(e)}")
            self.rir_status_text.SetForegroundColour(wx.Colour(200, 0, 0))
            wx.MessageBox(f"RIR测试失败:\n{str(e)}", "测试失败", wx.OK | wx.ICON_ERROR)
    
    def on_augmentation_toggle(self, event):
        """音频增强总开关切换事件"""
        self.update_controls_state()
    
    def update_controls_state(self):
        """更新控件状态"""
        enabled = self.enable_augmentation.GetValue()
        self.pitch_btn.Enable(enabled)
        self.time_btn.Enable(enabled)
        self.noise_btn.Enable(enabled)
        self.reverb_btn.Enable(enabled)
        
        # 更新当前面板的控件状态，但不影响各增强类型的复选框
        if self.current_panel:
            for child in self.current_panel.GetChildren():
                # 只禁用参数控件（SpinCtrlDouble），不禁用增强类型的复选框
                if isinstance(child, (wx.SpinCtrlDouble, wx.Slider)) and child != self.enable_augmentation:
                    child.Enable(enabled)
                # 对于复选框，只有在总开关关闭时才禁用，但保持其选中状态
                elif isinstance(child, wx.CheckBox) and child != self.enable_augmentation:
                    # 增强类型的复选框应该独立于总开关，只在总开关关闭时禁用界面交互
                    child.Enable(enabled)
    
    def on_ok(self, event):
        """确定按钮事件"""
        # 保存当前页面的设置（最后一次保存）
        self.save_current_page_settings()
        
        # 保存总开关
        try:
            self.settings['enable_augmentation'] = self.enable_augmentation.GetValue()
        except RuntimeError:
            self.settings['enable_augmentation'] = False
        
        # 保存其他默认设置
        self.settings['enable_filtering'] = True
        
        self.EndModal(wx.ID_OK)


class AllSettingsDialog(wx.Dialog):
    """所有设置对话框"""
    
    def __init__(self, parent, settings):
        super().__init__(parent, title="所有设置", size=(600, 600))
        self.settings = settings.copy()
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建所有设置界面"""
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 创建笔记本控件
        notebook = wx.Notebook(panel)
        
        # 说话人设置页面
        speaker_panel = wx.Panel(notebook)
        self.create_speaker_page(speaker_panel)
        notebook.AddPage(speaker_panel, "说话人")
        
        # 模型设置页面
        model_panel = wx.Panel(notebook)
        self.create_model_page(model_panel)
        notebook.AddPage(model_panel, "模型")
        
        # 音频设置页面
        audio_panel = wx.Panel(notebook)
        self.create_audio_page(audio_panel)
        notebook.AddPage(audio_panel, "音频")
        
        # 数据增强设置页面
        augment_panel = wx.Panel(notebook)
        self.create_augment_page(augment_panel)
        notebook.AddPage(augment_panel, "数据增强")
        
        # 按钮
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(panel, wx.ID_OK, "确定")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "取消")
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        
        # 布局
        sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 10)
        sizer.Add(btn_sizer, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        
        # 绑定事件
        ok_btn.Bind(wx.EVT_BUTTON, self.on_ok)
    
    def create_speaker_page(self, parent):
        """创建说话人设置页面"""
        # 这里简化显示，实际可以嵌入完整的说话人设置
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(parent, label="说话人设置请使用专门的说话人设置对话框")
        sizer.Add(label, 0, wx.ALL, 20)
        parent.SetSizer(sizer)
    
    def create_model_page(self, parent):
        """创建模型设置页面"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        model_path_sizer = wx.BoxSizer(wx.HORIZONTAL)
        model_path_sizer.Add(wx.StaticText(parent, label="模型路径:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.model_path = wx.TextCtrl(parent, value=self.settings.get('model_path', ''), size=(300, -1))
        model_browse_btn = wx.Button(parent, label="浏览...")
        model_browse_btn.Bind(wx.EVT_BUTTON, self.on_browse_model)
        model_path_sizer.Add(self.model_path, 1, wx.EXPAND | wx.RIGHT, 5)
        model_path_sizer.Add(model_browse_btn, 0)
        
        sizer.Add(model_path_sizer, 0, wx.EXPAND | wx.ALL, 20)
        parent.SetSizer(sizer)
    
    def create_audio_page(self, parent):
        """创建音频设置页面"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        sample_rate_sizer = wx.BoxSizer(wx.HORIZONTAL)
        sample_rate_sizer.Add(wx.StaticText(parent, label="采样率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.sample_rate = wx.Choice(parent, choices=["16000", "22050", "44100", "48000"])
        self.sample_rate.SetStringSelection(str(self.settings.get('sample_rate', 22050)))
        sample_rate_sizer.Add(self.sample_rate, 0)
        
        sizer.Add(sample_rate_sizer, 0, wx.EXPAND | wx.ALL, 20)
        parent.SetSizer(sizer)
    
    def create_augment_page(self, parent):
        """创建数据增强设置页面"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        self.enable_noise = wx.CheckBox(parent, label="启用噪声增强")
        self.enable_noise.SetValue(self.settings.get('enable_noise', True))
        sizer.Add(self.enable_noise, 0, wx.ALL, 20)
        
        self.enable_reverb = wx.CheckBox(parent, label="启用混响增强")
        self.enable_reverb.SetValue(self.settings.get('enable_reverb', True))
        sizer.Add(self.enable_reverb, 0, wx.ALL, 20)
        
        intensity_sizer = wx.BoxSizer(wx.HORIZONTAL)
        intensity_sizer.Add(wx.StaticText(parent, label="增强强度:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.augment_intensity = wx.Slider(parent, value=int(self.settings.get('augment_intensity', 50)), 
                                         minValue=0, maxValue=100, style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        intensity_sizer.Add(self.augment_intensity, 1, wx.EXPAND)
        sizer.Add(intensity_sizer, 0, wx.EXPAND | wx.ALL, 20)
        
        parent.SetSizer(sizer)
    
    def on_browse_model(self, event):
        """浏览模型文件"""
        wildcard = "ONNX模型文件 (*.onnx)|*.onnx"
        dlg = wx.FileDialog(self, "选择模型文件", wildcard=wildcard, style=wx.FD_OPEN)
        if dlg.ShowModal() == wx.ID_OK:
            self.model_path.SetValue(dlg.GetPath())
        dlg.Destroy()
    
    def on_ok(self, event):
        """确定按钮事件"""
        self.settings['model_path'] = self.model_path.GetValue()
        self.settings['sample_rate'] = int(self.sample_rate.GetStringSelection())
        self.settings['enable_noise'] = self.enable_noise.GetValue()
        self.settings['enable_reverb'] = self.enable_reverb.GetValue()
        self.settings['augment_intensity'] = self.augment_intensity.GetValue()
        self.EndModal(wx.ID_OK)


class LogPanel(wx.Panel):
    """日志输出面板"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.create_ui()
        
    def create_ui(self):
        """创建日志界面"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题和控制
        header_sizer = wx.BoxSizer(wx.HORIZONTAL)
        title = wx.StaticText(self, label="输出日志")
        title.SetFont(title.GetFont().Bold())
        header_sizer.Add(title, 1, wx.ALIGN_CENTER_VERTICAL)
        
        # 日志级别选择
        level_sizer = wx.BoxSizer(wx.HORIZONTAL)
        level_sizer.Add(wx.StaticText(self, label="级别:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.log_level = wx.Choice(self, choices=["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.SetSelection(1)  # 默认INFO
        self.log_level.Bind(wx.EVT_CHOICE, self.on_level_change)
        level_sizer.Add(self.log_level, 0, wx.RIGHT, 10)
        
        # 清空按钮
        clear_btn = wx.Button(self, label="清空", size=(60, 25))
        clear_btn.Bind(wx.EVT_BUTTON, self.on_clear)
        level_sizer.Add(clear_btn, 0)
        
        header_sizer.Add(level_sizer, 0, wx.ALIGN_CENTER_VERTICAL)
        
        # 日志文本框
        self.log_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.log_text.SetBackgroundColour(wx.Colour(248, 249, 250))
        self.log_text.SetFont(wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        
        # 布局
        sizer.Add(header_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.log_text, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(sizer)
        
        # 日志颜色
        self.log_colors = {
            'DEBUG': wx.Colour(108, 117, 125),
            'INFO': wx.Colour(13, 110, 253),
            'WARNING': wx.Colour(255, 193, 7),
            'ERROR': wx.Colour(220, 53, 69)
        }
        
        self.current_level = 'INFO'
    
    def add_log(self, level, message):
        """添加日志消息"""
        if self.should_show_level(level):
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_line = f"[{timestamp}] {level}: {message}\n"
            
            # 设置颜色
            self.log_text.SetDefaultStyle(wx.TextAttr(self.log_colors.get(level, wx.Colour(0, 0, 0))))
            self.log_text.AppendText(log_line)
            
            # 滚动到底部
            self.log_text.SetInsertionPointEnd()
    
    def should_show_level(self, level):
        """判断是否应该显示该级别的日志"""
        levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR']
        current_index = levels.index(self.current_level)
        level_index = levels.index(level)
        return level_index >= current_index
    
    def on_level_change(self, event):
        """日志级别改变事件"""
        self.current_level = self.log_level.GetStringSelection()
    
    def on_clear(self, event):
        """清空日志"""
        self.log_text.Clear()


class ModernKWSFrame(wx.Frame):
    """KWS关键词测试工具主窗口"""
    
    def __init__(self):
        super().__init__(None, title="KWS关键词测试工具", size=(1400, 800))
        
        self.logger = get_logger("ModernKWS")
        self.tts_engine = TTSEngine()
        self.latest_positive_file = None
        self.latest_negative_file = None
        # 拼接大音频缓冲区与锁
        self.concat_audio_map = {"positive": [], "negative": []}  # 每项为(audio_array, sample_rate)
        self.concat_lock = threading.Lock()
        
        # 音频序列记录缓冲区，用于生成序列文档
        self.audio_sequence_map = {"positive": [], "negative": []}  # 每项为序列信息字典
        
        # 音频增强器
        self.audio_augmenter = None
        
        # 实时播放器将直接从UI文本框获取正负样本
        
        # 设置图标和样式
        self.SetBackgroundColour(wx.Colour(ModernTheme.BACKGROUND))
        
        # 初始化设置
        self.settings = {
            'model_path': str(Path(__file__).parent.parent / "model" / "piper-standard" / "en_GB-vctk-medium.onnx"),
            'sample_rate': 22050,
            
            # 数据增强设置
            'enable_augmentation': True,
            'enable_noise': True,
            'enable_reverb': True,
            'enable_pitch_shift': True,
            'enable_time_stretch': True,
            'augment_intensity': 50,
            
            # 说话人设置
            'is_multi_speaker_mode': False,
            'single_speaker_id': 0,
            'multi_speaker_ids': []
        }
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建界面
        self.create_ui()
        
        # 居中显示
        self.Center()
        
        # 初始化TTS引擎和音频增强器
        wx.CallAfter(self.initialize_tts)
        wx.CallAfter(self.initialize_audio_augmenter)
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = wx.MenuBar()
        
        # 设置菜单
        settings_menu = wx.Menu()
        
        # 说话人设置
        speaker_item = settings_menu.Append(wx.ID_ANY, "说话人设置\tCtrl+S", "配置说话人相关设置")
        self.Bind(wx.EVT_MENU, self.on_speaker_settings, speaker_item)
        
        # 模型位置
        model_item = settings_menu.Append(wx.ID_ANY, "模型设置\tCtrl+M", "配置TTS模型路径")
        self.Bind(wx.EVT_MENU, self.on_model_settings, model_item)
        
        # 音频设置
        audio_item = settings_menu.Append(wx.ID_ANY, "音频设置\tCtrl+A", "配置音频参数")
        self.Bind(wx.EVT_MENU, self.on_audio_settings, audio_item)
        
        settings_menu.AppendSeparator()
        
        # 音频数据增强设置
        augment_item = settings_menu.Append(wx.ID_ANY, "数据增强设置\tCtrl+D", "配置音频数据增强参数")
        self.Bind(wx.EVT_MENU, self.on_augment_settings, augment_item)
        
        settings_menu.AppendSeparator()
        
        # 所有设置
        all_settings_item = settings_menu.Append(wx.ID_ANY, "所有设置\tCtrl+P", "打开设置对话框")
        self.Bind(wx.EVT_MENU, self.on_all_settings, all_settings_item)
        
        menubar.Append(settings_menu, "设置(&S)")
        
        # 帮助菜单
        help_menu = wx.Menu()
        about_item = help_menu.Append(wx.ID_ABOUT, "关于\tF1", "关于本程序")
        self.Bind(wx.EVT_MENU, self.on_about, about_item)
        menubar.Append(help_menu, "帮助(&H)")
        
        self.SetMenuBar(menubar)
    
    def create_ui(self):
        """创建用户界面"""
        # 创建主面板
        main_panel = wx.Panel(self)
        main_panel.SetBackgroundColour(wx.Colour(ModernTheme.BACKGROUND))
        
        # 创建主布局
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 标题栏
        self.create_header(main_panel, main_sizer)
        
        # 内容区域 - 使用水平分割
        content_splitter = wx.SplitterWindow(main_panel, style=wx.SP_3D | wx.SP_LIVE_UPDATE)
        content_splitter.SetMinimumPaneSize(300)
        
        # 左侧面板 - TTS功能（使用滚动面板）
        left_panel = scrolled.ScrolledPanel(content_splitter)
        left_panel.SetBackgroundColour(wx.Colour(ModernTheme.BACKGROUND))
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # TTS功能面板
        self.create_tts_panel(left_panel, left_sizer)
        
        left_panel.SetSizer(left_sizer)
        left_panel.SetupScrolling(scroll_x=False, scroll_y=True)  # 只允许垂直滚动
        
        # 右侧面板 - 日志输出
        self.log_panel = LogPanel(content_splitter)
        
        # 设置分割窗口
        content_splitter.SplitVertically(left_panel, self.log_panel)
        content_splitter.SetSashGravity(0.7)  # 左侧占70%
        
        main_sizer.Add(content_splitter, 1, wx.EXPAND | wx.ALL, 20)
        
        # 状态栏
        self.create_status_bar(main_panel, main_sizer)
        
        main_panel.SetSizer(main_sizer)
    
    def create_header(self, parent, sizer):
        """创建标题栏"""
        header_panel = wx.Panel(parent)
        header_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        header_panel.SetMinSize((-1, 80))
        
        header_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 标题
        title_label = wx.StaticText(header_panel, label="KWS关键词测试工具")
        title_font = title_label.GetFont()
        title_font.SetPointSize(18)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        title_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        # 副标题
        subtitle_label = wx.StaticText(header_panel, label="基于Piper TTS的语音合成与关键词检测")
        subtitle_font = subtitle_label.GetFont()
        subtitle_font.SetPointSize(10)
        subtitle_label.SetFont(subtitle_font)
        subtitle_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        
        # 标题布局
        title_sizer = wx.BoxSizer(wx.VERTICAL)
        title_sizer.Add(title_label, 0, wx.EXPAND)
        title_sizer.Add(subtitle_label, 0, wx.EXPAND | wx.TOP, 5)
        
        header_sizer.Add(title_sizer, 1, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 20)
        
        header_panel.SetSizer(header_sizer)
        sizer.Add(header_panel, 0, wx.EXPAND)
    
    def create_tts_panel(self, parent, sizer):
        """创建TTS功能面板"""
        tts_panel = wx.Panel(parent)
        tts_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        tts_panel.SetMinSize((500, -1))
        
        tts_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 面板标题
        title_label = wx.StaticText(tts_panel, label="TTS语音合成")
        title_font = title_label.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        title_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        tts_sizer.Add(title_label, 0, wx.ALL, 20)
        
        # 模型选择区域
        self.create_model_selection_section(tts_panel, tts_sizer)
        
        # 正向提示词区域
        self.create_positive_section(tts_panel, tts_sizer)
        
        # 分隔线
        line = wx.StaticLine(tts_panel)
        line.SetBackgroundColour(wx.Colour(ModernTheme.BORDER))
        tts_sizer.Add(line, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 20)
        
        # 逆向提示词区域
        self.create_negative_section(tts_panel, tts_sizer)

        # 底部批量生成按钮
        all_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.generate_all_btn = ModernButton(tts_panel, label="开始生成", primary=True)
        self.generate_all_btn.Bind(wx.EVT_BUTTON, self.on_generate_all)
        all_btn_sizer.AddStretchSpacer()
        all_btn_sizer.Add(self.generate_all_btn, 0)
        tts_sizer.Add(all_btn_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 分隔线
        line2 = wx.StaticLine(tts_panel)
        line2.SetBackgroundColour(wx.Colour(ModernTheme.BORDER))
        tts_sizer.Add(line2, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 实时播放器区域
        self.create_realtime_player_section(tts_panel, tts_sizer)
        
        tts_panel.SetSizer(tts_sizer)
        sizer.Add(tts_panel, 1, wx.EXPAND | wx.RIGHT, 10)
    
    def create_model_selection_section(self, parent, sizer):
        """创建模型选择区域"""
        # 模型选择标题
        model_label = wx.StaticText(parent, label="TTS模型选择")
        model_font = model_label.GetFont()
        model_font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        model_label.SetFont(model_font)
        model_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        sizer.Add(model_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 模型选择控件
        model_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 获取可用模型
        available_models = self.tts_engine.get_available_models()
        model_choices = []
        model_keys = []
        
        for key, info in available_models.items():
            model_choices.append(f"{info['name']} ({info['speakers']}个说话人)")
            model_keys.append(key)
        
        if not model_choices:
            model_choices = ["无可用模型"]
            model_keys = ["none"]
        
        self.model_choice = wx.Choice(parent, choices=model_choices)
        self.model_choice.SetSelection(0)
        self.model_choice.Bind(wx.EVT_CHOICE, self.on_model_changed)
        self.model_keys = model_keys  # 保存模型键值对应关系
        
        # 说话人范围显示
        self.speaker_range_label = wx.StaticText(parent, label="说话人范围: 0-108")
        self.speaker_range_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        
        model_sizer.Add(wx.StaticText(parent, label="模型:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        model_sizer.Add(self.model_choice, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 20)
        model_sizer.Add(self.speaker_range_label, 0, wx.ALIGN_CENTER_VERTICAL)
        
        sizer.Add(model_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 更新说话人范围显示
        self.update_speaker_range_display()
    
    def create_positive_section(self, parent, sizer):
        """创建正向提示词区域"""
        # 标题
        pos_label = wx.StaticText(parent, label="正向提示词（唤醒词）")
        pos_font = pos_label.GetFont()
        pos_font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        pos_label.SetFont(pos_font)
        pos_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        sizer.Add(pos_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 文本输入
        self.positive_text = ModernTextCtrl(
            parent, 
            style=wx.TE_MULTILINE,
            placeholder="输入唤醒词，每行一个\n例如：\nhey vibe\nhello assistant"
        )
        self.positive_text.SetMinSize((-1, 100))
        
        sizer.Add(self.positive_text, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 按钮
        pos_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.generate_positive_btn = ModernButton(parent, label="生成正向样本", primary=True)
        self.generate_positive_btn.Bind(wx.EVT_BUTTON, self.on_generate_positive)
        
        self.play_positive_btn = ModernButton(parent, label="播放预览")
        self.play_positive_btn.Bind(wx.EVT_BUTTON, self.on_play_positive)
        self.play_positive_btn.Enable(False)
        
        pos_btn_sizer.Add(self.generate_positive_btn, 0, wx.RIGHT, 10)
        pos_btn_sizer.Add(self.play_positive_btn, 0)
        
        sizer.Add(pos_btn_sizer, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
    
    def create_negative_section(self, parent, sizer):
        """创建逆向提示词区域"""
        # 标题
        neg_label = wx.StaticText(parent, label="逆向提示词（干扰词）")
        neg_font = neg_label.GetFont()
        neg_font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        neg_label.SetFont(neg_font)
        neg_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        sizer.Add(neg_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 文本输入
        self.negative_text = ModernTextCtrl(
            parent,
            style=wx.TE_MULTILINE,
            placeholder="输入干扰词，每行一个\n例如：\nhey wife\nhello system"
        )
        self.negative_text.SetMinSize((-1, 100))
        
        sizer.Add(self.negative_text, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 按钮
        neg_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.generate_negative_btn = ModernButton(parent, label="生成逆向样本", primary=True)
        self.generate_negative_btn.Bind(wx.EVT_BUTTON, self.on_generate_negative)
        
        self.play_negative_btn = ModernButton(parent, label="播放预览")
        self.play_negative_btn.Bind(wx.EVT_BUTTON, self.on_play_negative)
        self.play_negative_btn.Enable(False)
        
        neg_btn_sizer.Add(self.generate_negative_btn, 0, wx.RIGHT, 10)
        neg_btn_sizer.Add(self.play_negative_btn, 0)
        
        sizer.Add(neg_btn_sizer, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
    
    def create_realtime_player_section(self, parent, sizer):
        """创建实时播放器区域"""
        # 标题
        realtime_label = wx.StaticText(parent, label="实时TTS播放器")
        realtime_font = realtime_label.GetFont()
        realtime_font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        realtime_label.SetFont(realtime_font)
        realtime_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        sizer.Add(realtime_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 控制面板
        control_panel = wx.Panel(parent)
        control_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE_VARIANT))
        control_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 第一行：开关和设置按钮
        first_row_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 开关按钮
        self.realtime_toggle_btn = ModernButton(control_panel, label="开始实时播放", primary=True)
        self.realtime_toggle_btn.Bind(wx.EVT_BUTTON, self.on_realtime_toggle)
        first_row_sizer.Add(self.realtime_toggle_btn, 0, wx.RIGHT, 10)
        
        # 设置按钮
        self.realtime_settings_btn = ModernButton(control_panel, label="参数设置", primary=False)
        self.realtime_settings_btn.Bind(wx.EVT_BUTTON, self.on_realtime_settings)
        first_row_sizer.Add(self.realtime_settings_btn, 0, wx.RIGHT, 10)
        
        # 简化的显示信息（详细设置在设置窗口中）
        info_label = wx.StaticText(control_panel, label="点击'参数设置'配置播放参数")
        info_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        first_row_sizer.Add(info_label, 1, wx.ALIGN_CENTER_VERTICAL)
        
        control_sizer.Add(first_row_sizer, 0, wx.ALL, 10)
        
        # 第二行：状态显示
        status_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        status_label = wx.StaticText(control_panel, label="状态:")
        status_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        status_sizer.Add(status_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        
        self.realtime_status_text = wx.TextCtrl(control_panel, style=wx.TE_READONLY)
        self.realtime_status_text.SetValue("未启动")
        self.realtime_status_text.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        status_sizer.Add(self.realtime_status_text, 1, wx.EXPAND)
        
        control_sizer.Add(status_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        control_panel.SetSizer(control_sizer)
        sizer.Add(control_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 初始化实时播放器相关变量
        self.realtime_running = False
        self.realtime_timer = None
        self.realtime_count = 0
        self.realtime_filenames = []
        
        # 音频增强记录相关变量
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path(__file__).parent / "output" / "realtime_results"
        output_dir.mkdir(parents=True, exist_ok=True)
        self.enhancement_log_file = output_dir / f"audio_enhancement_extended_{timestamp}.log"
        self.enhancement_records = []
        self.session_start_time = None
    
    def create_speaker_section(self, parent, sizer):
        """创建说话人设置区域"""
        # 标题
        speaker_label = wx.StaticText(parent, label="说话人设置")
        speaker_font = speaker_label.GetFont()
        speaker_font.SetWeight(wx.FONTWEIGHT_MEDIUM)
        speaker_label.SetFont(speaker_font)
        speaker_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        sizer.Add(speaker_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 说话人模式选择
        mode_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.single_speaker_radio = wx.RadioButton(parent, label="单说话人模式", style=wx.RB_GROUP)
        self.multi_speaker_radio = wx.RadioButton(parent, label="多说话人模式")
        
        self.single_speaker_radio.SetValue(True)
        self.single_speaker_radio.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_change)
        self.multi_speaker_radio.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_change)
        
        mode_sizer.Add(self.single_speaker_radio, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 20)
        mode_sizer.Add(self.multi_speaker_radio, 0, wx.ALIGN_CENTER_VERTICAL)
        
        sizer.Add(mode_sizer, 0, wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 单说话人选择区域
        self.single_speaker_panel = wx.Panel(parent)
        single_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        speaker_id_label = wx.StaticText(self.single_speaker_panel, label="说话人ID:")
        speaker_id_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        
        # 初始化时使用默认范围，后续会根据模型动态更新
        max_speaker = self.tts_engine.get_speaker_range()[1] if hasattr(self, 'tts_engine') and self.tts_engine else 108
        self.speaker_spin = wx.SpinCtrl(self.single_speaker_panel, value="0", min=0, max=max_speaker)
        self.speaker_spin.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        self.speaker_spin.Bind(wx.EVT_SPINCTRL, self.on_speaker_id_change)
        
        # 随机选择按钮
        self.random_speaker_btn = ModernButton(self.single_speaker_panel, label="随机选择")
        self.random_speaker_btn.Bind(wx.EVT_BUTTON, self.on_random_speaker)
        
        # 预览按钮
        self.preview_speaker_btn = ModernButton(self.single_speaker_panel, label="预览声音")
        self.preview_speaker_btn.Bind(wx.EVT_BUTTON, self.on_preview_speaker)
        
        single_sizer.Add(speaker_id_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        single_sizer.Add(self.speaker_spin, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        single_sizer.Add(self.random_speaker_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        single_sizer.Add(self.preview_speaker_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        
        self.single_speaker_panel.SetSizer(single_sizer)
        sizer.Add(self.single_speaker_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 多说话人选择区域
        self.multi_speaker_panel = wx.Panel(parent)
        multi_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 说话人数量选择
        count_sizer = wx.BoxSizer(wx.HORIZONTAL)
        count_label = wx.StaticText(self.multi_speaker_panel, label="说话人数量:")
        count_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        
        self.speaker_count_spin = wx.SpinCtrl(self.multi_speaker_panel, value="3", min=2, max=10)
        self.speaker_count_spin.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        self.speaker_count_spin.Bind(wx.EVT_SPINCTRL, self.on_speaker_count_change)
        
        # 生成随机说话人按钮
        self.generate_speakers_btn = ModernButton(self.multi_speaker_panel, label="生成随机说话人")
        self.generate_speakers_btn.Bind(wx.EVT_BUTTON, self.on_generate_random_speakers)
        
        count_sizer.Add(count_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        count_sizer.Add(self.speaker_count_spin, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        count_sizer.Add(self.generate_speakers_btn, 0, wx.ALIGN_CENTER_VERTICAL)
        
        multi_sizer.Add(count_sizer, 0, wx.EXPAND | wx.BOTTOM, 10)
        
        # 说话人列表
        list_label = wx.StaticText(self.multi_speaker_panel, label="选中的说话人:")
        list_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        multi_sizer.Add(list_label, 0, wx.BOTTOM, 5)
        
        self.speaker_list = wx.ListBox(self.multi_speaker_panel, size=(200, 80))
        self.speaker_list.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        multi_sizer.Add(self.speaker_list, 0, wx.EXPAND | wx.BOTTOM, 10)
        
        # 手动添加/删除按钮
        list_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.add_speaker_btn = ModernButton(self.multi_speaker_panel, label="添加说话人")
        self.add_speaker_btn.Bind(wx.EVT_BUTTON, self.on_add_speaker_manual)
        
        self.remove_speaker_btn = ModernButton(self.multi_speaker_panel, label="删除选中")
        self.remove_speaker_btn.Bind(wx.EVT_BUTTON, self.on_remove_speaker_manual)
        
        self.clear_speakers_btn = ModernButton(self.multi_speaker_panel, label="清空列表")
        self.clear_speakers_btn.Bind(wx.EVT_BUTTON, self.on_clear_speakers)
        
        list_btn_sizer.Add(self.add_speaker_btn, 0, wx.RIGHT, 5)
        list_btn_sizer.Add(self.remove_speaker_btn, 0, wx.RIGHT, 5)
        list_btn_sizer.Add(self.clear_speakers_btn, 0)
        
        multi_sizer.Add(list_btn_sizer, 0, wx.EXPAND)
        
        self.multi_speaker_panel.SetSizer(multi_sizer)
        sizer.Add(self.multi_speaker_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 20)
        
        # 初始状态：显示单说话人模式
        self.multi_speaker_panel.Hide()
        
        # 初始化多说话人列表
        self.selected_speakers = []
    
    def create_placeholder_panel(self, parent, sizer):
        """创建功能占位符面板"""
        placeholder_panel = wx.Panel(parent)
        placeholder_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        placeholder_panel.SetMinSize((-1, 200))
        
        placeholder_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 面板标题
        title_label = wx.StaticText(placeholder_panel, label="高级功能")
        title_font = title_label.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        title_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_PRIMARY))
        
        placeholder_sizer.Add(title_label, 0, wx.ALL, 20)
        
        # 功能占位符
        features = [
            "数据增强处理",
            "噪声添加",
            "房间脉冲响应",
            "批量处理"
        ]
        
        for feature in features:
            feature_panel = wx.Panel(placeholder_panel)
            feature_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE_VARIANT))
            feature_panel.SetMinSize((-1, 40))
            
            feature_sizer = wx.BoxSizer(wx.HORIZONTAL)
            
            feature_label = wx.StaticText(feature_panel, label=feature)
            feature_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
            
            status_label = wx.StaticText(feature_panel, label="待实现")
            status_label.SetForegroundColour(wx.Colour(ModernTheme.TEXT_DISABLED))
            
            feature_sizer.Add(feature_label, 1, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 15)
            feature_sizer.Add(status_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 15)
            
            feature_panel.SetSizer(feature_sizer)
            placeholder_sizer.Add(feature_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        
        placeholder_panel.SetSizer(placeholder_sizer)
        sizer.Add(placeholder_panel, 0, wx.EXPAND | wx.ALL, 20)
    
    def create_status_bar(self, parent, sizer):
        """创建状态栏"""
        status_panel = wx.Panel(parent)
        status_panel.SetBackgroundColour(wx.Colour(ModernTheme.SURFACE))
        status_panel.SetMinSize((-1, 40))
        
        status_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.status_text = wx.StaticText(status_panel, label="就绪")
        self.status_text.SetForegroundColour(wx.Colour(ModernTheme.TEXT_SECONDARY))
        
        status_sizer.Add(self.status_text, 1, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 20)
        
        status_panel.SetSizer(status_sizer)
        sizer.Add(status_panel, 0, wx.EXPAND)
    
    def initialize_tts(self):
        """初始化TTS引擎"""
        self.update_status("正在初始化TTS引擎...")
        
        def init_worker():
            self.add_log("INFO", "正在初始化TTS引擎...")
            success = self.tts_engine.initialize()
            wx.CallAfter(self.on_tts_initialized, success)
        
        threading.Thread(target=init_worker, daemon=True).start()
    
    def on_tts_initialized(self, success):
        """TTS引擎初始化完成回调"""
        if success:
            self.update_status("TTS引擎初始化成功，就绪")
            self.add_log("INFO", "TTS引擎初始化成功")
            self.generate_positive_btn.Enable(True)
            self.generate_negative_btn.Enable(True)
            
            # 初始化模型选择
            self.initialize_model_selection()
        else:
            self.update_status("TTS引擎初始化失败")
            self.add_log("ERROR", "TTS引擎初始化失败")
    
    def initialize_model_selection(self):
        """初始化模型选择"""
        try:
            # 获取可用模型列表
            available_models = self.tts_engine.get_available_models()
            
            # 更新模型选择下拉框
            if hasattr(self, 'model_choice'):
                self.model_choice.Clear()
                self.model_keys = list(available_models.keys())  # 保存模型键列表
                
                for model_key, model_info in available_models.items():
                    model_name = model_info["name"]
                    speaker_count = model_info["speakers"]
                    self.model_choice.Append(f"{model_name} ({speaker_count}个说话人)")
                
                # 设置默认选择为当前模型
                current_model = self.tts_engine.model_type
                if current_model in self.model_keys:
                    self.model_choice.SetSelection(self.model_keys.index(current_model))
            
            # 更新说话人范围显示
            self.update_speaker_range_display()
            
            self.add_log("INFO", f"模型选择已初始化，当前模型: {self.tts_engine.model_type}")
            
        except Exception as e:
            self.add_log("ERROR", f"模型选择初始化失败: {str(e)}")
    
    def initialize_audio_augmenter(self):
        """初始化音频增强器"""
        try:
            self.add_log("INFO", "正在初始化音频增强器...")
            
            # 直接从设置中获取音频增强参数（修复配置传递问题）
            self.audio_augmenter = ModernAudioAugmenter(
                sample_rate=self.settings.get('sample_rate', 22050),
                enable_noise=self.settings.get('enable_noise', True),
                enable_rir=self.settings.get('enable_reverb', True),
                enable_distortion=self.settings.get('enable_distortion', True),
                enable_compression=self.settings.get('enable_compression', True),
                enable_filtering=self.settings.get('enable_filtering', True),
                enable_pitch_shift=self.settings.get('enable_pitch_shift', True),
                enable_time_stretch=self.settings.get('enable_time_stretch', True),
                min_pitch_shift=self.settings.get('min_pitch_shift', -3.0),
                max_pitch_shift=self.settings.get('max_pitch_shift', 3.0),
                min_speed_factor=self.settings.get('min_speed_factor', 0.8),
                max_speed_factor=self.settings.get('max_speed_factor', 1.2),
                noise_ids=self.settings.get('noise_ids', ["0001"]),
                min_noise_amplitude=self.settings.get('min_noise_amplitude', 0.001),
                max_noise_amplitude=self.settings.get('max_noise_amplitude', 0.015),
                # RIR相关参数
                rir_dir=self.settings.get('rir_dir', '../data/rir'),
                room_size=self.settings.get('room_size', 'all'),
                wet_level=self.settings.get('wet_level', 0.5),
                enable_synthetic_rir=self.settings.get('enable_synthetic_rir', True)
            )
            
            # 记录详细的增强器配置
            info = self.audio_augmenter.get_augmentation_info()
            self.add_log("INFO", f"音频增强器初始化成功 - 采样率: {info['sample_rate']}Hz")
            enabled_features = [k for k, v in info['enabled_features'].items() if v]
            if enabled_features:
                self.add_log("INFO", f"启用的增强功能: {', '.join(enabled_features)}")
            else:
                self.add_log("INFO", "所有增强功能已禁用")
            
        except Exception as e:
            self.add_log("ERROR", f"音频增强器初始化失败: {e}")
            self.audio_augmenter = None
    
    def add_log(self, level, message):
        """添加日志到右侧面板"""
        if hasattr(self, 'log_panel'):
            self.log_panel.add_log(level, message)
        self.logger.info(f"[{level}] {message}")
    
    def update_status(self, message):
        """更新状态栏"""
        self.status_text.SetLabel(message)
        self.logger.info(message)
        # 同时添加到日志面板
        if hasattr(self, 'log_panel'):
            self.log_panel.add_log('INFO', message)
    
    def on_generate_positive(self, event):
        """生成正向样本"""
        text = self.positive_text.GetRealValue()
        if not text.strip():
            self.add_log("WARNING", "请输入正向提示词")
            wx.MessageBox("请输入正向提示词", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        self.add_log("INFO", f"开始生成正向样本: {text}")
        self.generate_samples(text, "positive")
    
    def on_generate_negative(self, event):
        """生成负向样本"""
        text = self.negative_text.GetRealValue()
        if not text.strip():
            self.add_log("WARNING", "请输入负向提示词")
            wx.MessageBox("请输入负向提示词", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        self.add_log("INFO", f"开始生成负向样本: {text}")
        self.generate_samples(text, "negative")

    def on_model_changed(self, event):
        """模型切换事件处理"""
        selection = self.model_choice.GetSelection()
        if selection >= 0 and selection < len(self.model_keys):
            model_key = self.model_keys[selection]
            
            if model_key != "none" and model_key != self.tts_engine.model_type:
                self.add_log("INFO", f"切换TTS模型: {model_key}")
                self.update_status(f"正在切换模型到 {model_key}...")
                
                # 禁用UI控件，防止在切换过程中操作
                self.model_choice.Enable(False)
                
                # 切换模型
                old_model = self.tts_engine.model_type
                success = self.tts_engine.set_model_type(model_key)
                
                if success:
                    self.add_log("INFO", f"模型路径切换成功: {model_key}")
                    
                    # 重新初始化TTS引擎
                    def on_model_init_complete(init_success):
                        wx.CallAfter(self._on_model_switch_complete, init_success, model_key, old_model)
                    
                    # 添加初始化回调
                    self.tts_engine.add_initialization_callback(on_model_init_complete)
                    
                    # 异步初始化TTS引擎
                    def init_tts():
                        try:
                            init_success = self.tts_engine.initialize()
                            if not init_success:
                                wx.CallAfter(self._on_model_switch_complete, False, model_key, old_model)
                        except Exception as e:
                            self.add_log("ERROR", f"模型初始化异常: {e}")
                            wx.CallAfter(self._on_model_switch_complete, False, model_key, old_model)
                    
                    # 在后台线程中初始化
                    threading.Thread(target=init_tts, daemon=True).start()
                    
                else:
                    self.add_log("ERROR", f"模型路径切换失败: {model_key}")
                    self._on_model_switch_complete(False, model_key, old_model)
    
    def _on_model_switch_complete(self, success, new_model, old_model):
        """模型切换完成回调"""
        # 重新启用UI控件
        self.model_choice.Enable(True)
        
        if success:
            self.add_log("INFO", f"模型切换完成: {old_model} -> {new_model}")
            self.update_status(f"模型已切换到 {new_model}")
            
            # 更新说话人范围显示
            self.update_speaker_range_display()
            
            # 更新说话人控件的最大值
            if hasattr(self, 'speaker_spin'):
                min_val, max_val = self.tts_engine.get_speaker_range()
                self.speaker_spin.SetRange(min_val, max_val)
                if self.speaker_spin.GetValue() > max_val:
                    self.speaker_spin.SetValue(min_val)
            
        else:
            self.add_log("ERROR", f"模型切换失败: {new_model}")
            self.update_status(f"模型切换失败，保持使用 {old_model}")
            
            # 恢复到原来的选择
            if hasattr(self, 'model_keys') and old_model in self.model_keys:
                old_index = self.model_keys.index(old_model)
                self.model_choice.SetSelection(old_index)
            
            wx.MessageBox(f"模型切换失败，请检查模型文件是否存在", "错误", wx.OK | wx.ICON_ERROR)
    
    def update_speaker_range_display(self):
        """更新说话人范围显示"""
        min_speaker, max_speaker = self.tts_engine.get_speaker_range()
        self.speaker_range_label.SetLabel(f"说话人范围: {min_speaker}-{max_speaker}")
        
        # 更新说话人选择控件的范围
        if hasattr(self, 'speaker_spin'):
            self.speaker_spin.SetRange(min_speaker, max_speaker)
            # 确保当前值在有效范围内
            current_value = self.speaker_spin.GetValue()
            if current_value > max_speaker:
                self.speaker_spin.SetValue(max_speaker)
            elif current_value < min_speaker:
                self.speaker_spin.SetValue(min_speaker)
        
        # 更新所有打开的说话人设置对话框
        for child in self.GetChildren():
            if isinstance(child, SpeakerSettingsDialog):
                child.update_speaker_controls()
        
        # 更新所有打开的实时播放器设置对话框
        for child in self.GetChildren():
            if isinstance(child, RealtimePlayerSettings):
                child.update_speaker_controls()
                
        self.add_log("INFO", f"说话人范围已更新: {min_speaker}-{max_speaker}")

    def on_generate_all(self, event):
        """批量生成正向与负向样本，并输出到时间戳目录"""
        pos_text = self.positive_text.GetRealValue().strip()
        neg_text = self.negative_text.GetRealValue().strip()
        if not pos_text and not neg_text:
            self.add_log("WARNING", "请输入至少一个正向或逆向提示词")
            wx.MessageBox("请输入至少一个正向或逆向提示词", "提示", wx.OK | wx.ICON_WARNING)
            return

        # 设置时间戳输出根目录
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_output_root = project_root / "output" / timestamp
        self.add_log("INFO", f"批量生成输出目录: {self.current_output_root}")

        # 标记批量模式并禁用按钮
        self.batch_generation_active = True
        self.batch_pending_types = set()
        if pos_text:
            self.batch_pending_types.add("positive")
        if neg_text:
            self.batch_pending_types.add("negative")

        self.generate_all_btn.Enable(False)
        self.generate_positive_btn.Enable(False)
        self.generate_negative_btn.Enable(False)
        self.update_status("开始批量生成（正向+逆向）...")

        # 分别启动生成任务，共享同一输出根目录
        if pos_text:
            self.generate_samples(pos_text, "positive")
        if neg_text:
            self.generate_samples(neg_text, "negative")
    
    def generate_samples(self, text, sample_type):
        """生成样本"""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        if not lines:
            wx.MessageBox("请输入有效的文本", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        # 获取说话人设置
        if self.settings['is_multi_speaker_mode']:
            speaker_ids = self.settings['multi_speaker_ids']
            if not speaker_ids:
                wx.MessageBox("请在设置中选择至少一个说话人", "提示", wx.OK | wx.ICON_WARNING)
                return
        else:
            speaker_ids = [self.settings['single_speaker_id']]
        
        self.update_status(f"正在生成{sample_type}样本...")
        
        def generate_worker():
            try:
                success_count = 0
                base_samples = len(lines) * len(speaker_ids)
                
                # 计算增强版本数量
                augmentation_count = 0
                if self.settings.get('enable_augmentation', False):
                    if self.settings.get('enable_noise', True):
                        # 噪声增强：每个选中的噪声ID生成一个文件
                        selected_noise_ids = self.settings.get('noise_ids', ["0001"])
                        augmentation_count += len(selected_noise_ids) if selected_noise_ids else 1
                    if self.settings.get('enable_reverb', True):
                        augmentation_count += 1
                    if self.settings.get('enable_pitch_shift', True):
                        augmentation_count += 1
                    if self.settings.get('enable_time_stretch', True):
                        augmentation_count += 1
                
                total_samples = base_samples * (1 + augmentation_count)
                current_sample = 0
                
                if self.settings['is_multi_speaker_mode']:
                    self.add_log("DEBUG", f"使用多个说话人ID: {speaker_ids}")
                else:
                    self.add_log("DEBUG", f"使用单个说话人ID: {speaker_ids[0]}")
                
                if augmentation_count > 0:
                    self.add_log("INFO", f"准备生成 {len(lines)} 个文本 × {len(speaker_ids)} 个说话人 × {1 + augmentation_count} 个版本(含增强) = {total_samples} 个{sample_type}样本")
                else:
                    self.add_log("INFO", f"准备生成 {len(lines)} 个文本 × {len(speaker_ids)} 个说话人 = {total_samples} 个{sample_type}样本")
                
                # 创建输出目录（支持批量模式的时间戳根目录）
                base_output_root = getattr(self, 'current_output_root', None)
                if base_output_root is None:
                    base_output_root = project_root / "output"
                output_dir = base_output_root / sample_type
                output_dir.mkdir(parents=True, exist_ok=True)
                self.add_log("DEBUG", f"输出目录: {output_dir}")
                
                for speaker_id in speaker_ids:
                    for i, line in enumerate(lines):
                        current_sample += 1
                        self.add_log("DEBUG", f"正在生成第 {current_sample}/{total_samples} 个样本: 说话人{speaker_id} - {line}")
                        
                        # 清理文本内容用于文件名
                        text_for_filename = self._clean_text_for_filename(line)
                        filename = f"{sample_type}_{speaker_id:03d}_{text_for_filename}_{i:02d}.wav"
                        output_file = output_dir / filename
                        
                        if self.tts_engine.synthesize(line, speaker_id, str(output_file)):
                            success_count += 1
                            self.add_log("DEBUG", f"成功生成基础音频: {filename}")
                            # 读取原始音频并追加到拼接缓冲区（无论是否启用增强）
                            try:
                                audio_data, sample_rate = sf.read(str(output_file))
                                if isinstance(audio_data, np.ndarray) and audio_data.ndim > 1:
                                    audio_data = audio_data.mean(axis=1)
                                
                                # 计算音频时长
                                duration = len(audio_data) / sample_rate
                                
                                with self.concat_lock:
                                    self.concat_audio_map.setdefault(sample_type, []).append((audio_data, sample_rate))
                                    
                                    # 记录序列信息
                                    sequence_info = {
                                        "index": len(self.audio_sequence_map[sample_type]),
                                        "text": line,
                                        "speaker_id": speaker_id,
                                        "filename": filename,
                                        "duration": duration,
                                        "sample_rate": sample_rate,
                                        "text_content": text_for_filename,
                                        "sample_type": sample_type
                                    }
                                    self.audio_sequence_map.setdefault(sample_type, []).append(sequence_info)
                                    
                            except Exception as e:
                                self.add_log("WARNING", f"拼接缓冲追加失败 {filename}: {e}")
                            
                            # 应用音频增强 - 生成多个增强版本
                            if self.settings.get('enable_augmentation', False) and self.audio_augmenter is not None:
                                try:
                                    self.add_log("DEBUG", f"正在为 {filename} 生成增强版本...")
                                    # 使用前面读取的基础音频做增强
                                    
                                    # 定义增强类型列表
                                    augmentation_types = []
                                    
                                    # 处理噪声增强 - 为每个选中的噪声ID生成独立文件
                                    if self.settings.get('enable_noise', True):
                                        selected_noise_ids = self.settings.get('noise_ids', ["0001"])
                                        if selected_noise_ids:
                                            for noise_id in selected_noise_ids:
                                                augmentation_types.append(('noise', noise_id))
                                        else:
                                            # 如果没有选择具体噪声ID，使用随机噪声
                                            augmentation_types.append(('noise', 'random'))
                                    
                                    # 其他增强类型
                                    if self.settings.get('enable_reverb', True):
                                        augmentation_types.append(('rir', None))
                                    if self.settings.get('enable_pitch_shift', True):
                                        augmentation_types.append(('pitch_shift', None))
                                    if self.settings.get('enable_time_stretch', True):
                                        augmentation_types.append(('time_stretch', None))
                                    
                                    # 为每种增强类型生成一个文件
                                    for aug_info in augmentation_types:
                                        try:
                                            if isinstance(aug_info, tuple):
                                                aug_type, noise_id = aug_info
                                            else:
                                                aug_type = aug_info
                                                noise_id = None
                                            
                                            # 应用特定类型的增强
                                            if aug_type == 'noise' and noise_id:
                                                # 为特定噪声ID应用增强
                                                augmented_audio, params = self.audio_augmenter.apply_augmentation(
                                                    audio_data, 
                                                    augmentation_type=aug_type,
                                                    noise_id=noise_id
                                                )
                                            else:
                                                # 其他类型的增强
                                                augmented_audio, params = self.audio_augmenter.apply_augmentation(
                                                    audio_data, 
                                                    augmentation_type=aug_type
                                                )
                                            
                                            # 生成增强版本的文件名，包含具体参数
                                            base_name = output_file.stem
                                            param_suffix = ""
                                            
                                            if aug_type == "noise" and noise_id:
                                                # 获取噪声描述
                                                noise_mapping = {
                                                    "0001": "人声噪音",
                                                    "0010": "电话铃声噪音", 
                                                    "0019": "掌声",
                                                    "0040": "手机震动噪音",
                                                    "0042": "雨声"
                                                }
                                                noise_desc = noise_mapping.get(noise_id, noise_id)
                                                param_suffix = f"_{noise_id}_{noise_desc}"
                                                if "snr_db" in params:
                                                    param_suffix += f"_SNR{params['snr_db']}dB"
                                            elif aug_type == "pitch_shift" and "semitones" in params:
                                                semitones = params["semitones"]
                                                if semitones >= 0:
                                                    param_suffix = f"_+{semitones}st"
                                                else:
                                                    param_suffix = f"_{semitones}st"
                                            elif aug_type == "time_stretch" and "rate" in params:
                                                rate = params["rate"]
                                                param_suffix = f"_{rate}x"
                                            elif aug_type == "rir":
                                                # RIR增强使用更友好的文件名
                                                param_suffix = ""
                                                if "room_size" in params:
                                                    param_suffix += f"_{params['room_size']}"
                                                if "wet_level" in params:
                                                    param_suffix += f"_wet{params['wet_level']:.1f}"
                                            
                                            # 为RIR使用更友好的文件名
                                            display_aug_type = "reverb" if aug_type == "rir" else aug_type
                                            aug_filename = f"{base_name}_{display_aug_type}{param_suffix}.wav"
                                            aug_output_file = output_dir / aug_filename
                                            
                                            # 保存增强后的音频
                                            sf.write(str(aug_output_file), augmented_audio, sample_rate)
                                            success_count += 1
                                            self.add_log("DEBUG", f"成功生成增强音频: {aug_filename}")
                                            
                                            # 将增强音频也添加到拼接缓冲区
                                            try:
                                                # 确保音频是单声道
                                                if isinstance(augmented_audio, np.ndarray) and augmented_audio.ndim > 1:
                                                    augmented_audio = augmented_audio.mean(axis=1)
                                                
                                                # 计算音频时长
                                                aug_duration = len(augmented_audio) / sample_rate
                                                
                                                with self.concat_lock:
                                                    self.concat_audio_map.setdefault(sample_type, []).append((augmented_audio, sample_rate))
                                                    
                                                    # 记录增强音频的序列信息
                                                    aug_sequence_info = {
                                                        "index": len(self.audio_sequence_map[sample_type]),
                                                        "text": line,
                                                        "speaker_id": speaker_id,
                                                        "filename": aug_filename,
                                                        "duration": aug_duration,
                                                        "sample_rate": sample_rate,
                                                        "text_content": text_for_filename,
                                                        "sample_type": sample_type,
                                                        "augmentation_type": display_aug_type,
                                                        "augmentation_params": params
                                                    }
                                                    self.audio_sequence_map.setdefault(sample_type, []).append(aug_sequence_info)
                                                    
                                            except Exception as e:
                                                self.add_log("WARNING", f"增强音频拼接缓冲追加失败 {aug_filename}: {e}")
                                            
                                        except Exception as e:
                                            self.add_log("WARNING", f"生成 {aug_type} 增强失败 {filename}: {e}")
                                    
                                except Exception as e:
                                    self.add_log("WARNING", f"音频增强处理失败 {filename}: {e}")
                        else:
                            self.add_log("ERROR", f"生成失败: 说话人{speaker_id} - {line}")
                        
                        # 更新进度
                        progress = current_sample / total_samples * 100
                        wx.CallAfter(self.update_status, f"生成{sample_type}样本进度: {progress:.1f}% ({current_sample}/{total_samples})")
                
                wx.CallAfter(self.on_generation_complete, sample_type, success_count, total_samples)
                
            except Exception as e:
                self.add_log("ERROR", f"生成过程异常: {str(e)}")
                wx.CallAfter(self.on_generation_error, str(e))
        
        # 禁用按钮
        self.generate_positive_btn.Enable(False)
        self.generate_negative_btn.Enable(False)
        self.add_log("INFO", "开始语音合成...")
        
        threading.Thread(target=generate_worker, daemon=True).start()
    
    def on_generation_complete(self, sample_type, success_count, total_count):
        """生成完成回调"""
        # 重新启用按钮
        self.generate_positive_btn.Enable(True)
        self.generate_negative_btn.Enable(True)
        
        if success_count == total_count:
            message = f"{sample_type}样本生成完成: {success_count}/{total_count}"
            self.update_status(message)
            self.add_log("INFO", message)
            wx.MessageBox(f"{sample_type}样本生成完成！\n成功: {success_count}/{total_count}", "完成", wx.OK | wx.ICON_INFORMATION)
            
            # 启用播放按钮
            if sample_type == "positive":
                self.play_positive_btn.Enable(True)
            else:
                self.play_negative_btn.Enable(True)
            # 写出该类型的大音频文件
            try:
                base_output_root = getattr(self, 'current_output_root', None)
                if base_output_root is None:
                    base_output_root = project_root / "output"
                output_dir = base_output_root / sample_type
                self._write_concatenated_audio(sample_type, output_dir)
            except Exception as e:
                self.add_log("WARNING", f"写出拼接音频失败({sample_type}): {e}")
        else:
            message = f"{sample_type}样本生成部分失败: {success_count}/{total_count}"
            self.update_status(message)
            self.add_log("WARNING", message)
            wx.MessageBox(f"{sample_type}样本生成部分失败\n成功: {success_count}/{total_count}", "警告", wx.OK | wx.ICON_WARNING)

        # 批量模式：全部完成后再启用批量按钮，并提示汇总信息
        if getattr(self, 'batch_generation_active', False):
            try:
                if hasattr(self, 'batch_pending_types') and sample_type in self.batch_pending_types:
                    self.batch_pending_types.remove(sample_type)
                if not self.batch_pending_types:
                    # 两类均完成
                    self.batch_generation_active = False
                    if hasattr(self, 'generate_all_btn'):
                        self.generate_all_btn.Enable(True)
                    final_root = getattr(self, 'current_output_root', project_root / "output")
                    # 批量模式下写出混合拼接音频
                    try:
                        self._write_mixed_concatenated_audio_from_files(final_root)
                    except Exception as e:
                        self.add_log("WARNING", f"写出混合拼接音频失败: {e}")
                    # 重置当前输出根目录
                    self.current_output_root = None
                    wx.MessageBox(f"所有样本生成完成！\n输出目录: {final_root}", "完成", wx.OK | wx.ICON_INFORMATION)
            except Exception:
                # 安全兜底，不影响正常流程
                pass
    
    def on_generation_error(self, error_msg):
        """生成错误回调"""
        # 重新启用按钮
        self.generate_positive_btn.Enable(True)
        self.generate_negative_btn.Enable(True)
        if hasattr(self, 'generate_all_btn'):
            self.generate_all_btn.Enable(True)
        self.batch_generation_active = False
        self.current_output_root = None
        
        self.add_log("ERROR", f"生成失败: {error_msg}")
        self.update_status("生成失败")
        wx.MessageBox(f"生成失败: {error_msg}", "错误", wx.OK | wx.ICON_ERROR)

    # ====== 拼接音频相关方法 ======
    def _clean_text_for_filename(self, text: str, max_length: int = 30) -> str:
        """清理文本内容，使其适合作为文件名"""
        import re
        # 移除或替换不适合文件名的字符
        cleaned = re.sub(r'[<>:"/\\|?*]', '', text)  # 移除Windows不允许的字符
        cleaned = re.sub(r'[^\w\s-]', '', cleaned)  # 只保留字母、数字、空格和连字符
        cleaned = re.sub(r'\s+', '_', cleaned.strip())  # 将空格替换为下划线
        cleaned = cleaned.strip('_')  # 移除首尾的下划线
        
        # 限制长度
        if len(cleaned) > max_length:
            cleaned = cleaned[:max_length].rstrip('_')
        
        # 如果清理后为空，使用默认名称
        if not cleaned:
            cleaned = "audio"
            
        return cleaned

    def _resample_audio(self, audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
        """使用线性插值进行简易重采样（无依赖），仅用于保证拼接采样率一致"""
        if orig_sr == target_sr:
            return audio
        if audio.size == 0:
            return audio
        duration = audio.shape[0] / float(orig_sr)
        target_len = int(round(duration * target_sr))
        # 构造索引并插值
        x = np.linspace(0, audio.shape[0] - 1, num=audio.shape[0])
        xp = np.linspace(0, audio.shape[0] - 1, num=target_len)
        return np.interp(xp, x, audio).astype(audio.dtype)

    def _write_concatenated_audio(self, sample_type: str, output_dir: Path):
        """将某一类型的基础TTS音频拼接并写出为 all_<type>.wav，并生成序列文档"""
        with self.concat_lock:
            segments = list(self.concat_audio_map.get(sample_type, []))
            sequence_info = list(self.audio_sequence_map.get(sample_type, []))
        if not segments:
            self.add_log("INFO", f"无可拼接的{sample_type}基础音频，跳过写出")
            return
        # 目标采样率优先使用设置中的采样率
        target_sr = int(self.settings.get('sample_rate', 22050))
        gap_seconds = 0.3
        gap = np.zeros(int(target_sr * gap_seconds), dtype=np.float32)
        concat_list = []
        sequence_doc = {
            "audio_file": f"all_{sample_type}.wav",
            "sample_type": sample_type,
            "total_duration": 0.0,
            "sample_rate": target_sr,
            "gap_duration": gap_seconds,
            "segments": []
        }
        
        current_time = 0.0
        for i, ((audio, sr), seq_info) in enumerate(zip(segments, sequence_info)):
            # 统一到单声道并重采样到目标采样率
            if isinstance(audio, np.ndarray) and audio.ndim > 1:
                audio = audio.mean(axis=1)
            audio = audio.astype(np.float32)
            audio_rs = self._resample_audio(audio, sr, target_sr)
            
            # 计算重采样后的时长
            duration = len(audio_rs) / target_sr
            
            # 添加到序列文档
            segment_info = {
                "index": i + 1,
                "start_time": current_time,
                "end_time": current_time + duration,
                "duration": duration,
                "text": seq_info.get("text", ""),
                "speaker_id": seq_info.get("speaker_id", 0),
                "original_file": seq_info.get("filename", ""),
                "timestamp": seq_info.get("timestamp", "")
            }
            sequence_doc["segments"].append(segment_info)
            
            concat_list.append(audio_rs)
            current_time += duration
            
            # 添加间隔（除了最后一个）
            if i < len(segments) - 1:
                concat_list.append(gap)
                current_time += gap_seconds
        
        sequence_doc["total_duration"] = current_time
        
        # 拼接并写出音频
        full_audio = np.concatenate(concat_list) if concat_list else np.array([], dtype=np.float32)
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / f"all_{sample_type}.wav"
        sf.write(str(out_path), full_audio, target_sr)
        self.add_log("INFO", f"已写出拼接音频: {out_path}")
        
        # 写出序列文档
        sequence_json_path = output_dir / f"all_{sample_type}_sequence.json"
        with open(sequence_json_path, 'w', encoding='utf-8') as f:
            json.dump(sequence_doc, f, ensure_ascii=False, indent=2)
        self.add_log("INFO", f"已写出序列文档: {sequence_json_path}")
        
        # 清理已写出数据，避免后续重复累加
        with self.concat_lock:
            self.concat_audio_map[sample_type].clear()
            self.audio_sequence_map[sample_type].clear()

    def _write_mixed_concatenated_audio(self, output_dir: Path):
        """写出混合拼接的音频文件和简化的序列文档"""
        # 收集所有positive和negative音频
        all_audios = []
        all_sequences = []
        
        with self.concat_lock:
            # 添加positive音频
            if "positive" in self.concat_audio_map:
                positive_segments = list(self.concat_audio_map["positive"])
                positive_sequences = list(self.audio_sequence_map["positive"])
                for i, ((audio, sr), seq_info) in enumerate(zip(positive_segments, positive_sequences)):
                    all_audios.append((audio, sr, "positive"))
                    all_sequences.append({
                        "sample_type": "positive",
                        "speaker_id": seq_info.get("speaker_id", 0),
                        "text": seq_info.get("text", ""),
                        "filename": seq_info.get("filename", ""),
                        "timestamp": seq_info.get("timestamp", "")
                    })
            
            # 添加negative音频
            if "negative" in self.concat_audio_map:
                negative_segments = list(self.concat_audio_map["negative"])
                negative_sequences = list(self.audio_sequence_map["negative"])
                for i, ((audio, sr), seq_info) in enumerate(zip(negative_segments, negative_sequences)):
                    all_audios.append((audio, sr, "negative"))
                    all_sequences.append({
                        "sample_type": "negative",
                        "speaker_id": seq_info.get("speaker_id", 0),
                        "text": seq_info.get("text", ""),
                        "filename": seq_info.get("filename", ""),
                        "timestamp": seq_info.get("timestamp", "")
                    })
        
        if not all_audios:
            self.add_log("INFO", "无可拼接的音频，跳过混合拼接")
            return
        
        # 目标采样率
        target_sr = int(self.settings.get('sample_rate', 22050))
        
        # 重采样所有音频到统一采样率
        resampled_audios = []
        for audio, sr, sample_type in all_audios:
            # 统一到单声道
            if isinstance(audio, np.ndarray) and audio.ndim > 1:
                audio = audio.mean(axis=1)
            audio = audio.astype(np.float32)
            
            if sr != target_sr:
                resampled_audio = self._resample_audio(audio, sr, target_sr)
            else:
                resampled_audio = audio
            resampled_audios.append(resampled_audio)
        
        # 添加静音间隔（2秒）
        silence_duration = 2.0
        silence_samples = int(silence_duration * target_sr)
        silence = np.zeros(silence_samples, dtype=np.float32)
        
        # 拼接音频
        concatenated_parts = []
        for i, audio in enumerate(resampled_audios):
            concatenated_parts.append(audio)
            if i < len(resampled_audios) - 1:  # 不在最后一个音频后添加静音
                concatenated_parts.append(silence)
        
        concatenated_audio = np.concatenate(concatenated_parts)
        
        # 写出音频文件
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "all_mixed_samples.wav"
        sf.write(str(output_file), concatenated_audio, target_sr)
        
        # 生成简化的文件名列表文档
        filename_list_file = output_dir / "audio_filenames.txt"
        with open(filename_list_file, 'w', encoding='utf-8') as f:
            for seq_info in all_sequences:
                f.write(f"{seq_info['filename']}\n")
        
        # 生成文件名解析JSON文档
        parse_doc = []
        for i, seq_info in enumerate(all_sequences):
            # 从文件名中提取音频类型
            filename = seq_info['filename']
            audio_type = "origin"  # 默认为原始音频
            
            if "_noise_" in filename:
                audio_type = "noise"
                # 提取噪声类型
                if "0001" in filename:
                    audio_type = "noise_人声噪音"
                elif "0010" in filename:
                    audio_type = "noise_电话铃声噪音"
                elif "0019" in filename:
                    audio_type = "noise_掌声"
                elif "0040" in filename:
                    audio_type = "noise_手机震动噪音"
                elif "0042" in filename:
                    audio_type = "noise_雨声"
            elif "_pitch_shift" in filename:
                audio_type = "pitch_shift"
            elif "_reverb" in filename:
                audio_type = "reverb"
            elif "_time_stretch" in filename:
                audio_type = "time_stretch"
            
            parse_info = {
                "index": i,
                "sample_type": seq_info["sample_type"],
                "speaker_id": seq_info["speaker_id"],
                "text": seq_info["text"],
                "audio_type": audio_type,
                "filename": filename
            }
            parse_doc.append(parse_info)
        
        # 写出解析文档
        parse_file = output_dir / "audio_parse_info.json"
        with open(parse_file, 'w', encoding='utf-8') as f:
            json.dump(parse_doc, f, ensure_ascii=False, indent=2)
        
        self.add_log("INFO", f"已生成混合拼接音频: {output_file.name}")
        self.add_log("INFO", f"已生成文件名列表: {filename_list_file.name}")
        self.add_log("INFO", f"已生成解析文档: {parse_file.name}")
        
        # 清理所有缓存数据
        with self.concat_lock:
            if "positive" in self.concat_audio_map:
                self.concat_audio_map["positive"].clear()
                self.audio_sequence_map["positive"].clear()
            if "negative" in self.concat_audio_map:
                self.concat_audio_map["negative"].clear()
                self.audio_sequence_map["negative"].clear()
    
    def _write_mixed_concatenated_audio_from_files(self, output_dir: Path):
        """从输出文件夹扫描所有音频文件，混合拼接positive和negative音频，并在音频之间插入2秒静音"""
        try:
            # 扫描positive和negative文件夹中的所有wav文件
            all_audio_files = []
            
            for sample_type in ['positive', 'negative']:
                sample_dir = output_dir / sample_type
                if sample_dir.exists():
                    wav_files = list(sample_dir.glob("*.wav"))
                    # 过滤掉已经拼接的文件
                    wav_files = [f for f in wav_files if not f.name.startswith("all_")]
                    
                    for wav_file in wav_files:
                        all_audio_files.append({
                            'file_path': wav_file,
                            'sample_type': sample_type,
                            'filename': wav_file.name
                        })
            
            if not all_audio_files:
                self.add_log("INFO", "未找到可拼接的音频文件，跳过混合拼接")
                return
            
            # 按文件名排序，确保一致的拼接顺序
            all_audio_files.sort(key=lambda x: x['filename'])
            
            # 随机打乱音频文件顺序，实现negative和positive样本的随机混合
            import random
            random.shuffle(all_audio_files)
            
            self.add_log("INFO", f"找到 {len(all_audio_files)} 个音频文件，已随机排列，开始混合拼接...")
            
            # 统一采样率
            target_sr = int(self.settings.get('sample_rate', 22050))
            resampled_audios = []
            audio_info_list = []
            
            for audio_info in all_audio_files:
                try:
                    # 读取音频文件
                    audio_data, orig_sr = sf.read(str(audio_info['file_path']))
                    
                    # 确保是单声道
                    if isinstance(audio_data, np.ndarray) and audio_data.ndim > 1:
                        audio_data = audio_data.mean(axis=1)
                    
                    # 重采样到目标采样率
                    if orig_sr != target_sr:
                        audio_data = self._resample_audio(audio_data, orig_sr, target_sr)
                    
                    resampled_audios.append(audio_data)
                    
                    # 解析文件名获取信息
                    filename = audio_info['filename']
                    
                    # 从文件名解析说话人ID和文本信息
                    # 新格式: "positive_066_hello_vibe_01_time_stretch_1.03x.wav"
                    # 格式: {sample_type}_{speaker_id}_{text}_{index}_{augmentation_info}.wav
                    parts = filename.replace('.wav', '').split('_')
                    speaker_id = 'unknown'
                    text = ''
                    
                    if len(parts) >= 4:
                        try:
                            # 说话人ID在第二个位置
                            speaker_id = int(parts[1])
                            
                            # 文本内容在说话人ID之后，需要找到增强类型之前的部分
                            # 增强类型包括: noise, reverb, pitch, time, rir等
                            augmentation_keywords = ['noise', 'reverb', 'pitch', 'time', 'rir']
                            
                            # 从第3个部分开始查找文本内容（跳过sample_type和speaker_id）
                            text_parts = []
                            for i in range(2, len(parts)):
                                part = parts[i]
                                # 检查是否是增强类型关键词或数字索引
                                if any(keyword in part.lower() for keyword in augmentation_keywords):
                                    break
                                # 检查是否是纯数字（可能是索引）
                                if part.isdigit() and len(part) <= 2:
                                    break
                                text_parts.append(part)
                            
                            # 如果没有找到文本部分，使用默认逻辑
                            if text_parts:
                                text = '_'.join(text_parts)
                            else:
                                # 备用逻辑：取第3和第4个部分作为文本
                                if len(parts) >= 4:
                                    text = f"{parts[2]}_{parts[3]}" if len(parts) > 3 else parts[2]
                                    
                        except Exception as e:
                            speaker_id = 'unknown'
                            # 如果解析失败，尝试简单提取
                            if len(parts) >= 3:
                                text = parts[2]
                    
                    # 从文件名解析音频类型
                    audio_type = "origin"  # 默认类型
                    
                    if "_noise_" in filename or any(noise_id in filename for noise_id in ["_0001_", "_0010_", "_0019_", "_0040_", "_0042_"]):
                        if "_0001_" in filename:
                            audio_type = "noise_0001_人声噪音"
                        elif "_0010_" in filename:
                            audio_type = "noise_0010_电话铃声噪音"
                        elif "_0019_" in filename:
                            audio_type = "noise_0019_掌声"
                        elif "_0040_" in filename:
                            audio_type = "noise_0040_手机震动噪音"
                        elif "_0042_" in filename:
                            audio_type = "noise_0042_雨声"
                        else:
                            audio_type = "noise"
                    elif "_reverb" in filename or "_rir" in filename:
                        audio_type = "reverb"
                    elif "_pitch_shift" in filename:
                        audio_type = "pitch_shift"
                    elif "_time_stretch" in filename:
                        audio_type = "time_stretch"
                    
                    audio_info_entry = {
                        'sample_type': audio_info['sample_type'],
                        'speaker_id': speaker_id,
                        'text': text,
                        'index': len(audio_info_list),
                        'audio_type': audio_type,
                        'filename': filename,
                        'duration': len(audio_data) / target_sr
                    }
                    audio_info_list.append(audio_info_entry)
                    
                except Exception as e:
                    self.add_log("WARNING", f"读取音频文件失败 {audio_info['file_path']}: {e}")
                    continue
            
            if not resampled_audios:
                self.add_log("WARNING", "没有成功读取到音频数据，跳过混合拼接")
                return
            
            # 创建2秒静音
            silence_duration = 2.0  # 2秒
            silence_samples = int(silence_duration * target_sr)
            silence = np.zeros(silence_samples, dtype=np.float32)
            
            # 拼接所有音频，在每个音频之间插入静音
            concatenated_audio = []
            for i, audio in enumerate(resampled_audios):
                concatenated_audio.append(audio.astype(np.float32))
                if i < len(resampled_audios) - 1:  # 不在最后一个音频后添加静音
                    concatenated_audio.append(silence)
            
            # 合并所有音频片段
            final_audio = np.concatenate(concatenated_audio)
            
            # 保存混合拼接的音频文件
            mixed_output_file = output_dir / "all_mixed_samples.wav"
            sf.write(str(mixed_output_file), final_audio, target_sr)
            self.add_log("INFO", f"已写出混合拼接音频: {mixed_output_file}")
            
            # 生成简化的序列文档
            
            # 1. 纯文件名列表
            filenames_file = output_dir / "audio_filenames.txt"
            with open(filenames_file, 'w', encoding='utf-8') as f:
                for audio_info in audio_info_list:
                    f.write(f"{audio_info['filename']}\n")
            self.add_log("INFO", f"已写出文件名列表: {filenames_file}")
            
            # 2. JSON格式的解析信息
            parse_info_file = output_dir / "audio_parse_info.json"
            with open(parse_info_file, 'w', encoding='utf-8') as f:
                json.dump(audio_info_list, f, ensure_ascii=False, indent=2)
            self.add_log("INFO", f"已写出解析信息: {parse_info_file}")
            
        except Exception as e:
            self.add_log("ERROR", f"混合拼接音频失败: {e}")

    def _write_all_prompts_audio(self, base_output_root: Path):
        """在批量模式结束时写出包含正向与逆向的总拼接音频 all_prompts.wav，并生成序列文档"""
        with self.concat_lock:
            pos_segments = list(self.concat_audio_map.get('positive', []))
            neg_segments = list(self.concat_audio_map.get('negative', []))
            pos_sequence = list(self.audio_sequence_map.get('positive', []))
            neg_sequence = list(self.audio_sequence_map.get('negative', []))
        if not pos_segments and not neg_segments:
            self.add_log("INFO", "无可拼接的基础音频，跳过写出总拼接文件")
            return
        target_sr = int(self.settings.get('sample_rate', 22050))
        gap_seconds = 0.3
        gap = np.zeros(int(target_sr * gap_seconds), dtype=np.float32)
        concat_list = []
        
        sequence_doc = {
            "audio_file": "all_prompts.wav",
            "sample_type": "all_prompts",
            "total_duration": 0.0,
            "sample_rate": target_sr,
            "gap_duration": gap_seconds,
            "segments": []
        }
        
        current_time = 0.0
        segment_index = 1
        
        # 先拼接正向，再拼接逆向
        for sample_type, (segs, seq_infos) in [('positive', (pos_segments, pos_sequence)), 
                                               ('negative', (neg_segments, neg_sequence))]:
            for i, ((audio, sr), seq_info) in enumerate(zip(segs, seq_infos)):
                if isinstance(audio, np.ndarray) and audio.ndim > 1:
                    audio = audio.mean(axis=1)
                audio = audio.astype(np.float32)
                audio_rs = self._resample_audio(audio, sr, target_sr)
                
                # 计算重采样后的时长
                duration = len(audio_rs) / target_sr
                
                # 添加到序列文档
                segment_info = {
                    "index": segment_index,
                    "start_time": current_time,
                    "end_time": current_time + duration,
                    "duration": duration,
                    "text": seq_info.get("text", ""),
                    "speaker_id": seq_info.get("speaker_id", 0),
                    "original_file": seq_info.get("filename", ""),
                    "timestamp": seq_info.get("timestamp", ""),
                    "sample_type": sample_type
                }
                sequence_doc["segments"].append(segment_info)
                
                concat_list.append(audio_rs)
                current_time += duration
                segment_index += 1
                
                # 添加间隔（除了最后一个）
                total_segments = len(pos_segments) + len(neg_segments)
                if segment_index <= total_segments:
                    concat_list.append(gap)
                    current_time += gap_seconds
        
        sequence_doc["total_duration"] = current_time
        
        # 拼接并写出音频
        full_audio = np.concatenate(concat_list) if concat_list else np.array([], dtype=np.float32)
        out_path = base_output_root / "all_prompts.wav"
        base_output_root.mkdir(parents=True, exist_ok=True)
        sf.write(str(out_path), full_audio, target_sr)
        self.add_log("INFO", f"已写出总拼接音频: {out_path}")
        
        # 写出序列文档
        sequence_json_path = base_output_root / "all_prompts_sequence.json"
        with open(sequence_json_path, 'w', encoding='utf-8') as f:
            json.dump(sequence_doc, f, ensure_ascii=False, indent=2)
        self.add_log("INFO", f"已写出总序列文档: {sequence_json_path}")
        
        # 清空缓存
        with self.concat_lock:
            self.concat_audio_map['positive'].clear()
            self.concat_audio_map['negative'].clear()
            self.audio_sequence_map['positive'].clear()
            self.audio_sequence_map['negative'].clear()
    
    def on_play_positive(self, event):
        """播放正向样本预览"""
        self.play_latest_sample("positive")
    
    def on_play_negative(self, event):
        """播放逆向样本预览"""
        self.play_latest_sample("negative")
    
    def play_latest_sample(self, sample_type):
        """播放最新生成的样本"""
        output_dir = project_root / "output"
        if not output_dir.exists():
            wx.MessageBox("未找到生成的音频文件", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        # 查找最新的样本文件
        pattern = f"{sample_type}_*.wav"
        # 递归查找，兼容时间戳子目录
        files = list(output_dir.glob(f"**/{pattern}"))
        if not files:
            wx.MessageBox(f"未找到{sample_type}样本文件", "提示", wx.OK | wx.ICON_WARNING)
            return
        
        latest_file = max(files, key=lambda f: f.stat().st_mtime)
        
        # 播放音频（这里只是占位符，实际播放需要音频库）
        self.update_status(f"播放: {latest_file.name}")
        wx.MessageBox(f"播放音频文件: {latest_file.name}\n\n注意: 实际播放功能待实现", "播放", wx.OK | wx.ICON_INFORMATION)
    
    # 实时播放器相关方法
    def on_realtime_settings(self, event):
        """打开实时播放器参数设置窗口"""
        dlg = None
        try:
            dlg = RealtimePlayerSettings(self)
            if dlg.ShowModal() == wx.ID_OK:
                # 设置已在对话框内部保存，这里可以添加额外的处理逻辑
                self.add_log("INFO", "实时播放器设置已更新")
                self.update_status("实时播放器设置已更新")
        except Exception as e:
            self.add_log("ERROR", f"打开实时播放器设置失败: {str(e)}")
            wx.MessageBox(f"打开实时播放器设置失败:\n{str(e)}", "错误", wx.OK | wx.ICON_ERROR)
        finally:
            if dlg is not None:
                dlg.Destroy()
    
    def on_realtime_toggle(self, event):
        """实时播放器开关事件"""
        if not self.realtime_running:
            self.start_realtime_player()
        else:
            self.stop_realtime_player()
    
    def start_realtime_player(self):
        """启动实时播放器"""
        if not self.tts_engine or not self.tts_engine.voice:
            wx.MessageBox("TTS引擎未初始化，请等待初始化完成", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        # 初始化pygame音频
        try:
            pygame.mixer.init()
        except Exception as e:
            wx.MessageBox(f"音频系统初始化失败: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
            return
        
        self.realtime_running = True
        self.realtime_count = 0
        self.realtime_filenames = []
        
        # 初始化音频增强记录
        self.initialize_enhancement_log()
        
        # 更新UI
        self.realtime_toggle_btn.SetLabel("停止实时播放")
        self.realtime_toggle_btn.SetBackgroundColour(wx.Colour(239, 68, 68))  # 红色
        self.realtime_toggle_btn.Refresh()
        
        # 获取设置 - 直接从配置文件加载
        try:
            config_path = Path(__file__).parent / "configs" / "realtime_player_settings.json"
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            else:
                # 使用默认设置
                settings = {
                    "positive_prob": 0.5,
                    "interval": 2.0,
                    "volume_min": 0.3,
                    "volume_max": 0.8,
                    "play_mode": "continuous",
                    "timed_duration": "00:05:00",
                    "noise_enabled": False,
                    "noise_probability": 0.3,
                    "noise_level_min": 0.1,
                    "noise_level_max": 0.3,
                    "duration_scaling_enabled": False,
                    "duration_scaling_probability": 0.3,
                    "duration_scaling_min": 0.8,
                    "duration_scaling_max": 1.2
                }
        except Exception as e:
            self.add_log("WARNING", f"加载实时播放器设置失败，使用默认设置: {str(e)}")
            settings = {
                "positive_prob": 0.5,
                "interval": 2.0,
                "volume_min": 0.3,
                "volume_max": 0.8,
                "play_mode": "continuous",
                "timed_duration": "00:05:00",
                "noise_enabled": False,
                "noise_probability": 0.3,
                "noise_level_min": 0.1,
                "noise_level_max": 0.3,
                "duration_scaling_enabled": False,
                "duration_scaling_probability": 0.3,
                "duration_scaling_min": 0.8,
                "duration_scaling_max": 1.2
            }
        
        self.positive_prob = settings.get("positive_prob", 0.5)
        
        # 固定间隔时间
        self.interval_seconds = settings.get("interval", 2.0)
        
        # 保存设置供实时播放使用
        self.realtime_player_settings = settings
        
        # 启动定时器
        self.realtime_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_realtime_timer, self.realtime_timer)
        self.realtime_timer.Start(int(self.interval_seconds * 1000))  # 转换为毫秒
        
        # 检查是否为定时播放模式
        play_mode = settings.get("play_mode", "continuous")
        if play_mode == "timed":
            timed_duration = settings.get("timed_duration", "00:05:00")
            try:
                # 解析时间格式 HH:MM:SS
                time_parts = timed_duration.split(":")
                if len(time_parts) == 3:
                    hours = int(time_parts[0])
                    minutes = int(time_parts[1])
                    seconds = int(time_parts[2])
                    total_seconds = hours * 3600 + minutes * 60 + seconds
                    
                    # 启动定时停止定时器
                    self.timed_stop_timer = wx.Timer(self)
                    self.Bind(wx.EVT_TIMER, self.on_timed_stop, self.timed_stop_timer)
                    self.timed_stop_timer.Start(total_seconds * 1000, oneShot=True)  # 一次性定时器
                    
                    self.add_log("INFO", f"实时播放器已启动（定时模式，将在 {timed_duration} 后自动停止）")
                    self.update_status(f"实时播放器运行中（定时 {timed_duration}）...")
                else:
                    self.add_log("WARNING", f"定时播放时间格式错误: {timed_duration}，使用连续播放模式")
                    self.add_log("INFO", "实时播放器已启动（连续播放模式）")
                    self.update_status("实时播放器运行中...")
            except Exception as e:
                self.add_log("WARNING", f"解析定时播放时间失败: {str(e)}，使用连续播放模式")
                self.add_log("INFO", "实时播放器已启动（连续播放模式）")
                self.update_status("实时播放器运行中...")
        else:
            self.add_log("INFO", "实时播放器已启动（连续播放模式）")
            self.update_status("实时播放器运行中...")
        
        # 立即生成第一个音频
        wx.CallAfter(self.generate_and_play_realtime_audio)
    
    def stop_realtime_player(self):
        """停止实时播放器"""
        self.realtime_running = False
        
        if hasattr(self, 'realtime_timer') and self.realtime_timer:
            self.realtime_timer.Stop()
            self.realtime_timer = None
        
        # 停止定时停止定时器
        if hasattr(self, 'timed_stop_timer') and self.timed_stop_timer:
            self.timed_stop_timer.Stop()
            self.timed_stop_timer = None
        
        # 更新UI
        self.realtime_toggle_btn.SetLabel("开始实时播放")
        self.realtime_toggle_btn.SetBackgroundColour(wx.Colour(37, 99, 235))  # 蓝色
        self.realtime_toggle_btn.Refresh()
        
        # 保存结果
        self.save_realtime_results()
        
        # 清理pygame
        try:
            pygame.mixer.quit()
        except:
            pass
        
        self.add_log("INFO", f"实时播放器已停止，共生成 {self.realtime_count} 个音频")
        self.update_status("实时播放器已停止")
    
    def on_timed_stop(self, event):
        """定时停止事件处理"""
        self.add_log("INFO", "定时播放时间已到，自动停止播放器")
        self.stop_realtime_player()
    
    def on_realtime_timer(self, event):
        """定时器事件，生成并播放音频"""
        if self.realtime_running:
            self.generate_and_play_realtime_audio()
            
            # 设置下一次的固定间隔
            if hasattr(self, 'interval_seconds'):
                self.realtime_timer.Start(int(self.interval_seconds * 1000))  # 转换为毫秒
    
    def generate_and_play_realtime_audio(self):
        """生成并播放实时音频"""
        if not self.realtime_running:
            return
        
        try:
            # 获取设置参数
            settings = getattr(self, 'realtime_player_settings', {})
            
            # 根据设置选择说话人
            speaker_mode = settings.get("speaker_mode", "multi")
            if speaker_mode == "single":
                # 单说话人模式
                speaker_id = settings.get("single_speaker_id", 0)
            else:
                # 随机多说话人模式，动态获取说话人范围
                if self.tts_engine:
                    min_speaker, max_speaker = self.tts_engine.get_speaker_range()
                    speaker_id = random.randint(min_speaker, max_speaker)
                else:
                    # 如果TTS引擎不可用，使用默认范围
                    speaker_id = random.randint(0, 108)
            
            # 根据概率选择正负样本
            is_positive = random.random() < self.positive_prob
            
            if is_positive:
                # 从正样本文本框获取文本
                positive_text_content = self.positive_text.GetRealValue().strip()
                if not positive_text_content:
                    self.add_log("WARNING", "正样本文本框为空，跳过本次生成")
                    return
                
                positive_texts = [line.strip() for line in positive_text_content.split('\n') if line.strip()]
                if not positive_texts:
                    self.add_log("WARNING", "没有有效的正样本文本，跳过本次生成")
                    return
                
                text = random.choice(positive_texts)
                sample_type = "positive"
            else:
                # 从负样本文本框获取文本
                negative_text_content = self.negative_text.GetRealValue().strip()
                if not negative_text_content:
                    self.add_log("WARNING", "负样本文本框为空，跳过本次生成")
                    return
                
                negative_texts = [line.strip() for line in negative_text_content.split('\n') if line.strip()]
                if not negative_texts:
                    self.add_log("WARNING", "没有有效的负样本文本，跳过本次生成")
                    return
                
                text = random.choice(negative_texts)
                sample_type = "negative"
            
            # 生成临时文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            clean_text = self._clean_text_for_filename(text)
            filename = f"{sample_type}_{speaker_id:03d}_{clean_text}_{timestamp}.wav"
            
            # 创建临时目录
            temp_dir = Path(tempfile.gettempdir()) / "realtime_tts"
            temp_dir.mkdir(exist_ok=True)
            output_file = temp_dir / filename
            
            # 生成TTS音频
            success = self.tts_engine.synthesize(text, speaker_id, str(output_file))
            
            if success and output_file.exists():
                # 应用音频效果
                processed_file = self.apply_realtime_audio_effects(str(output_file), settings, sample_type, speaker_id, text)
                
                # 播放音频（使用处理后的文件或原文件）
                self.play_audio_file(processed_file)
                
                # 记录文件名
                self.realtime_filenames.append(filename)
                self.realtime_count += 1
                
                # 更新状态显示
                status_text = f"次数: {self.realtime_count} | 说话人: {speaker_id:03d} | 类型: {sample_type} | 文本: {text}"
                self.realtime_status_text.SetValue(status_text)
                
                # 输出到主日志
                self.add_log("INFO", f"实时播放 #{self.realtime_count}: {sample_type}_{speaker_id:03d} - {text}")
                
            else:
                self.add_log("ERROR", f"TTS生成失败: {text}")
                
        except Exception as e:
            self.add_log("ERROR", f"实时播放生成错误: {str(e)}")
    
    def apply_realtime_audio_effects(self, audio_file: str, settings: Dict[str, Any], 
                                   sample_type: str = "", speaker_id: int = 0, text: str = "") -> str:
        """为实时播放器应用音频效果"""
        try:
            # 读取音频文件
            audio_data, sample_rate = sf.read(audio_file)
            
            # 确保是单声道
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)
            
            processed_audio = audio_data.copy()
            effects_applied = []
            enhancement_details = {}
            
            # 应用噪声 - 完全复用主界面的噪声方案
            noise_applied = False
            if settings.get("noise_enabled", False) and random.random() < settings.get("noise_probability", 0.3):
                # 检查是否有可用的噪声增强器
                if hasattr(self, 'audio_augmenter') and self.audio_augmenter and self.audio_augmenter.enable_noise:
                    try:
                        # 使用主界面的噪声方案进行随机噪声增强
                        augmented_audio, noise_params = self.audio_augmenter.apply_augmentation(
                            processed_audio, 
                            augmentation_type="noise"
                        )
                        
                        if augmented_audio is not None and len(augmented_audio) > 0:
                            processed_audio = augmented_audio
                            noise_applied = True
                            
                            # 从返回的参数中获取噪声信息
                            noise_type = noise_params.get('noise_type', 'unknown')
                            noise_id = noise_params.get('noise_id', 'unknown')
                            snr_db = noise_params.get('snr_db', 'unknown')
                            
                            # 记录详细的噪声信息
                            if noise_type == 'real_noise' and noise_id in self.audio_augmenter.NOISE_ID_MAPPING:
                                noise_name = self.audio_augmenter.NOISE_ID_MAPPING[noise_id]
                                self.add_log("INFO", f"使用真实噪声: {noise_name} (ID: {noise_id}, SNR: {snr_db}dB)")
                            elif noise_type == 'gaussian':
                                self.add_log("INFO", f"使用高斯噪声 (回退方案)")
                            else:
                                self.add_log("INFO", f"使用噪声: {noise_type}")
                            
                            effects_applied.append(f"noise_{noise_type}_{noise_id}")
                            enhancement_details["noise"] = {
                                "applied": True,
                                "noise_type": noise_type,
                                "noise_id": noise_id,
                                "snr_db": snr_db,
                                "noise_name": self.audio_augmenter.NOISE_ID_MAPPING.get(noise_id, "未知噪声") if noise_id != 'unknown' else "未知噪声"
                            }
                        else:
                            self.add_log("WARNING", "噪声增强返回空结果")
                            enhancement_details["noise"] = {"applied": False, "error": "增强返回空结果"}
                            
                    except Exception as e:
                        self.add_log("ERROR", f"噪声增强失败: {str(e)}")
                        enhancement_details["noise"] = {"applied": False, "error": str(e)}
                else:
                    # 如果没有音频增强器或噪声功能未启用
                    if not hasattr(self, 'audio_augmenter') or not self.audio_augmenter:
                        self.add_log("WARNING", "音频增强器未初始化，跳过噪声增强")
                    elif not self.audio_augmenter.enable_noise:
                        self.add_log("INFO", "噪声增强功能未启用")
                    enhancement_details["noise"] = {"applied": False, "reason": "增强器不可用"}
            else:
                enhancement_details["noise"] = {"applied": False, "reason": "概率未触发或功能未启用"}
            
            # 应用时长缩放
            duration_scaling_applied = False
            if settings.get("duration_scaling_enabled", False) and random.random() < settings.get("duration_scaling_probability", 0.4):
                scaling_factor = random.uniform(
                    settings.get("duration_scaling_min", 0.8),
                    settings.get("duration_scaling_max", 1.2)
                )
                
                # 简单的时长缩放（重采样）
                original_length = len(processed_audio)
                new_length = int(len(processed_audio) / scaling_factor)
                processed_audio = scipy.signal.resample(processed_audio, new_length)
                effects_applied.append(f"duration_{scaling_factor:.2f}")
                enhancement_details["duration_scaling"] = {
                    "applied": True,
                    "scaling_factor": round(scaling_factor, 3),
                    "original_length": original_length,
                    "new_length": new_length
                }
                duration_scaling_applied = True
            else:
                enhancement_details["duration_scaling"] = {"applied": False}
            
            # 应用音量随机化
            volume_min = settings.get("volume_min", 0.7)
            volume_max = settings.get("volume_max", 1.0)
            volume_applied = False
            if volume_min < volume_max:
                volume_factor = random.uniform(volume_min, volume_max)
                processed_audio = processed_audio * volume_factor
                effects_applied.append(f"volume_{volume_factor:.2f}")
                enhancement_details["volume"] = {
                    "applied": True,
                    "volume_factor": round(volume_factor, 3),
                    "volume_range": [volume_min, volume_max]
                }
                volume_applied = True
            else:
                enhancement_details["volume"] = {"applied": False}
            
            # 记录音频增强参数（无论是否应用了效果都记录）
            self.record_audio_enhancement(
                output_count=self.realtime_count + 1,  # 下一次输出的计数
                effects_applied=effects_applied,
                settings=settings,
                enhancement_details=enhancement_details,
                sample_type=sample_type,
                speaker_id=speaker_id,
                text=text
            )
            
            # 如果应用了效果，保存处理后的音频
            if effects_applied:
                # 创建处理后的文件名
                base_name = Path(audio_file).stem
                processed_file = str(Path(audio_file).parent / f"{base_name}_processed.wav")
                
                # 保存处理后的音频
                sf.write(processed_file, processed_audio, sample_rate)
                
                # 记录应用的效果
                effects_str = ", ".join(effects_applied)
                self.add_log("INFO", f"应用音频效果: {effects_str}")
                
                return processed_file
            else:
                return audio_file
                
        except Exception as e:
            self.add_log("ERROR", f"音频效果处理失败: {str(e)}")
            return audio_file
    
    def initialize_enhancement_log(self):
        """初始化音频增强记录文件"""
        try:
            self.session_start_time = datetime.now()
            
            if not self.enhancement_log_file.exists():
                # 创建新的简洁格式记录文件
                with open(self.enhancement_log_file, 'w', encoding='utf-8') as f:
                    f.write("# 音频增强记录 - 简洁格式\n")
                    f.write("# 格式: [时间戳] 记录音频增强参数 #序号: 应用的效果列表\n")
                    f.write(f"# 会话开始时间: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write("# 设置将在第一次记录时写入\n\n")
                self.add_log("INFO", f"创建音频增强记录文件: {self.enhancement_log_file}")
            else:
                # 添加新会话标记
                with open(self.enhancement_log_file, 'a', encoding='utf-8') as f:
                    f.write(f"\n# 新会话开始: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                self.add_log("INFO", f"继续使用音频增强记录文件: {self.enhancement_log_file}")
                
            # 重置记录计数
            self.enhancement_records = []
            
        except Exception as e:
            self.add_log("ERROR", f"初始化音频增强记录文件失败: {str(e)}")
    
    def record_audio_enhancement(self, output_count: int, effects_applied: List[str], 
                               settings: Dict[str, Any], enhancement_details: Dict[str, Any],
                               sample_type: str = "", speaker_id: int = 0, text: str = ""):
        """记录音频增强参数"""
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            effects_str = ', '.join(effects_applied) if effects_applied else '无增强'
            
            # 如果是第一次记录，先写入设置信息
            if len(self.enhancement_records) == 0:
                with open(self.enhancement_log_file, 'a', encoding='utf-8') as f:
                    f.write(f"# 设置: noise_prob={settings.get('noise_probability', 0.3)}")
                    f.write(f"({settings.get('noise_level_min', 0.1)}-{settings.get('noise_level_max', 0.3)}), ")
                    f.write(f"duration_prob={settings.get('duration_scaling_probability', 0.3)}")
                    f.write(f"({settings.get('duration_scaling_min', 0.8)}-{settings.get('duration_scaling_max', 1.2)}), ")
                    f.write(f"volume=({settings.get('volume_min', 0.7)}-{settings.get('volume_max', 1.0)})\n\n")
            
            # 写入扩展格式的记录行，包含新字段
            with open(self.enhancement_log_file, 'a', encoding='utf-8') as f:
                # 格式: [时间戳] #{序号} [样本类型|说话人ID|文本] 效果列表
                sample_info = f"[{sample_type}|{speaker_id:03d}|{text}]" if sample_type else ""
                f.write(f"[{timestamp}] #{output_count} {sample_info} {effects_str}\n")
            
            # 保存到内存记录（用于统计）
            self.enhancement_records.append({
                "output_count": output_count,
                "effects_applied": effects_applied,
                "timestamp": timestamp,
                "sample_type": sample_type,
                "speaker_id": speaker_id,
                "text": text
            })
            
            self.add_log("INFO", f"记录音频增强参数 #{output_count}: {sample_info} {effects_str}")
            
        except Exception as e:
            self.add_log("ERROR", f"记录音频增强参数失败: {str(e)}")
    

    def play_audio_file(self, file_path):
        """播放音频文件"""
        try:
            # 首先尝试直接播放
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
        except Exception as e:
            # 如果直接播放失败，尝试转换格式
            self.add_log("WARNING", f"直接播放失败: {str(e)}，尝试格式转换...")
            try:
                converted_file = self._convert_audio_for_playback(file_path)
                if converted_file:
                    pygame.mixer.music.load(converted_file)
                    pygame.mixer.music.play()
                    self.add_log("INFO", "音频格式转换后播放成功")
                else:
                    self.add_log("ERROR", "音频格式转换失败")
            except Exception as e2:
                self.add_log("ERROR", f"音频播放失败: {str(e2)}")
    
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
            self.add_log("ERROR", f"音频格式转换失败: {str(e)}")
            return None
    
    def save_realtime_results(self):
        """保存实时播放结果到文件"""
        if not self.realtime_filenames:
            return
        
        try:
            # 创建输出目录
            output_dir = Path("output") / "realtime_results"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存文件名列表
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filenames_file = output_dir / f"realtime_filenames_{timestamp}.txt"
            
            with open(filenames_file, 'w', encoding='utf-8') as f:
                for filename in self.realtime_filenames:
                    f.write(filename + '\n')
            
            # 解析文件名并保存为JSON
            parsed_data = []
            for filename in self.realtime_filenames:
                try:
                    # 解析文件名格式: sample_type_speakerid_text_timestamp.wav
                    name_without_ext = filename.replace('.wav', '')
                    parts = name_without_ext.split('_')
                    
                    if len(parts) >= 4:
                        sample_type = parts[0]  # positive 或 negative
                        speaker_id = parts[1]   # 说话人ID
                        
                        # 分离文本和时间戳
                        # 时间戳格式通常是最后三个部分: YYYYMMDD_HHMMSS_mmm
                        if len(parts) >= 5:  # 至少有sample_type, speaker_id, text, date, time, ms
                            # 提取时间戳部分（最后三个部分）
                            timestamp_parts = parts[-3:]  # [YYYYMMDD, HHMMSS, mmm]
                            text_parts = parts[2:-3]  # 中间的文本部分
                            
                            # 解析时间戳
                            try:
                                date_str = timestamp_parts[0]  # YYYYMMDD
                                time_str = timestamp_parts[1]  # HHMMSS
                                ms_str = timestamp_parts[2]    # mmm
                                
                                # 转换为易读格式: 2025/10/15 18:17:48.091
                                year = date_str[:4]
                                month = date_str[4:6]
                                day = date_str[6:8]
                                hour = time_str[:2]
                                minute = time_str[2:4]
                                second = time_str[4:6]
                                
                                formatted_timestamp = f"{year}/{month}/{day} {hour}:{minute}:{second}.{ms_str}"
                                text = '_'.join(text_parts) if text_parts else ""
                                
                            except (IndexError, ValueError):
                                # 如果时间戳解析失败，回退到原来的方式
                                text_parts = parts[2:]
                                text = '_'.join(text_parts)
                                formatted_timestamp = None
                        else:
                            # 如果部分不够，使用原来的方式
                            text_parts = parts[2:]
                            text = '_'.join(text_parts)
                            formatted_timestamp = None
                        
                        # 构建JSON数据
                        data_entry = {
                            "filename": filename,
                            "sample_type": sample_type,
                            "speaker_id": speaker_id,
                            "text": text,
                            "audio_type": "original"  # 实时播放器只生成原始音频
                        }
                        
                        # 如果成功解析时间戳，添加timestamp字段
                        if formatted_timestamp:
                            data_entry["timestamp"] = formatted_timestamp
                        
                        parsed_data.append(data_entry)
                        
                except Exception as e:
                    self.add_log("WARNING", f"解析文件名失败: {filename} - {str(e)}")
            
            # 保存JSON文件
            json_file = output_dir / f"realtime_parse_info_{timestamp}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(parsed_data, f, ensure_ascii=False, indent=2)
            
            self.add_log("INFO", f"实时播放结果已保存:")
            self.add_log("INFO", f"  文件名列表: {filenames_file}")
            self.add_log("INFO", f"  解析信息: {json_file}")
            
        except Exception as e:
            self.add_log("ERROR", f"保存实时播放结果失败: {str(e)}")
    
    # 菜单事件处理
    def on_speaker_settings(self, event):
        """说话人设置"""
        dlg = SpeakerSettingsDialog(self, self.settings, self)
        if dlg.ShowModal() == wx.ID_OK:
            self.settings.update(dlg.settings)
            self.add_log("INFO", "说话人设置已更新")
            self.update_status("说话人设置已更新")
        dlg.Destroy()
    
    def on_model_settings(self, event):
        """模型设置"""
        dlg = ModelSettingsDialog(self, self.settings)
        if dlg.ShowModal() == wx.ID_OK:
            self.settings.update(dlg.settings)
            self.add_log("INFO", "模型设置已更新")
            self.update_status("模型设置已更新")
        dlg.Destroy()
    
    def on_audio_settings(self, event):
        """音频设置"""
        dlg = AudioSettingsDialog(self, self.settings)
        if dlg.ShowModal() == wx.ID_OK:
            self.settings.update(dlg.settings)
            self.add_log("INFO", "音频设置已更新")
            self.update_status("音频设置已更新")
        dlg.Destroy()
    
    def on_augment_settings(self, event):
        """数据增强设置"""
        dlg = AugmentSettingsDialog(self, self.settings)
        if dlg.ShowModal() == wx.ID_OK:
            self.settings.update(dlg.settings)
            self.add_log("INFO", "数据增强设置已更新")
            self.update_status("数据增强设置已更新")
            
            # 重新初始化音频增强器以应用新设置
            if self.settings.get('enable_augmentation', False):
                self.initialize_audio_augmenter()
            else:
                self.audio_augmenter = None
                self.add_log("INFO", "音频增强已禁用")
        dlg.Destroy()
    
    def on_all_settings(self, event):
        """所有设置"""
        dlg = AllSettingsDialog(self, self.settings)
        if dlg.ShowModal() == wx.ID_OK:
            self.settings.update(dlg.settings)
            self.add_log("INFO", "所有设置已更新")
            self.update_status("设置已更新")
        dlg.Destroy()
    
    def on_speaker_mode_change(self, event):
        """处理说话人模式切换"""
        try:
            if self.single_speaker_radio.GetValue():
                # 切换到单说话人模式
                self.single_speaker_panel.Show()
                self.multi_speaker_panel.Hide()
                self.add_log("INFO", "切换到单说话人模式")
            else:
                # 切换到多说话人模式
                self.single_speaker_panel.Hide()
                self.multi_speaker_panel.Show()
                self.add_log("INFO", "切换到多说话人模式")
            
            # 重新布局
            self.Layout()
            
        except Exception as e:
            self.add_log("ERROR", f"切换说话人模式失败: {e}")
    
    def on_speaker_id_change(self, event):
        """处理说话人ID变化"""
        try:
            speaker_id = self.speaker_spin.GetValue()
            self.add_log("INFO", f"说话人ID已更改为: {speaker_id}")
        except Exception as e:
            self.add_log("ERROR", f"处理说话人ID变化失败: {e}")
    
    def on_random_speaker(self, event):
        """随机选择说话人"""
        try:
            if hasattr(self, 'tts_engine') and self.tts_engine:
                min_speaker, max_speaker = self.tts_engine.get_speaker_range()
                import random
                random_id = random.randint(min_speaker, max_speaker)
                self.speaker_spin.SetValue(random_id)
                self.add_log("INFO", f"随机选择说话人ID: {random_id}")
            else:
                wx.MessageBox("TTS引擎未初始化", "错误", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            self.add_log("ERROR", f"随机选择说话人失败: {e}")
            wx.MessageBox(f"随机选择说话人失败: {e}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_preview_speaker(self, event):
        """预览当前说话人声音"""
        try:
            if hasattr(self, 'tts_engine') and self.tts_engine:
                speaker_id = self.speaker_spin.GetValue()
                preview_text = "这是说话人声音预览。"
                
                # 使用TTS引擎合成预览音频
                audio_data = self.tts_engine.synthesize(preview_text, speaker_id)
                if audio_data:
                    # 播放音频
                    self.play_audio_data(audio_data)
                    self.add_log("INFO", f"预览说话人 {speaker_id} 的声音")
                else:
                    wx.MessageBox("音频合成失败", "错误", wx.OK | wx.ICON_ERROR)
            else:
                wx.MessageBox("TTS引擎未初始化", "错误", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            self.add_log("ERROR", f"预览说话人声音失败: {e}")
            wx.MessageBox(f"预览说话人声音失败: {e}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_speaker_count_change(self, event):
        """处理说话人数量变化"""
        try:
            count = self.speaker_count_spin.GetValue()
            self.add_log("INFO", f"说话人数量已更改为: {count}")
        except Exception as e:
            self.add_log("ERROR", f"处理说话人数量变化失败: {e}")
    
    def on_generate_random_speakers(self, event):
        """生成随机说话人列表"""
        try:
            if hasattr(self, 'tts_engine') and self.tts_engine:
                min_speaker, max_speaker = self.tts_engine.get_speaker_range()
                count = self.speaker_count_spin.GetValue()
                
                import random
                # 生成不重复的随机说话人ID
                available_speakers = list(range(min_speaker, max_speaker + 1))
                if len(available_speakers) < count:
                    count = len(available_speakers)
                    self.speaker_count_spin.SetValue(count)
                
                random_speakers = random.sample(available_speakers, count)
                random_speakers.sort()
                
                # 更新说话人列表
                self.selected_speakers = random_speakers
                self.update_speaker_list_display()
                
                self.add_log("INFO", f"生成了 {count} 个随机说话人: {random_speakers}")
            else:
                wx.MessageBox("TTS引擎未初始化", "错误", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            self.add_log("ERROR", f"生成随机说话人失败: {e}")
            wx.MessageBox(f"生成随机说话人失败: {e}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_add_speaker_manual(self, event):
        """手动添加说话人"""
        try:
            if hasattr(self, 'tts_engine') and self.tts_engine:
                min_speaker, max_speaker = self.tts_engine.get_speaker_range()
                
                # 弹出对话框让用户输入说话人ID
                dlg = wx.NumberEntryDialog(
                    self, 
                    f"请输入说话人ID ({min_speaker}-{max_speaker}):",
                    "添加说话人",
                    "说话人ID",
                    min_speaker,
                    min_speaker,
                    max_speaker
                )
                
                if dlg.ShowModal() == wx.ID_OK:
                    speaker_id = dlg.GetValue()
                    if speaker_id not in self.selected_speakers:
                        self.selected_speakers.append(speaker_id)
                        self.selected_speakers.sort()
                        self.update_speaker_list_display()
                        self.add_log("INFO", f"手动添加说话人: {speaker_id}")
                    else:
                        wx.MessageBox("该说话人已存在于列表中", "提示", wx.OK | wx.ICON_INFORMATION)
                
                dlg.Destroy()
            else:
                wx.MessageBox("TTS引擎未初始化", "错误", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            self.add_log("ERROR", f"手动添加说话人失败: {e}")
            wx.MessageBox(f"手动添加说话人失败: {e}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_remove_speaker_manual(self, event):
        """删除选中的说话人"""
        try:
            selection = self.speaker_list.GetSelection()
            if selection != wx.NOT_FOUND:
                speaker_id = self.selected_speakers[selection]
                self.selected_speakers.remove(speaker_id)
                self.update_speaker_list_display()
                self.add_log("INFO", f"删除说话人: {speaker_id}")
            else:
                wx.MessageBox("请先选择要删除的说话人", "提示", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            self.add_log("ERROR", f"删除说话人失败: {e}")
            wx.MessageBox(f"删除说话人失败: {e}", "错误", wx.OK | wx.ICON_ERROR)
    
    def on_clear_speakers(self, event):
        """清空说话人列表"""
        try:
            self.selected_speakers.clear()
            self.update_speaker_list_display()
            self.add_log("INFO", "已清空说话人列表")
        except Exception as e:
            self.add_log("ERROR", f"清空说话人列表失败: {e}")
    
    def update_speaker_list_display(self):
        """更新说话人列表显示"""
        try:
            self.speaker_list.Clear()
            for speaker_id in self.selected_speakers:
                self.speaker_list.Append(f"说话人 {speaker_id}")
        except Exception as e:
            self.add_log("ERROR", f"更新说话人列表显示失败: {e}")
    
    def play_audio_data(self, audio_data):
        """播放音频数据"""
        try:
            import io
            import pygame
            
            # 初始化pygame mixer
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            
            # 将音频数据转换为BytesIO对象
            audio_io = io.BytesIO(audio_data)
            
            # 加载并播放音频
            pygame.mixer.music.load(audio_io)
            pygame.mixer.music.play()
            
            self.add_log("INFO", "音频播放成功")
            
        except Exception as e:
            self.add_log("ERROR", f"播放音频失败: {e}")
            # 如果pygame播放失败，尝试保存到临时文件并用系统播放器播放
            try:
                import tempfile
                import os
                
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                    temp_file.write(audio_data)
                    temp_path = temp_file.name
                
                # 使用系统默认播放器播放
                os.startfile(temp_path)
                
                # 延迟删除临时文件
                wx.CallLater(5000, lambda: os.unlink(temp_path) if os.path.exists(temp_path) else None)
                
            except Exception as e2:
                self.add_log("ERROR", f"备用音频播放方法也失败: {e2}")
                wx.MessageBox(f"音频播放失败: {e}", "错误", wx.OK | wx.ICON_ERROR)

    def on_about(self, event):
        """关于对话框"""
        info = wx.adv.AboutDialogInfo()
        info.SetName("KWS关键词测试工具")
        info.SetVersion("1.0.0")
        info.SetDescription("基于Piper TTS的语音合成与关键词检测系统")
        info.SetCopyright("(C) 2024")
        info.SetWebSite("https://github.com/")
        info.AddDeveloper("开发团队")
        
        wx.adv.AboutBox(info)


class ModernKWSApp(wx.App):
    """KWS关键词测试工具应用"""
    
    def OnInit(self):
        frame = ModernKWSFrame()
        frame.Show()
        return True


def main():
    """主函数"""
    app = ModernKWSApp()
    app.MainLoop()


if __name__ == "__main__":
    main()
