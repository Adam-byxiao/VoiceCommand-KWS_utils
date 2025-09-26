#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据生成器主模块
================

整合TTS合成和噪声增强功能，提供完整的KWS测试数据生成解决方案。

主要功能：
- 正样本生成（唤醒词TTS合成）
- 负样本生成（非唤醒词语音）
- 数据增强和环境模拟
- 数据集组织和管理
"""

import os
import json
import logging
import random
from typing import List, Dict, Optional, Union, Tuple
from pathlib import Path
import numpy as np
import soundfile as sf
from dataclasses import dataclass, asdict

from .tts_generator import TTSGenerator, TTSConfig
from .noise_augmenter import NoiseAugmenter, AugmentationConfig


@dataclass
class DataGenerationConfig:
    """数据生成配置类"""
    # 输出配置
    output_dir: str = "data/generated"
    sample_rate: int = 16000
    
    # TTS配置
    tts_config: Optional[TTSConfig] = None
    
    # 增强配置
    augmentation_config: Optional[AugmentationConfig] = None
    
    # 数据集配置
    positive_ratio: float = 0.3  # 正样本比例
    train_ratio: float = 0.7
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    
    # 生成参数
    variations_per_wake_word: int = 10
    augmentations_per_sample: int = 3
    max_negative_samples: int = 1000
    
    # 随机种子
    random_seed: Optional[int] = 42
    
    @classmethod
    def from_dict(cls, config_dict: Dict) -> 'DataGenerationConfig':
        """从字典创建配置对象"""
        # 处理嵌套的配置对象
        config_dict = config_dict.copy()
        
        # 处理TTS配置
        if 'tts_config' in config_dict and config_dict['tts_config'] is not None:
            if isinstance(config_dict['tts_config'], dict):
                config_dict['tts_config'] = TTSConfig.from_dict(config_dict['tts_config'])
        
        # 处理增强配置
        if 'augmentation_config' in config_dict and config_dict['augmentation_config'] is not None:
            if isinstance(config_dict['augmentation_config'], dict):
                config_dict['augmentation_config'] = AugmentationConfig.from_dict(config_dict['augmentation_config'])
        
        return cls(**config_dict)


class DataGenerator:
    """数据生成器主类"""
    
    def __init__(self, config: Optional[DataGenerationConfig] = None):
        """
        初始化数据生成器
        
        Args:
            config: 数据生成配置
        """
        self.config = config or DataGenerationConfig()
        self.logger = logging.getLogger(__name__)
        
        # 设置随机种子
        if self.config.random_seed is not None:
            random.seed(self.config.random_seed)
            np.random.seed(self.config.random_seed)
        
        # 初始化子模块
        self.tts_generator = TTSGenerator(self.config.tts_config)
        self.noise_augmenter = NoiseAugmenter(self.config.augmentation_config)
        
        # 创建输出目录
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        self.logger.info("数据生成器初始化完成")
    
    def generate_positive_samples(self, 
                                wake_words: List[str],
                                speakers: Optional[List[str]] = None) -> List[Dict]:
        """
        生成正样本（唤醒词）
        
        Args:
            wake_words: 唤醒词列表
            speakers: 说话人列表
            
        Returns:
            List[Dict]: 生成的正样本信息
        """
        self.logger.info(f"开始生成正样本，唤醒词: {wake_words}")
        
        # 创建正样本目录
        positive_dir = os.path.join(self.config.output_dir, "positive")
        os.makedirs(positive_dir, exist_ok=True)
        
        # 使用TTS生成唤醒词
        dataset_info = self.tts_generator.generate_wake_words(
            wake_words=wake_words,
            output_dir=positive_dir,
            speakers=speakers,
            variations_per_word=self.config.variations_per_wake_word
        )
        
        # 提取成功的样本
        positive_samples = [
            sample for sample in dataset_info["samples"] 
            if sample["success"]
        ]
        
        # 为每个样本添加标签信息
        for sample in positive_samples:
            sample.update({
                "sample_type": "positive",
                "is_wake_word": True,
                "label": 1
            })
        
        self.logger.info(f"正样本生成完成: {len(positive_samples)} 个样本")
        
        return positive_samples
    
    def generate_negative_samples(self, 
                                negative_texts: Optional[List[str]] = None,
                                negative_audio_dir: Optional[str] = None) -> List[Dict]:
        """
        生成负样本（非唤醒词）
        
        Args:
            negative_texts: 负样本文本列表
            negative_audio_dir: 负样本音频目录
            
        Returns:
            List[Dict]: 生成的负样本信息
        """
        self.logger.info("开始生成负样本")
        
        negative_samples = []
        
        # 创建负样本目录
        negative_dir = os.path.join(self.config.output_dir, "negative")
        os.makedirs(negative_dir, exist_ok=True)
        
        # 方法1: 使用TTS合成负样本文本
        if negative_texts:
            self.logger.info(f"使用TTS合成负样本: {len(negative_texts)} 个文本")
            
            # 限制负样本数量
            if len(negative_texts) > self.config.max_negative_samples:
                negative_texts = random.sample(negative_texts, self.config.max_negative_samples)
            
            # 批量合成
            results = self.tts_generator.batch_synthesize(
                texts=negative_texts,
                output_dir=negative_dir,
                filename_prefix="negative"
            )
            
            # 处理合成结果
            for i, result in enumerate(results):
                if result["success"]:
                    sample = {
                        "text": result["text"],
                        "output_path": result["output_path"],
                        "speaker": result.get("speaker"),
                        "language": result.get("language"),
                        "sample_type": "negative",
                        "is_wake_word": False,
                        "label": 0,
                        "source": "tts",
                        "index": i
                    }
                    negative_samples.append(sample)
        
        # 方法2: 复制现有的负样本音频文件
        if negative_audio_dir and os.path.exists(negative_audio_dir):
            self.logger.info(f"复制负样本音频文件: {negative_audio_dir}")
            
            audio_files = []
            for ext in ['.wav', '.mp3', '.flac', '.m4a']:
                audio_files.extend(Path(negative_audio_dir).rglob(f'*{ext}'))
            
            # 限制文件数量
            if len(audio_files) > self.config.max_negative_samples:
                audio_files = random.sample(audio_files, self.config.max_negative_samples)
            
            for i, audio_file in enumerate(audio_files):
                try:
                    # 加载和处理音频
                    audio, sr = sf.read(str(audio_file))
                    
                    # 确保单声道
                    if audio.ndim > 1:
                        audio = np.mean(audio, axis=1)
                    
                    # 重采样
                    if sr != self.config.sample_rate:
                        import librosa
                        audio = librosa.resample(audio, orig_sr=sr, target_sr=self.config.sample_rate)
                    
                    # 保存到负样本目录
                    output_filename = f"negative_audio_{i:04d}.wav"
                    output_path = os.path.join(negative_dir, output_filename)
                    sf.write(output_path, audio, self.config.sample_rate)
                    
                    sample = {
                        "original_path": str(audio_file),
                        "output_path": output_path,
                        "sample_type": "negative",
                        "is_wake_word": False,
                        "label": 0,
                        "source": "audio_file",
                        "index": i,
                        "duration": len(audio) / self.config.sample_rate
                    }
                    negative_samples.append(sample)
                    
                except Exception as e:
                    self.logger.error(f"处理负样本音频失败 {audio_file}: {e}")
        
        self.logger.info(f"负样本生成完成: {len(negative_samples)} 个样本")
        
        return negative_samples
    
    def apply_augmentation(self, samples: List[Dict]) -> List[Dict]:
        """
        对样本应用数据增强
        
        Args:
            samples: 原始样本列表
            
        Returns:
            List[Dict]: 增强后的样本列表（包含原始样本）
        """
        self.logger.info(f"开始数据增强，原始样本: {len(samples)}")
        
        augmented_samples = []
        
        # 创建增强目录
        augmented_dir = os.path.join(self.config.output_dir, "augmented")
        os.makedirs(augmented_dir, exist_ok=True)
        
        for sample_idx, sample in enumerate(samples):
            # 添加原始样本
            augmented_samples.append(sample)
            
            try:
                # 加载原始音频
                audio, sr = sf.read(sample["output_path"])
                
                # 确保单声道
                if audio.ndim > 1:
                    audio = np.mean(audio, axis=1)
                
                # 生成增强版本
                for aug_idx in range(self.config.augmentations_per_sample):
                    # 应用增强
                    augmented_audio, aug_params = self.noise_augmenter.augment_audio(audio, sr)
                    
                    # 生成增强样本文件名
                    base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                    aug_filename = f"{base_name}_aug_{aug_idx:02d}.wav"
                    aug_path = os.path.join(augmented_dir, aug_filename)
                    
                    # 保存增强音频
                    sf.write(aug_path, augmented_audio, sr)
                    
                    # 创建增强样本信息
                    aug_sample = sample.copy()
                    aug_sample.update({
                        "output_path": aug_path,
                        "original_sample_index": sample_idx,
                        "augmentation_index": aug_idx,
                        "augmentation_params": aug_params,
                        "is_augmented": True
                    })
                    
                    augmented_samples.append(aug_sample)
                
                self.logger.debug(f"样本增强完成 ({sample_idx+1}/{len(samples)})")
                
            except Exception as e:
                self.logger.error(f"样本增强失败 {sample['output_path']}: {e}")
        
        self.logger.info(f"数据增强完成: {len(augmented_samples)} 个样本（含原始样本）")
        
        return augmented_samples
    
    def apply_advanced_effects(self, samples: List[Dict], effect_types: Optional[List[str]] = None) -> List[Dict]:
        """
        对样本应用高级音频效果
        
        Args:
            samples: 原始样本列表
            effect_types: 要应用的效果类型列表
            
        Returns:
            List[Dict]: 应用效果后的样本列表
        """
        if effect_types is None:
            effect_types = ["speed", "pitch", "reverb", "echo", "noise"]
        
        self.logger.info(f"开始应用高级音频效果，样本数: {len(samples)}")
        
        enhanced_samples = []
        
        # 创建效果目录
        effects_dir = os.path.join(self.config.output_dir, "effects")
        os.makedirs(effects_dir, exist_ok=True)
        
        # 检查是否有高级音频效果处理器
        if not hasattr(self.noise_augmenter, 'effects_processor') or not self.noise_augmenter.effects_processor:
            self.logger.warning("高级音频效果处理器不可用，跳过高级效果处理")
            return samples
        
        effects_processor = self.noise_augmenter.effects_processor
        
        for sample_idx, sample in enumerate(samples):
            try:
                # 加载原始音频
                audio, sr = sf.read(sample["output_path"])
                
                # 确保单声道
                if audio.ndim > 1:
                    audio = np.mean(audio, axis=1)
                
                # 为每种效果类型生成一个变体
                for effect_type in effect_types:
                    processed_audio = audio.copy()
                    applied_effects = {}
                    
                    if effect_type == "speed":
                        # 应用多种变速效果
                        for speed_factor in [0.85, 0.95, 1.05, 1.15]:
                            speed_audio = effects_processor.change_speed_advanced(audio, sr, speed_factor)
                            
                            # 保存变速音频
                            base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                            effect_filename = f"{base_name}_speed_{speed_factor:.2f}.wav"
                            effect_path = os.path.join(effects_dir, effect_filename)
                            sf.write(effect_path, speed_audio, sr)
                            
                            # 创建效果样本信息
                            effect_sample = sample.copy()
                            effect_sample.update({
                                "output_path": effect_path,
                                "original_sample_index": sample_idx,
                                "effect_type": "speed",
                                "effect_params": {"speed_factor": speed_factor},
                                "is_effect_enhanced": True
                            })
                            enhanced_samples.append(effect_sample)
                    
                    elif effect_type == "pitch":
                        # 应用多种音调效果
                        for pitch_shift in [-2.0, -1.0, 1.0, 2.0]:
                            pitch_audio = effects_processor.change_pitch_advanced(audio, sr, pitch_shift)
                            
                            # 保存变调音频
                            base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                            effect_filename = f"{base_name}_pitch_{pitch_shift:+.1f}.wav"
                            effect_path = os.path.join(effects_dir, effect_filename)
                            sf.write(effect_path, pitch_audio, sr)
                            
                            # 创建效果样本信息
                            effect_sample = sample.copy()
                            effect_sample.update({
                                "output_path": effect_path,
                                "original_sample_index": sample_idx,
                                "effect_type": "pitch",
                                "effect_params": {"pitch_shift": pitch_shift},
                                "is_effect_enhanced": True
                            })
                            enhanced_samples.append(effect_sample)
                    
                    elif effect_type == "reverb":
                        # 应用不同类型的混响
                        reverb_configs = [
                            {"reverb_type": "room", "wet_level": 0.2, "room_size": 0.3},
                            {"reverb_type": "hall", "wet_level": 0.3, "room_size": 0.6},
                            {"reverb_type": "room", "wet_level": 0.4, "room_size": 0.8}
                        ]
                        
                        for i, config in enumerate(reverb_configs):
                            reverb_audio = effects_processor.add_reverb(
                                audio, sr, 
                                config["reverb_type"], 
                                config["wet_level"], 
                                config["room_size"]
                            )
                            
                            # 保存混响音频
                            base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                            effect_filename = f"{base_name}_reverb_{i+1}.wav"
                            effect_path = os.path.join(effects_dir, effect_filename)
                            sf.write(effect_path, reverb_audio, sr)
                            
                            # 创建效果样本信息
                            effect_sample = sample.copy()
                            effect_sample.update({
                                "output_path": effect_path,
                                "original_sample_index": sample_idx,
                                "effect_type": "reverb",
                                "effect_params": config,
                                "is_effect_enhanced": True
                            })
                            enhanced_samples.append(effect_sample)
                    
                    elif effect_type == "echo":
                        # 应用不同的回声效果
                        echo_configs = [
                            {"delay": 0.15, "decay": 0.3},
                            {"delay": 0.25, "decay": 0.4},
                            {"delay": 0.35, "decay": 0.5}
                        ]
                        
                        for i, config in enumerate(echo_configs):
                            echo_audio = effects_processor.add_echo(
                                audio, sr, 
                                config["delay"], 
                                config["decay"]
                            )
                            
                            # 保存回声音频
                            base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                            effect_filename = f"{base_name}_echo_{i+1}.wav"
                            effect_path = os.path.join(effects_dir, effect_filename)
                            sf.write(effect_path, echo_audio, sr)
                            
                            # 创建效果样本信息
                            effect_sample = sample.copy()
                            effect_sample.update({
                                "output_path": effect_path,
                                "original_sample_index": sample_idx,
                                "effect_type": "echo",
                                "effect_params": config,
                                "is_effect_enhanced": True
                            })
                            enhanced_samples.append(effect_sample)
                    
                    elif effect_type == "noise":
                        # 应用不同类型的噪音
                        noise_configs = [
                            {"noise_type": "white", "snr_db": 15.0},
                            {"noise_type": "pink", "snr_db": 12.0},
                            {"noise_type": "environmental", "snr_db": 18.0}
                        ]
                        
                        for i, config in enumerate(noise_configs):
                            noise_audio = effects_processor.add_noise_advanced(
                                audio, sr, 
                                config["noise_type"], 
                                config["snr_db"]
                            )
                            
                            # 保存噪音音频
                            base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                            effect_filename = f"{base_name}_noise_{config['noise_type']}.wav"
                            effect_path = os.path.join(effects_dir, effect_filename)
                            sf.write(effect_path, noise_audio, sr)
                            
                            # 创建效果样本信息
                            effect_sample = sample.copy()
                            effect_sample.update({
                                "output_path": effect_path,
                                "original_sample_index": sample_idx,
                                "effect_type": "noise",
                                "effect_params": config,
                                "is_effect_enhanced": True
                            })
                            enhanced_samples.append(effect_sample)
                
                self.logger.debug(f"高级效果处理完成 ({sample_idx+1}/{len(samples)})")
                
            except Exception as e:
                self.logger.error(f"高级效果处理失败 {sample['output_path']}: {e}")
        
        self.logger.info(f"高级音频效果处理完成: {len(enhanced_samples)} 个增强样本")
        
        return enhanced_samples
    
    def split_dataset(self, samples: List[Dict]) -> Dict[str, List[Dict]]:
        """
        分割数据集为训练/验证/测试集
        
        Args:
            samples: 样本列表
            
        Returns:
            Dict[str, List[Dict]]: 分割后的数据集
        """
        self.logger.info(f"开始分割数据集，总样本: {len(samples)}")
        
        # 按类别分组
        positive_samples = [s for s in samples if s["label"] == 1]
        negative_samples = [s for s in samples if s["label"] == 0]
        
        # 打乱样本顺序
        random.shuffle(positive_samples)
        random.shuffle(negative_samples)
        
        def split_samples(sample_list: List[Dict]) -> Tuple[List[Dict], List[Dict], List[Dict]]:
            """分割样本列表"""
            n_total = len(sample_list)
            n_train = int(n_total * self.config.train_ratio)
            n_val = int(n_total * self.config.val_ratio)
            
            train = sample_list[:n_train]
            val = sample_list[n_train:n_train + n_val]
            test = sample_list[n_train + n_val:]
            
            return train, val, test
        
        # 分别分割正负样本
        pos_train, pos_val, pos_test = split_samples(positive_samples)
        neg_train, neg_val, neg_test = split_samples(negative_samples)
        
        # 合并并打乱
        train_set = pos_train + neg_train
        val_set = pos_val + neg_val
        test_set = pos_test + neg_test
        
        random.shuffle(train_set)
        random.shuffle(val_set)
        random.shuffle(test_set)
        
        dataset_splits = {
            "train": train_set,
            "val": val_set,
            "test": test_set
        }
        
        # 打印统计信息
        for split_name, split_samples in dataset_splits.items():
            pos_count = sum(1 for s in split_samples if s["label"] == 1)
            neg_count = sum(1 for s in split_samples if s["label"] == 0)
            self.logger.info(f"{split_name}: {len(split_samples)} 样本 (正样本: {pos_count}, 负样本: {neg_count})")
        
        return dataset_splits
    
    def save_dataset(self, dataset_splits: Dict[str, List[Dict]], metadata: Dict) -> str:
        """
        保存数据集信息
        
        Args:
            dataset_splits: 数据集分割
            metadata: 元数据
            
        Returns:
            str: 数据集文件路径
        """
        # 创建数据集信息
        dataset_info = {
            "metadata": metadata,
            "config": asdict(self.config),
            "statistics": {
                "total_samples": sum(len(samples) for samples in dataset_splits.values()),
                "train_samples": len(dataset_splits["train"]),
                "val_samples": len(dataset_splits["val"]),
                "test_samples": len(dataset_splits["test"]),
                "positive_samples": sum(1 for samples in dataset_splits.values() 
                                      for s in samples if s["label"] == 1),
                "negative_samples": sum(1 for samples in dataset_splits.values() 
                                      for s in samples if s["label"] == 0),
            },
            "splits": dataset_splits
        }
        
        # 保存数据集文件
        dataset_file = os.path.join(self.config.output_dir, "kws_dataset.json")
        with open(dataset_file, 'w', encoding='utf-8') as f:
            json.dump(dataset_info, f, ensure_ascii=False, indent=2)
        
        # 保存每个分割的单独文件
        for split_name, samples in dataset_splits.items():
            split_file = os.path.join(self.config.output_dir, f"{split_name}_set.json")
            with open(split_file, 'w', encoding='utf-8') as f:
                json.dump(samples, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"数据集保存完成: {dataset_file}")
        
        return dataset_file
    
    def generate_complete_dataset(self,
                                wake_words: List[str],
                                negative_texts: Optional[List[str]] = None,
                                negative_audio_dir: Optional[str] = None,
                                speakers: Optional[List[str]] = None,
                                enable_advanced_effects: bool = True) -> str:
        """
        生成完整的KWS数据集
        
        Args:
            wake_words: 唤醒词列表
            negative_texts: 负样本文本列表
            negative_audio_dir: 负样本音频目录
            speakers: 说话人列表
            enable_advanced_effects: 是否启用高级音频效果
            
        Returns:
            str: 数据集文件路径
        """
        self.logger.info("开始生成完整的KWS数据集")
        
        # 1. 生成正样本
        positive_samples = self.generate_positive_samples(wake_words, speakers)
        
        # 2. 生成负样本
        negative_samples = self.generate_negative_samples(negative_texts, negative_audio_dir)
        
        # 3. 合并所有样本
        all_samples = positive_samples + negative_samples
        
        # 4. 应用数据增强
        augmented_samples = self.apply_augmentation(all_samples)
        
        # 5. 应用高级音频效果
        effect_enhanced_samples = []
        if enable_advanced_effects:
            effect_enhanced_samples = self.apply_advanced_effects(all_samples)
            augmented_samples.extend(effect_enhanced_samples)
        
        # 6. 分割数据集
        dataset_splits = self.split_dataset(augmented_samples)
        
        # 7. 准备元数据
        metadata = {
            "wake_words": wake_words,
            "speakers": speakers,
            "generation_time": str(np.datetime64('now')),
            "sample_rate": self.config.sample_rate,
            "total_original_samples": len(all_samples),
            "total_augmented_samples": len(augmented_samples),
            "effect_enhanced_samples": len(effect_enhanced_samples),
            "advanced_effects_enabled": enable_advanced_effects
        }
        
        # 8. 保存数据集
        dataset_file = self.save_dataset(dataset_splits, metadata)
        
        self.logger.info("完整数据集生成完成")
        self.logger.info(f"  - 原始样本: {len(all_samples)}")
        self.logger.info(f"  - 增强样本: {len(augmented_samples) - len(effect_enhanced_samples)}")
        self.logger.info(f"  - 效果增强样本: {len(effect_enhanced_samples)}")
        
        return dataset_file


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="数据生成器测试")
    parser.add_argument("--wake-words", nargs='+', default=["小爱同学", "Hey Siri"], help="唤醒词列表")
    parser.add_argument("--output-dir", type=str, default="test_dataset", help="输出目录")
    parser.add_argument("--negative-texts", nargs='*', help="负样本文本列表")
    parser.add_argument("--negative-audio-dir", type=str, help="负样本音频目录")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = DataGenerationConfig(
        output_dir=args.output_dir,
        variations_per_wake_word=3,  # 测试用较小值
        augmentations_per_sample=2,
        max_negative_samples=10
    )
    
    # 创建数据生成器
    data_gen = DataGenerator(config)
    
    # 生成数据集
    dataset_file = data_gen.generate_complete_dataset(
        wake_words=args.wake_words,
        negative_texts=args.negative_texts,
        negative_audio_dir=args.negative_audio_dir
    )
    
    print(f"数据集生成完成: {dataset_file}")


if __name__ == "__main__":
    main()