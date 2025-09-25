#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试控制器模块
==============

用于控制KWS测试流程，包括：
- 音频播放控制
- 测试序列管理
- 时间戳记录
- 测试报告生成
"""

# 延迟导入避免循环导入问题
def __getattr__(name):
    if name == "AudioPlayer":
        from .audio_player import AudioPlayer
        return AudioPlayer
    elif name == "TestController":
        from .test_controller import TestController
        return TestController
    elif name == "TestScheduler":
        from .test_scheduler import TestScheduler
        return TestScheduler
    elif name == "TestCase":
        from .test_controller import TestCase
        return TestCase
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "AudioPlayer",
    "TestController",
    "TestScheduler",
    "TestCase",
]