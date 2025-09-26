#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实音频处理示例

此示例展示如何使用真实音频处理工作流对输入的音频文件应用各种音频效果
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from real_audio_processor import RealAudioProcessor

def setup_logging():
    """
    设置日志
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('real_audio_example.log', encoding='utf-8')
        ]
    )
    return logging.getLogger(__name__)

def example_single_file_processing():
    """
    示例1: 单文件处理
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 示例1: 单文件处理 ===")
    
    # 创建处理器
    processor = RealAudioProcessor("configs/real_audio_config.yaml")
    
    # 假设我们有一个测试音频文件
    input_file = "test_output/advanced_effects/positive/wake_word_0000.wav"
    output_dir = "output/real_audio_example/single_file"
    
    if not os.path.exists(input_file):
        logger.warning(f"测试文件不存在: {input_file}")
        logger.info("请先运行 test_advanced_effects.py 生成测试文件")
        return
    
    # 处理单个文件，应用所有效果
    results = processor.process_single_audio(
        input_path=input_file,
        output_dir=output_dir,
        effect_types=["speed", "pitch", "reverb", "echo", "noise"]
    )
    
    # 打印结果
    logger.info("处理结果:")
    for effect_type, files in results.items():
        logger.info(f"  {effect_type}: {len(files)} 个文件")
        for file_path in files[:2]:  # 只显示前2个文件
            logger.info(f"    - {os.path.basename(file_path)}")
        if len(files) > 2:
            logger.info(f"    ... 还有 {len(files) - 2} 个文件")

def example_custom_parameters():
    """
    示例2: 自定义参数处理
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 示例2: 自定义参数处理 ===")
    
    # 创建处理器
    processor = RealAudioProcessor("configs/real_audio_config.yaml")
    
    # 测试文件
    input_file = "test_output/advanced_effects/positive/wake_word_0001.wav"
    output_dir = "output/real_audio_example/custom_params"
    
    if not os.path.exists(input_file):
        logger.warning(f"测试文件不存在: {input_file}")
        return
    
    # 自定义参数
    custom_params = {
        "speed_factors": [0.8, 0.9, 1.1, 1.2],  # 自定义速度因子
        "pitch_shifts": [-3.0, -1.5, 1.5, 3.0],  # 自定义音调偏移
        "reverb_configs": [
            {"reverb_type": "room", "wet_level": 0.1, "room_size": 0.2},
            {"reverb_type": "hall", "wet_level": 0.5, "room_size": 0.9}
        ],
        "echo_configs": [
            {"delay": 0.1, "decay": 0.2},
            {"delay": 0.4, "decay": 0.6}
        ],
        "noise_configs": [
            {"noise_type": "white", "snr_db": 20.0},
            {"noise_type": "pink", "snr_db": 8.0}
        ]
    }
    
    # 处理文件
    results = processor.process_single_audio(
        input_path=input_file,
        output_dir=output_dir,
        effect_types=["speed", "pitch", "reverb", "echo", "noise"],
        custom_params=custom_params
    )
    
    # 打印结果
    logger.info("自定义参数处理结果:")
    for effect_type, files in results.items():
        logger.info(f"  {effect_type}: {len(files)} 个文件")

def example_batch_processing():
    """
    示例3: 批量处理
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 示例3: 批量处理 ===")
    
    # 创建处理器
    processor = RealAudioProcessor("configs/real_audio_config.yaml")
    
    # 批量处理目录
    input_dir = "test_output/advanced_effects/positive"
    output_dir = "output/real_audio_example/batch_processing"
    
    if not os.path.exists(input_dir):
        logger.warning(f"输入目录不存在: {input_dir}")
        return
    
    # 批量处理（只处理前3个文件以节省时间）
    results = processor.process_batch_audio(
        input_dir=input_dir,
        output_dir=output_dir,
        effect_types=["speed", "pitch"],  # 只应用速度和音调效果
        file_pattern="wake_word_000[0-2].wav"  # 只处理前3个文件
    )
    
    # 打印结果
    logger.info(f"批量处理完成，处理了 {len(results)} 个文件")
    for input_file, file_results in results.items():
        logger.info(f"  {os.path.basename(input_file)}:")
        total_generated = sum(len(files) for files in file_results.values())
        logger.info(f"    生成了 {total_generated} 个文件")

def example_selective_effects():
    """
    示例4: 选择性效果应用
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 示例4: 选择性效果应用 ===")
    
    # 创建处理器
    processor = RealAudioProcessor("configs/real_audio_config.yaml")
    
    # 测试文件
    input_file = "test_output/advanced_effects/positive/wake_word_0002.wav"
    
    if not os.path.exists(input_file):
        logger.warning(f"测试文件不存在: {input_file}")
        return
    
    # 分别应用不同的效果组合
    effect_combinations = [
        (["speed"], "speed_only"),
        (["pitch"], "pitch_only"),
        (["reverb", "echo"], "spatial_effects"),
        (["noise"], "noise_only"),
        (["speed", "pitch", "noise"], "combined_effects")
    ]
    
    for effects, folder_name in effect_combinations:
        output_dir = f"output/real_audio_example/selective/{folder_name}"
        
        logger.info(f"应用效果: {', '.join(effects)}")
        
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=effects
        )
        
        total_files = sum(len(files) for files in results.values())
        logger.info(f"  生成了 {total_files} 个文件")

def example_quality_comparison():
    """
    示例5: 质量对比分析
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 示例5: 质量对比分析 ===")
    
    # 创建处理器
    processor = RealAudioProcessor("configs/real_audio_config.yaml")
    
    # 测试文件
    input_file = "test_output/advanced_effects/positive/wake_word_0000.wav"
    output_dir = "output/real_audio_example/quality_comparison"
    
    if not os.path.exists(input_file):
        logger.warning(f"测试文件不存在: {input_file}")
        return
    
    # 应用不同强度的效果
    intensity_configs = {
        "light": {
            "speed_factors": [0.95, 1.05],
            "pitch_shifts": [-1.0, 1.0],
            "noise_configs": [{"noise_type": "white", "snr_db": 20.0}]
        },
        "medium": {
            "speed_factors": [0.9, 1.1],
            "pitch_shifts": [-2.0, 2.0],
            "noise_configs": [{"noise_type": "pink", "snr_db": 15.0}]
        },
        "heavy": {
            "speed_factors": [0.8, 1.2],
            "pitch_shifts": [-3.0, 3.0],
            "noise_configs": [{"noise_type": "environmental", "snr_db": 10.0}]
        }
    }
    
    for intensity, params in intensity_configs.items():
        intensity_output_dir = os.path.join(output_dir, intensity)
        
        logger.info(f"应用 {intensity} 强度效果")
        
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=intensity_output_dir,
            effect_types=["speed", "pitch", "noise"],
            custom_params=params
        )
        
        total_files = sum(len(files) for files in results.values())
        logger.info(f"  {intensity} 强度生成了 {total_files} 个文件")

def main():
    """
    主函数
    """
    logger = setup_logging()
    logger.info("开始真实音频处理示例")
    
    try:
        # 创建输出目录
        os.makedirs("output/real_audio_example", exist_ok=True)
        
        # 运行各个示例
        example_single_file_processing()
        example_custom_parameters()
        example_batch_processing()
        example_selective_effects()
        example_quality_comparison()
        
        logger.info("所有示例完成！")
        logger.info("检查 output/real_audio_example/ 目录查看生成的音频文件")
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()