#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KWS测试工具包
==============

一个用于关键词唤醒(KWS)系统测试的综合工具包，包含：
- 数据生成和增强
- 测试控制和自动化
- 音频处理工具
- 配置管理

主要模块：
- data_generator: 数据生成和增强模块
- test_controller: 测试控制器模块
- utils: 通用工具模块
"""

__version__ = "0.1.0"
__author__ = "KWS Test Team"
__email__ = ""

# 延迟导入避免循环导入问题
def __getattr__(name):
    if name == "DataGenerator":
        from .data_generator import DataGenerator
        return DataGenerator
    elif name == "TTSGenerator":
        from .data_generator import TTSGenerator
        return TTSGenerator
    elif name == "NoiseAugmenter":
        from .data_generator import NoiseAugmenter
        return NoiseAugmenter
    elif name == "TestController":
        from .test_controller import TestController
        return TestController
    elif name == "AudioPlayer":
        from .test_controller import AudioPlayer
        return AudioPlayer
    elif name == "AudioUtils":
        from .utils import AudioUtils
        return AudioUtils
    elif name == "ConfigManager":
        from .utils import ConfigManager
        return ConfigManager
    elif name == "Logger":
        from .utils import Logger
        return Logger
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "DataGenerator",
    "TTSGenerator", 
    "NoiseAugmenter",
    "TestController",
    "AudioPlayer",
    "AudioUtils",
    "ConfigManager",
    "Logger",
]