#!/usr/bin/env python3
"""
测试说话人ID修复效果
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.tts_generator import TTSConfig, TTSGenerator
from kws_utils.utils.logger import setup_logger

def test_speaker_id_fix():
    """测试说话人ID修复效果"""
    logger = setup_logger("test_speaker_fix", level="DEBUG")
    
    logger.info("=== 测试说话人ID修复效果 ===")
    
    # 测试1: 单说话人模式
    logger.info("\n--- 测试1: 单说话人模式 ---")
    tts_config1 = TTSConfig()
    tts_config1.engine = "piper"
    tts_config1.piper.model_path = "model/piper-standard/en_GB-vctk-medium.onnx"
    tts_config1.piper.config_path = "model/piper-standard/en_GB-vctk-medium.onnx.json"
    tts_config1.piper.multi_speaker = False
    tts_config1.piper.speaker_id = 25  # 设置女声说话人
    
    logger.info(f"配置: multi_speaker={tts_config1.piper.multi_speaker}, speaker_id={tts_config1.piper.speaker_id}")
    
    tts_generator1 = TTSGenerator(tts_config1)
    
    # 生成测试音频
    output_path1 = "debug_output/test_fix_single_speaker.wav"
    os.makedirs(os.path.dirname(output_path1), exist_ok=True)
    success1 = tts_generator1.synthesize("Hello computer", output_path1)
    logger.info(f"单说话人测试结果: {success1}")
    
    # 测试2: 多说话人模式
    logger.info("\n--- 测试2: 多说话人模式 ---")
    tts_config2 = TTSConfig()
    tts_config2.engine = "piper"
    tts_config2.piper.model_path = "model/piper-standard/en_GB-vctk-medium.onnx"
    tts_config2.piper.config_path = "model/piper-standard/en_GB-vctk-medium.onnx.json"
    tts_config2.piper.multi_speaker = True
    tts_config2.piper.speaker_id = 0  # 默认说话人
    tts_config2.piper.speaker_list = [0, 25, 50]  # 说话人列表
    
    logger.info(f"配置: multi_speaker={tts_config2.piper.multi_speaker}, speaker_id={tts_config2.piper.speaker_id}, speaker_list={tts_config2.piper.speaker_list}")
    
    tts_generator2 = TTSGenerator(tts_config2)
    
    # 获取可用说话人
    available_speakers = tts_generator2.get_available_speakers()
    logger.info(f"可用说话人: {available_speakers}")
    
    # 测试不同说话人
    for i, speaker in enumerate([0, 25, 50]):
        output_path = f"debug_output/test_fix_multi_speaker_{speaker}.wav"
        success = tts_generator2.synthesize("Hello computer", output_path, speaker=speaker)
        logger.info(f"多说话人测试 (speaker={speaker}): {success}")
    
    # 测试3: 模拟GUI配置
    logger.info("\n--- 测试3: 模拟GUI配置 ---")
    
    # 模拟GUI中的配置创建过程
    gui_config = {
        'tts_engine': 'piper',
        'language': 'en',
        'sample_rate': 16000,
        'multi_speaker': True,
        'speakers': [0, 25, 50],
        'model_path': 'model/piper-standard/en_GB-vctk-medium.onnx',
        'config_path': 'model/piper-standard/en_GB-vctk-medium.onnx.json'
    }
    
    # 创建TTS配置（模拟修复后的GUI逻辑）
    tts_config3 = TTSConfig(
        engine=gui_config['tts_engine'],
        language=gui_config['language'],
        output_sample_rate=gui_config['sample_rate']
    )
    
    if tts_config3.engine == 'piper':
        if gui_config.get('model_path'):
            tts_config3.piper.model_path = gui_config['model_path']
        if gui_config.get('config_path'):
            tts_config3.piper.config_path = gui_config['config_path']
        
        # 关键修复：设置说话人配置
        tts_config3.piper.multi_speaker = gui_config.get('multi_speaker', False)
        if gui_config.get('speakers'):
            # 设置默认说话人ID为第一个说话人
            default_speaker = gui_config['speakers'][0] if isinstance(gui_config['speakers'], list) else gui_config['speakers']
            tts_config3.piper.speaker_id = int(default_speaker)
            # 设置说话人列表
            if gui_config.get('multi_speaker', False):
                tts_config3.piper.speaker_list = [int(s) for s in gui_config['speakers']]
    
    logger.info(f"GUI模拟配置: multi_speaker={tts_config3.piper.multi_speaker}, speaker_id={tts_config3.piper.speaker_id}, speaker_list={getattr(tts_config3.piper, 'speaker_list', None)}")
    
    tts_generator3 = TTSGenerator(tts_config3)
    
    # 测试第一个说话人（应该是ID=0）
    output_path3 = "debug_output/test_fix_gui_speaker_0.wav"
    success3 = tts_generator3.synthesize("Hello computer", output_path3)
    logger.info(f"GUI模拟测试 (默认说话人): {success3}")
    
    # 测试指定说话人
    for speaker in [0, 25, 50]:
        output_path = f"debug_output/test_fix_gui_speaker_{speaker}.wav"
        success = tts_generator3.synthesize("Hello computer", output_path, speaker=speaker)
        logger.info(f"GUI模拟测试 (speaker={speaker}): {success}")
    
    logger.info("\n=== 测试完成 ===")
    logger.info("请检查 debug_output/ 目录中的音频文件，验证不同说话人的音色是否正确")

if __name__ == "__main__":
    test_speaker_id_fix()