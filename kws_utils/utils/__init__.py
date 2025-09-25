#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用工具模块
============

提供各种通用工具和辅助功能，包括：
- 音频处理工具
- 配置管理
- 日志系统
- 文件操作
"""

# 延迟导入避免循环导入问题
def __getattr__(name):
    if name == "AudioUtils":
        from .audio_utils import AudioUtils
        return AudioUtils
    elif name == "ConfigManager":
        from .config_manager import ConfigManager
        return ConfigManager
    elif name == "Logger":
        from .logger import Logger
        return Logger
    elif name == "FileUtils":
        from .file_utils import FileUtils
        return FileUtils
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "AudioUtils",
    "ConfigManager",
    "Logger", 
    "FileUtils",
]