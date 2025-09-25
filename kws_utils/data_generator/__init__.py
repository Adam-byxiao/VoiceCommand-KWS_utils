#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据生成模块
============

用于生成KWS测试所需的各种音频数据，包括：
- TTS合成正样本（唤醒词）
- 噪声增强和环境模拟
- 负样本生成
- 数据集管理
"""

# 延迟导入避免循环导入问题
def __getattr__(name):
    if name == "TTSGenerator":
        from .tts_generator import TTSGenerator
        return TTSGenerator
    elif name == "NoiseAugmenter":
        from .noise_augmenter import NoiseAugmenter
        return NoiseAugmenter
    elif name == "DataGenerator":
        from .data_generator import DataGenerator
        return DataGenerator
    elif name == "DatasetManager":
        from .dataset_manager import DatasetManager
        return DatasetManager
    elif name == "DataGenerationConfig":
        from .data_generator import DataGenerationConfig
        return DataGenerationConfig
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "TTSGenerator",
    "NoiseAugmenter", 
    "DataGenerator",
    "DatasetManager",
    "DataGenerationConfig",
]