#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据生成命令行接口

专门用于数据生成的命令行工具，支持各种TTS引擎和数据增强功能
"""

import argparse
import sys
import os
import json
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils import ConfigManager
from kws_utils.utils.logger import setup_logger
from kws_utils.data_generator import DataGenerator
from kws_utils.data_generator.data_generator import DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="kws-datagen",
        description="KWS数据生成工具 - 生成关键词唤醒测试数据",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 使用Piper TTS生成数据
  kws-datagen --wake-words "你好小助手,打开音乐" --engine piper --speaker 100
  
  # 批量生成多说话人数据
  kws-datagen --wake-words "hello computer" --engine piper --multi-speaker --speakers "0,50,100,150,200"
  
  # 从文件读取文本
  kws-datagen --wake-words-file wake_words.txt --negative-file negative.txt --engine piper
  
  # 生成增强数据
  kws-datagen --wake-words "你好" --engine piper --augment --noise-dir data/noise
        """
    )
    
    # 基本参数
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="配置文件路径"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="启用详细输出"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别"
    )
    
    # 文本输入
    text_group = parser.add_argument_group("文本输入")
    text_group.add_argument(
        "--wake-words", "-w",
        type=str,
        help="唤醒词列表，用逗号分隔"
    )
    text_group.add_argument(
        "--wake-words-file",
        type=str,
        help="唤醒词文件路径（每行一个）"
    )
    text_group.add_argument(
        "--negative-words", "-n",
        type=str,
        help="负样本文本，用逗号分隔"
    )
    text_group.add_argument(
        "--negative-file",
        type=str,
        help="负样本文件路径（每行一个）"
    )
    
    # TTS配置
    tts_group = parser.add_argument_group("TTS配置")
    tts_group.add_argument(
        "--engine",
        choices=["system", "coqui", "piper"],
        default="system",
        help="TTS引擎"
    )
    tts_group.add_argument(
        "--model-path",
        type=str,
        help="模型文件路径（Piper引擎）"
    )
    tts_group.add_argument(
        "--config-path",
        type=str,
        help="配置文件路径（Piper引擎）"
    )
    tts_group.add_argument(
        "--speaker",
        type=int,
        help="说话人ID（Piper引擎）"
    )
    tts_group.add_argument(
        "--multi-speaker",
        action="store_true",
        help="启用多说话人模式"
    )
    tts_group.add_argument(
        "--speakers",
        type=str,
        help="说话人ID列表，用逗号分隔（多说话人模式）"
    )
    tts_group.add_argument(
        "--language",
        type=str,
        default="zh",
        help="语言代码"
    )
    tts_group.add_argument(
        "--sample-rate",
        type=int,
        default=16000,
        help="采样率"
    )
    
    # 生成配置
    gen_group = parser.add_argument_group("生成配置")
    gen_group.add_argument(
        "--output-dir", "-o",
        type=str,
        default="output/datagen",
        help="输出目录"
    )
    gen_group.add_argument(
        "--variations",
        type=int,
        default=3,
        help="每个唤醒词的变体数量"
    )
    gen_group.add_argument(
        "--max-negative",
        type=int,
        default=50,
        help="最大负样本数量"
    )
    gen_group.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="批处理大小"
    )
    
    # 数据增强
    aug_group = parser.add_argument_group("数据增强")
    aug_group.add_argument(
        "--augment",
        action="store_true",
        help="启用数据增强"
    )
    aug_group.add_argument(
        "--noise-dir",
        type=str,
        help="噪声文件目录"
    )
    aug_group.add_argument(
        "--rir-dir",
        type=str,
        help="房间冲激响应文件目录"
    )
    aug_group.add_argument(
        "--noise-levels",
        type=str,
        default="0.1,0.2,0.3",
        help="噪声级别列表，用逗号分隔"
    )
    
    # 输出格式
    output_group = parser.add_argument_group("输出格式")
    output_group.add_argument(
        "--format",
        choices=["wav", "mp3", "flac"],
        default="wav",
        help="音频格式"
    )
    output_group.add_argument(
        "--create-dataset",
        action="store_true",
        help="创建数据集文件"
    )
    output_group.add_argument(
        "--split-ratio",
        type=str,
        default="0.7,0.2,0.1",
        help="数据集分割比例（训练,验证,测试）"
    )
    
    return parser


def load_text_from_file(file_path: str) -> List[str]:
    """从文件加载文本列表"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except Exception as e:
        raise ValueError(f"无法读取文件 {file_path}: {e}")


def parse_speaker_list(speakers_str: str) -> List[int]:
    """解析说话人ID列表"""
    try:
        return [int(s.strip()) for s in speakers_str.split(',')]
    except ValueError as e:
        raise ValueError(f"无效的说话人ID列表: {speakers_str}")


def parse_split_ratio(ratio_str: str) -> tuple:
    """解析数据集分割比例"""
    try:
        ratios = [float(r.strip()) for r in ratio_str.split(',')]
        if len(ratios) != 3:
            raise ValueError("需要3个比例值")
        if abs(sum(ratios) - 1.0) > 0.01:
            raise ValueError("比例总和应为1.0")
        return tuple(ratios)
    except ValueError as e:
        raise ValueError(f"无效的分割比例: {ratio_str}, {e}")


def create_tts_config(args) -> TTSConfig:
    """根据参数创建TTS配置"""
    config = TTSConfig(
        engine=args.engine,
        language=args.language,
        output_sample_rate=args.sample_rate
    )
    
    if args.engine == "piper":
        # 从命令行参数或默认配置加载Piper配置
        if args.model_path:
            config.piper.model_path = args.model_path
        else:
            # 使用默认配置中的模型路径
            config.piper.model_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
            
        if args.config_path:
            config.piper.config_path = args.config_path
        else:
            # 使用默认配置中的配置路径
            config.piper.config_path = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
            
        # 设置说话人ID - 支持单说话人和多说话人模式
        if args.speaker is not None:
            config.piper.speaker_id = args.speaker
        elif hasattr(args, 'multi_speaker') and args.multi_speaker and hasattr(args, 'speakers') and args.speakers:
            # 多说话人模式下，从speakers列表中取第一个作为默认说话人ID
            # 注意：这里只是为了兼容性，实际的多说话人处理在数据生成器中进行
            speaker_list = parse_speaker_list(args.speakers)
            if speaker_list:
                config.piper.speaker_id = speaker_list[0]
    
    return config


def generate_single_speaker_data(args, logger, wake_words: List[str], negative_words: List[str]):
    """生成单说话人数据"""
    tts_config = create_tts_config(args)
    
    gen_config = DataGenerationConfig(
        output_dir=args.output_dir,
        variations_per_wake_word=args.variations,
        max_negative_samples=args.max_negative,
        sample_rate=args.sample_rate,
        tts_config=tts_config
    )
    
    # 创建数据生成器
    data_generator = DataGenerator(gen_config)
    
    logger.info(f"开始生成完整数据集，使用{args.engine}引擎")
    logger.info(f"唤醒词数量: {len(wake_words)}")
    logger.info(f"负样本数量: {len(negative_words)}")
    
    # 获取说话人列表
    speakers = None
    if args.multi_speaker and args.speakers:
        speakers = parse_speaker_list(args.speakers)
    elif args.speaker:
        speakers = [args.speaker]
    
    # 使用新的完整数据集生成方法
    dataset_path = data_generator.generate_complete_dataset(
        wake_words=wake_words,
        negative_texts=negative_words if negative_words else None,
        speakers=speakers,
        enable_advanced_effects=True
    )
    
    logger.info(f"完整数据集生成完成: {dataset_path}")
    
    # 返回数据集路径和元数据
    return {
        'dataset_path': dataset_path,
        'wake_words': wake_words,
        'negative_words': negative_words,
        'speakers': speakers
    }


def generate_multi_speaker_data(args, logger, wake_words: List[str], negative_words: List[str]):
    """生成多说话人数据"""
    if not args.speakers:
        raise ValueError("多说话人模式需要指定说话人列表")
    
    speaker_ids = parse_speaker_list(args.speakers)
    logger.info(f"多说话人模式，说话人ID: {speaker_ids}")
    
    all_results = {}
    
    for speaker_id in speaker_ids:
        logger.info(f"生成说话人 {speaker_id} 的数据...")
        
        # 为每个说话人创建单独的配置
        speaker_args = argparse.Namespace(**vars(args))
        speaker_args.speaker = speaker_id
        speaker_args.output_dir = os.path.join(args.output_dir, f"speaker_{speaker_id:03d}")
        
        # 生成数据
        speaker_results = generate_single_speaker_data(
            speaker_args, logger, wake_words, negative_words
        )
        
        all_results[f"speaker_{speaker_id}"] = speaker_results
        logger.info(f"说话人 {speaker_id} 数据生成完成")
    
    return all_results


def apply_data_augmentation(args, logger, results: Dict[str, Any]):
    """应用数据增强"""
    if not args.augment:
        return results
    
    logger.info("开始数据增强...")
    
    from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig
    
    # 创建增强配置
    aug_config = AugmentationConfig(
        noise_dir=args.noise_dir,
        rir_dir=args.rir_dir,
        noise_levels=[float(x.strip()) for x in args.noise_levels.split(',')]
    )
    
    # 创建增强器
    augmenter = NoiseAugmenter(aug_config)
    
    # 对每个音频文件应用增强
    augmented_results = {}
    
    for category, files in results.items():
        if isinstance(files, list):
            augmented_files = []
            for file_info in files:
                if 'output_path' in file_info and os.path.exists(file_info['output_path']):
                    aug_files = augmenter.augment_file(
                        file_info['output_path'],
                        os.path.join(args.output_dir, "augmented", category)
                    )
                    augmented_files.extend(aug_files)
            
            augmented_results[f"{category}_augmented"] = augmented_files
    
    logger.info(f"数据增强完成")
    return {**results, **augmented_results}


def create_dataset_files(args, logger, results: Dict[str, Any]):
    """创建数据集文件"""
    if not args.create_dataset:
        return
    
    logger.info("创建数据集文件...")
    
    from kws_utils.data_generator.dataset_manager import DatasetManager
    
    # 收集所有音频文件
    all_files = []
    
    for category, files in results.items():
        if isinstance(files, list):
            for file_info in files:
                if 'output_path' in file_info and os.path.exists(file_info['output_path']):
                    all_files.append({
                        'file_path': file_info['output_path'],
                        'label': 1 if 'positive' in category else 0,
                        'category': category,
                        'text': file_info.get('text', ''),
                        'speaker': file_info.get('speaker', 0)
                    })
    
    if not all_files:
        logger.warning("没有找到音频文件，跳过数据集创建")
        return
    
    # 创建数据集管理器
    dataset_manager = DatasetManager()
    
    # 分割数据集
    train_ratio, val_ratio, test_ratio = parse_split_ratio(args.split_ratio)
    
    dataset_info = dataset_manager.create_dataset(
        all_files,
        args.output_dir,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio
    )
    
    # 保存数据集信息
    dataset_file = os.path.join(args.output_dir, "dataset_info.json")
    with open(dataset_file, 'w', encoding='utf-8') as f:
        json.dump(dataset_info, f, ensure_ascii=False, indent=2)
    
    logger.info(f"数据集创建完成: {dataset_file}")
    logger.info(f"训练集: {len(dataset_info['train'])} 个")
    logger.info(f"验证集: {len(dataset_info['val'])} 个")
    logger.info(f"测试集: {len(dataset_info['test'])} 个")


def main():
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logger("kws-datagen", level=args.log_level)
    
    try:
        # 验证参数
        if not args.wake_words and not args.wake_words_file:
            logger.error("必须指定唤醒词（--wake-words 或 --wake-words-file）")
            return 1
        
        # 加载文本
        wake_words = []
        if args.wake_words:
            wake_words.extend([w.strip() for w in args.wake_words.split(',')])
        if args.wake_words_file:
            wake_words.extend(load_text_from_file(args.wake_words_file))
        
        negative_words = []
        if args.negative_words:
            negative_words.extend([w.strip() for w in args.negative_words.split(',')])
        if args.negative_file:
            negative_words.extend(load_text_from_file(args.negative_file))
        
        logger.info(f"加载了 {len(wake_words)} 个唤醒词")
        logger.info(f"加载了 {len(negative_words)} 个负样本")
        
        # 创建输出目录
        os.makedirs(args.output_dir, exist_ok=True)
        
        # 生成数据（包含系统化增强）
        if args.multi_speaker:
            results = generate_multi_speaker_data(args, logger, wake_words, negative_words)
        else:
            results = generate_single_speaker_data(args, logger, wake_words, negative_words)
        
        # 注意：数据增强已经在generate_complete_dataset中系统化处理
        logger.info("数据增强已在生成过程中完成")
        
        # 保存生成结果
        results_file = os.path.join(args.output_dir, "generation_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        logger.info(f"数据生成完成！")
        logger.info(f"输出目录: {args.output_dir}")
        logger.info(f"结果文件: {results_file}")
        
    except Exception as e:
        logger.error(f"数据生成失败: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())