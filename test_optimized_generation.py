"""
测试优化的数据生成器
对比优化前后的效率和结果
"""

import os
import time
import json
from pathlib import Path

from kws_utils.data_generator.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.data_generator.optimized_data_generator import OptimizedDataGenerator, OptimizedDataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig
from kws_utils.data_generator.noise_augmenter import AugmentationConfig
from kws_utils.utils.logger import get_logger

logger = get_logger(__name__)


def test_original_vs_optimized():
    """对比原始和优化的数据生成器"""
    
    # 测试配置
    wake_words = ["你好", "小助手"]
    negative_words = ["再见", "谢谢"]
    speakers = ["0", "25", "50"]
    
    # 输出目录
    original_output = "test_output/original_generation"
    optimized_output = "test_output/optimized_generation"
    
    # 清理输出目录
    import shutil
    for output_dir in [original_output, optimized_output]:
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        os.makedirs(output_dir, exist_ok=True)
    
    # TTS配置
    tts_config = TTSConfig(
        engine="piper",
        piper={
            "model_path": "models/piper/zh_CN-huayan-medium.onnx",
            "config_path": "models/piper/zh_CN-huayan-medium.onnx.json",
            "multi_speaker": True,
            "speaker_list": speakers
        }
    )
    
    # 增强配置
    augmentation_config = AugmentationConfig(
        enable_noise=True,
        enable_rir=True,
        enable_speed_change=True,
        enable_pitch_shift=True,
        noise_prob=0.3,
        rir_prob=0.2,
        speed_change_prob=0.2,
        pitch_shift_prob=0.2
    )
    
    logger.info("开始对比测试...")
    
    # 测试原始数据生成器
    logger.info("=" * 50)
    logger.info("测试原始数据生成器")
    logger.info("=" * 50)
    
    original_config = DataGenerationConfig(
        output_dir=original_output,
        variations_per_wake_word=3,  # 生成3个重复的基础样本
        max_negative_samples=len(negative_words),
        sample_rate=22050,
        tts_config=tts_config,
        augmentation_config=augmentation_config
    )
    
    start_time = time.time()
    original_generator = DataGenerator(original_config)
    
    try:
        # 生成正样本
        positive_samples = original_generator.generate_positive_samples(wake_words, speakers)
        logger.info(f"原始生成器 - 正样本: {len(positive_samples)}")
        
        # 生成负样本
        negative_samples = original_generator.generate_negative_samples(negative_words, speakers=speakers)
        logger.info(f"原始生成器 - 负样本: {len(negative_samples)}")
        
        # 应用增强
        all_samples = positive_samples + negative_samples
        augmented_samples = original_generator.apply_augmentation(all_samples)
        logger.info(f"原始生成器 - 增强后样本: {len(augmented_samples)}")
        
        original_time = time.time() - start_time
        original_stats = {
            "generation_time": original_time,
            "total_samples": len(augmented_samples),
            "positive_samples": len(positive_samples),
            "negative_samples": len(negative_samples),
            "augmented_samples": len(augmented_samples)
        }
        
    except Exception as e:
        logger.error(f"原始生成器测试失败: {e}")
        original_stats = {"error": str(e)}
        original_time = time.time() - start_time
    
    # 测试优化数据生成器
    logger.info("=" * 50)
    logger.info("测试优化数据生成器")
    logger.info("=" * 50)
    
    optimized_config = OptimizedDataGenerationConfig(
        output_dir=optimized_output,
        base_samples_per_word=1,  # 每个词只生成1个基础样本
        speakers_per_word=len(speakers),
        max_negative_samples=len(negative_words),
        sample_rate=22050,
        tts_config=tts_config,
        augmentation_config=augmentation_config,
        enable_augmentation=True
    )
    
    start_time = time.time()
    optimized_generator = OptimizedDataGenerator(optimized_config)
    
    try:
        # 生成完整数据集
        optimized_stats = optimized_generator.generate_dataset(
            wake_words=wake_words,
            negative_texts=negative_words,
            speakers=speakers
        )
        
        optimized_time = time.time() - start_time
        optimized_stats["generation_time"] = optimized_time
        
    except Exception as e:
        logger.error(f"优化生成器测试失败: {e}")
        optimized_stats = {"error": str(e)}
        optimized_time = time.time() - start_time
    
    # 生成对比报告
    logger.info("=" * 50)
    logger.info("对比结果")
    logger.info("=" * 50)
    
    comparison_report = {
        "test_config": {
            "wake_words": wake_words,
            "negative_words": negative_words,
            "speakers": speakers
        },
        "original_generator": original_stats,
        "optimized_generator": optimized_stats,
        "comparison": {}
    }
    
    # 计算对比指标
    if "error" not in original_stats and "error" not in optimized_stats:
        comparison_report["comparison"] = {
            "time_improvement": f"{((original_time - optimized_time) / original_time * 100):.1f}%",
            "time_ratio": f"{optimized_time / original_time:.2f}x",
            "sample_count_comparison": {
                "original": original_stats["total_samples"],
                "optimized": optimized_stats["total_samples"],
                "difference": optimized_stats["total_samples"] - original_stats["total_samples"]
            }
        }
        
        logger.info(f"生成时间对比:")
        logger.info(f"  原始生成器: {original_time:.2f}秒")
        logger.info(f"  优化生成器: {optimized_time:.2f}秒")
        logger.info(f"  时间改进: {comparison_report['comparison']['time_improvement']}")
        
        logger.info(f"样本数量对比:")
        logger.info(f"  原始生成器: {original_stats['total_samples']} 个样本")
        logger.info(f"  优化生成器: {optimized_stats['total_samples']} 个样本")
    
    # 保存对比报告
    report_file = "test_output/generation_comparison_report.json"
    os.makedirs(os.path.dirname(report_file), exist_ok=True)
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(comparison_report, f, ensure_ascii=False, indent=2)
    
    logger.info(f"对比报告已保存: {report_file}")
    
    return comparison_report


def analyze_file_structure():
    """分析生成的文件结构"""
    
    logger.info("分析文件结构...")
    
    original_dir = "test_output/original_generation"
    optimized_dir = "test_output/optimized_generation"
    
    analysis = {
        "original_structure": {},
        "optimized_structure": {}
    }
    
    # 分析原始生成器的文件结构
    if os.path.exists(original_dir):
        analysis["original_structure"] = analyze_directory_structure(original_dir)
    
    # 分析优化生成器的文件结构
    if os.path.exists(optimized_dir):
        analysis["optimized_structure"] = analyze_directory_structure(optimized_dir)
    
    # 保存分析结果
    analysis_file = "test_output/file_structure_analysis.json"
    with open(analysis_file, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    
    logger.info(f"文件结构分析已保存: {analysis_file}")
    
    return analysis


def analyze_directory_structure(directory: str) -> dict:
    """分析目录结构"""
    
    structure = {
        "total_files": 0,
        "total_size_mb": 0,
        "subdirectories": {},
        "file_types": {}
    }
    
    for root, dirs, files in os.walk(directory):
        rel_path = os.path.relpath(root, directory)
        if rel_path == ".":
            rel_path = "root"
        
        subdir_info = {
            "file_count": len(files),
            "files": []
        }
        
        for file in files:
            file_path = os.path.join(root, file)
            file_size = os.path.getsize(file_path)
            file_ext = os.path.splitext(file)[1].lower()
            
            subdir_info["files"].append({
                "name": file,
                "size_bytes": file_size,
                "extension": file_ext
            })
            
            structure["total_files"] += 1
            structure["total_size_mb"] += file_size / (1024 * 1024)
            
            if file_ext in structure["file_types"]:
                structure["file_types"][file_ext] += 1
            else:
                structure["file_types"][file_ext] = 1
        
        structure["subdirectories"][rel_path] = subdir_info
    
    structure["total_size_mb"] = round(structure["total_size_mb"], 2)
    
    return structure


if __name__ == "__main__":
    try:
        # 运行对比测试
        comparison_report = test_original_vs_optimized()
        
        # 分析文件结构
        file_analysis = analyze_file_structure()
        
        logger.info("测试完成！")
        logger.info("查看以下文件了解详细结果:")
        logger.info("- test_output/generation_comparison_report.json")
        logger.info("- test_output/file_structure_analysis.json")
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())