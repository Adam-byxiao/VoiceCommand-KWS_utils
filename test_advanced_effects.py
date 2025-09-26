#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级音频效果测试脚本

此脚本用于测试新增的高级音频效果功能，包括：
1. 变速效果
2. 音调变化
3. 混响效果
4. 回声效果
5. 高级噪声
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig
from kws_utils.data_generator.noise_augmenter import AugmentationConfig
from kws_utils.utils.config_manager import ConfigManager

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('test_advanced_effects.log')
        ]
    )
    return logging.getLogger(__name__)

def test_basic_generation():
    """测试基本音频生成"""
    logger = logging.getLogger(__name__)
    logger.info("开始测试基本音频生成...")
    
    try:
        # 加载配置
        config_manager = ConfigManager()
        config_dict = config_manager.load_config("configs/default_config.yaml")
        
        # 创建TTS配置
        tts_config = TTSConfig(
            engine="piper",
            model_path="model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx",
            config_path="model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx.json",
            sample_rate=16000,
            speaker_id=0
        )
        
        # 创建增强配置
        augmentation_config = AugmentationConfig(
            noise_dir="data/noise",
            rir_dir="data/rir",
            speed_range=(0.8, 1.2),
            pitch_range=(-3, 3),
            sample_rate=16000
        )
        
        # 创建数据生成配置
        data_config = DataGenerationConfig(
            output_dir="test_output/advanced_effects",
            tts_config=tts_config,
            augmentation_config=augmentation_config,
            sample_rate=16000,
            augmentations_per_sample=2
        )
        
        # 创建数据生成器
        generator = DataGenerator(data_config)
        
        # 测试唤醒词
        wake_words = ["hello world", "wake up", "hey assistant"]
        
        # 生成基本样本
        logger.info("生成正样本...")
        positive_samples = generator.generate_positive_samples(wake_words)
        logger.info(f"生成了 {len(positive_samples)} 个正样本")
        
        return positive_samples, generator
        
    except Exception as e:
        logger.error(f"基本音频生成测试失败: {e}")
        raise

def test_advanced_effects(samples, generator):
    """测试高级音频效果"""
    logger = logging.getLogger(__name__)
    logger.info("开始测试高级音频效果...")
    
    try:
        # 测试所有效果类型
        effect_types = ["speed", "pitch", "reverb", "echo", "noise"]
        
        for effect_type in effect_types:
            logger.info(f"测试 {effect_type} 效果...")
            
            # 应用单一效果类型
            enhanced_samples = generator.apply_advanced_effects(
                samples[:2],  # 只测试前2个样本
                effect_types=[effect_type]
            )
            
            logger.info(f"{effect_type} 效果生成了 {len(enhanced_samples)} 个增强样本")
        
        # 测试所有效果组合
        logger.info("测试所有效果组合...")
        all_enhanced_samples = generator.apply_advanced_effects(
            samples[:1],  # 只测试1个样本
            effect_types=effect_types
        )
        
        logger.info(f"所有效果组合生成了 {len(all_enhanced_samples)} 个增强样本")
        
        return all_enhanced_samples
        
    except Exception as e:
        logger.error(f"高级音频效果测试失败: {e}")
        raise

def test_complete_dataset_generation():
    """测试完整数据集生成（包含高级效果）"""
    logger = logging.getLogger(__name__)
    logger.info("开始测试完整数据集生成...")
    
    try:
        # 加载配置
        config_manager = ConfigManager()
        config_dict = config_manager.load_config("configs/default_config.yaml")
        
        # 创建TTS配置
        tts_config = TTSConfig(
            engine="piper",
            model_path="model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx",
            config_path="model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx.json",
            sample_rate=16000,
            speaker_id=0
        )
        
        # 创建增强配置
        augmentation_config = AugmentationConfig(
            noise_dir="data/noise",
            rir_dir="data/rir",
            speed_range=(0.8, 1.2),
            pitch_range=(-3, 3),
            sample_rate=16000
        )
        
        # 创建数据生成配置
        data_config = DataGenerationConfig(
            output_dir="test_output/complete_dataset",
            tts_config=tts_config,
            augmentation_config=augmentation_config,
            sample_rate=16000,
            augmentations_per_sample=1  # 减少增强数量以加快测试
        )
        
        # 创建数据生成器
        generator = DataGenerator(data_config)
        
        # 测试唤醒词和负样本文本
        wake_words = ["hello world", "wake up"]
        negative_texts = ["this is not a wake word", "random speech"]
        
        # 生成完整数据集（启用高级效果）
        logger.info("生成完整数据集（启用高级效果）...")
        dataset_file = generator.generate_complete_dataset(
            wake_words=wake_words,
            negative_texts=negative_texts,
            enable_advanced_effects=True
        )
        
        # 读取数据集信息
        import json
        info_path = os.path.join(data_config.output_dir, "dataset_info.json")
        if os.path.exists(info_path):
            with open(info_path, 'r', encoding='utf-8') as f:
                dataset_info = json.load(f)
        else:
            dataset_info = {"message": "Dataset generated successfully", "file": dataset_file}
        
        logger.info("数据集生成完成！")
        if 'total_samples' in dataset_info:
            logger.info(f"总样本数: {dataset_info.get('total_samples', 'N/A')}")
            logger.info(f"正样本数: {dataset_info.get('positive_samples', 'N/A')}")
            logger.info(f"负样本数: {dataset_info.get('negative_samples', 'N/A')}")
            logger.info(f"增强样本数: {dataset_info.get('augmented_samples', 'N/A')}")
            logger.info(f"效果增强样本数: {dataset_info.get('effect_enhanced_samples', 'N/A')}")
        else:
            logger.info(f"数据集文件: {dataset_info.get('file', dataset_file)}")
            logger.info(f"消息: {dataset_info.get('message', '生成完成')}")
        
        return dataset_info
        
    except Exception as e:
        logger.error(f"完整数据集生成测试失败: {e}")
        raise

def main():
    """主函数"""
    logger = setup_logging()
    logger.info("开始高级音频效果测试")
    
    try:
        # 创建输出目录
        os.makedirs("test_output", exist_ok=True)
        
        # 测试1: 基本音频生成
        logger.info("=== 测试1: 基本音频生成 ===")
        samples, generator = test_basic_generation()
        
        # 测试2: 高级音频效果
        logger.info("=== 测试2: 高级音频效果 ===")
        enhanced_samples = test_advanced_effects(samples, generator)
        
        # 测试3: 完整数据集生成
        logger.info("=== 测试3: 完整数据集生成 ===")
        dataset_info = test_complete_dataset_generation()
        
        logger.info("所有测试完成！")
        logger.info("检查 test_output/ 目录查看生成的音频文件")
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()