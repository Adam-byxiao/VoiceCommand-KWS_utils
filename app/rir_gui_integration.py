"""
RIR GUI集成模块
将改进的RIR功能集成到GUI工具中
"""

import os
import sys
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import soundfile as sf
from typing import Optional, Dict, Any
import threading

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig


class RIRGUIIntegration:
    """RIR GUI集成类"""
    
    def __init__(self, parent_frame: tk.Frame):
        self.parent_frame = parent_frame
        self.logger = logging.getLogger(__name__)
        
        # RIR处理器
        self.rir_processor: Optional[RIRProcessor] = None
        self.rir_config = RIRConfig()
        
        # GUI变量
        self.rir_enabled = tk.BooleanVar(value=False)
        self.room_size = tk.StringVar(value="all")
        self.wet_level = tk.DoubleVar(value=0.5)
        self.rir_dir = tk.StringVar(value="")
        self.enable_synthetic = tk.BooleanVar(value=True)
        
        # 状态变量
        self.rir_status = tk.StringVar(value="未初始化")
        self.rir_count_info = tk.StringVar(value="")
        
        # 创建GUI
        self._create_gui()
        
        # 尝试自动初始化
        self._auto_initialize()
    
    def _create_gui(self):
        """创建GUI界面"""
        # 主框架
        main_frame = ttk.LabelFrame(self.parent_frame, text="RIR混响效果", padding="10")
        main_frame.pack(fill="x", padx=5, pady=5)
        
        # 启用开关
        enable_frame = ttk.Frame(main_frame)
        enable_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Checkbutton(
            enable_frame, 
            text="启用RIR混响效果", 
            variable=self.rir_enabled,
            command=self._on_enable_changed
        ).pack(side="left")
        
        # 状态显示
        status_label = ttk.Label(enable_frame, textvariable=self.rir_status, foreground="blue")
        status_label.pack(side="right")
        
        # 配置框架
        config_frame = ttk.Frame(main_frame)
        config_frame.pack(fill="x", pady=(0, 10))
        
        # RIR目录选择
        dir_frame = ttk.Frame(config_frame)
        dir_frame.pack(fill="x", pady=(0, 5))
        
        ttk.Label(dir_frame, text="RIR目录:").pack(side="left")
        ttk.Entry(dir_frame, textvariable=self.rir_dir, width=40).pack(side="left", padx=(5, 5))
        ttk.Button(dir_frame, text="浏览", command=self._browse_rir_dir).pack(side="left")
        ttk.Button(dir_frame, text="初始化", command=self._initialize_rir).pack(side="left", padx=(5, 0))
        
        # 房间大小选择
        room_frame = ttk.Frame(config_frame)
        room_frame.pack(fill="x", pady=(0, 5))
        
        ttk.Label(room_frame, text="房间大小:").pack(side="left")
        room_combo = ttk.Combobox(
            room_frame, 
            textvariable=self.room_size,
            values=["all", "small", "medium", "large"],
            state="readonly",
            width=15
        )
        room_combo.pack(side="left", padx=(5, 0))
        
        # 混响强度
        wet_frame = ttk.Frame(config_frame)
        wet_frame.pack(fill="x", pady=(0, 5))
        
        ttk.Label(wet_frame, text="混响强度:").pack(side="left")
        wet_scale = ttk.Scale(
            wet_frame,
            from_=0.0,
            to=1.0,
            variable=self.wet_level,
            orient="horizontal",
            length=200
        )
        wet_scale.pack(side="left", padx=(5, 5))
        
        wet_value_label = ttk.Label(wet_frame, text="0.5")
        wet_value_label.pack(side="left")
        
        # 更新标签显示
        def update_wet_label(*args):
            wet_value_label.config(text=f"{self.wet_level.get():.2f}")
        self.wet_level.trace("w", update_wet_label)
        
        # 合成RIR选项
        synthetic_frame = ttk.Frame(config_frame)
        synthetic_frame.pack(fill="x", pady=(0, 5))
        
        ttk.Checkbutton(
            synthetic_frame,
            text="启用合成RIR（当真实RIR文件不可用时）",
            variable=self.enable_synthetic
        ).pack(side="left")
        
        # 信息显示
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill="x")
        
        info_label = ttk.Label(info_frame, textvariable=self.rir_count_info, foreground="green")
        info_label.pack(side="left")
        
        # 测试按钮
        test_frame = ttk.Frame(main_frame)
        test_frame.pack(fill="x", pady=(10, 0))
        
        ttk.Button(test_frame, text="测试RIR效果", command=self._test_rir_effect).pack(side="left")
        ttk.Button(test_frame, text="刷新状态", command=self._refresh_status).pack(side="left", padx=(5, 0))
    
    def _auto_initialize(self):
        """自动初始化RIR"""
        # 尝试默认路径
        default_rir_dir = "d:/work/Repository/VoiceCommand-KWS_utils/data/rir"
        if os.path.exists(default_rir_dir):
            self.rir_dir.set(default_rir_dir)
            self._initialize_rir()
    
    def _browse_rir_dir(self):
        """浏览RIR目录"""
        directory = filedialog.askdirectory(title="选择RIR目录")
        if directory:
            self.rir_dir.set(directory)
    
    def _initialize_rir(self):
        """初始化RIR处理器"""
        try:
            # 更新配置
            self.rir_config.rir_dir = self.rir_dir.get() if self.rir_dir.get() else None
            self.rir_config.enable_synthetic_rir = self.enable_synthetic.get()
            self.rir_config.wet_level = self.wet_level.get()
            
            # 创建处理器
            self.rir_processor = RIRProcessor(self.rir_config)
            
            # 更新状态
            self._refresh_status()
            
            messagebox.showinfo("成功", "RIR处理器初始化成功！")
            
        except Exception as e:
            self.logger.error(f"初始化RIR处理器失败: {e}")
            messagebox.showerror("错误", f"初始化RIR处理器失败:\n{e}")
            self.rir_status.set("初始化失败")
    
    def _refresh_status(self):
        """刷新状态显示"""
        if self.rir_processor is None:
            self.rir_status.set("未初始化")
            self.rir_count_info.set("")
            return
        
        try:
            # 获取摘要信息
            summary = self.rir_processor.get_room_info_summary()
            
            # 更新状态
            self.rir_status.set("已就绪")
            
            # 更新计数信息
            info_parts = []
            for size in ["small", "medium", "large"]:
                count = summary["rir_counts"][size]
                if count > 0:
                    info_parts.append(f"{size}: {count}")
            
            if info_parts:
                self.rir_count_info.set(f"可用RIR - {', '.join(info_parts)}")
            else:
                self.rir_count_info.set("无可用RIR")
            
        except Exception as e:
            self.logger.error(f"刷新状态失败: {e}")
            self.rir_status.set("状态异常")
    
    def _on_enable_changed(self):
        """启用状态改变时的回调"""
        if self.rir_enabled.get() and self.rir_processor is None:
            # 如果启用但未初始化，尝试初始化
            self._initialize_rir()
    
    def _test_rir_effect(self):
        """测试RIR效果"""
        if self.rir_processor is None:
            messagebox.showwarning("警告", "请先初始化RIR处理器")
            return
        
        def test_thread():
            try:
                # 生成测试音频（1秒的正弦波）
                duration = 1.0
                sample_rate = 16000
                frequency = 440  # A4音符
                
                t = np.linspace(0, duration, int(sample_rate * duration), False)
                test_audio = 0.5 * np.sin(2 * np.pi * frequency * t)
                
                # 应用RIR
                room_size = self.room_size.get()
                wet_level = self.wet_level.get()
                
                reverb_audio = self.rir_processor.apply_rir(
                    test_audio, 
                    room_size=room_size,
                    wet_level=wet_level
                )
                
                # 保存测试文件
                output_dir = "test_output"
                os.makedirs(output_dir, exist_ok=True)
                
                original_file = os.path.join(output_dir, "test_original.wav")
                reverb_file = os.path.join(output_dir, f"test_reverb_{room_size}.wav")
                
                sf.write(original_file, test_audio, sample_rate)
                sf.write(reverb_file, reverb_audio, sample_rate)
                
                # 在主线程中显示结果
                self.parent_frame.after(0, lambda: messagebox.showinfo(
                    "测试完成", 
                    f"RIR效果测试完成！\n"
                    f"房间大小: {room_size}\n"
                    f"混响强度: {wet_level:.2f}\n"
                    f"原始音频: {original_file}\n"
                    f"混响音频: {reverb_file}"
                ))
                
            except Exception as e:
                self.logger.error(f"测试RIR效果失败: {e}")
                self.parent_frame.after(0, lambda: messagebox.showerror(
                    "测试失败", f"测试RIR效果失败:\n{e}"
                ))
        
        # 在后台线程中运行测试
        threading.Thread(target=test_thread, daemon=True).start()
    
    def apply_rir_to_audio(self, audio: np.ndarray, sample_rate: int = 16000) -> np.ndarray:
        """对音频应用RIR效果"""
        if not self.rir_enabled.get() or self.rir_processor is None:
            return audio
        
        try:
            # 更新配置
            self.rir_config.sample_rate = sample_rate
            self.rir_config.wet_level = self.wet_level.get()
            
            # 应用RIR
            return self.rir_processor.apply_rir(
                audio,
                room_size=self.room_size.get(),
                wet_level=self.wet_level.get()
            )
            
        except Exception as e:
            self.logger.error(f"应用RIR失败: {e}")
            return audio
    
    def get_config(self) -> Dict[str, Any]:
        """获取当前配置"""
        return {
            "enabled": self.rir_enabled.get(),
            "rir_dir": self.rir_dir.get(),
            "room_size": self.room_size.get(),
            "wet_level": self.wet_level.get(),
            "enable_synthetic": self.enable_synthetic.get()
        }
    
    def set_config(self, config: Dict[str, Any]):
        """设置配置"""
        if "enabled" in config:
            self.rir_enabled.set(config["enabled"])
        if "rir_dir" in config:
            self.rir_dir.set(config["rir_dir"])
        if "room_size" in config:
            self.room_size.set(config["room_size"])
        if "wet_level" in config:
            self.wet_level.set(config["wet_level"])
        if "enable_synthetic" in config:
            self.enable_synthetic.set(config["enable_synthetic"])


def main():
    """测试GUI集成"""
    root = tk.Tk()
    root.title("RIR GUI集成测试")
    root.geometry("800x400")
    
    # 创建主框架
    main_frame = ttk.Frame(root, padding="10")
    main_frame.pack(fill="both", expand=True)
    
    # 创建RIR GUI集成
    rir_gui = RIRGUIIntegration(main_frame)
    
    # 添加一些测试按钮
    test_frame = ttk.Frame(main_frame)
    test_frame.pack(fill="x", pady=(20, 0))
    
    def show_config():
        config = rir_gui.get_config()
        messagebox.showinfo("当前配置", str(config))
    
    ttk.Button(test_frame, text="显示配置", command=show_config).pack(side="left")
    
    root.mainloop()


if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    main()