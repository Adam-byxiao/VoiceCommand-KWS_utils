#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Piper TTS (VITS2) 示例脚本
========================

演示如何使用Piper TTS引擎进行语音合成，包括：
- 基本的文本转语音
- 多说话人语音生成
- 批量语音合成
- 不同参数设置的效果
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.tts_generator import TTSGenerator, TTSConfig
from kws_utils.utils.config_manager import ConfigManager
from kws_utils.utils.logger import setup_logger


def main():
    """主函数"""
    # 设置日志
    logger = setup_logger("piper_tts_example", "logs/piper_tts_example.log")
    logger.info("开始Piper TTS示例")
    
    # 创建输出目录
    output_dir = "output/piper_tts_example"
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # 示例1: 使用默认配置
        logger.info("=== 示例1: 使用默认Piper TTS配置 ===")
        config_manager = ConfigManager()
        config = config_manager.load_config("configs/default_config.yaml")
        
        # 创建TTS配置 - 使用正确的Piper VCTK模型路径
        from kws_utils.utils.config_manager import PiperConfig
        
        piper_config = PiperConfig(
            model_path="model/piper-standard/en_GB-vctk-medium.onnx",
            config_path="model/piper-standard/en_GB-vctk-medium.onnx.json",
            speaker_id=0,
            multi_speaker=True
        )
        
        tts_config = TTSConfig()
        tts_config.engine = "piper"
        tts_config.piper = piper_config
        tts_config.output_sample_rate = 22050  # VCTK模型的采样率
        
        # 创建TTS生成器
        tts_generator = TTSGenerator(tts_config)
        
        # 合成单个文本
        test_text = "Hello, this is a test of Piper TTS synthesis."
        output_path = os.path.join(output_dir, "basic_example.wav")
        
        success = tts_generator.synthesize(test_text, output_path)
        if success:
            logger.info(f"基本合成成功: {output_path}")
        else:
            logger.error("基本合成失败")
        
        # 示例2: 多说话人测试
        logger.info("=== 示例2: 多说话人语音合成 ===")
        
        speakers_to_test = [0, 25, 50, 75, 100]  # 测试不同的说话人ID (VCTK模型支持0-108)
        test_text = "This is speaker number {speaker_id} speaking."
        
        for speaker_id in speakers_to_test:
            # 更新说话人配置
            tts_config.piper.speaker_id = speaker_id
            tts_generator = TTSGenerator(tts_config)
            
            # 合成语音
            speaker_text = test_text.format(speaker_id=speaker_id)
            output_path = os.path.join(output_dir, f"speaker_{speaker_id:03d}.wav")
            
            success = tts_generator.synthesize(speaker_text, output_path)
            if success:
                logger.info(f"说话人 {speaker_id} 合成成功: {output_path}")
            else:
                logger.error(f"说话人 {speaker_id} 合成失败")
        
        # 示例3: 不同语速设置
        logger.info("=== 示例3: 不同语速设置效果 ===")
        
        test_text = "This demonstrates different speech speed settings."
        
        # 测试不同的语速值
        speed_values = [0.8, 1.0, 1.2, 1.5]
        for speed in speed_values:
            tts_config.speed = speed
            tts_config.piper.speaker_id = 0
            tts_generator = TTSGenerator(tts_config)
            
            output_path = os.path.join(output_dir, f"speed_{speed:.1f}.wav")
            success = tts_generator.synthesize(test_text, output_path)
            if success:
                logger.info(f"语速 {speed} 合成成功: {output_path}")
            else:
                logger.error(f"语速 {speed} 合成失败")
        
        # 示例4: 批量合成
        logger.info("=== 示例4: 批量语音合成 ===")
        
        # 重置配置
        tts_config.speed = 1.0
        tts_config.piper.speaker_id = 0
        tts_generator = TTSGenerator(tts_config)
        
        # 准备批量文本
        batch_texts = [
            "Wake up assistant",
            "Hello computer",
            "Hey there",
            "Good morning",
            "Start listening"
        ]
        
        batch_output_dir = os.path.join(output_dir, "batch")
        
        results = tts_generator.batch_synthesize(
            texts=batch_texts,
            output_dir=batch_output_dir,
            filename_prefix="wake_word"
        )
        
        logger.info(f"批量合成完成，成功: {len([r for r in results if r['success']])}/{len(results)}")
        
        # 示例5: KWS唤醒词生成
        logger.info("=== 示例5: KWS唤醒词数据生成 ===")
        
        wake_words = ["hey assistant", "wake up", "hello computer"]
        kws_output_dir = os.path.join(output_dir, "kws_data")
        
        # 为每个唤醒词生成多个变体
        kws_results = tts_generator.generate_wake_words(
            wake_words=wake_words,
            output_dir=kws_output_dir,
            speakers=[0, 25, 50, 75, 100],  # 使用5个不同说话人 (VCTK模型支持0-108)
            variations_per_word=3
        )
        
        logger.info(f"KWS数据生成完成: {kws_results}")
        
        # 生成报告
        generate_report(output_dir, logger)
        
    except Exception as e:
        logger.error(f"示例执行失败: {e}")
        raise
    
    logger.info("Piper TTS示例完成")


def generate_report(output_dir: str, logger):
    """生成测试报告"""
    report_path = os.path.join(output_dir, "synthesis_report.txt")
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("Piper TTS 语音合成报告\n")
        f.write("=" * 50 + "\n\n")
        
        # 统计生成的文件
        audio_files = []
        for root, dirs, files in os.walk(output_dir):
            for file in files:
                if file.endswith('.wav'):
                    audio_files.append(os.path.join(root, file))
        
        f.write(f"总共生成音频文件: {len(audio_files)}\n\n")
        
        f.write("生成的文件列表:\n")
        for audio_file in sorted(audio_files):
            rel_path = os.path.relpath(audio_file, output_dir)
            file_size = os.path.getsize(audio_file)
            f.write(f"  - {rel_path} ({file_size} bytes)\n")
        
        f.write("\n模型信息:\n")
        f.write("  - 模型: vits-piper-en_US-libritts_r-medium\n")
        f.write("  - 语言: English (US)\n")
        f.write("  - 说话人数量: 904\n")
        f.write("  - 质量: Medium\n")
        f.write("  - 采样率: 22,050 Hz\n")
        
        f.write("\n使用说明:\n")
        f.write("  1. 基本合成: basic_example.wav\n")
        f.write("  2. 多说话人: speaker_*.wav\n")
        f.write("  3. 参数测试: noise_scale_*.wav, length_scale_*.wav\n")
        f.write("  4. 批量合成: batch/wake_word_*.wav\n")
        f.write("  5. KWS数据: kws_data/*/\n")
    
    logger.info(f"报告已生成: {report_path}")


if __name__ == "__main__":
    main()