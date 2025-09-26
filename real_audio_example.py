#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实音频处理器使用示例

演示如何使用真实音频处理器对真实音频文件应用各种音频效果
"""

import os
import sys
import logging
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from real_audio_processor import RealAudioProcessor

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def example_single_file_processing():
    """
    示例1: 单文件处理
    """
    logger = logging.getLogger(__name__)
    logger.info("\n" + "=" * 60)
    logger.info("示例1: 单文件音频处理")
    logger.info("=" * 60)
    
    # 初始化处理器
    processor = RealAudioProcessor()
    
    # 假设你有一个音频文件
    input_file = "path/to/your/audio.wav"  # 请替换为实际的音频文件路径
    output_dir = "output/single_file"
    
    # 如果没有真实音频文件，创建一个示例
    if not os.path.exists(input_file):
        logger.info("未找到输入音频文件，跳过此示例")
        logger.info("请将 input_file 变量设置为实际的音频文件路径")
        return
    
    try:
        # 处理音频文件，应用所有效果
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=["speed", "pitch", "reverb", "echo", "noise"]
        )
        
        # 显示结果
        logger.info("处理完成！生成的文件：")
        for effect_type, files in results.items():
            logger.info(f"  {effect_type}: {len(files)} 个文件")
            for file_path in files:
                logger.info(f"    - {os.path.basename(file_path)}")
        
        # 生成处理报告
        report_path = os.path.join(output_dir, "processing_report.json")
        processor.generate_processing_report({input_file: results}, report_path)
        logger.info(f"处理报告已保存到: {report_path}")
        
    except Exception as e:
        logger.error(f"处理失败: {e}")

def example_custom_parameters():
    """
    示例2: 使用自定义参数
    """
    logger = logging.getLogger(__name__)
    logger.info("\n" + "=" * 60)
    logger.info("示例2: 使用自定义参数")
    logger.info("=" * 60)
    
    # 初始化处理器
    processor = RealAudioProcessor()
    
    input_file = "path/to/your/audio.wav"  # 请替换为实际的音频文件路径
    output_dir = "output/custom_params"
    
    if not os.path.exists(input_file):
        logger.info("未找到输入音频文件，跳过此示例")
        return
    
    # 自定义参数
    custom_params = {
        # 自定义速度变化因子
        "speed_factors": [0.8, 0.9, 1.1, 1.2, 1.3],
        
        # 自定义音调变化
        "pitch_shifts": [-3.0, -1.5, 1.5, 3.0],
        
        # 自定义混响配置
        "reverb_configs": [
            {"reverb_type": "room", "wet_level": 0.2, "room_size": 0.3},
            {"reverb_type": "hall", "wet_level": 0.4, "room_size": 0.7},
            {"reverb_type": "room", "wet_level": 0.6, "room_size": 0.9}
        ],
        
        # 自定义回声配置
        "echo_configs": [
            {"delay": 0.1, "decay": 0.2},
            {"delay": 0.3, "decay": 0.4},
            {"delay": 0.5, "decay": 0.6}
        ],
        
        # 自定义噪音配置
        "noise_configs": [
            {"noise_type": "white", "snr_db": 20.0},
            {"noise_type": "pink", "snr_db": 15.0},
            {"noise_type": "environmental", "snr_db": 8.0}
        ]
    }
    
    try:
        # 处理音频文件
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=["speed", "pitch", "reverb", "echo", "noise"],
            custom_params=custom_params
        )
        
        # 显示结果
        logger.info("使用自定义参数处理完成！")
        total_files = sum(len(files) for files in results.values())
        logger.info(f"总共生成了 {total_files} 个文件")
        
    except Exception as e:
        logger.error(f"处理失败: {e}")

def example_batch_processing():
    """
    示例3: 批量处理
    """
    logger = logging.getLogger(__name__)
    logger.info("\n" + "=" * 60)
    logger.info("示例3: 批量处理音频文件")
    logger.info("=" * 60)
    
    # 初始化处理器
    processor = RealAudioProcessor()
    
    input_dir = "path/to/your/audio/directory"  # 请替换为实际的音频目录路径
    output_dir = "output/batch_processing"
    
    if not os.path.exists(input_dir):
        logger.info("未找到输入音频目录，跳过此示例")
        logger.info("请将 input_dir 变量设置为包含音频文件的目录路径")
        return
    
    try:
        # 批量处理音频文件
        results = processor.process_batch_audio(
            input_dir=input_dir,
            output_dir=output_dir,
            effect_types=["speed", "pitch", "reverb"],  # 选择部分效果以节省时间
            file_pattern="*.wav"  # 只处理wav文件
        )
        
        # 显示结果统计
        logger.info("批量处理完成！")
        logger.info(f"处理了 {len(results)} 个输入文件")
        
        total_output_files = 0
        for input_file, file_results in results.items():
            file_count = sum(len(files) for files in file_results.values())
            total_output_files += file_count
            logger.info(f"  {os.path.basename(input_file)}: 生成 {file_count} 个文件")
        
        logger.info(f"总共生成了 {total_output_files} 个输出文件")
        
        # 生成批量处理报告
        report_path = os.path.join(output_dir, "batch_processing_report.json")
        processor.generate_processing_report(results, report_path)
        logger.info(f"批量处理报告已保存到: {report_path}")
        
    except Exception as e:
        logger.error(f"批量处理失败: {e}")

def example_selective_effects():
    """
    示例4: 选择性应用效果
    """
    logger = logging.getLogger(__name__)
    logger.info("\n" + "=" * 60)
    logger.info("示例4: 选择性应用音频效果")
    logger.info("=" * 60)
    
    # 初始化处理器
    processor = RealAudioProcessor()
    
    input_file = "path/to/your/audio.wav"  # 请替换为实际的音频文件路径
    
    if not os.path.exists(input_file):
        logger.info("未找到输入音频文件，跳过此示例")
        return
    
    # 分别应用不同的效果组合
    effect_combinations = [
        (["speed"], "output/speed_only"),
        (["pitch"], "output/pitch_only"),
        (["reverb", "echo"], "output/spatial_effects"),
        (["noise"], "output/noise_only"),
        (["speed", "pitch"], "output/time_pitch")
    ]
    
    try:
        for effects, output_dir in effect_combinations:
            logger.info(f"\n应用效果: {', '.join(effects)}")
            
            results = processor.process_single_audio(
                input_path=input_file,
                output_dir=output_dir,
                effect_types=effects
            )
            
            total_files = sum(len(files) for files in results.values())
            logger.info(f"生成了 {total_files} 个文件到 {output_dir}")
            
    except Exception as e:
        logger.error(f"选择性效果处理失败: {e}")

def example_quality_comparison():
    """
    示例5: 音质对比
    """
    logger = logging.getLogger(__name__)
    logger.info("\n" + "=" * 60)
    logger.info("示例5: 不同参数的音质对比")
    logger.info("=" * 60)
    
    # 初始化处理器
    processor = RealAudioProcessor()
    
    input_file = "path/to/your/audio.wav"  # 请替换为实际的音频文件路径
    
    if not os.path.exists(input_file):
        logger.info("未找到输入音频文件，跳过此示例")
        return
    
    # 不同质量级别的参数
    quality_levels = {
        "high_quality": {
            "speed_factors": [0.95, 1.05],  # 轻微变化
            "pitch_shifts": [-0.5, 0.5],    # 轻微音调变化
            "noise_configs": [
                {"noise_type": "white", "snr_db": 25.0}  # 高信噪比
            ]
        },
        "medium_quality": {
            "speed_factors": [0.85, 1.15],  # 中等变化
            "pitch_shifts": [-1.5, 1.5],    # 中等音调变化
            "noise_configs": [
                {"noise_type": "white", "snr_db": 15.0}  # 中等信噪比
            ]
        },
        "aggressive": {
            "speed_factors": [0.7, 1.3],    # 大幅变化
            "pitch_shifts": [-3.0, 3.0],    # 大幅音调变化
            "noise_configs": [
                {"noise_type": "white", "snr_db": 8.0}   # 低信噪比
            ]
        }
    }
    
    try:
        for quality_name, params in quality_levels.items():
            logger.info(f"\n处理质量级别: {quality_name}")
            
            output_dir = f"output/quality_{quality_name}"
            
            results = processor.process_single_audio(
                input_path=input_file,
                output_dir=output_dir,
                effect_types=["speed", "pitch", "noise"],
                custom_params=params
            )
            
            total_files = sum(len(files) for files in results.values())
            logger.info(f"{quality_name} 质量级别生成了 {total_files} 个文件")
            
    except Exception as e:
        logger.error(f"音质对比处理失败: {e}")

def main():
    """
    运行所有示例
    """
    logger = setup_logging()
    
    logger.info("真实音频处理器使用示例")
    logger.info("=" * 80)
    logger.info("注意：请在运行示例前设置正确的音频文件路径")
    logger.info("=" * 80)
    
    # 运行所有示例
    examples = [
        ("单文件处理", example_single_file_processing),
        ("自定义参数", example_custom_parameters),
        ("批量处理", example_batch_processing),
        ("选择性效果", example_selective_effects),
        ("音质对比", example_quality_comparison)
    ]
    
    for example_name, example_func in examples:
        try:
            logger.info(f"\n{'='*20} {example_name} {'='*20}")
            example_func()
        except Exception as e:
            logger.error(f"示例 '{example_name}' 执行失败: {e}")
    
    logger.info("\n" + "=" * 80)
    logger.info("所有示例执行完成！")
    logger.info("\n使用说明：")
    logger.info("1. 将示例中的文件路径替换为实际的音频文件路径")
    logger.info("2. 根据需要调整效果类型和参数")
    logger.info("3. 检查输出目录中生成的音频文件")
    logger.info("4. 查看生成的处理报告了解详细信息")
    logger.info("=" * 80)

if __name__ == "__main__":
    main()