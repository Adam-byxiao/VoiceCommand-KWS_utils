#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频播放器模块
==============

用于KWS测试中的音频播放控制，包括：
- 多种音频播放方式
- 播放时间戳记录
- 播放状态监控
- 音量和速度控制
"""

import os
import time
import threading
import logging
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass
from enum import Enum
import numpy as np
import soundfile as sf
import sounddevice as sd
from queue import Queue, Empty
import json


class PlaybackState(Enum):
    """播放状态枚举"""
    IDLE = "idle"
    PLAYING = "playing"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class PlaybackEvent:
    """播放事件"""
    timestamp: float
    event_type: str  # start, stop, pause, resume, error
    file_path: str
    position: float = 0.0
    metadata: Dict[str, Any] = None


@dataclass
class AudioConfig:
    """音频配置"""
    sample_rate: int = 16000
    channels: int = 1
    device: Optional[int] = None
    latency: str = "low"  # low, high
    volume: float = 1.0
    buffer_size: int = 1024


class AudioPlayer:
    """音频播放器主类"""
    
    def __init__(self, config: Optional[AudioConfig] = None):
        """
        初始化音频播放器
        
        Args:
            config: 音频配置
        """
        self.config = config or AudioConfig()
        self.logger = logging.getLogger(__name__)
        
        # 播放状态
        self.state = PlaybackState.IDLE
        self.current_file = None
        self.current_position = 0.0
        self.total_duration = 0.0
        
        # 事件记录
        self.events = []
        self.event_callbacks = []
        
        # 播放控制
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._play_thread = None
        
        # 音频数据
        self._audio_data = None
        self._audio_info = None
        
        # 播放队列
        self.playlist = Queue()
        self.auto_play_next = False
        
        # 初始化音频设备
        self._init_audio_device()
    
    def _init_audio_device(self):
        """初始化音频设备"""
        try:
            # 获取默认设备信息
            if self.config.device is None:
                self.config.device = sd.default.device[1]  # 输出设备
            
            device_info = sd.query_devices(self.config.device)
            self.logger.info(f"使用音频设备: {device_info['name']}")
            
        except Exception as e:
            self.logger.error(f"音频设备初始化失败: {e}")
    
    def load_file(self, file_path: str) -> bool:
        """
        加载音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            bool: 加载是否成功
        """
        try:
            if not os.path.exists(file_path):
                self.logger.error(f"音频文件不存在: {file_path}")
                return False
            
            # 读取音频文件
            self._audio_data, sample_rate = sf.read(file_path)
            self._audio_info = sf.info(file_path)
            
            # 检查声道数
            if len(self._audio_data.shape) == 1:
                self._audio_data = self._audio_data.reshape(-1, 1)
            
            # 重采样（如果需要）
            if sample_rate != self.config.sample_rate:
                self.logger.warning(f"音频采样率 {sample_rate} 与配置不匹配 {self.config.sample_rate}")
            
            self.current_file = file_path
            self.total_duration = self._audio_info.duration
            self.current_position = 0.0
            
            self.logger.info(f"音频文件加载成功: {file_path}")
            self.logger.info(f"时长: {self.total_duration:.2f}s, 采样率: {sample_rate}Hz")
            
            return True
            
        except Exception as e:
            self.logger.error(f"加载音频文件失败: {e}")
            self.state = PlaybackState.ERROR
            return False
    
    def play(self, file_path: Optional[str] = None, 
             start_time: float = 0.0, 
             end_time: Optional[float] = None,
             callback: Optional[Callable] = None) -> bool:
        """
        播放音频
        
        Args:
            file_path: 音频文件路径（可选，使用已加载的文件）
            start_time: 开始时间（秒）
            end_time: 结束时间（秒）
            callback: 播放完成回调函数
            
        Returns:
            bool: 播放是否开始成功
        """
        try:
            # 如果指定了新文件，先加载
            if file_path and file_path != self.current_file:
                if not self.load_file(file_path):
                    return False
            
            # 检查是否有音频数据
            if self._audio_data is None:
                self.logger.error("没有加载音频数据")
                return False
            
            # 停止当前播放
            self.stop()
            
            # 计算播放范围
            sample_rate = self._audio_info.samplerate
            start_sample = int(start_time * sample_rate)
            end_sample = int(end_time * sample_rate) if end_time else len(self._audio_data)
            
            # 提取播放片段
            audio_segment = self._audio_data[start_sample:end_sample]
            
            # 应用音量
            if self.config.volume != 1.0:
                audio_segment = audio_segment * self.config.volume
            
            # 记录播放开始事件
            event = PlaybackEvent(
                timestamp=time.time(),
                event_type="start",
                file_path=self.current_file,
                position=start_time,
                metadata={
                    "start_time": start_time,
                    "end_time": end_time,
                    "duration": (end_time or self.total_duration) - start_time
                }
            )
            self._add_event(event)
            
            # 启动播放线程
            self.state = PlaybackState.PLAYING
            self.current_position = start_time
            self._stop_event.clear()
            self._pause_event.clear()
            
            self._play_thread = threading.Thread(
                target=self._play_audio,
                args=(audio_segment, sample_rate, callback)
            )
            self._play_thread.start()
            
            return True
            
        except Exception as e:
            self.logger.error(f"播放失败: {e}")
            self.state = PlaybackState.ERROR
            return False
    
    def _play_audio(self, audio_data: np.ndarray, sample_rate: int, callback: Optional[Callable]):
        """播放音频数据（在单独线程中运行）"""
        try:
            # 播放音频
            sd.play(
                audio_data,
                samplerate=sample_rate,
                device=self.config.device,
                channels=audio_data.shape[1] if len(audio_data.shape) > 1 else 1
            )
            
            # 等待播放完成或停止信号
            start_time = time.time()
            duration = len(audio_data) / sample_rate
            
            while not self._stop_event.is_set():
                # 检查暂停
                if self._pause_event.is_set():
                    sd.stop()
                    self.state = PlaybackState.PAUSED
                    
                    # 等待恢复或停止
                    while self._pause_event.is_set() and not self._stop_event.is_set():
                        time.sleep(0.01)
                    
                    if not self._stop_event.is_set():
                        # 恢复播放
                        remaining_data = audio_data[int((time.time() - start_time) * sample_rate):]
                        if len(remaining_data) > 0:
                            sd.play(remaining_data, samplerate=sample_rate, device=self.config.device)
                            self.state = PlaybackState.PLAYING
                
                # 更新播放位置
                elapsed = time.time() - start_time
                self.current_position += elapsed / duration * (duration)
                
                # 检查是否播放完成
                if elapsed >= duration:
                    break
                
                time.sleep(0.01)
            
            # 停止播放
            sd.stop()
            
            # 记录播放结束事件
            event = PlaybackEvent(
                timestamp=time.time(),
                event_type="stop",
                file_path=self.current_file,
                position=self.current_position
            )
            self._add_event(event)
            
            self.state = PlaybackState.IDLE
            
            # 调用回调函数
            if callback:
                callback()
            
            # 自动播放下一个
            if self.auto_play_next and not self.playlist.empty():
                self.play_next()
                
        except Exception as e:
            self.logger.error(f"播放线程错误: {e}")
            self.state = PlaybackState.ERROR
            
            # 记录错误事件
            event = PlaybackEvent(
                timestamp=time.time(),
                event_type="error",
                file_path=self.current_file,
                position=self.current_position,
                metadata={"error": str(e)}
            )
            self._add_event(event)
    
    def pause(self):
        """暂停播放"""
        if self.state == PlaybackState.PLAYING:
            self._pause_event.set()
            
            event = PlaybackEvent(
                timestamp=time.time(),
                event_type="pause",
                file_path=self.current_file,
                position=self.current_position
            )
            self._add_event(event)
    
    def resume(self):
        """恢复播放"""
        if self.state == PlaybackState.PAUSED:
            self._pause_event.clear()
            
            event = PlaybackEvent(
                timestamp=time.time(),
                event_type="resume",
                file_path=self.current_file,
                position=self.current_position
            )
            self._add_event(event)
    
    def stop(self):
        """停止播放"""
        if self.state in [PlaybackState.PLAYING, PlaybackState.PAUSED]:
            self._stop_event.set()
            self._pause_event.clear()
            
            # 等待播放线程结束
            if self._play_thread and self._play_thread.is_alive():
                self._play_thread.join(timeout=1.0)
            
            sd.stop()
            self.state = PlaybackState.STOPPED
    
    def set_volume(self, volume: float):
        """
        设置音量
        
        Args:
            volume: 音量（0.0-2.0）
        """
        self.config.volume = max(0.0, min(2.0, volume))
        self.logger.info(f"音量设置为: {self.config.volume}")
    
    def get_position(self) -> float:
        """获取当前播放位置（秒）"""
        return self.current_position
    
    def get_duration(self) -> float:
        """获取总时长（秒）"""
        return self.total_duration
    
    def get_state(self) -> PlaybackState:
        """获取播放状态"""
        return self.state
    
    def add_to_playlist(self, file_path: str, metadata: Optional[Dict] = None):
        """
        添加文件到播放列表
        
        Args:
            file_path: 音频文件路径
            metadata: 元数据
        """
        item = {
            "file_path": file_path,
            "metadata": metadata or {}
        }
        self.playlist.put(item)
    
    def play_next(self) -> bool:
        """播放下一个文件"""
        try:
            if not self.playlist.empty():
                item = self.playlist.get_nowait()
                return self.play(item["file_path"])
            return False
        except Empty:
            return False
    
    def clear_playlist(self):
        """清空播放列表"""
        while not self.playlist.empty():
            try:
                self.playlist.get_nowait()
            except Empty:
                break
    
    def add_event_callback(self, callback: Callable[[PlaybackEvent], None]):
        """
        添加事件回调函数
        
        Args:
            callback: 回调函数
        """
        self.event_callbacks.append(callback)
    
    def _add_event(self, event: PlaybackEvent):
        """添加事件到记录"""
        self.events.append(event)
        
        # 调用回调函数
        for callback in self.event_callbacks:
            try:
                callback(event)
            except Exception as e:
                self.logger.error(f"事件回调错误: {e}")
    
    def get_events(self) -> List[PlaybackEvent]:
        """获取所有事件记录"""
        return self.events.copy()
    
    def clear_events(self):
        """清空事件记录"""
        self.events.clear()
    
    def export_events(self, output_file: str):
        """
        导出事件记录到文件
        
        Args:
            output_file: 输出文件路径
        """
        events_data = []
        for event in self.events:
            event_dict = {
                "timestamp": event.timestamp,
                "event_type": event.event_type,
                "file_path": event.file_path,
                "position": event.position,
                "metadata": event.metadata
            }
            events_data.append(event_dict)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(events_data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"事件记录导出到: {output_file}")
    
    def get_device_info(self) -> Dict:
        """获取音频设备信息"""
        try:
            devices = sd.query_devices()
            current_device = sd.query_devices(self.config.device)
            
            return {
                "current_device": current_device,
                "all_devices": devices,
                "default_input": sd.default.device[0],
                "default_output": sd.default.device[1]
            }
        except Exception as e:
            self.logger.error(f"获取设备信息失败: {e}")
            return {}
    
    def __del__(self):
        """析构函数"""
        self.stop()


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="音频播放器测试")
    parser.add_argument("--file", type=str, help="音频文件路径")
    parser.add_argument("--volume", type=float, default=1.0, help="音量")
    parser.add_argument("--device", type=int, help="音频设备ID")
    parser.add_argument("--list-devices", action="store_true", help="列出音频设备")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 列出设备
    if args.list_devices:
        print("可用音频设备:")
        devices = sd.query_devices()
        for i, device in enumerate(devices):
            print(f"  {i}: {device['name']} ({'输入' if device['max_input_channels'] > 0 else ''}{'输出' if device['max_output_channels'] > 0 else ''})")
        return
    
    # 创建播放器
    config = AudioConfig(volume=args.volume, device=args.device)
    player = AudioPlayer(config)
    
    # 添加事件回调
    def on_event(event):
        print(f"事件: {event.event_type} - {event.file_path} @ {event.position:.2f}s")
    
    player.add_event_callback(on_event)
    
    if args.file:
        # 播放文件
        print(f"播放文件: {args.file}")
        if player.play(args.file):
            # 等待播放完成
            while player.get_state() == PlaybackState.PLAYING:
                time.sleep(0.1)
            
            print("播放完成")
            
            # 导出事件记录
            player.export_events("playback_events.json")
        else:
            print("播放失败")
    else:
        print("请指定音频文件")


if __name__ == "__main__":
    main()