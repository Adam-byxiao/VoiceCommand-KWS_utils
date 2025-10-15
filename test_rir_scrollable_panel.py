#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试RIR设置面板滚动功能
验证修改后的ScrolledPanel是否正常工作
"""

import os
import sys
import time
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import wx
import wx.lib.scrolledpanel as scrolled

class TestRIRScrollablePanel(wx.Frame):
    """测试RIR滚动面板的独立窗口"""
    
    def __init__(self):
        super().__init__(None, title="RIR设置面板滚动功能测试", size=(700, 500))
        self.create_ui()
        self.Center()
    
    def create_ui(self):
        """创建测试界面"""
        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # 左侧选项栏（模拟原始界面）
        sidebar = wx.Panel(panel)
        sidebar.SetBackgroundColour(wx.Colour(241, 245, 249))
        sidebar_sizer = wx.BoxSizer(wx.VERTICAL)
        
        title = wx.StaticText(sidebar, label="增强功能")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sidebar_sizer.Add(title, 0, wx.ALL, 10)
        
        # 功能选项按钮
        self.reverb_btn = wx.Button(sidebar, label="混响增强", size=(120, 35))
        self.reverb_btn.SetBackgroundColour(wx.Colour(59, 130, 246))
        self.reverb_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        sidebar_sizer.Add(self.reverb_btn, 0, wx.ALL, 5)
        
        sidebar.SetSizer(sidebar_sizer)
        main_sizer.Add(sidebar, 0, wx.EXPAND | wx.ALL, 5)
        
        # 右侧设置面板区域
        self.settings_panel = wx.Panel(panel)
        self.settings_panel.SetBackgroundColour(wx.Colour(248, 250, 252))
        self.settings_sizer = wx.BoxSizer(wx.VERTICAL)
        self.settings_panel.SetSizer(self.settings_sizer)
        main_sizer.Add(self.settings_panel, 1, wx.EXPAND | wx.ALL, 5)
        
        panel.SetSizer(main_sizer)
        
        # 创建RIR设置面板
        self.show_reverb_settings()
    
    def show_reverb_settings(self):
        """显示混响增强设置面板（使用ScrolledPanel）"""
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
        self.enable_reverb.SetValue(True)
        sizer.Add(self.enable_reverb, 0, wx.ALL, 10)
        
        # RIR目录设置
        rir_dir_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "RIR数据目录")
        
        rir_dir_panel = wx.Panel(self.current_panel)
        rir_dir_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.rir_dir_text = wx.TextCtrl(rir_dir_panel, value="data/rir", size=(300, -1))
        rir_dir_sizer.Add(self.rir_dir_text, 1, wx.EXPAND | wx.RIGHT, 5)
        
        browse_btn = wx.Button(rir_dir_panel, label="浏览")
        rir_dir_sizer.Add(browse_btn, 0, wx.EXPAND)
        
        rir_dir_panel.SetSizer(rir_dir_sizer)
        rir_dir_box.Add(rir_dir_panel, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(rir_dir_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 房间大小选择
        room_size_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "房间大小")
        
        self.room_size_choice = wx.Choice(self.current_panel, choices=["all", "small", "medium", "large"])
        self.room_size_choice.SetSelection(0)
        
        room_size_box.Add(self.room_size_choice, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(room_size_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 混响强度设置
        wet_level_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "混响强度")
        
        wet_level_panel = wx.Panel(self.current_panel)
        wet_level_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.wet_level_slider = wx.Slider(wet_level_panel, value=50, 
                                         minValue=0, maxValue=100, style=wx.SL_HORIZONTAL | wx.SL_LABELS)
        wet_level_sizer.Add(self.wet_level_slider, 1, wx.EXPAND | wx.RIGHT, 10)
        
        self.wet_level_text = wx.StaticText(wet_level_panel, label="0.50")
        wet_level_sizer.Add(self.wet_level_text, 0, wx.ALIGN_CENTER_VERTICAL)
        
        wet_level_panel.SetSizer(wet_level_sizer)
        wet_level_box.Add(wet_level_panel, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(wet_level_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 合成RIR选项
        synthetic_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, "合成RIR选项")
        
        self.enable_synthetic = wx.CheckBox(self.current_panel, label="启用合成RIR（当真实RIR文件不可用时）")
        self.enable_synthetic.SetValue(True)
        synthetic_box.Add(self.enable_synthetic, 0, wx.ALL, 5)
        
        sizer.Add(synthetic_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 添加更多内容来测试滚动功能
        for i in range(5):
            test_box = wx.StaticBoxSizer(wx.VERTICAL, self.current_panel, f"测试区域 {i+1}")
            
            for j in range(3):
                test_ctrl = wx.TextCtrl(self.current_panel, value=f"测试控件 {i+1}-{j+1}", size=(300, -1))
                test_box.Add(test_ctrl, 0, wx.EXPAND | wx.ALL, 5)
            
            sizer.Add(test_box, 0, wx.EXPAND | wx.ALL, 10)
        
        # 状态信息
        self.rir_status_text = wx.StaticText(self.current_panel, label="状态: 滚动功能测试中...")
        self.rir_status_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(self.rir_status_text, 0, wx.ALL, 10)
        
        # 测试按钮
        test_btn = wx.Button(self.current_panel, label="测试滚动功能")
        test_btn.Bind(wx.EVT_BUTTON, self.on_test_scroll)
        sizer.Add(test_btn, 0, wx.ALL, 10)
        
        self.current_panel.SetSizer(sizer)
        
        # 重新布局
        self.settings_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.settings_panel.Layout()
    
    def on_test_scroll(self, event):
        """测试滚动功能"""
        wx.MessageBox("滚动功能测试：\n\n1. 请尝试使用鼠标滚轮滚动面板\n2. 请尝试拖拽滚动条\n3. 确认所有控件都可以正常访问", 
                     "滚动功能测试", wx.OK | wx.ICON_INFORMATION)


class TestApp(wx.App):
    """测试应用"""
    
    def OnInit(self):
        frame = TestRIRScrollablePanel()
        frame.Show()
        return True


def main():
    """主函数"""
    print("=" * 60)
    print("RIR设置面板滚动功能测试")
    print("=" * 60)
    print("测试内容：")
    print("1. ScrolledPanel是否正确创建")
    print("2. 滚动功能是否正常工作")
    print("3. 所有控件是否可以正常访问")
    print("4. 界面布局是否正确")
    print("=" * 60)
    
    app = TestApp()
    app.MainLoop()
    
    print("测试完成！")


if __name__ == "__main__":
    main()