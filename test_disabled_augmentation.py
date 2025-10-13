#!/usr/bin/env python3
"""
测试禁用噪声和RIR功能后的说话人音色生成效果
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig
from kws_utils.data_generator.tts_generator import TTSGenerator, TTSConfig
from kws_utils.utils.config_manager import PiperConfig
import numpy as np
import soundfile as sf

def test_disabled_augmentation():
    """测试禁用增强功能"""
    print("=== 测试禁用噪声和RIR功能 ===")
    
    # 创建增强配置
    config = AugmentationConfig()
    print(f"噪声增强启用状态: {config.enable_noise}")
    print(f"RIR增强启用状态: {config.enable_rir}")
    print(f"噪声概率: {config.noise_prob}")
    print(f"RIR概率: {config.rir_prob}")
    
    # 创建噪声增强器
    augmenter = NoiseAugmenter(config)
    
    # 获取可用的增强分支
    branches = augmenter.get_augmentation_branches()
    print(f"\n可用的增强分支数量: {len(branches)}")
    for branch in branches:
        print(f"  - {branch['name']}: {branch['description']}")
    
    # 测试TTS生成
    print("\n=== 测试TTS音色生成 ===")
    
    # 配置Piper TTS
    piper_config = PiperConfig(
        model_path="model/piper-standard/en_GB-vctk-medium.onnx",
        config_path="model/piper-standard/en_GB-vctk-medium.onnx.json",
        speaker_id=25  # 使用说话人25
    )
    
    tts_config = TTSConfig()
    tts_config.engine = "piper"
    tts_config.piper = piper_config
    tts_config.output_sample_rate = 22050
    
    try:
        # 创建TTS实例
        tts = TTSGenerator(tts_config)
        
        # 生成测试音频
        text = "Hello world test"
        output_path = "debug_output/test_disabled_augmentation/temp_audio.wav"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        success = tts.synthesize(text, output_path)
        if not success:
            raise Exception("TTS合成失败")
            
        # 读取生成的音频
        audio_data, sr = sf.read(output_path)
        
        # 保存原始音频
        output_dir = Path("debug_output/test_disabled_augmentation")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        original_path = output_dir / "original_speaker25.wav"
        sf.write(original_path, audio_data, sr)
        print(f"原始音频已保存: {original_path}")
        
        # 测试增强功能（应该只有变速和音调变化）
        for branch in branches:
            if branch['name'] != 'original':
                try:
                    augmented_audio, params = augmenter.apply_specific_augmentation(
                        audio_data, sr, branch['params']
                    )
                    
                    augmented_path = output_dir / f"{branch['name']}_speaker25.wav"
                    sf.write(augmented_path, augmented_audio, sr)
                    print(f"增强音频已保存: {augmented_path}")
                    
                except Exception as e:
                    print(f"增强 {branch['name']} 失败: {e}")
        
        print(f"\n测试完成！音频文件保存在: {output_dir}")
        
    except Exception as e:
        print(f"TTS测试失败: {e}")
        print("这可能是因为模型文件不存在，但增强功能的禁用测试已完成")

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 运行测试
    test_disabled_augmentation()