#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据生成到自定义目录示例

这个脚本展示如何将生成的语音数据保存到指定的输出目录
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator import DataGenerator
from kws_utils.data_generator.data_generator import DataGenerationConfig
from kws_utils.data_generator.noise_augmenter import AugmentationConfig
from kws_utils.utils.config_manager import TTSConfig, PiperConfig
from kws_utils.utils.logger import setup_logger


def generate_data_to_custom_directory():
    """生成数据到自定义目录"""
    logger = setup_logger("custom_data_gen", level="INFO")
    
    # 设置输出目录 - 用户可以修改这个路径
    output_directory = "./generated_datasets/my_kws_dataset"
    
    # 创建输出目录（如果不存在）
    os.makedirs(output_directory, exist_ok=True)
    logger.info(f"数据将保存到: {os.path.abspath(output_directory)}")
    
    # 定义唤醒词和负样本词
    wake_words = ["hello", "open", "start"]  # 你的唤醒词
    negative_words = ["close", "stop", "end", "cancel"]  # 负样本词
    speakers = ["0", "1", "2"]  # 说话人ID
    
    # 配置Piper模型
    piper_config = PiperConfig(
        model_path="f:\\python\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx",
        config_path="f:\\python\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json",
        speaker_id=0,  # 默认说话人
        multi_speaker=True  # VCTK是多说话人模型
    )
    
    # 配置Piper TTS
    tts_config = TTSConfig(
        engine="piper",
        piper=piper_config,
        output_sample_rate=22050,
        language="en_GB"
    )
    
    # 配置音频增强
    augmentation_config = AugmentationConfig(
        enable_noise=True,
        enable_rir=True,
        enable_speed_change=True,
        enable_pitch_shift=True,
        noise_prob=0.5,
        rir_prob=0.3,
        speed_change_prob=0.3
    )
    
    # 配置数据生成
    gen_config = DataGenerationConfig(
        output_dir=output_directory,  # 指定输出目录
        variations_per_wake_word=2,   # 每个唤醒词生成2个变体
        max_negative_samples=len(negative_words),
        sample_rate=22050,
        tts_config=tts_config,
        augmentation_config=augmentation_config
    )
    
    # 创建数据生成器
    data_generator = DataGenerator(gen_config)
    
    try:
        logger.info("开始生成数据集...")
        logger.info(f"唤醒词: {wake_words}")
        logger.info(f"负样本词: {negative_words}")
        logger.info(f"说话人: {speakers}")
        
        # 生成完整数据集
        dataset_path = data_generator.generate_complete_dataset(
            wake_words=wake_words,
            negative_texts=negative_words,
            speakers=speakers,
            enable_advanced_effects=True
        )
        
        logger.info(f"✅ 数据集生成完成！")
        logger.info(f"📁 数据保存位置: {os.path.abspath(dataset_path)}")
        
        # 显示生成的文件统计 - 在输出目录中递归搜索所有WAV文件
        audio_files = list(Path(output_directory).glob("**/*.wav"))
        logger.info(f"🎵 总共生成了 {len(audio_files)} 个音频文件")
        
        # 按类型统计文件
        pos_files = [f for f in audio_files if f.name.startswith("pos_")]
        neg_files = [f for f in audio_files if f.name.startswith("neg_")]
        
        logger.info(f"   - 正样本: {len(pos_files)} 个")
        logger.info(f"   - 负样本: {len(neg_files)} 个")
        
        # 显示一些文件名示例
        if pos_files:
            logger.info(f"正样本示例: {pos_files[0].name}")
        if neg_files:
            logger.info(f"负样本示例: {neg_files[0].name}")
            
        return True
        
    except Exception as e:
        logger.error(f"❌ 数据生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 开始生成数据到自定义目录...")
    success = generate_data_to_custom_directory()
    
    if success:
        print("\n🎉 数据生成完成！")
        print("📂 请查看 './generated_datasets/my_kws_dataset' 目录")
    else:
        print("\n💥 数据生成失败！")
        sys.exit(1)