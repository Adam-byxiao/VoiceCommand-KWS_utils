#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KWS 数据生成 wxPython GUI 应用

提供一个桌面版 GUI，封装原有 CLI 参数，直接调用 CLI 内的函数生成数据。
"""
import os
import sys
import threading
import argparse
import wx
import wx.adv
import logging
from datetime import datetime
import wx.aui as aui

# 将项目根目录加入路径，便于直接导入内部模块
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from kws_utils.data_generator.cli import (
    create_parser,
    create_tts_config,
    generate_single_speaker_data,
    generate_multi_speaker_data,
)
from kws_utils.utils.logger import setup_logger

def get_art_bitmap(candidates, client, size):
    """安全获取 ArtProvider 图标，兼容不同 wx 版本中缺失的常量"""
    try:
        for name in candidates:
            art_id = getattr(wx, name, None)
            if art_id is not None:
                bmp = wx.ArtProvider.GetBitmap(art_id, client, size)
                try:
                    if bmp and bmp.IsOk():
                        return bmp
                except Exception:
                    # 某些版本可能无 IsOk，直接返回
                    return bmp
        # 默认降级到帮助图标
        default_id = getattr(wx, 'ART_HELP', None)
        if default_id is not None:
            bmp = wx.ArtProvider.GetBitmap(default_id, client, size)
            return bmp
    except Exception:
        pass
    return wx.NullBitmap

class LogTextCtrlHandler:
    """简单的日志输出到 TextCtrl 控件的处理器"""
    def __init__(self, text_ctrl: wx.TextCtrl):
        self.text_ctrl = text_ctrl
        self.lock = threading.Lock()
    
    def write(self, message: str):
        if not message:
            return
        with self.lock:
            wx.CallAfter(self.text_ctrl.AppendText, message)
    
    def flush(self):
        pass

# 现代风格：将设置集中到一个对话框中，使用分类标签页
class SettingsDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="设置 (Settings)", size=(800, 650))
        self.SetMinSize(wx.Size(800, 650))
        
        # 创建主面板
        main_panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 创建标题
        title_label = wx.StaticText(main_panel, label="应用设置")
        title_font = title_label.GetFont()
        title_font.SetPointSize(16)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        title_label.SetForegroundColour(wx.Colour(52, 58, 64))
        
        # 创建分隔线
        separator = wx.StaticLine(main_panel)
        
        # 创建标签页控件
        self.notebook = wx.Notebook(main_panel)
        self.notebook.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        # 创建各个标签页
        self.create_basic_page(parent)
        self.create_tts_page(parent)
        self.create_audio_page(parent)
        self.create_model_page(parent)
        self.create_system_page(parent)
        
        # 创建按钮区域
        button_panel = wx.Panel(main_panel)
        button_panel.SetBackgroundColour(wx.Colour(248, 249, 250))
        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 添加重置按钮
        reset_btn = wx.Button(button_panel, label="重置为默认")
        reset_btn.SetBackgroundColour(wx.Colour(108, 117, 125))
        reset_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        
        # 添加弹性空间
        button_sizer.Add(reset_btn, 0, wx.ALL, 5)
        button_sizer.AddStretchSpacer()
        
        # 标准对话框按钮
        btn_ok = wx.Button(button_panel, wx.ID_OK, label="确定")
        btn_cancel = wx.Button(button_panel, wx.ID_CANCEL, label="取消")
        
        # 美化按钮
        btn_ok.SetBackgroundColour(wx.Colour(40, 167, 69))
        btn_ok.SetForegroundColour(wx.Colour(255, 255, 255))
        btn_cancel.SetBackgroundColour(wx.Colour(220, 53, 69))
        btn_cancel.SetForegroundColour(wx.Colour(255, 255, 255))
        
        button_sizer.Add(btn_cancel, 0, wx.ALL, 5)
        button_sizer.Add(btn_ok, 0, wx.ALL, 5)
        
        button_panel.SetSizer(button_sizer)
        
        # 组装主布局
        main_sizer.Add(title_label, 0, wx.ALL | wx.CENTER, 15)
        main_sizer.Add(separator, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        main_sizer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 15)
        main_sizer.Add(button_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        main_panel.SetSizer(main_sizer)
        
        # 绑定重置按钮事件
        reset_btn.Bind(wx.EVT_BUTTON, self.on_reset)
        
        self.Layout()
        self.Center()
    
    def create_basic_page(self, parent):
        """创建基础配置页面"""
        page = wx.Panel(self.notebook)
        page.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(page, label="基础配置")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 创建配置组
        basic_group = self.create_group_box(page, "数据配置")
        basic_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 唤醒词配置
        wake_words_label = wx.StaticText(basic_group, label="唤醒词")
        wake_words_label.SetFont(self.get_bold_font(wake_words_label))
        self.wake_words = wx.TextCtrl(basic_group, value=parent.wake_words.GetValue(), 
                                     style=wx.TE_MULTILINE | wx.BORDER_SIMPLE)
        self.wake_words.SetMinSize(wx.Size(-1, 100))
        self.wake_words.SetHint("每行一个词/短语，或用逗号分隔")
        self.wake_words.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        # 负样本配置
        negative_words_label = wx.StaticText(basic_group, label="负样本")
        negative_words_label.SetFont(self.get_bold_font(negative_words_label))
        self.negative_words = wx.TextCtrl(basic_group, value=parent.negative_words.GetValue(), 
                                         style=wx.TE_MULTILINE | wx.BORDER_SIMPLE)
        self.negative_words.SetMinSize(wx.Size(-1, 100))
        self.negative_words.SetHint("每行一个词/短语，或用逗号分隔")
        self.negative_words.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        # 输出目录配置
        output_dir_label = wx.StaticText(basic_group, label="输出目录")
        output_dir_label.SetFont(self.get_bold_font(output_dir_label))
        self.output_dir = wx.DirPickerCtrl(basic_group, message="选择输出目录", 
                                          path=parent.output_dir.GetPath())
        
        # 添加到组布局
        basic_sizer.Add(wake_words_label, 0, wx.ALL, 5)
        basic_sizer.Add(self.wake_words, 0, wx.EXPAND | wx.ALL, 5)
        basic_sizer.Add(negative_words_label, 0, wx.ALL, 5)
        basic_sizer.Add(self.negative_words, 0, wx.EXPAND | wx.ALL, 5)
        basic_sizer.Add(output_dir_label, 0, wx.ALL, 5)
        basic_sizer.Add(self.output_dir, 0, wx.EXPAND | wx.ALL, 5)
        
        basic_group.SetSizer(basic_sizer)
        
        # 添加到页面布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(basic_group, 1, wx.EXPAND | wx.ALL, 10)
        
        page.SetSizer(sizer)
        self.notebook.AddPage(page, "基础配置", True)
    
    def create_tts_page(self, parent):
        """创建TTS引擎配置页面"""
        page = wx.Panel(self.notebook)
        page.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(page, label="TTS引擎配置")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 引擎选择组
        engine_group = self.create_group_box(page, "引擎选择")
        engine_sizer = wx.BoxSizer(wx.VERTICAL)
        
        engine_label = wx.StaticText(engine_group, label="TTS 引擎")
        engine_label.SetFont(self.get_bold_font(engine_label))
        self.engine = wx.Choice(engine_group, choices=["system", "coqui", "piper"])
        self.engine.SetSelection(parent.engine.GetSelection())
        
        engine_sizer.Add(engine_label, 0, wx.ALL, 5)
        engine_sizer.Add(self.engine, 0, wx.EXPAND | wx.ALL, 5)
        engine_group.SetSizer(engine_sizer)
        
        # 说话人配置组
        speaker_group = self.create_group_box(page, "说话人配置")
        speaker_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 说话人模式选择（单选按钮组）
        mode_label = wx.StaticText(speaker_group, label="说话人模式")
        mode_label.SetFont(self.get_bold_font(mode_label))
        
        # 单说话人模式
        self.single_speaker_mode = wx.RadioButton(speaker_group, label="单说话人模式", style=wx.RB_GROUP)
        self.single_speaker_mode.SetValue(not parent.multi_speaker.GetValue())
        self.single_speaker_mode.SetFont(self.get_bold_font(self.single_speaker_mode))
        
        # 多说话人模式
        self.multi_speaker_mode = wx.RadioButton(speaker_group, label="多说话人模式")
        self.multi_speaker_mode.SetValue(parent.multi_speaker.GetValue())
        self.multi_speaker_mode.SetFont(self.get_bold_font(self.multi_speaker_mode))
        
        # 单说话人配置
        single_speaker_box = wx.StaticBoxSizer(wx.VERTICAL, speaker_group, "单说话人设置")
        single_speaker_panel = single_speaker_box.GetStaticBox()
        
        speaker_id_label = wx.StaticText(single_speaker_panel, label="说话人ID")
        speaker_id_label.SetFont(self.get_bold_font(speaker_id_label))
        self.speaker = wx.SpinCtrl(single_speaker_panel, min=0, max=400, initial=int(parent.speaker.GetValue()))
        
        single_speaker_box.Add(speaker_id_label, 0, wx.ALL, 5)
        single_speaker_box.Add(self.speaker, 0, wx.EXPAND | wx.ALL, 5)
        
        # 多说话人配置
        multi_speaker_box = wx.StaticBoxSizer(wx.VERTICAL, speaker_group, "多说话人设置")
        multi_speaker_panel = multi_speaker_box.GetStaticBox()
        
        speakers_label = wx.StaticText(multi_speaker_panel, label="说话人列表")
        speakers_label.SetFont(self.get_bold_font(speakers_label))
        self.speakers = wx.TextCtrl(multi_speaker_panel, value=parent.speakers.GetValue())
        self.speakers.SetHint("用逗号分隔，例如：0,25,50")
        self.speakers.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        multi_speaker_box.Add(speakers_label, 0, wx.ALL, 5)
        multi_speaker_box.Add(self.speakers, 0, wx.EXPAND | wx.ALL, 5)
        
        # 保存控件引用以便控制启用/禁用状态
        self.single_speaker_controls = [speaker_id_label, self.speaker]
        self.multi_speaker_controls = [speakers_label, self.speakers]
        
        # 绑定事件处理器
        self.single_speaker_mode.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_change)
        self.multi_speaker_mode.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_change)
        
        # 初始化控件状态
        self.update_speaker_controls()
        
        speaker_sizer.Add(mode_label, 0, wx.ALL, 5)
        speaker_sizer.Add(self.single_speaker_mode, 0, wx.ALL, 5)
        speaker_sizer.Add(self.multi_speaker_mode, 0, wx.ALL, 5)
        speaker_sizer.Add(single_speaker_box, 0, wx.EXPAND | wx.ALL, 10)
        speaker_sizer.Add(multi_speaker_box, 0, wx.EXPAND | wx.ALL, 10)
        speaker_group.SetSizer(speaker_sizer)
        
        # 添加到页面布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(engine_group, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(speaker_group, 1, wx.EXPAND | wx.ALL, 10)
        
        page.SetSizer(sizer)
        self.notebook.AddPage(page, "TTS引擎")
    
    def on_speaker_mode_change(self, event):
        """处理说话人模式切换事件"""
        self.update_speaker_controls()
    
    def update_speaker_controls(self):
        """更新说话人控件的启用/禁用状态"""
        is_single_mode = self.single_speaker_mode.GetValue()
        
        # 控制单说话人控件
        for control in self.single_speaker_controls:
            control.Enable(is_single_mode)
            if hasattr(control, 'SetForegroundColour'):
                if is_single_mode:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))  # 正常颜色
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))  # 置灰颜色
        
        # 控制多说话人控件
        for control in self.multi_speaker_controls:
            control.Enable(not is_single_mode)
            if hasattr(control, 'SetForegroundColour'):
                if not is_single_mode:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))  # 正常颜色
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))  # 置灰颜色
        
        # 刷新界面
        self.Refresh()
    
    def create_audio_page(self, parent):
        """创建音频设置页面（使用侧边栏布局）"""
        page = wx.Panel(self.notebook)
        page.SetBackgroundColour(wx.Colour(255, 255, 255))
        
        # 创建主水平布局
        main_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 创建侧边栏（效果分类选择）
        sidebar = wx.Panel(page)
        sidebar.SetBackgroundColour(wx.Colour(248, 249, 250))
        sidebar.SetMinSize(wx.Size(180, -1))
        sidebar_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 侧边栏标题
        sidebar_title = wx.StaticText(sidebar, label="音频效果分类")
        sidebar_title_font = sidebar_title.GetFont()
        sidebar_title_font.SetPointSize(10)
        sidebar_title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        sidebar_title.SetFont(sidebar_title_font)
        sidebar_title.SetForegroundColour(wx.Colour(52, 58, 64))
        
        # 创建效果分类列表
        self.audio_effect_list = wx.ListBox(sidebar, choices=[
            "基础音频参数",
            "噪音增强",
            "RIR混响效果",
            "音调变化",
            "语速变化", 
            "回声效果",
            "音频压缩",
            "音频失真",
            "组合效果设置"
        ], style=wx.LB_SINGLE)
        self.audio_effect_list.SetSelection(0)
        self.audio_effect_list.SetBackgroundColour(wx.Colour(255, 255, 255))
        
        sidebar_sizer.Add(sidebar_title, 0, wx.ALL | wx.CENTER, 10)
        sidebar_sizer.Add(self.audio_effect_list, 1, wx.EXPAND | wx.ALL, 10)
        sidebar.SetSizer(sidebar_sizer)
        
        # 创建内容区域
        content_panel = wx.Panel(page)
        content_panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        self.content_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 创建滚动窗口
        self.scroll_panel = wx.ScrolledWindow(content_panel)
        self.scroll_panel.SetScrollRate(5, 5)
        self.scroll_panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        
        # 初始化所有效果配置面板
        self.init_audio_effect_panels()
        
        # 绑定侧边栏选择事件
        self.audio_effect_list.Bind(wx.EVT_LISTBOX, self.on_audio_effect_select)
        
        # 显示默认面板
        self.show_audio_effect_panel(0)
        
        self.content_sizer.Add(self.scroll_panel, 1, wx.EXPAND | wx.ALL, 5)
        content_panel.SetSizer(self.content_sizer)
        
        # 组装主布局
        main_sizer.Add(sidebar, 0, wx.EXPAND | wx.ALL, 5)
        main_sizer.Add(wx.StaticLine(page, style=wx.LI_VERTICAL), 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 5)
        main_sizer.Add(content_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        page.SetSizer(main_sizer)
        self.notebook.AddPage(page, "音频设置")
    
    def init_audio_effect_panels(self):
        """初始化所有音频效果配置面板"""
        self.audio_panels = {}
        
        # 创建滚动窗口的布局
        self.scroll_sizer = wx.BoxSizer(wx.VERTICAL)
        self.scroll_panel.SetSizer(self.scroll_sizer)
        
        # 创建所有面板并添加到布局中，但隐藏
        self.audio_panels[0] = self.create_basic_audio_panel()
        self.audio_panels[1] = self.create_noise_panel()
        self.audio_panels[2] = self.create_rir_panel()
        self.audio_panels[3] = self.create_pitch_panel()
        self.audio_panels[4] = self.create_speed_panel()
        self.audio_panels[5] = self.create_echo_panel()
        self.audio_panels[6] = self.create_compression_panel()
        self.audio_panels[7] = self.create_distortion_panel()
        self.audio_panels[8] = self.create_combination_panel()
        
        # 将所有面板添加到布局中并隐藏
        for panel in self.audio_panels.values():
            self.scroll_sizer.Add(panel, 1, wx.EXPAND | wx.ALL, 10)
            panel.Hide()
    
    def on_audio_effect_select(self, event):
        """处理音频效果分类选择事件"""
        selection = event.GetSelection()
        self.show_audio_effect_panel(selection)
    
    def show_audio_effect_panel(self, panel_index):
        """显示指定的音频效果配置面板"""
        # 隐藏所有面板
        for panel in self.audio_panels.values():
            panel.Hide()
        
        # 显示选中的面板
        if panel_index in self.audio_panels:
            panel = self.audio_panels[panel_index]
            panel.Show()
            
            # 刷新布局
            self.scroll_panel.FitInside()
            self.scroll_panel.Layout()
            self.content_sizer.Layout()
    
    def create_basic_audio_panel(self):
        """创建基础音频参数配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="基础音频参数")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 音频参数组
        audio_group = self.create_group_box(panel, "采样率设置")
        audio_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 采样率
        sample_rate_label = wx.StaticText(audio_group, label="采样率 (Hz)")
        sample_rate_label.SetFont(self.get_bold_font(sample_rate_label))
        self.sample_rate = wx.SpinCtrl(audio_group, min=8000, max=48000, initial=16000)
        
        # 添加预设按钮
        preset_sizer = wx.BoxSizer(wx.HORIZONTAL)
        preset_8k = wx.Button(audio_group, label="8kHz", size=(60, 25))
        preset_16k = wx.Button(audio_group, label="16kHz", size=(60, 25))
        preset_22k = wx.Button(audio_group, label="22kHz", size=(60, 25))
        preset_44k = wx.Button(audio_group, label="44kHz", size=(60, 25))
        
        # 绑定预设按钮事件
        preset_8k.Bind(wx.EVT_BUTTON, lambda e: self.sample_rate.SetValue(8000))
        preset_16k.Bind(wx.EVT_BUTTON, lambda e: self.sample_rate.SetValue(16000))
        preset_22k.Bind(wx.EVT_BUTTON, lambda e: self.sample_rate.SetValue(22050))
        preset_44k.Bind(wx.EVT_BUTTON, lambda e: self.sample_rate.SetValue(44100))
        
        preset_sizer.Add(preset_8k, 0, wx.ALL, 2)
        preset_sizer.Add(preset_16k, 0, wx.ALL, 2)
        preset_sizer.Add(preset_22k, 0, wx.ALL, 2)
        preset_sizer.Add(preset_44k, 0, wx.ALL, 2)
        
        audio_sizer.Add(sample_rate_label, 0, wx.ALL, 5)
        audio_sizer.Add(self.sample_rate, 0, wx.EXPAND | wx.ALL, 5)
        audio_sizer.Add(wx.StaticText(audio_group, label="快速设置:"), 0, wx.ALL, 5)
        audio_sizer.Add(preset_sizer, 0, wx.ALL, 5)
        
        audio_group.SetSizer(audio_sizer)
        
        # 音频质量组
        quality_group = self.create_group_box(panel, "音频质量设置")
        quality_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 位深度
        bit_depth_label = wx.StaticText(quality_group, label="位深度")
        bit_depth_label.SetFont(self.get_bold_font(bit_depth_label))
        self.bit_depth = wx.Choice(quality_group, choices=["16位", "24位", "32位"])
        self.bit_depth.SetSelection(0)
        
        # 声道数
        channels_label = wx.StaticText(quality_group, label="声道数")
        channels_label.SetFont(self.get_bold_font(channels_label))
        self.channels = wx.Choice(quality_group, choices=["单声道", "立体声"])
        self.channels.SetSelection(0)
        
        quality_sizer.Add(bit_depth_label, 0, wx.ALL, 5)
        quality_sizer.Add(self.bit_depth, 0, wx.EXPAND | wx.ALL, 5)
        quality_sizer.Add(channels_label, 0, wx.ALL, 5)
        quality_sizer.Add(self.channels, 0, wx.EXPAND | wx.ALL, 5)
        
        quality_group.SetSizer(quality_sizer)
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(audio_group, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(quality_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_noise_panel(self):
        """创建噪音增强配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="噪音增强设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 噪音增强配置组
        noise_group = self.create_group_box(panel, "噪音增强配置")
        noise_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用噪音增强
        self.enable_noise = wx.CheckBox(noise_group, label="启用噪音增强")
        self.enable_noise.SetValue(True)
        self.enable_noise.SetFont(self.get_bold_font(self.enable_noise))
        
        # 噪音目录
        noise_dir_label = wx.StaticText(noise_group, label="噪音数据目录")
        noise_dir_label.SetFont(self.get_bold_font(noise_dir_label))
        self.noise_dir = wx.DirPickerCtrl(noise_group, message="选择噪音数据目录", 
                                         path="d:\\work\\Repository\\VoiceCommand-KWS_utils\\data\\noise")
        
        # 信噪比范围
        snr_label = wx.StaticText(noise_group, label="信噪比范围 (dB)")
        snr_label.SetFont(self.get_bold_font(snr_label))
        
        snr_sizer = wx.BoxSizer(wx.HORIZONTAL)
        snr_min_label = wx.StaticText(noise_group, label="最小值:")
        self.snr_min = wx.SpinCtrl(noise_group, min=0, max=50, initial=5)
        snr_max_label = wx.StaticText(noise_group, label="最大值:")
        self.snr_max = wx.SpinCtrl(noise_group, min=0, max=50, initial=20)
        
        snr_sizer.Add(snr_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        snr_sizer.Add(self.snr_min, 0, wx.ALL, 5)
        snr_sizer.Add(snr_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        snr_sizer.Add(self.snr_max, 0, wx.ALL, 5)
        
        # 生成说明
        generation_info = wx.StaticText(noise_group, label="生成模式：为每种选中的噪音类型生成独立的音频文件")
        generation_info.SetForegroundColour(wx.Colour(25, 135, 84))  # 绿色信息文字
        generation_info_font = generation_info.GetFont()
        generation_info_font.SetPointSize(9)
        generation_info.SetFont(generation_info_font)
        
        # 噪音类型选择
        noise_type_label = wx.StaticText(noise_group, label="噪音类型选择")
        noise_type_label.SetFont(self.get_bold_font(noise_type_label))
        self.noise_types = wx.CheckListBox(noise_group, choices=[
            "白噪音", "粉红噪音", "环境噪音", "交通噪音", "人声噪音", "机械噪音"
        ])
        self.noise_types.Check(0, True)  # 默认选择白噪音
        self.noise_types.Check(2, True)  # 默认选择环境噪音
        
        # 文件命名说明
        naming_info = wx.StaticText(noise_group, label="文件命名：原文件名_noise_[噪音类型].wav")
        naming_info.SetForegroundColour(wx.Colour(108, 117, 125))  # 灰色说明文字
        naming_info_font = naming_info.GetFont()
        naming_info_font.SetPointSize(8)
        naming_info.SetFont(naming_info_font)
        
        # 噪音控件列表
        self.noise_controls = [noise_dir_label, self.noise_dir, snr_label, snr_min_label, 
                              self.snr_min, snr_max_label, self.snr_max, generation_info,
                              noise_type_label, self.noise_types, naming_info]
        
        # 绑定噪音启用事件
        self.enable_noise.Bind(wx.EVT_CHECKBOX, self.on_noise_enable_change)
        
        noise_sizer.Add(self.enable_noise, 0, wx.ALL, 5)
        noise_sizer.Add(noise_dir_label, 0, wx.ALL, 5)
        noise_sizer.Add(self.noise_dir, 0, wx.EXPAND | wx.ALL, 5)
        noise_sizer.Add(snr_label, 0, wx.ALL, 5)
        noise_sizer.Add(snr_sizer, 0, wx.EXPAND | wx.ALL, 5)
        noise_sizer.Add(generation_info, 0, wx.ALL, 5)
        noise_sizer.Add(noise_type_label, 0, wx.ALL, 5)
        noise_sizer.Add(self.noise_types, 0, wx.EXPAND | wx.ALL, 5)
        noise_sizer.Add(naming_info, 0, wx.ALL, 5)
        
        noise_group.SetSizer(noise_sizer)
        
        # 初始化控件状态
        self.update_noise_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(noise_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_rir_panel(self):
        """创建RIR增强配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="RIR 混响效果设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # RIR增强配置组
        rir_group = self.create_group_box(panel, "RIR 混响效果配置")
        rir_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用RIR增强
        self.enable_rir = wx.CheckBox(rir_group, label="启用RIR增强")
        self.enable_rir.SetValue(True)
        self.enable_rir.SetFont(self.get_bold_font(self.enable_rir))
        
        # RIR目录
        rir_dir_label = wx.StaticText(rir_group, label="RIR数据目录")
        rir_dir_label.SetFont(self.get_bold_font(rir_dir_label))
        self.rir_dir = wx.DirPickerCtrl(rir_group, message="选择RIR数据目录", 
                                       path="d:\\work\\Repository\\VoiceCommand-KWS_utils\\data\\rir")
        
        # 生成说明
        generation_info = wx.StaticText(rir_group, label="生成模式：为每种选中的房间类型和大小组合生成独立的混响音频文件")
        generation_info.SetForegroundColour(wx.Colour(25, 135, 84))  # 绿色信息文字
        generation_info_font = generation_info.GetFont()
        generation_info_font.SetPointSize(9)
        generation_info.SetFont(generation_info_font)
        
        # 房间大小选择
        room_size_label = wx.StaticText(rir_group, label="房间大小选择")
        room_size_label.SetFont(self.get_bold_font(room_size_label))
        self.room_sizes = wx.CheckListBox(rir_group, choices=[
            "小房间", "中等房间", "大房间"
        ])
        self.room_sizes.Check(0, True)  # 默认选择小房间
        self.room_sizes.Check(1, True)  # 默认选择中等房间
        
        # 房间类型选择
        room_type_label = wx.StaticText(rir_group, label="房间类型选择")
        room_type_label.SetFont(self.get_bold_font(room_type_label))
        self.room_types = wx.CheckListBox(rir_group, choices=[
            "办公室", "会议室", "教室", "音乐厅", "体育馆", "走廊", "浴室", "客厅"
        ])
        self.room_types.Check(0, True)  # 默认选择办公室
        self.room_types.Check(1, True)  # 默认选择会议室
        
        # 湿声比例
        wet_level_label = wx.StaticText(rir_group, label="湿声比例")
        wet_level_label.SetFont(self.get_bold_font(wet_level_label))
        self.wet_level = wx.Slider(rir_group, value=50, minValue=0, maxValue=100, 
                                  style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 混响时间范围
        rt60_label = wx.StaticText(rir_group, label="混响时间范围 (RT60, 秒)")
        rt60_label.SetFont(self.get_bold_font(rt60_label))
        
        rt60_sizer = wx.BoxSizer(wx.HORIZONTAL)
        rt60_min_label = wx.StaticText(rir_group, label="最小值:")
        self.rt60_min = wx.SpinCtrlDouble(rir_group, min=0.1, max=5.0, initial=0.3, inc=0.1)
        rt60_max_label = wx.StaticText(rir_group, label="最大值:")
        self.rt60_max = wx.SpinCtrlDouble(rir_group, min=0.1, max=5.0, initial=1.2, inc=0.1)
        
        rt60_sizer.Add(rt60_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        rt60_sizer.Add(self.rt60_min, 0, wx.ALL, 5)
        rt60_sizer.Add(rt60_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        rt60_sizer.Add(self.rt60_max, 0, wx.ALL, 5)
        
        # 文件命名说明
        naming_info = wx.StaticText(rir_group, label="文件命名：原文件名_rir_[房间类型]_[房间大小].wav")
        naming_info.SetForegroundColour(wx.Colour(108, 117, 125))  # 灰色说明文字
        naming_info_font = naming_info.GetFont()
        naming_info_font.SetPointSize(8)
        naming_info.SetFont(naming_info_font)
        
        # RIR控件列表
        self.rir_controls = [rir_dir_label, self.rir_dir, generation_info,
                            room_size_label, self.room_sizes, room_type_label, self.room_types,
                            wet_level_label, self.wet_level, rt60_label, rt60_min_label, 
                            self.rt60_min, rt60_max_label, self.rt60_max, naming_info]
        
        # 绑定RIR启用事件
        self.enable_rir.Bind(wx.EVT_CHECKBOX, self.on_rir_enable_change)
        
        rir_sizer.Add(self.enable_rir, 0, wx.ALL, 5)
        rir_sizer.Add(rir_dir_label, 0, wx.ALL, 5)
        rir_sizer.Add(self.rir_dir, 0, wx.EXPAND | wx.ALL, 5)
        rir_sizer.Add(generation_info, 0, wx.ALL, 5)
        rir_sizer.Add(room_size_label, 0, wx.ALL, 5)
        rir_sizer.Add(self.room_sizes, 0, wx.EXPAND | wx.ALL, 5)
        rir_sizer.Add(room_type_label, 0, wx.ALL, 5)
        rir_sizer.Add(self.room_types, 0, wx.EXPAND | wx.ALL, 5)
        rir_sizer.Add(wet_level_label, 0, wx.ALL, 5)
        rir_sizer.Add(self.wet_level, 0, wx.EXPAND | wx.ALL, 5)
        rir_sizer.Add(rt60_label, 0, wx.ALL, 5)
        rir_sizer.Add(rt60_sizer, 0, wx.EXPAND | wx.ALL, 5)
        rir_sizer.Add(naming_info, 0, wx.ALL, 5)
        
        rir_group.SetSizer(rir_sizer)
        
        # 初始化控件状态
        self.update_rir_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(rir_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_pitch_panel(self):
        """创建音调变化配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="音调变化设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 音调变化配置组
        pitch_group = self.create_group_box(panel, "音调变化配置")
        pitch_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用音调变化
        self.enable_pitch = wx.CheckBox(pitch_group, label="启用音调变化")
        self.enable_pitch.SetValue(False)
        self.enable_pitch.SetFont(self.get_bold_font(self.enable_pitch))
        
        # 音调变化范围
        pitch_range_label = wx.StaticText(pitch_group, label="音调变化范围 (半音)")
        pitch_range_label.SetFont(self.get_bold_font(pitch_range_label))
        
        pitch_range_sizer = wx.BoxSizer(wx.HORIZONTAL)
        pitch_min_label = wx.StaticText(pitch_group, label="最小值:")
        self.pitch_min = wx.SpinCtrlDouble(pitch_group, min=-12.0, max=12.0, initial=-2.0, inc=0.5)
        pitch_max_label = wx.StaticText(pitch_group, label="最大值:")
        self.pitch_max = wx.SpinCtrlDouble(pitch_group, min=-12.0, max=12.0, initial=2.0, inc=0.5)
        
        pitch_range_sizer.Add(pitch_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        pitch_range_sizer.Add(self.pitch_min, 0, wx.ALL, 5)
        pitch_range_sizer.Add(pitch_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        pitch_range_sizer.Add(self.pitch_max, 0, wx.ALL, 5)
        
        # 音调变化概率
        pitch_prob_label = wx.StaticText(pitch_group, label="音调变化概率")
        pitch_prob_label.SetFont(self.get_bold_font(pitch_prob_label))
        self.pitch_prob = wx.Slider(pitch_group, value=30, minValue=0, maxValue=100, 
                                   style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 音调变化方法
        pitch_method_label = wx.StaticText(pitch_group, label="音调变化方法")
        pitch_method_label.SetFont(self.get_bold_font(pitch_method_label))
        self.pitch_methods = wx.CheckListBox(pitch_group, choices=[
            "PSOLA算法", "相位声码器", "时域拉伸", "频域变换"
        ])
        self.pitch_methods.Check(0, True)  # 默认选择PSOLA算法
        
        # 保持时长选项
        self.preserve_duration = wx.CheckBox(pitch_group, label="保持音频时长不变")
        self.preserve_duration.SetValue(True)
        
        # 音调控件列表
        self.pitch_controls = [pitch_range_label, pitch_min_label, self.pitch_min, 
                              pitch_max_label, self.pitch_max, pitch_prob_label, 
                              self.pitch_prob, pitch_method_label, self.pitch_methods,
                              self.preserve_duration]
        
        # 绑定音调启用事件
        self.enable_pitch.Bind(wx.EVT_CHECKBOX, self.on_pitch_enable_change)
        
        pitch_sizer.Add(self.enable_pitch, 0, wx.ALL, 5)
        pitch_sizer.Add(pitch_range_label, 0, wx.ALL, 5)
        pitch_sizer.Add(pitch_range_sizer, 0, wx.EXPAND | wx.ALL, 5)
        pitch_sizer.Add(pitch_prob_label, 0, wx.ALL, 5)
        pitch_sizer.Add(self.pitch_prob, 0, wx.EXPAND | wx.ALL, 5)
        pitch_sizer.Add(pitch_method_label, 0, wx.ALL, 5)
        pitch_sizer.Add(self.pitch_methods, 0, wx.EXPAND | wx.ALL, 5)
        pitch_sizer.Add(self.preserve_duration, 0, wx.ALL, 5)
        
        pitch_group.SetSizer(pitch_sizer)
        
        # 初始化控件状态
        self.update_pitch_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(pitch_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_speed_panel(self):
        """创建语速变化配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="语速变化设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 语速变化配置组
        speed_group = self.create_group_box(panel, "语速变化配置")
        speed_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用语速变化
        self.enable_speed = wx.CheckBox(speed_group, label="启用语速变化")
        self.enable_speed.SetValue(False)
        self.enable_speed.SetFont(self.get_bold_font(self.enable_speed))
        
        # 语速变化范围
        speed_range_label = wx.StaticText(speed_group, label="语速变化范围 (倍数)")
        speed_range_label.SetFont(self.get_bold_font(speed_range_label))
        
        speed_range_sizer = wx.BoxSizer(wx.HORIZONTAL)
        speed_min_label = wx.StaticText(speed_group, label="最小值:")
        self.speed_min = wx.SpinCtrlDouble(speed_group, min=0.5, max=2.0, initial=0.8, inc=0.1)
        speed_max_label = wx.StaticText(speed_group, label="最大值:")
        self.speed_max = wx.SpinCtrlDouble(speed_group, min=0.5, max=2.0, initial=1.2, inc=0.1)
        
        speed_range_sizer.Add(speed_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        speed_range_sizer.Add(self.speed_min, 0, wx.ALL, 5)
        speed_range_sizer.Add(speed_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        speed_range_sizer.Add(self.speed_max, 0, wx.ALL, 5)
        
        # 语速变化概率
        speed_prob_label = wx.StaticText(speed_group, label="语速变化概率")
        speed_prob_label.SetFont(self.get_bold_font(speed_prob_label))
        self.speed_prob = wx.Slider(speed_group, value=25, minValue=0, maxValue=100, 
                                   style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 语速变化方法
        speed_method_label = wx.StaticText(speed_group, label="语速变化方法")
        speed_method_label.SetFont(self.get_bold_font(speed_method_label))
        self.speed_methods = wx.CheckListBox(speed_group, choices=[
            "时域拉伸压缩(TDHS)", "相位声码器", "WSOLA算法", "SOLA算法"
        ])
        self.speed_methods.Check(0, True)  # 默认选择时域拉伸压缩
        
        # 保持音调选项
        self.preserve_pitch = wx.CheckBox(speed_group, label="保持音调不变")
        self.preserve_pitch.SetValue(True)
        
        # 质量设置
        quality_label = wx.StaticText(speed_group, label="处理质量")
        quality_label.SetFont(self.get_bold_font(quality_label))
        self.speed_quality = wx.Choice(speed_group, choices=["快速", "标准", "高质量"])
        self.speed_quality.SetSelection(1)  # 默认标准质量
        
        # 语速控件列表
        self.speed_controls = [speed_range_label, speed_min_label, self.speed_min, 
                              speed_max_label, self.speed_max, speed_prob_label, 
                              self.speed_prob, speed_method_label, self.speed_methods,
                              self.preserve_pitch, quality_label, self.speed_quality]
        
        # 绑定语速启用事件
        self.enable_speed.Bind(wx.EVT_CHECKBOX, self.on_speed_enable_change)
        
        speed_sizer.Add(self.enable_speed, 0, wx.ALL, 5)
        speed_sizer.Add(speed_range_label, 0, wx.ALL, 5)
        speed_sizer.Add(speed_range_sizer, 0, wx.EXPAND | wx.ALL, 5)
        speed_sizer.Add(speed_prob_label, 0, wx.ALL, 5)
        speed_sizer.Add(self.speed_prob, 0, wx.EXPAND | wx.ALL, 5)
        speed_sizer.Add(speed_method_label, 0, wx.ALL, 5)
        speed_sizer.Add(self.speed_methods, 0, wx.EXPAND | wx.ALL, 5)
        speed_sizer.Add(self.preserve_pitch, 0, wx.ALL, 5)
        speed_sizer.Add(quality_label, 0, wx.ALL, 5)
        speed_sizer.Add(self.speed_quality, 0, wx.EXPAND | wx.ALL, 5)
        
        speed_group.SetSizer(speed_sizer)
        
        # 初始化控件状态
        self.update_speed_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(speed_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_reverb_panel(self):
        """创建混响效果配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="混响效果设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 混响效果配置组
        reverb_group = self.create_group_box(panel, "混响效果配置")
        reverb_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用混响效果
        self.enable_reverb = wx.CheckBox(reverb_group, label="启用混响效果")
        self.enable_reverb.SetValue(False)
        self.enable_reverb.SetFont(self.get_bold_font(self.enable_reverb))
        
        # 混响类型
        reverb_type_label = wx.StaticText(reverb_group, label="混响类型")
        reverb_type_label.SetFont(self.get_bold_font(reverb_type_label))
        self.reverb_types = wx.CheckListBox(reverb_group, choices=[
            "房间混响", "大厅混响", "教堂混响", "板式混响", "弹簧混响"
        ])
        self.reverb_types.Check(0, True)  # 默认选择房间混响
        
        # 湿声比例范围
        reverb_wet_label = wx.StaticText(reverb_group, label="湿声比例范围 (%)")
        reverb_wet_label.SetFont(self.get_bold_font(reverb_wet_label))
        
        reverb_wet_sizer = wx.BoxSizer(wx.HORIZONTAL)
        reverb_wet_min_label = wx.StaticText(reverb_group, label="最小值:")
        self.reverb_wet_min = wx.SpinCtrl(reverb_group, min=0, max=100, initial=10)
        reverb_wet_max_label = wx.StaticText(reverb_group, label="最大值:")
        self.reverb_wet_max = wx.SpinCtrl(reverb_group, min=0, max=100, initial=40)
        
        reverb_wet_sizer.Add(reverb_wet_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        reverb_wet_sizer.Add(self.reverb_wet_min, 0, wx.ALL, 5)
        reverb_wet_sizer.Add(reverb_wet_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        reverb_wet_sizer.Add(self.reverb_wet_max, 0, wx.ALL, 5)
        
        # 房间大小范围
        room_size_range_label = wx.StaticText(reverb_group, label="房间大小范围")
        room_size_range_label.SetFont(self.get_bold_font(room_size_range_label))
        
        room_size_range_sizer = wx.BoxSizer(wx.HORIZONTAL)
        room_size_min_label = wx.StaticText(reverb_group, label="最小值:")
        self.reverb_room_min = wx.SpinCtrlDouble(reverb_group, min=0.0, max=1.0, initial=0.2, inc=0.1)
        room_size_max_label = wx.StaticText(reverb_group, label="最大值:")
        self.reverb_room_max = wx.SpinCtrlDouble(reverb_group, min=0.0, max=1.0, initial=0.8, inc=0.1)
        
        room_size_range_sizer.Add(room_size_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        room_size_range_sizer.Add(self.reverb_room_min, 0, wx.ALL, 5)
        room_size_range_sizer.Add(room_size_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        room_size_range_sizer.Add(self.reverb_room_max, 0, wx.ALL, 5)
        
        # 混响概率
        reverb_prob_label = wx.StaticText(reverb_group, label="混响应用概率")
        reverb_prob_label.SetFont(self.get_bold_font(reverb_prob_label))
        self.reverb_prob = wx.Slider(reverb_group, value=20, minValue=0, maxValue=100, 
                                    style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 混响控件列表
        self.reverb_controls = [reverb_type_label, self.reverb_types, reverb_wet_label,
                               reverb_wet_min_label, self.reverb_wet_min, reverb_wet_max_label,
                               self.reverb_wet_max, room_size_range_label, room_size_min_label,
                               self.reverb_room_min, room_size_max_label, self.reverb_room_max,
                               reverb_prob_label, self.reverb_prob]
        
        # 绑定混响启用事件
        self.enable_reverb.Bind(wx.EVT_CHECKBOX, self.on_reverb_enable_change)
        
        reverb_sizer.Add(self.enable_reverb, 0, wx.ALL, 5)
        reverb_sizer.Add(reverb_type_label, 0, wx.ALL, 5)
        reverb_sizer.Add(self.reverb_types, 0, wx.EXPAND | wx.ALL, 5)
        reverb_sizer.Add(reverb_wet_label, 0, wx.ALL, 5)
        reverb_sizer.Add(reverb_wet_sizer, 0, wx.EXPAND | wx.ALL, 5)
        reverb_sizer.Add(room_size_range_label, 0, wx.ALL, 5)
        reverb_sizer.Add(room_size_range_sizer, 0, wx.EXPAND | wx.ALL, 5)
        reverb_sizer.Add(reverb_prob_label, 0, wx.ALL, 5)
        reverb_sizer.Add(self.reverb_prob, 0, wx.EXPAND | wx.ALL, 5)
        
        reverb_group.SetSizer(reverb_sizer)
        
        # 初始化控件状态
        self.update_reverb_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(reverb_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_echo_panel(self):
        """创建回声效果配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="回声效果设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 回声效果配置组
        echo_group = self.create_group_box(panel, "回声效果配置")
        echo_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用回声效果
        self.enable_echo = wx.CheckBox(echo_group, label="启用回声效果")
        self.enable_echo.SetValue(False)
        self.enable_echo.SetFont(self.get_bold_font(self.enable_echo))
        
        # 延迟时间范围
        echo_delay_label = wx.StaticText(echo_group, label="延迟时间范围 (毫秒)")
        echo_delay_label.SetFont(self.get_bold_font(echo_delay_label))
        
        echo_delay_sizer = wx.BoxSizer(wx.HORIZONTAL)
        echo_delay_min_label = wx.StaticText(echo_group, label="最小值:")
        self.echo_delay_min = wx.SpinCtrl(echo_group, min=50, max=2000, initial=100)
        echo_delay_max_label = wx.StaticText(echo_group, label="最大值:")
        self.echo_delay_max = wx.SpinCtrl(echo_group, min=50, max=2000, initial=500)
        
        echo_delay_sizer.Add(echo_delay_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        echo_delay_sizer.Add(self.echo_delay_min, 0, wx.ALL, 5)
        echo_delay_sizer.Add(echo_delay_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        echo_delay_sizer.Add(self.echo_delay_max, 0, wx.ALL, 5)
        
        # 衰减范围
        echo_decay_label = wx.StaticText(echo_group, label="衰减范围")
        echo_decay_label.SetFont(self.get_bold_font(echo_decay_label))
        
        echo_decay_sizer = wx.BoxSizer(wx.HORIZONTAL)
        echo_decay_min_label = wx.StaticText(echo_group, label="最小值:")
        self.echo_decay_min = wx.SpinCtrlDouble(echo_group, min=0.1, max=0.9, initial=0.3, inc=0.1)
        echo_decay_max_label = wx.StaticText(echo_group, label="最大值:")
        self.echo_decay_max = wx.SpinCtrlDouble(echo_group, min=0.1, max=0.9, initial=0.6, inc=0.1)
        
        echo_decay_sizer.Add(echo_decay_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        echo_decay_sizer.Add(self.echo_decay_min, 0, wx.ALL, 5)
        echo_decay_sizer.Add(echo_decay_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        echo_decay_sizer.Add(self.echo_decay_max, 0, wx.ALL, 5)
        
        # 回声概率
        echo_prob_label = wx.StaticText(echo_group, label="回声应用概率")
        echo_prob_label.SetFont(self.get_bold_font(echo_prob_label))
        self.echo_prob = wx.Slider(echo_group, value=15, minValue=0, maxValue=100, 
                                  style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 回声控件列表
        self.echo_controls = [echo_delay_label, echo_delay_min_label, self.echo_delay_min,
                             echo_delay_max_label, self.echo_delay_max, echo_decay_label,
                             echo_decay_min_label, self.echo_decay_min, echo_decay_max_label,
                             self.echo_decay_max, echo_prob_label, self.echo_prob]
        
        # 绑定回声启用事件
        self.enable_echo.Bind(wx.EVT_CHECKBOX, self.on_echo_enable_change)
        
        echo_sizer.Add(self.enable_echo, 0, wx.ALL, 5)
        echo_sizer.Add(echo_delay_label, 0, wx.ALL, 5)
        echo_sizer.Add(echo_delay_sizer, 0, wx.EXPAND | wx.ALL, 5)
        echo_sizer.Add(echo_decay_label, 0, wx.ALL, 5)
        echo_sizer.Add(echo_decay_sizer, 0, wx.EXPAND | wx.ALL, 5)
        echo_sizer.Add(echo_prob_label, 0, wx.ALL, 5)
        echo_sizer.Add(self.echo_prob, 0, wx.EXPAND | wx.ALL, 5)
        
        echo_group.SetSizer(echo_sizer)
        
        # 初始化控件状态
        self.update_echo_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(echo_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_compression_panel(self):
        """创建音频压缩配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="音频压缩设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 音频压缩配置组
        compression_group = self.create_group_box(panel, "音频压缩配置")
        compression_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用音频压缩
        self.enable_compression = wx.CheckBox(compression_group, label="启用音频压缩")
        self.enable_compression.SetValue(False)
        self.enable_compression.SetFont(self.get_bold_font(self.enable_compression))
        
        # 压缩比范围
        compression_ratio_label = wx.StaticText(compression_group, label="压缩比范围")
        compression_ratio_label.SetFont(self.get_bold_font(compression_ratio_label))
        
        compression_ratio_sizer = wx.BoxSizer(wx.HORIZONTAL)
        compression_ratio_min_label = wx.StaticText(compression_group, label="最小值:")
        self.compression_ratio_min = wx.SpinCtrlDouble(compression_group, min=1.0, max=20.0, initial=2.0, inc=0.5)
        compression_ratio_max_label = wx.StaticText(compression_group, label="最大值:")
        self.compression_ratio_max = wx.SpinCtrlDouble(compression_group, min=1.0, max=20.0, initial=8.0, inc=0.5)
        
        compression_ratio_sizer.Add(compression_ratio_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        compression_ratio_sizer.Add(self.compression_ratio_min, 0, wx.ALL, 5)
        compression_ratio_sizer.Add(compression_ratio_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        compression_ratio_sizer.Add(self.compression_ratio_max, 0, wx.ALL, 5)
        
        # 阈值范围
        compression_threshold_label = wx.StaticText(compression_group, label="阈值范围 (dB)")
        compression_threshold_label.SetFont(self.get_bold_font(compression_threshold_label))
        
        compression_threshold_sizer = wx.BoxSizer(wx.HORIZONTAL)
        compression_threshold_min_label = wx.StaticText(compression_group, label="最小值:")
        self.compression_threshold_min = wx.SpinCtrl(compression_group, min=-60, max=0, initial=-20)
        compression_threshold_max_label = wx.StaticText(compression_group, label="最大值:")
        self.compression_threshold_max = wx.SpinCtrl(compression_group, min=-60, max=0, initial=-10)
        
        compression_threshold_sizer.Add(compression_threshold_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        compression_threshold_sizer.Add(self.compression_threshold_min, 0, wx.ALL, 5)
        compression_threshold_sizer.Add(compression_threshold_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        compression_threshold_sizer.Add(self.compression_threshold_max, 0, wx.ALL, 5)
        
        # 压缩概率
        compression_prob_label = wx.StaticText(compression_group, label="压缩应用概率")
        compression_prob_label.SetFont(self.get_bold_font(compression_prob_label))
        self.compression_prob = wx.Slider(compression_group, value=25, minValue=0, maxValue=100, 
                                         style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 压缩控件列表
        self.compression_controls = [compression_ratio_label, compression_ratio_min_label,
                                   self.compression_ratio_min, compression_ratio_max_label,
                                   self.compression_ratio_max, compression_threshold_label,
                                   compression_threshold_min_label, self.compression_threshold_min,
                                   compression_threshold_max_label, self.compression_threshold_max,
                                   compression_prob_label, self.compression_prob]
        
        # 绑定压缩启用事件
        self.enable_compression.Bind(wx.EVT_CHECKBOX, self.on_compression_enable_change)
        
        compression_sizer.Add(self.enable_compression, 0, wx.ALL, 5)
        compression_sizer.Add(compression_ratio_label, 0, wx.ALL, 5)
        compression_sizer.Add(compression_ratio_sizer, 0, wx.EXPAND | wx.ALL, 5)
        compression_sizer.Add(compression_threshold_label, 0, wx.ALL, 5)
        compression_sizer.Add(compression_threshold_sizer, 0, wx.EXPAND | wx.ALL, 5)
        compression_sizer.Add(compression_prob_label, 0, wx.ALL, 5)
        compression_sizer.Add(self.compression_prob, 0, wx.EXPAND | wx.ALL, 5)
        
        compression_group.SetSizer(compression_sizer)
        
        # 初始化控件状态
        self.update_compression_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(compression_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_distortion_panel(self):
        """创建音频失真配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="音频失真设置")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 音频失真配置组
        distortion_group = self.create_group_box(panel, "音频失真配置")
        distortion_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 启用音频失真
        self.enable_distortion = wx.CheckBox(distortion_group, label="启用音频失真")
        self.enable_distortion.SetValue(False)
        self.enable_distortion.SetFont(self.get_bold_font(self.enable_distortion))
        
        # 失真类型
        distortion_type_label = wx.StaticText(distortion_group, label="失真类型")
        distortion_type_label.SetFont(self.get_bold_font(distortion_type_label))
        self.distortion_types = wx.CheckListBox(distortion_group, choices=[
            "过载失真", "削波失真", "饱和失真", "位深度降低", "采样率降低"
        ])
        self.distortion_types.Check(0, True)  # 默认选择过载失真
        
        # 失真强度范围
        distortion_amount_label = wx.StaticText(distortion_group, label="失真强度范围")
        distortion_amount_label.SetFont(self.get_bold_font(distortion_amount_label))
        
        distortion_amount_sizer = wx.BoxSizer(wx.HORIZONTAL)
        distortion_amount_min_label = wx.StaticText(distortion_group, label="最小值:")
        self.distortion_amount_min = wx.SpinCtrlDouble(distortion_group, min=0.1, max=1.0, initial=0.2, inc=0.1)
        distortion_amount_max_label = wx.StaticText(distortion_group, label="最大值:")
        self.distortion_amount_max = wx.SpinCtrlDouble(distortion_group, min=0.1, max=1.0, initial=0.6, inc=0.1)
        
        distortion_amount_sizer.Add(distortion_amount_min_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        distortion_amount_sizer.Add(self.distortion_amount_min, 0, wx.ALL, 5)
        distortion_amount_sizer.Add(distortion_amount_max_label, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        distortion_amount_sizer.Add(self.distortion_amount_max, 0, wx.ALL, 5)
        
        # 失真概率
        distortion_prob_label = wx.StaticText(distortion_group, label="失真应用概率")
        distortion_prob_label.SetFont(self.get_bold_font(distortion_prob_label))
        self.distortion_prob = wx.Slider(distortion_group, value=10, minValue=0, maxValue=100, 
                                        style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        
        # 失真控件列表
        self.distortion_controls = [distortion_type_label, self.distortion_types,
                                   distortion_amount_label, distortion_amount_min_label,
                                   self.distortion_amount_min, distortion_amount_max_label,
                                   self.distortion_amount_max, distortion_prob_label,
                                   self.distortion_prob]
        
        # 绑定失真启用事件
        self.enable_distortion.Bind(wx.EVT_CHECKBOX, self.on_distortion_enable_change)
        
        distortion_sizer.Add(self.enable_distortion, 0, wx.ALL, 5)
        distortion_sizer.Add(distortion_type_label, 0, wx.ALL, 5)
        distortion_sizer.Add(self.distortion_types, 0, wx.EXPAND | wx.ALL, 5)
        distortion_sizer.Add(distortion_amount_label, 0, wx.ALL, 5)
        distortion_sizer.Add(distortion_amount_sizer, 0, wx.EXPAND | wx.ALL, 5)
        distortion_sizer.Add(distortion_prob_label, 0, wx.ALL, 5)
        distortion_sizer.Add(self.distortion_prob, 0, wx.EXPAND | wx.ALL, 5)
        
        distortion_group.SetSizer(distortion_sizer)
        
        # 初始化控件状态
        self.update_distortion_controls()
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(distortion_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def create_combination_panel(self):
        """创建组合效果配置面板"""
        panel = wx.Panel(self.scroll_panel)
        panel.SetBackgroundColour(wx.Colour(245, 245, 245))  # 灰色背景表示禁用
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(panel, label="组合效果设置 (暂时不可用)")
        title_font = title.GetFont()
        title_font.SetPointSize(14)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(128, 128, 128))  # 灰色文字
        
        # 不可用说明
        notice = wx.StaticText(panel, label="当前版本暂时不支持组合效果生成。\n音频效果将单独应用，每种效果生成独立的音频文件。")
        notice.SetForegroundColour(wx.Colour(220, 53, 69))  # 红色警告文字
        notice_font = notice.GetFont()
        notice_font.SetPointSize(10)
        notice.SetFont(notice_font)
        
        # 组合效果配置组（禁用状态）
        combination_group = self.create_group_box(panel, "组合效果配置")
        combination_group.Enable(False)  # 禁用整个组
        combination_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 效果应用顺序
        order_label = wx.StaticText(combination_group, label="效果应用顺序")
        order_label.SetFont(self.get_bold_font(order_label))
        self.effect_order = wx.Choice(combination_group, choices=[
            "随机顺序", "固定顺序: 音调→语速→噪音→混响", "固定顺序: 噪音→混响→音调→语速"
        ])
        self.effect_order.SetSelection(0)  # 默认随机顺序
        self.effect_order.Enable(False)
        
        # 组合概率
        combination_prob_label = wx.StaticText(combination_group, label="组合效果概率")
        combination_prob_label.SetFont(self.get_bold_font(combination_prob_label))
        self.combination_prob = wx.Slider(combination_group, value=30, minValue=0, maxValue=100, 
                                         style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        self.combination_prob.Enable(False)
        
        # 最大同时效果数
        max_effects_label = wx.StaticText(combination_group, label="最大同时效果数")
        max_effects_label.SetFont(self.get_bold_font(max_effects_label))
        self.max_effects = wx.SpinCtrl(combination_group, min=1, max=8, initial=3)
        self.max_effects.Enable(False)
        
        # 效果强度调节
        intensity_label = wx.StaticText(combination_group, label="组合时效果强度调节")
        intensity_label.SetFont(self.get_bold_font(intensity_label))
        self.intensity_factor = wx.Slider(combination_group, value=80, minValue=50, maxValue=100, 
                                         style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        self.intensity_factor.Enable(False)
        intensity_help = wx.StaticText(combination_group, label="(组合多个效果时降低单个效果强度以避免过度处理)")
        intensity_help.SetForegroundColour(wx.Colour(108, 117, 125))
        
        combination_sizer.Add(order_label, 0, wx.ALL, 5)
        combination_sizer.Add(self.effect_order, 0, wx.EXPAND | wx.ALL, 5)
        combination_sizer.Add(combination_prob_label, 0, wx.ALL, 5)
        combination_sizer.Add(self.combination_prob, 0, wx.EXPAND | wx.ALL, 5)
        combination_sizer.Add(max_effects_label, 0, wx.ALL, 5)
        combination_sizer.Add(self.max_effects, 0, wx.ALL, 5)
        combination_sizer.Add(intensity_label, 0, wx.ALL, 5)
        combination_sizer.Add(self.intensity_factor, 0, wx.EXPAND | wx.ALL, 5)
        combination_sizer.Add(intensity_help, 0, wx.ALL, 5)
        
        combination_group.SetSizer(combination_sizer)
        
        # 添加到面板布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(notice, 0, wx.ALL, 10)
        sizer.Add(combination_group, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(sizer)
        panel.Hide()
        return panel
    
    def on_noise_enable_change(self, event):
        """处理噪音启用状态变化"""
        self.update_noise_controls()
    
    def on_rir_enable_change(self, event):
        """处理RIR启用状态变化"""
        self.update_rir_controls()
    
    def update_noise_controls(self):
        """更新噪音控件的启用/禁用状态"""
        enabled = self.enable_noise.GetValue()
        for control in self.noise_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_rir_controls(self):
        """更新RIR控件的启用/禁用状态"""
        enabled = self.enable_rir.GetValue()
        for control in self.rir_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def on_pitch_enable_change(self, event):
        """处理音调启用状态变化"""
        self.update_pitch_controls()
    
    def on_speed_enable_change(self, event):
        """处理语速启用状态变化"""
        self.update_speed_controls()
    
    def on_reverb_enable_change(self, event):
        """处理混响启用状态变化"""
        self.update_reverb_controls()
    
    def on_echo_enable_change(self, event):
        """处理回声启用状态变化"""
        self.update_echo_controls()
    
    def on_compression_enable_change(self, event):
        """处理压缩启用状态变化"""
        self.update_compression_controls()
    
    def on_distortion_enable_change(self, event):
        """处理失真启用状态变化"""
        self.update_distortion_controls()
    
    def update_pitch_controls(self):
        """更新音调控件的启用/禁用状态"""
        enabled = self.enable_pitch.GetValue()
        for control in self.pitch_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_speed_controls(self):
        """更新语速控件的启用/禁用状态"""
        enabled = self.enable_speed.GetValue()
        for control in self.speed_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_reverb_controls(self):
        """更新混响控件的启用/禁用状态"""
        enabled = self.enable_reverb.GetValue()
        for control in self.reverb_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_echo_controls(self):
        """更新回声控件的启用/禁用状态"""
        enabled = self.enable_echo.GetValue()
        for control in self.echo_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_compression_controls(self):
        """更新压缩控件的启用/禁用状态"""
        enabled = self.enable_compression.GetValue()
        for control in self.compression_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def update_distortion_controls(self):
        """更新失真控件的启用/禁用状态"""
        enabled = self.enable_distortion.GetValue()
        for control in self.distortion_controls:
            control.Enable(enabled)
            if hasattr(control, 'SetForegroundColour'):
                if enabled:
                    control.SetForegroundColour(wx.Colour(33, 37, 41))
                else:
                    control.SetForegroundColour(wx.Colour(173, 181, 189))
    
    def create_model_page(self, parent):
        """创建模型配置页面"""
        page = wx.Panel(self.notebook)
        page.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(page, label="模型配置")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # Piper模型组
        piper_group = self.create_group_box(page, "Piper模型设置")
        piper_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 模型路径
        model_path_label = wx.StaticText(piper_group, label="模型文件路径")
        model_path_label.SetFont(self.get_bold_font(model_path_label))
        self.model_path = wx.FilePickerCtrl(piper_group, message="选择Piper模型文件", 
                                           path=parent.model_path.GetPath())
        
        # 配置路径
        config_path_label = wx.StaticText(piper_group, label="配置文件路径")
        config_path_label.SetFont(self.get_bold_font(config_path_label))
        self.config_path = wx.FilePickerCtrl(piper_group, message="选择Piper配置文件", 
                                            path=parent.config_path.GetPath())
        
        # 添加说明文本
        info_text = wx.StaticText(piper_group, label="提示：模型文件通常以.onnx结尾，配置文件以.json结尾")
        info_text.SetForegroundColour(wx.Colour(108, 117, 125))
        info_font = info_text.GetFont()
        info_font.SetPointSize(9)
        info_text.SetFont(info_font)
        
        piper_sizer.Add(model_path_label, 0, wx.ALL, 5)
        piper_sizer.Add(self.model_path, 0, wx.EXPAND | wx.ALL, 5)
        piper_sizer.Add(config_path_label, 0, wx.ALL, 5)
        piper_sizer.Add(self.config_path, 0, wx.EXPAND | wx.ALL, 5)
        piper_sizer.Add(info_text, 0, wx.ALL, 5)
        
        piper_group.SetSizer(piper_sizer)
        
        # 添加到页面布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(piper_group, 1, wx.EXPAND | wx.ALL, 10)
        
        page.SetSizer(sizer)
        self.notebook.AddPage(page, "模型配置")
    
    def create_system_page(self, parent):
        """创建系统设置页面"""
        page = wx.Panel(self.notebook)
        page.SetBackgroundColour(wx.Colour(255, 255, 255))
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 页面标题
        title = wx.StaticText(page, label="系统设置")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 日志设置组
        log_group = self.create_group_box(page, "日志设置")
        log_sizer = wx.BoxSizer(wx.VERTICAL)
        
        log_level_label = wx.StaticText(log_group, label="日志级别")
        log_level_label.SetFont(self.get_bold_font(log_level_label))
        self.log_level = wx.Choice(log_group, choices=["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.SetSelection(parent.log_level.GetSelection())
        
        # 添加日志级别说明
        log_info = wx.StaticText(log_group, label="DEBUG: 详细调试信息\nINFO: 一般信息\nWARNING: 警告信息\nERROR: 仅错误信息")
        log_info.SetForegroundColour(wx.Colour(108, 117, 125))
        log_info_font = log_info.GetFont()
        log_info_font.SetPointSize(9)
        log_info.SetFont(log_info_font)
        
        log_sizer.Add(log_level_label, 0, wx.ALL, 5)
        log_sizer.Add(self.log_level, 0, wx.EXPAND | wx.ALL, 5)
        log_sizer.Add(log_info, 0, wx.ALL, 5)
        
        log_group.SetSizer(log_sizer)
        
        # 添加到页面布局
        sizer.Add(title, 0, wx.ALL, 10)
        sizer.Add(log_group, 0, wx.EXPAND | wx.ALL, 10)
        
        page.SetSizer(sizer)
        self.notebook.AddPage(page, "系统设置")
    
    def create_group_box(self, parent, title):
        """创建分组框"""
        group = wx.StaticBoxSizer(wx.VERTICAL, parent, title)
        group_panel = wx.Panel(parent)
        group_panel.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        # 设置分组框样式
        static_box = group.GetStaticBox()
        font = static_box.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        static_box.SetFont(font)
        static_box.SetForegroundColour(wx.Colour(52, 58, 64))
        
        return group_panel
    
    def get_bold_font(self, control):
        """获取粗体字体"""
        font = control.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        return font
    
    def on_reset(self, event):
        """重置为默认值"""
        dlg = wx.MessageDialog(self, "确定要重置所有设置为默认值吗？", "确认重置", 
                              wx.YES_NO | wx.ICON_QUESTION)
        if dlg.ShowModal() == wx.ID_YES:
            # 重置基础配置
            self.wake_words.SetValue("hey computer")
            self.negative_words.SetValue("hello world\ncomputer vision")
            self.output_dir.SetPath("output")
            
            # 重置TTS引擎配置
            self.engine.SetSelection(2)  # piper
            self.multi_speaker_mode.SetValue(False)  # 默认单说话人模式
            self.single_speaker_mode.SetValue(True)
            self.speaker.SetValue(25)
            self.speakers.SetValue("0,25,50")
            self.update_speaker_controls()
            
            # 重置音频设置
            self.sample_rate.SetValue(22050)
            
            # 重置噪音设置
            self.enable_noise.SetValue(True)
            self.noise_dir.SetPath("d:\\work\\Repository\\VoiceCommand-KWS_utils\\data\\noise")
            self.snr_min.SetValue(5)
            self.snr_max.SetValue(20)
            self.noise_prob.SetValue(40)
            self.update_noise_controls()
            
            # 重置RIR设置
            self.enable_rir.SetValue(True)
            self.rir_dir.SetPath("d:\\work\\Repository\\VoiceCommand-KWS_utils\\data\\rir")
            self.rir_prob.SetValue(30)
            self.room_size.SetSelection(0)  # 全部
            self.wet_level.SetValue(50)
            self.update_rir_controls()
            
            # 重置组合效果设置
            self.effect_order.SetSelection(0)  # RIR → 噪音
            self.combo_prob.SetValue(20)
            
            # 重置模型配置
            self.model_path.SetPath("")
            self.config_path.SetPath("")
            
            # 重置系统设置
            self.log_level.SetSelection(1)  # INFO
        dlg.Destroy()
    
    def get_multi_speaker_value(self):
        """获取多说话人模式的值，兼容新的单选按钮设计"""
        return self.multi_speaker_mode.GetValue()

class KWSDataGenFrame(wx.Frame):
    def __init__(self, parent=None, title="KWS 数据生成 (wxPython)"):
        super().__init__(parent, title=title, size=(900, 700))
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        
        # 顶部参数区域（放入可隐藏的子面板）
        self.settings_box_panel = wx.Panel(panel)
        grid = wx.FlexGridSizer(cols=2, hgap=8, vgap=8)
        grid.AddGrowableCol(1)
        
        # 唤醒词
        self.wake_words = wx.TextCtrl(self.settings_box_panel, value="hello computer\nhey assistant", style=wx.TE_MULTILINE)
        self.wake_words.SetMinSize(wx.Size(-1, 120))
        self.wake_words.SetHint("每行一个词/短语，或用逗号分隔")
        grid.Add(wx.StaticText(self.settings_box_panel, label="唤醒词（每行一个，或用逗号分隔）"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.wake_words, 1, wx.EXPAND)
        
        # 负样本
        self.negative_words = wx.TextCtrl(self.settings_box_panel, value="", style=wx.TE_MULTILINE)
        self.negative_words.SetMinSize(wx.Size(-1, 120))
        self.negative_words.SetHint("每行一个词/短语，或用逗号分隔")
        grid.Add(wx.StaticText(self.settings_box_panel, label="负样本（每行一个，或用逗号分隔）"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.negative_words, 1, wx.EXPAND)
        
        # 引擎
        self.engine = wx.Choice(self.settings_box_panel, choices=["system", "coqui", "piper"])
        self.engine.SetSelection(2)  # 默认 piper
        grid.Add(wx.StaticText(self.settings_box_panel, label="TTS 引擎"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.engine, 0, wx.EXPAND)
        
        # 输出目录
        self.output_dir = wx.DirPickerCtrl(self.settings_box_panel, message="选择输出目录", path=os.path.join(PROJECT_ROOT, "temp_gen"))
        grid.Add(wx.StaticText(self.settings_box_panel, label="输出目录"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.output_dir, 1, wx.EXPAND)
        
        # 多说话人
        self.multi_speaker = wx.CheckBox(self.settings_box_panel, label="")
        self.multi_speaker.SetValue(False)  # 默认使用单说话人模式
        grid.Add(wx.StaticText(self.settings_box_panel, label="多说话人模式"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.multi_speaker, 0, wx.ALIGN_CENTER_VERTICAL)
        
        # 说话人(单)
        self.speaker = wx.SpinCtrl(self.settings_box_panel, min=0, max=400, initial=25)
        grid.Add(wx.StaticText(self.settings_box_panel, label="说话人ID(单)"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.speaker, 0, wx.EXPAND)
        
        # 说话人列表
        self.speakers = wx.TextCtrl(self.settings_box_panel, value="0,25,50")
        grid.Add(wx.StaticText(self.settings_box_panel, label="说话人列表"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.speakers, 1, wx.EXPAND)
        
        # 采样率
        self.sample_rate = wx.SpinCtrl(self.settings_box_panel, min=8000, max=48000, initial=22050)
        grid.Add(wx.StaticText(self.settings_box_panel, label="采样率"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.sample_rate, 0, wx.EXPAND)
        
        # 日志级别
        self.log_level = wx.Choice(self.settings_box_panel, choices=["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.SetSelection(0)
        grid.Add(wx.StaticText(self.settings_box_panel, label="日志级别"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.log_level, 0, wx.EXPAND)
        
        # Piper 模型路径
        self.model_path = wx.FilePickerCtrl(self.settings_box_panel, message="选择Piper模型文件", path=os.path.join(PROJECT_ROOT, "model", "piper-standard", "en_GB-vctk-medium.onnx"))
        grid.Add(wx.StaticText(self.settings_box_panel, label="Piper 模型路径"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.model_path, 1, wx.EXPAND)
        
        # Piper 配置路径
        self.config_path = wx.FilePickerCtrl(self.settings_box_panel, message="选择Piper配置文件", path=os.path.join(PROJECT_ROOT, "model", "piper-standard", "en_GB-vctk-medium.onnx.json"))
        grid.Add(wx.StaticText(self.settings_box_panel, label="Piper 配置路径"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.config_path, 1, wx.EXPAND)
        
        # 将设置区域包装到子面板，默认隐藏，通过菜单打开设置
        self.settings_box_panel.SetSizer(grid)
        vbox.Add(self.settings_box_panel, 0, wx.EXPAND | wx.ALL, 12)
        self.settings_box_panel.Hide()
        
        # 操作按钮（改为工具栏，不再在主界面显示按钮）
        self.run_btn = wx.Button(panel, label="开始生成")
        self.stop_btn = wx.Button(panel, label="停止")
        # 不添加到 vbox，以便由 AUI 工具栏替代
        
        # 日志输出（由 AUI 管理，不直接添加到主面板）
        # self.log_text = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        # vbox.Add(self.log_text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        
        # 创建现代化的中心内容区域
        self.create_main_content_area(panel, vbox)
        spacer = wx.Panel(panel)
        vbox.Add(spacer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 0)
        
        # 菜单栏与状态栏（带图标的菜单项）
        # 菜单栏与状态栏（现代化设计）
        menubar = wx.MenuBar()
        
        # 文件菜单
        file_menu = wx.Menu()
        
        # 新建项目菜单项
        m_new_item = wx.MenuItem(file_menu, wx.NewIdRef(), "新建项目\tCtrl+N", "创建新的语音数据项目")
        m_new_item.SetBitmap(get_art_bitmap(['ART_NEW', 'ART_PLUS'], wx.ART_MENU, wx.Size(16, 16)))
        file_menu.Append(m_new_item)
        
        # 打开项目菜单项
        m_open_item = wx.MenuItem(file_menu, wx.NewIdRef(), "打开项目\tCtrl+O", "打开现有的语音数据项目")
        m_open_item.SetBitmap(get_art_bitmap(['ART_FILE_OPEN', 'ART_FOLDER_OPEN'], wx.ART_MENU, wx.Size(16, 16)))
        file_menu.Append(m_open_item)
        
        file_menu.AppendSeparator()
        
        # 设置菜单项
        m_settings_item = wx.MenuItem(file_menu, wx.ID_PREFERENCES, "设置\tCtrl+,", "配置应用程序设置")
        m_settings_item.SetBitmap(get_art_bitmap(['ART_PREFERENCES', 'ART_EXECUTABLE_FILE'], wx.ART_MENU, wx.Size(16, 16)))
        file_menu.Append(m_settings_item)
        
        file_menu.AppendSeparator()
        
        # 退出菜单项
        m_exit_item = wx.MenuItem(file_menu, wx.ID_EXIT, "退出\tAlt+F4", "退出应用程序")
        m_exit_item.SetBitmap(get_art_bitmap(['ART_QUIT', 'ART_CLOSE'], wx.ART_MENU, wx.Size(16, 16)))
        file_menu.Append(m_exit_item)
        
        # 工具菜单
        tools_menu = wx.Menu()
        
        # 数据生成菜单项
        m_generate_item = wx.MenuItem(tools_menu, wx.NewIdRef(), "开始生成\tF5", "开始生成语音数据")
        m_generate_item.SetBitmap(get_art_bitmap(['ART_GO_FORWARD', 'ART_EXECUTABLE_FILE'], wx.ART_MENU, wx.Size(16, 16)))
        tools_menu.Append(m_generate_item)
        
        # 停止生成菜单项
        m_stop_item = wx.MenuItem(tools_menu, wx.NewIdRef(), "停止生成\tEsc", "停止当前的数据生成")
        m_stop_item.SetBitmap(get_art_bitmap(['ART_STOP', 'ART_CANCEL'], wx.ART_MENU, wx.Size(16, 16)))
        tools_menu.Append(m_stop_item)
        
        tools_menu.AppendSeparator()
        
        # 清理日志菜单项
        m_clear_log_item = wx.MenuItem(tools_menu, wx.NewIdRef(), "清理日志\tCtrl+L", "清空日志输出")
        m_clear_log_item.SetBitmap(get_art_bitmap(['ART_DELETE', 'ART_MISSING_IMAGE'], wx.ART_MENU, wx.Size(16, 16)))
        tools_menu.Append(m_clear_log_item)
        
        # 帮助菜单
        help_menu = wx.Menu()
        
        # 用户手册菜单项
        m_manual_item = wx.MenuItem(help_menu, wx.NewIdRef(), "用户手册\tF1", "查看用户使用手册")
        m_manual_item.SetBitmap(get_art_bitmap(['ART_HELP_BOOK', 'ART_HELP'], wx.ART_MENU, wx.Size(16, 16)))
        help_menu.Append(m_manual_item)
        
        help_menu.AppendSeparator()
        
        # 关于菜单项
        m_about_item = wx.MenuItem(help_menu, wx.ID_ABOUT, "关于", "关于本应用程序")
        m_about_item.SetBitmap(get_art_bitmap(['ART_INFORMATION', 'ART_TIP'], wx.ART_MENU, wx.Size(16, 16)))
        help_menu.Append(m_about_item)
        
        # 添加菜单到菜单栏
        menubar.Append(file_menu, "文件(&F)")
        menubar.Append(tools_menu, "工具(&T)")
        menubar.Append(help_menu, "帮助(&H)")
        
        self.SetMenuBar(menubar)
        
        # 创建现代化状态栏
        self.CreateStatusBar(2)  # 创建两个状态栏字段
        self.SetStatusText("就绪", 0)
        self.SetStatusText("KWS数据生成工具 v1.0", 1)
        
        # 设置状态栏字段宽度
        self.GetStatusBar().SetStatusWidths([-1, 200])  # 第一个字段自适应，第二个字段固定200像素
        
        # AUI Manager：现代化停靠布局、工具栏与日志面板
        self._aui = aui.AuiManager(self)
        
        # 创建现代化工具栏
        self.create_modern_toolbar(get_art_bitmap)
        
        # 底部日志面板
        log_panel = wx.Panel(self)
        log_panel.SetBackgroundColour(wx.Colour(248, 249, 250))  # 现代化背景色
        log_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 日志面板标题栏
        log_header = wx.Panel(log_panel)
        log_header.SetBackgroundColour(wx.Colour(233, 236, 239))
        log_header_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        log_title = wx.StaticText(log_header, label="📋 日志输出")
        log_title_font = log_title.GetFont()
        log_title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        log_title.SetFont(log_title_font)
        log_title.SetForegroundColour(wx.Colour(73, 80, 87))
        
        # 日志操作按钮
        clear_log_btn = wx.Button(log_header, label="清空", size=(60, 24))
        clear_log_btn.SetBackgroundColour(wx.Colour(220, 53, 69))
        clear_log_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        clear_log_btn.Bind(wx.EVT_BUTTON, self.on_clear_log)
        
        log_header_sizer.Add(log_title, 1, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        log_header_sizer.Add(clear_log_btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        log_header.SetSizer(log_header_sizer)
        
        # 日志文本控件
        self.log_text = wx.TextCtrl(log_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.log_text.SetBackgroundColour(wx.Colour(255, 255, 255))
        self.log_text.SetFont(wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        
        log_sizer.Add(log_header, 0, wx.EXPAND)
        log_sizer.Add(self.log_text, 1, wx.EXPAND | wx.ALL, 6)
        log_panel.SetSizer(log_sizer)
        
        self._aui.AddPane(log_panel, aui.AuiPaneInfo().Name("log").Caption("日志输出").Bottom().Resizable(True).BestSize(wx.Size(-1, 250)).CloseButton(True))
        
        # 中心内容面板（保留设置子面板，后续可扩展更多内容）
        self._aui.AddPane(panel, aui.AuiPaneInfo().CenterPane().PaneBorder(False))
        self._aui.Update()
        
        # 事件绑定（菜单与工具栏）
        self.Bind(wx.EVT_MENU, self.on_open_settings, m_settings_item)
        self.Bind(wx.EVT_MENU, self.on_exit, m_exit_item)
        self.Bind(wx.EVT_MENU, self.on_about, m_about_item)
        self.Bind(wx.EVT_MENU, self.on_run, m_generate_item)
        self.Bind(wx.EVT_MENU, self.on_stop, m_stop_item)
        self.Bind(wx.EVT_MENU, self.on_clear_log, m_clear_log_item)
        
        # 状态
        self._worker = None
        self._stop_flag = threading.Event()
        
        panel.SetSizer(vbox)

    def create_modern_toolbar(self, get_art_bitmap):
        """创建现代化工具栏"""
        # 创建工具栏
        toolbar = aui.AuiToolBar(self, style=aui.AUI_TB_DEFAULT_STYLE | aui.AUI_TB_HORIZONTAL)
        toolbar.SetToolBitmapSize(wx.Size(24, 24))
        toolbar.SetBackgroundColour(wx.Colour(248, 249, 250))
        
        # 开始生成按钮
        start_bmp = get_art_bitmap(['ART_GO_FORWARD', 'ART_TICK_MARK'], wx.ART_TOOLBAR, wx.Size(24, 24))
        self.start_tool_id = wx.NewIdRef()
        toolbar.AddTool(self.start_tool_id, "开始生成", start_bmp, "开始生成语音数据")
        
        # 停止按钮
        stop_bmp = get_art_bitmap(['ART_STOP', 'ART_CROSS_MARK'], wx.ART_TOOLBAR, wx.Size(24, 24))
        self.stop_tool_id = wx.NewIdRef()
        toolbar.AddTool(self.stop_tool_id, "停止", stop_bmp, "停止当前生成")
        
        toolbar.AddSeparator()
        
        # 设置按钮
        settings_bmp = get_art_bitmap(['ART_PREFERENCES', 'ART_EXECUTABLE_FILE'], wx.ART_TOOLBAR, wx.Size(24, 24))
        self.settings_tool_id = wx.NewIdRef()
        toolbar.AddTool(self.settings_tool_id, "设置", settings_bmp, "打开设置对话框")
        
        # 清空日志按钮
        clear_bmp = get_art_bitmap(['ART_DELETE', 'ART_MISSING_IMAGE'], wx.ART_TOOLBAR, wx.Size(24, 24))
        self.clear_tool_id = wx.NewIdRef()
        toolbar.AddTool(self.clear_tool_id, "清空日志", clear_bmp, "清空日志输出")
        
        toolbar.AddSeparator()
        
        # 退出按钮
        exit_bmp = get_art_bitmap(['ART_QUIT', 'ART_CLOSE'], wx.ART_TOOLBAR, wx.Size(24, 24))
        self.exit_tool_id = wx.NewIdRef()
        toolbar.AddTool(self.exit_tool_id, "退出", exit_bmp, "退出应用程序")
        
        toolbar.Realize()
        
        # 绑定工具栏事件
        self.Bind(wx.EVT_TOOL, self.on_run, id=self.start_tool_id)
        self.Bind(wx.EVT_TOOL, self.on_stop, id=self.stop_tool_id)
        self.Bind(wx.EVT_TOOL, self.on_open_settings, id=self.settings_tool_id)
        self.Bind(wx.EVT_TOOL, self.on_clear_log, id=self.clear_tool_id)
        self.Bind(wx.EVT_TOOL, self.on_exit, id=self.exit_tool_id)
        
        # 添加到AUI管理器
        self._aui.AddPane(toolbar, aui.AuiPaneInfo().Name("toolbar").Caption("工具栏").ToolbarPane().Top().Gripper(False))

    def on_clear_log(self, event):
        """清空日志"""
        if hasattr(self, 'log_text'):
            self.log_text.Clear()
            self.SetStatusText("日志已清空")

    def on_open_settings(self, event):
        dlg = SettingsDialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            # 同步设置回主界面控件
            self.wake_words.SetValue(dlg.wake_words.GetValue())
            self.negative_words.SetValue(dlg.negative_words.GetValue())
            self.engine.SetSelection(dlg.engine.GetSelection())
            self.output_dir.SetPath(dlg.output_dir.GetPath())
            self.multi_speaker.SetValue(dlg.get_multi_speaker_value())
            self.speaker.SetValue(dlg.speaker.GetValue())
            self.speakers.SetValue(dlg.speakers.GetValue())
            self.sample_rate.SetValue(dlg.sample_rate.GetValue())
            self.log_level.SetSelection(dlg.log_level.GetSelection())
            self.model_path.SetPath(dlg.model_path.GetPath())
            self.config_path.SetPath(dlg.config_path.GetPath())
            
            # 更新配置概览显示
            self.update_config_overview()
            
            self.SetStatusText("设置已更新")
        dlg.Destroy()

    def on_about(self, event):
        info = (
            "KWS 数据生成工具 (wxPython)\n\n"
            "提供桌面版 GUI，整合 CLI 生成逻辑，支持 Piper/Coqui/System 引擎。\n"
            "支持多说话人、时间戳子目录输出、日志输出到界面。"
        )
        wx.MessageBox(info, "关于", wx.OK | wx.ICON_INFORMATION)

    def on_exit(self, event):
        try:
            if hasattr(self, "_aui"):
                self._aui.UnInit()
        except Exception:
            pass
        self.Close(True)

    def build_args(self):
        """从 UI 读取，构造 argparse.Namespace 与 CLI 保持一致"""
        args = argparse.Namespace()
        
        # 基本
        args.verbose = True
        args.log_level = self.log_level.GetString(self.log_level.GetSelection())
        
        # 文本
        args.wake_words = self.wake_words.GetValue()
        args.wake_words_file = None
        args.negative_words = self.negative_words.GetValue()
        args.negative_file = None
        
        # TTS
        args.engine = self.engine.GetString(self.engine.GetSelection())
        args.model_path = self.model_path.GetPath() if args.engine == "piper" else None
        args.config_path = self.config_path.GetPath() if args.engine == "piper" else None
        
        # 修复说话人ID配置问题
        if self.multi_speaker.GetValue():
            # 多说话人模式：设置speakers列表，speaker设为None让CLI从speakers中选择
            args.multi_speaker = True
            args.speakers = self.speakers.GetValue()
            args.speaker = None
        else:
            # 单说话人模式：设置具体的speaker ID
            args.multi_speaker = False
            args.speaker = int(self.speaker.GetValue())
            args.speakers = None
            
        args.language = "zh"
        args.sample_rate = int(self.sample_rate.GetValue())
        
        # 生成配置
        args.output_dir = self.output_dir.GetPath()
        args.variations = 3
        args.max_negative = 0
        args.batch_size = 10
        
        # 增强
        args.augment = False
        args.noise_dir = None
        args.rir_dir = None
        args.noise_levels = "0.1,0.2,0.3"
        
        # 输出格式
        args.format = "wav"
        args.create_dataset = False
        args.split_ratio = "0.7,0.2,0.1"
        
        return args
    
    def on_run(self, event):
        if self._worker and self._worker.is_alive():
            wx.MessageBox("已有任务在运行", "提示", wx.OK | wx.ICON_INFORMATION)
            return
        
        # 设置 GUI 日志器，将 stdout 重定向到文本框
        handler = LogTextCtrlHandler(self.log_text)
        sys.stdout = handler
        sys.stderr = handler
        
        # 创建 logger 并附加到 GUI 文本框
        logger = setup_logger("kws-datagen", level=self.log_level.GetString(self.log_level.GetSelection()))
        gui_stream_handler = logging.StreamHandler(handler)
        gui_stream_handler.setLevel(self.log_level.GetString(self.log_level.GetSelection()))
        gui_stream_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        # 将 GUI handler 附加到底层 logging.Logger
        logger.get_logger().addHandler(gui_stream_handler)
        
        args = self.build_args()
        # 为输出增加时间戳子目录，避免不同轮次输出到同一目录
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        args.output_dir = os.path.join(args.output_dir, timestamp)
        self.SetStatusText("生成中...")
        
        # 启动后台线程执行生成
        self._stop_flag.clear()
        self._worker = threading.Thread(target=self._run_task, args=(args, logger), daemon=True)
        self._worker.start()
    
    def _run_task(self, args, logger):
        try:
            os.makedirs(args.output_dir, exist_ok=True)
            print(f"开始生成数据，输出目录: {args.output_dir}\n")
            
            if args.multi_speaker:
                # 支持按回车或逗号分隔的输入
                wake_items = []
                for line in (args.wake_words or '').splitlines():
                    for seg in line.split(','):
                        s = seg.strip()
                        if s:
                            wake_items.append(s)
                negative_items = []
                for line in (args.negative_words or '').splitlines():
                    for seg in line.split(','):
                        s = seg.strip()
                        if s:
                            negative_items.append(s)
                results = generate_multi_speaker_data(
                    args,
                    logger,
                    wake_items,
                    negative_items,
                )
            else:
                wake_items = []
                for line in (args.wake_words or '').splitlines():
                    for seg in line.split(','):
                        s = seg.strip()
                        if s:
                            wake_items.append(s)
                negative_items = []
                for line in (args.negative_words or '').splitlines():
                    for seg in line.split(','):
                        s = seg.strip()
                        if s:
                            negative_items.append(s)
                results = generate_single_speaker_data(
                    args,
                    logger,
                    wake_items,
                    negative_items,
                )
            
            # 保存生成结果
            results_file = os.path.join(args.output_dir, "generation_results.json")
            with open(results_file, 'w', encoding='utf-8') as f:
                import json
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"数据生成完成！结果文件: {results_file}\n")
            wx.CallAfter(wx.MessageBox, f"数据生成完成！\n输出目录:\n{args.output_dir}\n结果文件:\n{results_file}", "生成完成", wx.OK | wx.ICON_INFORMATION)
            wx.CallAfter(self.SetStatusText, "生成完成")
        except Exception as e:
            print(f"任务失败: {e}\n")
            wx.CallAfter(self.SetStatusText, "任务失败")
    
    def on_stop(self, event):
        # 简化：当前生成流程为短任务，提供标志位以便后续扩展
        self._stop_flag.set()
        print("停止信号已发送（如有长任务将尝试在安全点结束）\n")

    def create_main_content_area(self, parent, vbox):
        """创建现代化的主内容区域"""
        # 主内容面板
        main_content = wx.Panel(parent)
        main_content.SetBackgroundColour(wx.Colour(248, 249, 250))  # 浅灰背景
        content_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 欢迎标题区域
        welcome_panel = wx.Panel(main_content)
        welcome_panel.SetBackgroundColour(wx.Colour(255, 255, 255))  # 白色背景
        welcome_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 主标题
        title = wx.StaticText(welcome_panel, label="KWS 数据生成工具")
        title_font = title.GetFont()
        title_font.SetPointSize(18)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        title.SetForegroundColour(wx.Colour(33, 37, 41))
        
        # 副标题
        subtitle = wx.StaticText(welcome_panel, label="使用 TTS 引擎生成高质量的关键词唤醒数据集")
        subtitle_font = subtitle.GetFont()
        subtitle_font.SetPointSize(11)
        subtitle.SetFont(subtitle_font)
        subtitle.SetForegroundColour(wx.Colour(108, 117, 125))
        
        welcome_sizer.Add(title, 0, wx.ALIGN_CENTER | wx.TOP, 20)
        welcome_sizer.Add(subtitle, 0, wx.ALIGN_CENTER | wx.TOP, 8)
        welcome_sizer.Add((0, 20))  # 底部间距
        welcome_panel.SetSizer(welcome_sizer)
        
        # 快速操作卡片区域
        cards_panel = wx.Panel(main_content)
        cards_panel.SetBackgroundColour(wx.Colour(248, 249, 250))
        cards_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 创建快速操作卡片
        self.create_action_card(cards_panel, cards_sizer, "🎯", "快速开始", 
                               "使用默认设置快速生成数据", self.on_quick_start)
        self.create_action_card(cards_panel, cards_sizer, "⚙️", "自定义设置", 
                               "配置详细参数和选项", self.on_open_settings)
        self.create_action_card(cards_panel, cards_sizer, "📊", "查看历史", 
                               "浏览之前的生成记录", self.on_view_history)
        
        cards_panel.SetSizer(cards_sizer)
        
        # 状态概览区域
        status_panel = wx.Panel(main_content)
        status_panel.SetBackgroundColour(wx.Colour(255, 255, 255))
        status_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 状态标题
        status_title = wx.StaticText(status_panel, label="当前配置概览")
        status_title_font = status_title.GetFont()
        status_title_font.SetPointSize(12)
        status_title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        status_title.SetFont(status_title_font)
        status_title.SetForegroundColour(wx.Colour(33, 37, 41))
        
        status_sizer.Add(status_title, 0, wx.ALL, 15)
        
        # 使用动态配置概览
        self.create_dynamic_config_overview(status_panel, status_sizer)
        
        status_panel.SetSizer(status_sizer)
        
        # 组装主内容区域
        content_sizer.Add(welcome_panel, 0, wx.EXPAND | wx.ALL, 10)
        content_sizer.Add(cards_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        content_sizer.Add(status_panel, 0, wx.EXPAND | wx.ALL, 10)
        content_sizer.AddStretchSpacer(1)  # 填充剩余空间
        
        main_content.SetSizer(content_sizer)
        vbox.Add(main_content, 1, wx.EXPAND)
    
    def create_action_card(self, parent, sizer, icon, title, description, callback):
        """创建操作卡片"""
        card = wx.Panel(parent)
        card.SetBackgroundColour(wx.Colour(255, 255, 255))
        card.SetCursor(wx.Cursor(wx.CURSOR_HAND))
        
        card_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 图标
        icon_label = wx.StaticText(card, label=icon)
        icon_font = icon_label.GetFont()
        icon_font.SetPointSize(24)
        icon_label.SetFont(icon_font)
        
        # 标题
        title_label = wx.StaticText(card, label=title)
        title_font = title_label.GetFont()
        title_font.SetPointSize(11)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_label.SetFont(title_font)
        title_label.SetForegroundColour(wx.Colour(33, 37, 41))
        
        # 描述
        desc_label = wx.StaticText(card, label=description)
        desc_label.Wrap(150)
        desc_font = desc_label.GetFont()
        desc_font.SetPointSize(9)
        desc_label.SetFont(desc_font)
        desc_label.SetForegroundColour(wx.Colour(108, 117, 125))
        
        card_sizer.Add(icon_label, 0, wx.ALIGN_CENTER | wx.TOP, 15)
        card_sizer.Add(title_label, 0, wx.ALIGN_CENTER | wx.TOP, 10)
        card_sizer.Add(desc_label, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        
        card.SetSizer(card_sizer)
        card.SetMinSize(wx.Size(180, 120))
        
        # 绑定点击事件
        card.Bind(wx.EVT_LEFT_UP, callback)
        icon_label.Bind(wx.EVT_LEFT_UP, callback)
        title_label.Bind(wx.EVT_LEFT_UP, callback)
        desc_label.Bind(wx.EVT_LEFT_UP, callback)
        
        # 添加悬停效果
        def on_enter(event):
            card.SetBackgroundColour(wx.Colour(240, 242, 245))
            card.Refresh()
        
        def on_leave(event):
            card.SetBackgroundColour(wx.Colour(255, 255, 255))
            card.Refresh()
        
        card.Bind(wx.EVT_ENTER_WINDOW, on_enter)
        card.Bind(wx.EVT_LEAVE_WINDOW, on_leave)
        
        sizer.Add(card, 1, wx.EXPAND | wx.ALL, 5)
    
    def add_config_item(self, grid, parent, label, value):
        """添加配置项到网格"""
        label_ctrl = wx.StaticText(parent, label=label)
        label_font = label_ctrl.GetFont()
        label_font.SetWeight(wx.FONTWEIGHT_BOLD)
        label_ctrl.SetFont(label_font)
        label_ctrl.SetForegroundColour(wx.Colour(73, 80, 87))
        
        value_ctrl = wx.StaticText(parent, label=value)
        value_ctrl.SetForegroundColour(wx.Colour(108, 117, 125))
        
        grid.Add(label_ctrl, 0, wx.ALIGN_RIGHT | wx.ALIGN_CENTER_VERTICAL)
        grid.Add(value_ctrl, 0, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
    
    def update_config_overview(self):
        """更新配置概览显示"""
        if hasattr(self, 'config_overview_items'):
            # 获取当前配置值
            engine_name = self.engine.GetString(self.engine.GetSelection())
            speaker_mode = "多说话人" if self.multi_speaker.GetValue() else "单说话人"
            sample_rate = f"{self.sample_rate.GetValue()} Hz"
            output_format = "WAV"
            
            # 更新显示
            self.config_overview_items['engine'].SetLabel(engine_name.title())
            self.config_overview_items['speaker_mode'].SetLabel(speaker_mode)
            self.config_overview_items['sample_rate'].SetLabel(sample_rate)
            self.config_overview_items['format'].SetLabel(output_format)
            
            # 刷新显示
            for item in self.config_overview_items.values():
                item.GetParent().Refresh()
    
    def create_dynamic_config_overview(self, parent, sizer):
        """创建动态配置概览"""
        # 配置信息网格
        config_grid = wx.FlexGridSizer(2, 4, 10, 20)
        config_grid.AddGrowableCol(1)
        config_grid.AddGrowableCol(3)
        
        # 存储配置项控件的引用
        self.config_overview_items = {}
        
        # TTS 引擎
        engine_label = wx.StaticText(parent, label="TTS 引擎:")
        engine_label.SetFont(self.get_bold_font(engine_label))
        engine_label.SetForegroundColour(wx.Colour(73, 80, 87))
        engine_value = wx.StaticText(parent, label="Piper")
        engine_value.SetForegroundColour(wx.Colour(108, 117, 125))
        self.config_overview_items['engine'] = engine_value
        config_grid.Add(engine_label, 0, wx.ALIGN_RIGHT | wx.ALIGN_CENTER_VERTICAL)
        config_grid.Add(engine_value, 0, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
        
        # 说话人模式
        speaker_label = wx.StaticText(parent, label="说话人模式:")
        speaker_label.SetFont(self.get_bold_font(speaker_label))
        speaker_label.SetForegroundColour(wx.Colour(73, 80, 87))
        speaker_value = wx.StaticText(parent, label="多说话人")
        speaker_value.SetForegroundColour(wx.Colour(108, 117, 125))
        self.config_overview_items['speaker_mode'] = speaker_value
        config_grid.Add(speaker_label, 0, wx.ALIGN_RIGHT | wx.ALIGN_CENTER_VERTICAL)
        config_grid.Add(speaker_value, 0, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
        
        # 采样率
        rate_label = wx.StaticText(parent, label="采样率:")
        rate_label.SetFont(self.get_bold_font(rate_label))
        rate_label.SetForegroundColour(wx.Colour(73, 80, 87))
        rate_value = wx.StaticText(parent, label="22050 Hz")
        rate_value.SetForegroundColour(wx.Colour(108, 117, 125))
        self.config_overview_items['sample_rate'] = rate_value
        config_grid.Add(rate_label, 0, wx.ALIGN_RIGHT | wx.ALIGN_CENTER_VERTICAL)
        config_grid.Add(rate_value, 0, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
        
        # 输出格式
        format_label = wx.StaticText(parent, label="输出格式:")
        format_label.SetFont(self.get_bold_font(format_label))
        format_label.SetForegroundColour(wx.Colour(73, 80, 87))
        format_value = wx.StaticText(parent, label="WAV")
        format_value.SetForegroundColour(wx.Colour(108, 117, 125))
        self.config_overview_items['format'] = format_value
        config_grid.Add(format_label, 0, wx.ALIGN_RIGHT | wx.ALIGN_CENTER_VERTICAL)
        config_grid.Add(format_value, 0, wx.ALIGN_LEFT | wx.ALIGN_CENTER_VERTICAL)
        
        sizer.Add(config_grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 15)
    
    def get_bold_font(self, control):
        """获取加粗字体"""
        font = control.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        return font

    def on_quick_start(self, event):
        """快速开始生成"""
        self.on_run(event)
    
    def on_view_history(self, event):
        """查看历史记录"""
        output_base = self.output_dir.GetPath()
        if os.path.exists(output_base):
            # 在 Windows 上打开文件夹
            import subprocess
            try:
                subprocess.run(['explorer', output_base], check=True)
            except:
                wx.MessageBox(f"输出目录: {output_base}", "历史记录", wx.OK | wx.ICON_INFORMATION)
        else:
            wx.MessageBox("尚未生成任何数据", "历史记录", wx.OK | wx.ICON_INFORMATION)

class KWSApp(wx.App):
    def OnInit(self):
        frame = KWSDataGenFrame()
        frame.Show()
        return True

if __name__ == "__main__":
    app = KWSApp(False)
    app.MainLoop()