#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试wxPython设置窗口功能
"""

import wx
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from realtime_player_settings import RealtimePlayerSettings

class TestApp(wx.App):
    """测试应用"""
    
    def OnInit(self):
        # 创建一个简单的主窗口
        frame = wx.Frame(None, title="测试wxPython设置窗口", size=(400, 300))
        panel = wx.Panel(frame)
        
        # 创建测试按钮
        btn = wx.Button(panel, label="打开设置窗口")
        btn.Bind(wx.EVT_BUTTON, self.on_open_settings)
        
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(btn, 0, wx.ALL | wx.CENTER, 20)
        panel.SetSizer(sizer)
        
        frame.Show()
        self.frame = frame
        return True
    
    def on_open_settings(self, event):
        """打开设置窗口"""
        try:
            dlg = RealtimePlayerSettings(self.frame)
            result = dlg.ShowModal()
            
            if result == wx.ID_OK:
                print("设置已保存")
            else:
                print("设置已取消")
                
            dlg.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"打开设置窗口时出错: {str(e)}", "错误", wx.OK | wx.ICON_ERROR)
            print(f"错误详情: {e}")
            import traceback
            traceback.print_exc()

def main():
    """主函数"""
    app = TestApp()
    app.MainLoop()

if __name__ == "__main__":
    main()