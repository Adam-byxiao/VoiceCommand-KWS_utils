#!/usr/bin/env python3
"""
调试说话人ID传递问题的脚本
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.tts_generator import TTSGenerator, TTSConfig
from kws_utils.utils.logger import setup_logger

def test_speaker_id_passing():
    """测试说话人ID的传递"""
    logger = setup_logger("debug_speaker", level="DEBUG")
    
    # 创建TTS配置
    tts_config = TTSConfig()
    tts_config.engine = "piper"
    tts_config.piper.model_path = "model/piper-standard/en_GB-vctk-medium.onnx"
    tts_config.piper.config_path = "model/piper-standard/en_GB-vctk-medium.onnx.json"
    tts_config.piper.speaker_id = 25  # 设置默认说话人ID
    
    logger.info(f"TTS配置中的speaker_id: {tts_config.piper.speaker_id}")
    
    # 创建TTS生成器
    tts_generator = TTSGenerator(tts_config)
    
    # 测试1: 直接调用synthesize方法，不传speaker参数
    logger.info("=== 测试1: 不传speaker参数 ===")
    output_path1 = "debug_output/test1_no_speaker.wav"
    os.makedirs(os.path.dirname(output_path1), exist_ok=True)
    success1 = tts_generator.synthesize("Hello world", output_path1)
    logger.info(f"测试1结果: {success1}")
    
    # 测试2: 传递speaker=25
    logger.info("=== 测试2: 传递speaker=25 ===")
    output_path2 = "debug_output/test2_speaker_25.wav"
    success2 = tts_generator.synthesize("Hello world", output_path2, speaker=25)
    logger.info(f"测试2结果: {success2}")
    
    # 测试3: 传递speaker="25"（字符串）
    logger.info("=== 测试3: 传递speaker='25' ===")
    output_path3 = "debug_output/test3_speaker_str_25.wav"
    success3 = tts_generator.synthesize("Hello world", output_path3, speaker="25")
    logger.info(f"测试3结果: {success3}")
    
    # 测试4: 使用generate_wake_words方法，传递speakers=[25]
    logger.info("=== 测试4: generate_wake_words with speakers=[25] ===")
    output_dir4 = "debug_output/test4_wake_words"
    results4 = tts_generator.generate_wake_words(
        wake_words=["Hello world"],
        output_dir=output_dir4,
        speakers=[25],
        variations_per_word=1
    )
    logger.info(f"测试4结果: {results4}")
    
    # 测试5: 使用generate_wake_words方法，传递speakers=["25"]
    logger.info("=== 测试5: generate_wake_words with speakers=['25'] ===")
    output_dir5 = "debug_output/test5_wake_words_str"
    results5 = tts_generator.generate_wake_words(
        wake_words=["Hello world"],
        output_dir=output_dir5,
        speakers=["25"],
        variations_per_word=1
    )
    logger.info(f"测试5结果: {results5}")
    
    # 测试6: 使用generate_wake_words方法，不传speakers参数
    logger.info("=== 测试6: generate_wake_words without speakers ===")
    output_dir6 = "debug_output/test6_wake_words_no_speakers"
    results6 = tts_generator.generate_wake_words(
        wake_words=["Hello world"],
        output_dir=output_dir6,
        variations_per_word=1
    )
    logger.info(f"测试6结果: {results6}")

if __name__ == "__main__":
    test_speaker_id_passing()