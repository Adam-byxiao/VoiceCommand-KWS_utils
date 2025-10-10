#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 'hey vibe' 数据集

唤醒词: 'hey vibe'
负样本: 'hey, five'
说话人: 1-10号
音频效果: 升降调[-1,0,1]
预期: 30正样本 + 30负样本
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


def generate_hey_vibe_dataset():
    """生成 hey vibe 数据集"""
    logger = setup_logger("hey_vibe_gen", level="INFO")
    
    # 设置输出目录
    output_directory = "./generated_datasets/hey_vibe_dataset"
    
    # 创建输出目录（如果不存在）
    os.makedirs(output_directory, exist_ok=True)
    logger.info(f"数据将保存到: {os.path.abspath(output_directory)}")
    
    # 定义唤醒词和负样本词
    wake_words = ["hey vibe"]  # 1个唤醒词
    negative_words = ["hey, five"]  # 1个负样本词
    speakers = ["0", "25", "50"]  # 使用VCTK数据集中的有效说话人ID（只用3个说话人进行测试）
    
    logger.info(f"唤醒词: {wake_words}")
    logger.info(f"负样本词: {negative_words}")
    logger.info(f"说话人数量: {len(speakers)} 个")
    
    # 配置Piper模型
    piper_config = PiperConfig(
        model_path="f:\\python\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx",
        config_path="f:\\python\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json",
        speaker_id=0,  # 默认说话人
        multi_speaker=True  # VCTK是多说话人模型
    )
    
    # 配置TTS引擎 - 使用Piper TTS
    tts_config = TTSConfig(
        engine="piper",  # 使用Piper TTS
        piper=piper_config,
        output_sample_rate=22050,
        language="en"
    )
    
    # 配置音频增强 - 禁用所有增强以获得纯净的TTS输出
    augmentation_config = AugmentationConfig(
        enable_noise=False,
        enable_rir=False,
        enable_speed_change=False,
        enable_pitch_shift=False,
        enable_compression=False,
        noise_prob=0.0,
        rir_prob=0.0,
        speed_change_prob=0.0
    )
    
    # 配置数据生成 - 单说话人模型，通过音频增强创建变化
    gen_config = DataGenerationConfig(
        output_dir=output_directory,
        variations_per_wake_word=1,   # 每个唤醒词1个基础变体
        augmentations_per_sample=1,   # 每个样本1个增强版本
        max_negative_samples=len(negative_words),
        sample_rate=22050,  # 与TTS输出采样率保持一致
        tts_config=tts_config,
        augmentation_config=augmentation_config
    )
    
    # 创建数据生成器
    data_generator = DataGenerator(gen_config)
    
    try:
        logger.info("开始生成 hey vibe 数据集...")
        
        # 计算预期的文件数量
        # 正样本: 1个唤醒词 × 3个说话人 × 1个基础变体 = 3个基础样本
        # 负样本: 1个负样本词 × 3个说话人 × 1个基础变体 = 3个基础样本
        # 总计: 6个基础样本
        # 经过数据增强后: 6个基础样本 × 1个增强分支(仅原始) = 6个最终样本
        
        # 基础样本数量（未增强前）
        expected_positive_base = len(wake_words) * len(speakers) * 1  # 1个基础变体
        expected_negative_base = len(negative_words) * len(speakers) * 1  # 1个基础变体
        expected_total_base = expected_positive_base + expected_negative_base
        
        # 增强后样本数量（假设4个增强分支：原始+高音调+低音调+原始）
        expected_positive = expected_positive_base * 4
        expected_negative = expected_negative_base * 4
        expected_total = expected_positive + expected_negative
        
        logger.info(f"预期正样本数量: {expected_positive}")
        logger.info(f"预期负样本数量: {expected_negative}")
        logger.info(f"预期总文件数量: {expected_total}")
        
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
        logger.info(f"🎵 实际生成了 {len(audio_files)} 个音频文件")
        
        # 按类型统计文件
        pos_files = [f for f in audio_files if f.name.startswith("pos_")]
        neg_files = [f for f in audio_files if f.name.startswith("neg_")]
        
        logger.info(f"   - 正样本: {len(pos_files)} 个")
        logger.info(f"   - 负样本: {len(neg_files)} 个")
        
        # 验证数量是否符合预期
        if len(pos_files) == expected_positive and len(neg_files) == expected_negative:
            logger.info("🎯 生成数量完全符合预期！")
        else:
            logger.warning(f"⚠️ 生成数量与预期不符：")
            logger.warning(f"   预期正样本: {expected_positive}, 实际: {len(pos_files)}")
            logger.warning(f"   预期负样本: {expected_negative}, 实际: {len(neg_files)}")
        
        # 显示一些文件名示例
        if pos_files:
            logger.info(f"正样本示例: {pos_files[0].name}")
            if len(pos_files) > 1:
                logger.info(f"正样本示例: {pos_files[1].name}")
        if neg_files:
            logger.info(f"负样本示例: {neg_files[0].name}")
            if len(neg_files) > 1:
                logger.info(f"负样本示例: {neg_files[1].name}")
        
        # 按升降调类型统计
        pitch_high_files = [f for f in audio_files if "pitch_high" in f.name]
        pitch_low_files = [f for f in audio_files if "pitch_low" in f.name]
        original_files = [f for f in audio_files if "original" in f.name]
        
        logger.info(f"📊 按升降调类型统计:")
        logger.info(f"   - 原始音调: {len(original_files)} 个")
        logger.info(f"   - 高音调: {len(pitch_high_files)} 个")
        logger.info(f"   - 低音调: {len(pitch_low_files)} 个")
            
        return True
        
    except Exception as e:
        logger.error(f"❌ 数据生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 开始生成 hey vibe 数据集...")
    print("📋 配置信息:")
    print("   - 唤醒词: 'hey vibe'")
    print("   - 负样本: 'hey, five'")
    print("   - 说话人: 0, 25, 50 (共3个)")
    print("   - 音频效果: 禁用所有增强，仅原始音频")
    print("   - 预期: 3正样本 + 3负样本 = 6个文件")
    print()
    
    success = generate_hey_vibe_dataset()
    
    if success:
        print("\n🎉 hey vibe 数据集生成完成！")
        print("📂 请查看 './generated_datasets/hey_vibe_dataset' 目录")
    else:
        print("\n💥 数据生成失败！")
        sys.exit(1)