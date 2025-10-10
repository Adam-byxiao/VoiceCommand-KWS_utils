#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新的数据生成逻辑

验证修复后的数据输出逻辑：
- 参数1：positive和negative唤醒词数量n+m
- 参数2：说话人总数：k
- 参数3：数据处理分支数：l
- 预期结果：(n+m)*k*l的音频数据总量
"""

import os
import sys
import json
import tempfile
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator import DataGenerator
from kws_utils.data_generator.data_generator import DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig
from kws_utils.data_generator.noise_augmenter import AugmentationConfig
from kws_utils.utils.logger import setup_logger


def test_data_generation_logic():
    """测试数据生成逻辑"""
    logger = setup_logger("test_data_gen", level="INFO")
    
    # 创建临时输出目录
    with tempfile.TemporaryDirectory() as temp_dir:
        logger.info(f"使用临时目录: {temp_dir}")
        
        # 测试参数
        wake_words = ["hello", "open"]  # n=2 (正样本)
        negative_words = ["close", "stop"]  # m=2 (负样本)
        speakers = ["0", "1"]  # k=2 (说话人数)
        
        # 配置TTS和增强 - 使用Piper TTS引擎
        from kws_utils.utils.config_manager import PiperConfig
        
        tts_config = TTSConfig(
            engine="piper",  # 使用Piper TTS引擎
            output_sample_rate=22050,
            language="en_GB"
        )
        
        # 配置Piper模型
        tts_config.piper = PiperConfig(
            model_path="model/piper-standard/en_GB-vctk-medium.onnx",
            config_path="model/piper-standard/en_GB-vctk-medium.onnx.json",
            speaker_id=0,
            multi_speaker=True
        )
        
        augmentation_config = AugmentationConfig(
            enable_noise=True,
            enable_rir=True,
            enable_speed_change=True,
            enable_pitch_shift=True,
            noise_prob=0.5,
            rir_prob=0.3,
            speed_change_prob=0.3
        )
        
        gen_config = DataGenerationConfig(
            output_dir=temp_dir,
            variations_per_wake_word=1,  # 每个唤醒词1个变体
            max_negative_samples=len(negative_words),
            sample_rate=22050,  # 与Piper VCTK模型采样率保持一致
            tts_config=tts_config,
            augmentation_config=augmentation_config
        )
        
        # 创建数据生成器
        data_generator = DataGenerator(gen_config)
        
        logger.info("开始测试数据生成...")
        logger.info(f"正样本数量(n): {len(wake_words)}")
        logger.info(f"负样本数量(m): {len(negative_words)}")
        logger.info(f"说话人数量(k): {len(speakers)}")
        
        # 获取处理分支数量
        augmentation_branches = data_generator.noise_augmenter.get_augmentation_branches()
        l = len(augmentation_branches)
        logger.info(f"处理分支数量(l): {l}")
        
        # 计算预期数据量
        n_plus_m = len(wake_words) + len(negative_words)
        k = len(speakers)
        expected_total = n_plus_m * k * l
        logger.info(f"预期音频文件总数: ({len(wake_words)}+{len(negative_words)}) * {k} * {l} = {expected_total}")
        
        # 生成完整数据集
        try:
            # 先单独测试正样本生成
            logger.info("开始单独测试正样本生成...")
            positive_samples = data_generator.generate_positive_samples(wake_words, speakers)
            logger.info(f"正样本生成结果: {len(positive_samples)} 个样本")
            
            # 如果正样本生成失败，记录详细信息
            if len(positive_samples) == 0:
                logger.error("正样本生成失败，没有生成任何样本")
                # 检查TTS生成器状态
                logger.info(f"TTS引擎: {data_generator.tts_generator.config.engine}")
                logger.info(f"可用说话人: {data_generator.tts_generator.get_available_speakers()}")
            
            dataset_path = data_generator.generate_complete_dataset(
                wake_words=wake_words,
                negative_texts=negative_words,
                speakers=speakers,
                enable_advanced_effects=True
            )
            
            logger.info(f"数据集生成完成: {dataset_path}")
            
            # 验证结果
            verify_generation_results(temp_dir, expected_total, logger)
            
        except Exception as e:
            logger.error(f"数据生成失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    return True


def verify_generation_results(output_dir: str, expected_total: int, logger):
    """验证生成结果"""
    logger.info("验证生成结果...")
    
    # 统计生成的音频文件
    audio_files = []
    for root, dirs, files in os.walk(output_dir):
        for file in files:
            if file.endswith('.wav'):
                audio_files.append(os.path.join(root, file))
    
    actual_total = len(audio_files)
    logger.info(f"实际生成音频文件数: {actual_total}")
    logger.info(f"预期音频文件数: {expected_total}")
    
    # 检查文件命名
    logger.info("检查文件命名规则...")
    naming_patterns = {
        'pos_': 0,  # 正样本
        'neg_': 0,  # 负样本
    }
    
    for audio_file in audio_files[:10]:  # 只检查前10个文件
        filename = os.path.basename(audio_file)
        logger.info(f"文件名示例: {filename}")
        
        for pattern in naming_patterns:
            if pattern in filename:
                naming_patterns[pattern] += 1
    
    logger.info(f"文件命名统计: {naming_patterns}")
    
    # 检查元数据文件
    metadata_file = os.path.join(output_dir, "dataset_metadata.json")
    if os.path.exists(metadata_file):
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        logger.info("元数据信息:")
        if 'data_volume_calculation' in metadata:
            calc = metadata['data_volume_calculation']
            logger.info(f"  - 正样本数(n): {calc.get('positive_samples_n', 'N/A')}")
            logger.info(f"  - 负样本数(m): {calc.get('negative_samples_m', 'N/A')}")
            logger.info(f"  - 说话人数(k): {calc.get('speakers_k', 'N/A')}")
            logger.info(f"  - 处理分支数(l): {calc.get('processing_branches_l', 'N/A')}")
            logger.info(f"  - 预期总数: {calc.get('expected_total', 'N/A')}")
            logger.info(f"  - 实际总数: {calc.get('actual_total', 'N/A')}")
        
        if 'processing_branches' in metadata:
            logger.info(f"  - 处理分支: {len(metadata['processing_branches'])} 个")
            for i, branch in enumerate(metadata['processing_branches'][:5]):
                logger.info(f"    {i+1}. {branch['name']}: {branch['description']}")
    
    # 验证结果
    if actual_total == expected_total:
        logger.info("✅ 数据量验证通过！")
    else:
        logger.warning(f"⚠️ 数据量不匹配！预期{expected_total}，实际{actual_total}")
    
    return actual_total == expected_total


if __name__ == "__main__":
    print("开始测试新的数据生成逻辑...")
    success = test_data_generation_logic()
    
    if success:
        print("\n✅ 测试完成！新的数据生成逻辑工作正常。")
    else:
        print("\n❌ 测试失败！需要进一步调试。")
        sys.exit(1)