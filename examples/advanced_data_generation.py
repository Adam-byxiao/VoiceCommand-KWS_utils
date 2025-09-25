#!/usr/bin/env python3
"""
高级数据生成示例

演示如何使用KWS工具进行高级数据生成，包括自定义增强、批量处理等
"""

import os
import sys
from pathlib import Path
import time

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator import (
    DataGenerator, DataGenerationConfig,
    TTSGenerator, TTSConfig,
    NoiseAugmenter, AugmentationConfig
)
from kws_utils.utils import ConfigManager, get_logger, AudioUtils


def main():
    """高级数据生成示例"""
    # 设置日志
    logger = get_logger("advanced_example")
    logger.info("开始高级数据生成示例")
    
    try:
        # 1. 加载高质量配置
        config_file = project_root / "configs" / "high_quality_config.yaml"
        config_manager = ConfigManager(str(config_file))
        config = config_manager.get_config()
        
        logger.info(f"加载配置文件: {config_file}")
        
        # 2. 创建输出目录
        output_dir = project_root / "output" / "advanced_example"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 3. 准备关键词列表
        keywords = [
            "Hello Vibe",
            "Hey Vibe"
        ]
        
        negative_words = [
            "Hey five",
            "Hey wife",
            "Hey bot",
            "Hello five",
            "Hello wife",
            "Hello bot"
        ]
        
        logger.info(f"准备关键词: {len(keywords)} 个正样本, {len(negative_words)} 个负样本")
        
        # 4. 创建TTS生成器
        tts_config = TTSConfig(
            engine=config.tts.engine,
            model_name=config.tts.model_name,
            language=config.tts.language,
            output_sample_rate=config.audio.sample_rate
        )
        
        tts_generator = TTSGenerator(tts_config)
        logger.info("创建TTS生成器")
        
        # 5. 创建噪声增强器
        aug_config = AugmentationConfig(
            enable_noise=config.augmentation.enable_noise,
            noise_level_range=tuple(config.augmentation.noise_level_range),
            enable_rir=config.augmentation.enable_rir,
            enable_speed_change=config.augmentation.enable_speed_change,
            speed_range=tuple(config.augmentation.speed_range),
            enable_pitch_shift=config.augmentation.enable_pitch_shift,
            pitch_range=tuple(config.augmentation.pitch_range)
        )
        
        noise_augmenter = NoiseAugmenter(aug_config)
        logger.info("创建噪声增强器")
        
        # 6. 分阶段生成数据
        logger.info("开始分阶段数据生成...")
        
        # 阶段1: 生成基础TTS音频
        logger.info("阶段1: 生成基础TTS音频")
        base_audio_dir = output_dir / "base_audio"
        base_audio_dir.mkdir(exist_ok=True)
        
        positive_base_files = []
        negative_base_files = []
        
        # 生成正样本基础音频
        for i, keyword in enumerate(keywords):
            logger.info(f"生成正样本 {i+1}/{len(keywords)}: {keyword}")
            
            audio_file = base_audio_dir / f"positive_{i+1:03d}_{keyword.replace(' ', '_')}.wav"
            
            if tts_generator.synthesize_text(keyword, str(audio_file)):
                positive_base_files.append(str(audio_file))
                logger.info(f"  保存到: {audio_file}")
            else:
                logger.error(f"  生成失败: {keyword}")
        
        # 生成负样本基础音频
        for i, word in enumerate(negative_words):
            logger.info(f"生成负样本 {i+1}/{len(negative_words)}: {word}")
            
            audio_file = base_audio_dir / f"negative_{i+1:03d}_{word.replace(' ', '_')}.wav"
            
            if tts_generator.synthesize_text(word, str(audio_file)):
                negative_base_files.append(str(audio_file))
                logger.info(f"  保存到: {audio_file}")
            else:
                logger.error(f"  生成失败: {word}")
        
        logger.info(f"基础音频生成完成: {len(positive_base_files)} 正样本, {len(negative_base_files)} 负样本")
        
        # 阶段2: 音频增强
        logger.info("阶段2: 音频增强")
        augmented_dir = output_dir / "augmented_audio"
        augmented_dir.mkdir(exist_ok=True)
        
        augmented_positive = []
        augmented_negative = []
        
        # 增强正样本
        for i, base_file in enumerate(positive_base_files):
            logger.info(f"增强正样本 {i+1}/{len(positive_base_files)}")
            
            # 为每个基础文件生成多个增强版本
            for aug_idx in range(3):  # 每个文件生成3个增强版本
                aug_file = augmented_dir / f"positive_aug_{i+1:03d}_{aug_idx+1}.wav"
                
                if noise_augmenter.augment_audio(base_file, str(aug_file)):
                    augmented_positive.append(str(aug_file))
                    logger.info(f"  增强版本 {aug_idx+1}: {aug_file}")
        
        # 增强负样本
        for i, base_file in enumerate(negative_base_files):
            logger.info(f"增强负样本 {i+1}/{len(negative_base_files)}")
            
            # 为每个基础文件生成多个增强版本
            for aug_idx in range(2):  # 每个文件生成2个增强版本
                aug_file = augmented_dir / f"negative_aug_{i+1:03d}_{aug_idx+1}.wav"
                
                if noise_augmenter.augment_audio(base_file, str(aug_file)):
                    augmented_negative.append(str(aug_file))
                    logger.info(f"  增强版本 {aug_idx+1}: {aug_file}")
        
        logger.info(f"音频增强完成: {len(augmented_positive)} 正样本, {len(augmented_negative)} 负样本")
        
        # 阶段3: 音频质量分析
        logger.info("阶段3: 音频质量分析")
        audio_utils = AudioUtils()
        
        quality_report = {
            'positive_samples': [],
            'negative_samples': [],
            'statistics': {}
        }
        
        # 分析正样本
        for audio_file in augmented_positive[:5]:  # 分析前5个样本
            try:
                audio_data, sr = audio_utils.load_audio(audio_file)
                features = audio_utils.extract_features(audio_data, sr)
                
                quality_info = {
                    'file': os.path.basename(audio_file),
                    'duration': features.get('duration', 0),
                    'rms': features.get('rms', 0),
                    'max_amplitude': features.get('max_amplitude', 0),
                    'spectral_centroid_mean': features.get('spectral_centroid_mean', 0)
                }
                quality_report['positive_samples'].append(quality_info)
                
                logger.info(f"  分析正样本: {quality_info['file']}, "
                           f"时长={quality_info['duration']:.2f}s, "
                           f"RMS={quality_info['rms']:.3f}")
                
            except Exception as e:
                logger.error(f"分析音频失败: {audio_file}, 错误: {str(e)}")
        
        # 分析负样本
        for audio_file in augmented_negative[:5]:  # 分析前5个样本
            try:
                audio_data, sr = audio_utils.load_audio(audio_file)
                features = audio_utils.extract_features(audio_data, sr)
                
                quality_info = {
                    'file': os.path.basename(audio_file),
                    'duration': features.get('duration', 0),
                    'rms': features.get('rms', 0),
                    'max_amplitude': features.get('max_amplitude', 0),
                    'spectral_centroid_mean': features.get('spectral_centroid_mean', 0)
                }
                quality_report['negative_samples'].append(quality_info)
                
                logger.info(f"  分析负样本: {quality_info['file']}, "
                           f"时长={quality_info['duration']:.2f}s, "
                           f"RMS={quality_info['rms']:.3f}")
                
            except Exception as e:
                logger.error(f"分析音频失败: {audio_file}, 错误: {str(e)}")
        
        # 计算统计信息
        all_positive_durations = [s['duration'] for s in quality_report['positive_samples']]
        all_negative_durations = [s['duration'] for s in quality_report['negative_samples']]
        
        quality_report['statistics'] = {
            'total_positive_samples': len(augmented_positive),
            'total_negative_samples': len(augmented_negative),
            'avg_positive_duration': sum(all_positive_durations) / len(all_positive_durations) if all_positive_durations else 0,
            'avg_negative_duration': sum(all_negative_durations) / len(all_negative_durations) if all_negative_durations else 0,
            'total_audio_files': len(augmented_positive) + len(augmented_negative)
        }
        
        # 阶段4: 生成最终报告
        logger.info("阶段4: 生成最终报告")
        report_file = output_dir / "advanced_generation_report.txt"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("KWS工具高级数据生成报告\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"配置文件: {config_file}\n")
            f.write(f"输出目录: {output_dir}\n\n")
            
            f.write("数据统计:\n")
            f.write(f"  关键词数量: {len(keywords)}\n")
            f.write(f"  负样本词数量: {len(negative_words)}\n")
            f.write(f"  基础正样本: {len(positive_base_files)}\n")
            f.write(f"  基础负样本: {len(negative_base_files)}\n")
            f.write(f"  增强正样本: {len(augmented_positive)}\n")
            f.write(f"  增强负样本: {len(augmented_negative)}\n")
            f.write(f"  总音频文件: {quality_report['statistics']['total_audio_files']}\n\n")
            
            f.write("质量分析:\n")
            f.write(f"  平均正样本时长: {quality_report['statistics']['avg_positive_duration']:.2f}s\n")
            f.write(f"  平均负样本时长: {quality_report['statistics']['avg_negative_duration']:.2f}s\n\n")
            
            f.write("关键词列表:\n")
            for i, keyword in enumerate(keywords, 1):
                f.write(f"  {i:2d}. {keyword}\n")
            
            f.write("\n负样本词列表:\n")
            for i, word in enumerate(negative_words, 1):
                f.write(f"  {i:2d}. {word}\n")
        
        logger.info(f"最终报告已保存: {report_file}")
        
        # 输出总结
        logger.info("高级数据生成完成!")
        logger.info(f"  总计生成 {quality_report['statistics']['total_audio_files']} 个音频文件")
        logger.info(f"  输出目录: {output_dir}")
        logger.info(f"  详细报告: {report_file}")
        
    except Exception as e:
        logger.exception(f"高级数据生成失败: {str(e)}")


if __name__ == "__main__":
    main()