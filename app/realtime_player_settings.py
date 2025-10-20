"""
实时播放器参数设置对话框 - wxPython版本
"""

import os
import json
import wx
import wx.lib.scrolledpanel as scrolled


class RealtimePlayerSettingsDialog(wx.Dialog):
    """实时播放器参数设置对话框"""
    
    def __init__(self, parent, title="实时播放器参数设置"):
        super().__init__(parent, title=title, size=(600, 700))
        self.parent = parent
        self.settings_file = "realtime_player_settings.json"
        
        # 默认设置
        self.default_settings = {
            'positive_prob': 0.5,
            'interval': 2.0,
            'volume_min': 0.5,
            'volume_max': 1.0,
            'noise_enabled': False,
            'noise_probability': 0.3,
            'noise_level_min': 0.01,
            'noise_level_max': 0.05,
            'duration_scaling_enabled': False,
            'duration_scaling_probability': 0.3,
            'duration_scaling_min': 0.8,
            'duration_scaling_max': 1.2,
            'play_mode': 'continuous',  # 'continuous' 或 'timed'
            'timed_duration': '00:05:00',  # 默认5分钟，格式 HH:MM:SS
            'speaker_mode': 'multi',  # 'single' 或 'multi'
            'single_speaker_id': 0  # 单说话人模式下的说话人ID
        }
        
        # 当前设置
        self.settings = self.load_settings()
        
        self.create_ui()
        self.load_values()
        self.Center()
    
    def create_ui(self):
        """创建用户界面"""
        # 使用滚动面板
        panel = scrolled.ScrolledPanel(self)
        panel.SetupScrolling()
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # 基本播放设置
        basic_box = wx.StaticBox(panel, label="基本播放设置")
        basic_sizer = wx.StaticBoxSizer(basic_box, wx.VERTICAL)
        
        # 正样本概率
        prob_sizer = wx.BoxSizer(wx.HORIZONTAL)
        prob_sizer.Add(wx.StaticText(panel, label="正样本概率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.positive_prob_ctrl = wx.SpinCtrlDouble(panel, value="0.5", min=0.0, max=1.0, inc=0.1, size=(100, -1))
        self.positive_prob_ctrl.SetDigits(2)
        prob_sizer.Add(self.positive_prob_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        basic_sizer.Add(prob_sizer, 0, wx.ALL, 10)
        
        # 播放间隔
        interval_sizer = wx.BoxSizer(wx.HORIZONTAL)
        interval_sizer.Add(wx.StaticText(panel, label="播放间隔 (秒):"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.interval_ctrl = wx.SpinCtrlDouble(panel, value="2.0", min=0.1, max=10.0, inc=0.1, size=(80, -1))
        self.interval_ctrl.SetDigits(1)
        interval_sizer.Add(self.interval_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        basic_sizer.Add(interval_sizer, 0, wx.ALL, 10)
        
        # 音量范围
        volume_sizer = wx.BoxSizer(wx.HORIZONTAL)
        volume_sizer.Add(wx.StaticText(panel, label="音量范围:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        volume_sizer.Add(wx.StaticText(panel, label="最小:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.volume_min_ctrl = wx.SpinCtrlDouble(panel, value="0.5", min=0.0, max=1.0, inc=0.1, size=(80, -1))
        self.volume_min_ctrl.SetDigits(2)
        volume_sizer.Add(self.volume_min_ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        volume_sizer.Add(wx.StaticText(panel, label="最大:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.volume_max_ctrl = wx.SpinCtrlDouble(panel, value="1.0", min=0.0, max=1.0, inc=0.1, size=(80, -1))
        self.volume_max_ctrl.SetDigits(2)
        volume_sizer.Add(self.volume_max_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        basic_sizer.Add(volume_sizer, 0, wx.ALL, 10)
        
        # 播放模式选择
        mode_sizer = wx.BoxSizer(wx.VERTICAL)
        mode_label = wx.StaticText(panel, label="播放模式:")
        mode_label.SetFont(mode_label.GetFont().Bold())
        mode_sizer.Add(mode_label, 0, wx.BOTTOM, 5)
        
        # 单选按钮组
        mode_radio_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.continuous_radio = wx.RadioButton(panel, label="一直播放", style=wx.RB_GROUP)
        self.timed_radio = wx.RadioButton(panel, label="定时播放")
        
        # 绑定事件
        self.continuous_radio.Bind(wx.EVT_RADIOBUTTON, self.on_play_mode_changed)
        self.timed_radio.Bind(wx.EVT_RADIOBUTTON, self.on_play_mode_changed)
        
        mode_radio_sizer.Add(self.continuous_radio, 0, wx.RIGHT, 20)
        mode_radio_sizer.Add(self.timed_radio, 0)
        mode_sizer.Add(mode_radio_sizer, 0, wx.BOTTOM, 10)
        
        # 定时播放时间输入
        time_input_sizer = wx.BoxSizer(wx.HORIZONTAL)
        time_input_sizer.Add(wx.StaticText(panel, label="播放时长:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        
        # 时间输入控件 (HH:MM:SS格式)
        self.time_input_ctrl = wx.TextCtrl(panel, value="00:05:00", size=(100, -1))
        self.time_input_ctrl.SetToolTip("格式: HH:MM:SS (小时:分钟:秒)")
        time_input_sizer.Add(self.time_input_ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        time_input_sizer.Add(wx.StaticText(panel, label="(HH:MM:SS)"), 0, wx.ALIGN_CENTER_VERTICAL)
        
        mode_sizer.Add(time_input_sizer, 0, wx.LEFT, 20)
        basic_sizer.Add(mode_sizer, 0, wx.ALL, 10)
        
        # 说话人设置
        speaker_box = wx.StaticBox(panel, label="说话人设置")
        speaker_sizer = wx.StaticBoxSizer(speaker_box, wx.VERTICAL)
        
        # 说话人模式选择
        speaker_mode_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.single_speaker_radio = wx.RadioButton(panel, label="单说话人", style=wx.RB_GROUP)
        self.multi_speaker_radio = wx.RadioButton(panel, label="随机多说话人")
        
        self.single_speaker_radio.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_changed)
        self.multi_speaker_radio.Bind(wx.EVT_RADIOBUTTON, self.on_speaker_mode_changed)
        
        speaker_mode_sizer.Add(self.single_speaker_radio, 0, wx.RIGHT, 20)
        speaker_mode_sizer.Add(self.multi_speaker_radio, 0)
        speaker_sizer.Add(speaker_mode_sizer, 0, wx.ALL, 10)
        
        # 单说话人选择
        single_speaker_sizer = wx.BoxSizer(wx.HORIZONTAL)
        single_speaker_sizer.Add(wx.StaticText(panel, label="选择说话人:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        
        # 创建说话人选择下拉菜单，动态获取范围
        min_speaker, max_speaker = self.get_speaker_range()
        speaker_choices = [str(i) for i in range(min_speaker, max_speaker + 1)]
        self.single_speaker_choice = wx.Choice(panel, choices=speaker_choices, size=(100, -1))
        self.single_speaker_choice.SetSelection(0)  # 默认选择第一个说话人
        single_speaker_sizer.Add(self.single_speaker_choice, 0, wx.ALIGN_CENTER_VERTICAL)
        
        speaker_sizer.Add(single_speaker_sizer, 0, wx.ALL | wx.LEFT, 20)
        
        # 多说话人范围显示
        multi_speaker_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.multi_speaker_label = wx.StaticText(panel, label=f"随机范围: {min_speaker}-{max_speaker}")
        multi_speaker_sizer.Add(self.multi_speaker_label, 0, wx.ALIGN_CENTER_VERTICAL)
        speaker_sizer.Add(multi_speaker_sizer, 0, wx.ALL | wx.LEFT, 20)
        
        # 存储说话人控件引用
        self.single_speaker_controls = [self.single_speaker_choice]
        self.multi_speaker_controls = []  # 目前多说话人模式没有额外控件
        
        basic_sizer.Add(speaker_sizer, 0, wx.ALL, 10)
        
        # 噪声设置
        noise_box = wx.StaticBox(panel, label="噪声随机设置")
        noise_sizer = wx.StaticBoxSizer(noise_box, wx.VERTICAL)
        
        # 噪声启用
        self.noise_enabled_cb = wx.CheckBox(panel, label="启用噪声随机")
        self.noise_enabled_cb.Bind(wx.EVT_CHECKBOX, self.on_noise_enabled_changed)
        noise_sizer.Add(self.noise_enabled_cb, 0, wx.ALL, 10)
        
        # 噪声概率
        noise_prob_sizer = wx.BoxSizer(wx.HORIZONTAL)
        noise_prob_sizer.Add(wx.StaticText(panel, label="噪声概率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.noise_probability_ctrl = wx.SpinCtrlDouble(panel, value="0.3", min=0.0, max=1.0, inc=0.1, size=(100, -1))
        self.noise_probability_ctrl.SetDigits(2)
        noise_prob_sizer.Add(self.noise_probability_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        noise_sizer.Add(noise_prob_sizer, 0, wx.ALL, 10)
        
        # 噪声强度
        noise_level_sizer = wx.BoxSizer(wx.HORIZONTAL)
        noise_level_sizer.Add(wx.StaticText(panel, label="噪声强度:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        noise_level_sizer.Add(wx.StaticText(panel, label="最小:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.noise_level_min_ctrl = wx.SpinCtrlDouble(panel, value="0.01", min=0.0, max=1.0, inc=0.01, size=(80, -1))
        self.noise_level_min_ctrl.SetDigits(3)
        noise_level_sizer.Add(self.noise_level_min_ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        noise_level_sizer.Add(wx.StaticText(panel, label="最大:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.noise_level_max_ctrl = wx.SpinCtrlDouble(panel, value="0.05", min=0.0, max=1.0, inc=0.01, size=(80, -1))
        self.noise_level_max_ctrl.SetDigits(3)
        noise_level_sizer.Add(self.noise_level_max_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        noise_sizer.Add(noise_level_sizer, 0, wx.ALL, 10)
        
        # 存储噪声控件引用
        self.noise_controls = [
            self.noise_probability_ctrl,
            self.noise_level_min_ctrl,
            self.noise_level_max_ctrl
        ]
        
        # 时长缩放设置
        duration_box = wx.StaticBox(panel, label="时长缩放随机设置")
        duration_sizer = wx.StaticBoxSizer(duration_box, wx.VERTICAL)
        
        # 时长缩放启用
        self.duration_scaling_enabled_cb = wx.CheckBox(panel, label="启用时长缩放随机")
        self.duration_scaling_enabled_cb.Bind(wx.EVT_CHECKBOX, self.on_duration_enabled_changed)
        duration_sizer.Add(self.duration_scaling_enabled_cb, 0, wx.ALL, 10)
        
        # 时长缩放概率
        duration_prob_sizer = wx.BoxSizer(wx.HORIZONTAL)
        duration_prob_sizer.Add(wx.StaticText(panel, label="缩放概率:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        self.duration_scaling_probability_ctrl = wx.SpinCtrlDouble(panel, value="0.3", min=0.0, max=1.0, inc=0.1, size=(100, -1))
        self.duration_scaling_probability_ctrl.SetDigits(2)
        duration_prob_sizer.Add(self.duration_scaling_probability_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        duration_sizer.Add(duration_prob_sizer, 0, wx.ALL, 10)
        
        # 时长缩放范围
        duration_range_sizer = wx.BoxSizer(wx.HORIZONTAL)
        duration_range_sizer.Add(wx.StaticText(panel, label="缩放范围:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        duration_range_sizer.Add(wx.StaticText(panel, label="最小:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.duration_scaling_min_ctrl = wx.SpinCtrlDouble(panel, value="0.8", min=0.1, max=2.0, inc=0.1, size=(80, -1))
        self.duration_scaling_min_ctrl.SetDigits(2)
        duration_range_sizer.Add(self.duration_scaling_min_ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        duration_range_sizer.Add(wx.StaticText(panel, label="最大:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.duration_scaling_max_ctrl = wx.SpinCtrlDouble(panel, value="1.2", min=0.1, max=2.0, inc=0.1, size=(80, -1))
        self.duration_scaling_max_ctrl.SetDigits(2)
        duration_range_sizer.Add(self.duration_scaling_max_ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
        duration_sizer.Add(duration_range_sizer, 0, wx.ALL, 10)
        
        # 存储时长缩放控件引用
        self.duration_controls = [
            self.duration_scaling_probability_ctrl,
            self.duration_scaling_min_ctrl,
            self.duration_scaling_max_ctrl
        ]
        
        # 按钮
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        reset_btn = wx.Button(panel, label="重置为默认")
        save_btn = wx.Button(panel, wx.ID_OK, "保存")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "取消")
        
        reset_btn.Bind(wx.EVT_BUTTON, self.on_reset)
        save_btn.Bind(wx.EVT_BUTTON, self.on_save)
        
        btn_sizer.Add(reset_btn, 0, wx.RIGHT, 10)
        btn_sizer.AddStretchSpacer()
        btn_sizer.Add(save_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0)
        
        # 布局
        main_sizer.Add(basic_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(noise_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(duration_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(main_sizer)
        
        # 初始化控件状态
        self.update_control_states()
    
    def on_noise_enabled_changed(self, event):
        """噪声启用状态改变"""
        self.update_control_states()
    
    def on_duration_enabled_changed(self, event):
        """时长缩放启用状态改变"""
        self.update_control_states()
    
    def on_play_mode_changed(self, event):
        """播放模式改变"""
        self.update_control_states()
    
    def on_speaker_mode_changed(self, event):
        """说话人模式切换事件处理"""
        self.update_speaker_control_states()
    
    def update_speaker_control_states(self):
        """更新说话人控件状态"""
        is_single_mode = self.single_speaker_radio.GetValue()
        
        # 单说话人控件状态
        for ctrl in self.single_speaker_controls:
            ctrl.Enable(is_single_mode)
    
    def get_speaker_range(self):
        """获取说话人范围"""
        # 尝试从父窗口获取TTS引擎的说话人范围
        if hasattr(self.parent, 'tts_engine') and self.parent.tts_engine:
            try:
                return self.parent.tts_engine.get_speaker_range()
            except:
                pass
        # 默认范围
        return 0, 108
    
    def update_speaker_controls(self):
        """更新说话人控件的范围"""
        min_speaker, max_speaker = self.get_speaker_range()
        
        # 更新单说话人选择控件
        if hasattr(self, 'single_speaker_choice'):
            current_selection = self.single_speaker_choice.GetSelection()
            current_speaker_id = min_speaker + current_selection if current_selection >= 0 else min_speaker
            
            self.single_speaker_choice.Clear()
            for i in range(min_speaker, max_speaker + 1):
                self.single_speaker_choice.Append(str(i))
            
            # 恢复选择，如果超出范围则选择第一个
            if min_speaker <= current_speaker_id <= max_speaker:
                self.single_speaker_choice.SetSelection(current_speaker_id - min_speaker)
            else:
                self.single_speaker_choice.SetSelection(0)
        
        # 更新多说话人范围显示
        if hasattr(self, 'multi_speaker_label'):
            self.multi_speaker_label.SetLabel(f"随机范围: {min_speaker}-{max_speaker}")
        
        # 多说话人控件状态（目前没有额外控件，但保留接口）
        for ctrl in self.multi_speaker_controls:
            ctrl.Enable(not is_single_mode)
    
    def update_control_states(self):
        """更新控件启用状态"""
        # 更新噪声控件状态
        noise_enabled = self.noise_enabled_cb.GetValue()
        for control in self.noise_controls:
            control.Enable(noise_enabled)
        
        # 更新时长缩放控件状态
        duration_enabled = self.duration_scaling_enabled_cb.GetValue()
        for control in self.duration_controls:
            control.Enable(duration_enabled)
        
        # 更新定时播放控件状态
        timed_mode = self.timed_radio.GetValue()
        self.time_input_ctrl.Enable(timed_mode)
        
        # 说话人控件状态
        self.update_speaker_control_states()
    
    def load_values(self):
        """加载设置值到控件"""
        self.positive_prob_ctrl.SetValue(self.settings['positive_prob'])
        self.interval_ctrl.SetValue(self.settings.get('interval', 2.0))
        self.volume_min_ctrl.SetValue(self.settings['volume_min'])
        self.volume_max_ctrl.SetValue(self.settings['volume_max'])
        
        # 加载播放模式设置
        play_mode = self.settings.get('play_mode', 'continuous')
        if play_mode == 'continuous':
            self.continuous_radio.SetValue(True)
        else:
            self.timed_radio.SetValue(True)
        
        self.time_input_ctrl.SetValue(self.settings.get('timed_duration', '00:05:00'))
        
        # 加载说话人设置
        speaker_mode = self.settings.get('speaker_mode', 'single')
        if speaker_mode == 'single':
            self.single_speaker_radio.SetValue(True)
        else:
            self.multi_speaker_radio.SetValue(True)
        
        # 将实际说话人ID转换为选择框索引
        min_speaker, max_speaker = self.get_speaker_range()
        actual_speaker_id = self.settings.get('single_speaker_id', min_speaker)
        if min_speaker <= actual_speaker_id <= max_speaker:
            selection_index = actual_speaker_id - min_speaker
        else:
            selection_index = 0  # 如果超出范围，选择第一个
        self.single_speaker_choice.SetSelection(selection_index)
        
        self.noise_enabled_cb.SetValue(self.settings['noise_enabled'])
        self.noise_probability_ctrl.SetValue(self.settings['noise_probability'])
        self.noise_level_min_ctrl.SetValue(self.settings['noise_level_min'])
        self.noise_level_max_ctrl.SetValue(self.settings['noise_level_max'])
        
        self.duration_scaling_enabled_cb.SetValue(self.settings['duration_scaling_enabled'])
        self.duration_scaling_probability_ctrl.SetValue(self.settings['duration_scaling_probability'])
        self.duration_scaling_min_ctrl.SetValue(self.settings['duration_scaling_min'])
        self.duration_scaling_max_ctrl.SetValue(self.settings['duration_scaling_max'])
        
        self.update_control_states()
    
    def get_settings(self):
        """获取当前设置"""
        # 获取实际的说话人ID，而不是选择框索引
        min_speaker, max_speaker = self.get_speaker_range()
        selected_index = self.single_speaker_choice.GetSelection()
        actual_speaker_id = min_speaker + selected_index if selected_index >= 0 else min_speaker
        
        return {
            'positive_prob': self.positive_prob_ctrl.GetValue(),
            'interval': self.interval_ctrl.GetValue(),
            'volume_min': self.volume_min_ctrl.GetValue(),
            'volume_max': self.volume_max_ctrl.GetValue(),
            'play_mode': 'continuous' if self.continuous_radio.GetValue() else 'timed',
            'timed_duration': self.time_input_ctrl.GetValue(),
            'speaker_mode': 'single' if self.single_speaker_radio.GetValue() else 'multi',
            'single_speaker_id': actual_speaker_id,
            'noise_enabled': self.noise_enabled_cb.GetValue(),
            'noise_probability': self.noise_probability_ctrl.GetValue(),
            'noise_level_min': self.noise_level_min_ctrl.GetValue(),
            'noise_level_max': self.noise_level_max_ctrl.GetValue(),
            'duration_scaling_enabled': self.duration_scaling_enabled_cb.GetValue(),
            'duration_scaling_probability': self.duration_scaling_probability_ctrl.GetValue(),
            'duration_scaling_min': self.duration_scaling_min_ctrl.GetValue(),
            'duration_scaling_max': self.duration_scaling_max_ctrl.GetValue()
        }
    
    def validate_settings(self):
        """验证设置的有效性"""
        settings = self.get_settings()
        
        # 间隔值已经是单一值，无需验证范围
        
        # 验证音量范围
        if settings['volume_min'] >= settings['volume_max']:
            wx.MessageBox("音量最小值必须小于最大值", "设置错误", wx.OK | wx.ICON_ERROR)
            return False
        
        # 验证定时播放设置
        if settings.get('play_mode') == 'timed':
            time_str = settings.get('timed_duration', '')
            if not self.validate_time_format(time_str):
                wx.MessageBox("定时播放时间格式错误，请使用HH:MM:SS格式", "设置错误", wx.OK | wx.ICON_ERROR)
                return False
        
        # 验证噪声强度范围
        if settings['noise_level_min'] >= settings['noise_level_max']:
            wx.MessageBox("噪声强度最小值必须小于最大值", "设置错误", wx.OK | wx.ICON_ERROR)
            return False
        
        # 验证时长缩放范围
        if settings['duration_scaling_min'] >= settings['duration_scaling_max']:
            wx.MessageBox("时长缩放最小值必须小于最大值", "设置错误", wx.OK | wx.ICON_ERROR)
            return False
        
        return True
    
    def validate_time_format(self, time_str):
        """验证时间格式 HH:MM:SS"""
        import re
        pattern = r'^([0-1]?[0-9]|2[0-3]):([0-5]?[0-9]):([0-5]?[0-9])$'
        return bool(re.match(pattern, time_str))
    
    def on_reset(self, event):
        """重置为默认设置"""
        self.settings = self.default_settings.copy()
        self.load_values()
        wx.MessageBox("已重置为默认设置", "提示", wx.OK | wx.ICON_INFORMATION)
    
    def on_save(self, event):
        """保存设置"""
        if not self.validate_settings():
            return
        
        self.settings = self.get_settings()
        self.save_settings()
        wx.MessageBox("设置已保存", "提示", wx.OK | wx.ICON_INFORMATION)
        self.EndModal(wx.ID_OK)
    
    def load_settings(self):
        """从文件加载设置"""
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                # 合并默认设置，确保所有键都存在
                merged_settings = self.default_settings.copy()
                merged_settings.update(settings)
                return merged_settings
            except Exception as e:
                print(f"加载设置失败: {e}")
                return self.default_settings.copy()
        return self.default_settings.copy()
    
    def save_settings(self):
        """保存设置到文件"""
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存设置失败: {e}")


# 为了兼容性，保留原来的类名作为别名
RealtimePlayerSettings = RealtimePlayerSettingsDialog