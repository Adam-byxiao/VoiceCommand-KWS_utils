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
    
    # 生成参数 - 重新定义含义
    variations_per_wake_word: int = 1  # 每个唤醒词的基础TTS样本数量（建议设为1以避免冗余）
    augmentations_per_sample: int = 3  # 已弃用，由增强分支自动确定
    max_negative_samples: int = 1000
    
    # 新增参数 - 更清晰的配置
    base_samples_per_word: int = 1  # 每个唤醒词生成的基础音频数量（推荐值：1）
    speakers_per_word: Optional[int] = None  # 每个唤醒词使用的说话人数量（None表示使用所有可用说话人）
    enable_augmentation_optimization: bool = True  # 是否启用增强优化（避免重复增强相同音频）
    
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
        生成正样本（唤醒词）- 优化版本
        
        使用优化的数据生成逻辑：
        1. 每个唤醒词只生成必要的基础TTS音频（通常为1个）
        2. 根据配置限制说话人数量
        3. 避免重复生成相同的音频内容
        
        Args:
            wake_words: 唤醒词列表
            speakers: 说话人列表
            
        Returns:
            List[Dict]: 生成的正样本信息
        """
        self.logger.info(f"开始生成正样本（优化模式），唤醒词: {wake_words}")
        
        # 创建正样本目录
        positive_dir = os.path.join(self.config.output_dir, "positive")
        os.makedirs(positive_dir, exist_ok=True)
        
        # 确定实际使用的基础样本数量
        base_samples = self.config.base_samples_per_word or self.config.variations_per_wake_word
        if base_samples > 1:
            self.logger.warning(f"基础样本数量设为 {base_samples}，建议设为1以获得最佳效率")
        
        # 处理说话人列表
        if speakers and self.config.speakers_per_word:
            # 限制说话人数量
            if len(speakers) > self.config.speakers_per_word:
                speakers = speakers[:self.config.speakers_per_word]
                self.logger.info(f"限制说话人数量为 {self.config.speakers_per_word}")
        
        # 使用优化的TTS生成策略
        self.logger.info(f"优化TTS生成: base_samples={base_samples}, speakers={len(speakers) if speakers else 'auto'}")
        dataset_info = self.tts_generator.generate_wake_words(
            wake_words=wake_words,
            output_dir=positive_dir,
            speakers=speakers,
            variations_per_word=base_samples  # 使用优化的基础样本数量
        )
        
        # 提取成功的样本
        positive_samples = [
            sample for sample in dataset_info["samples"] 
            if sample["success"]
        ]
        
        # 为每个样本添加标签信息和优化标记
        for sample in positive_samples:
            sample.update({
                "sample_type": "positive",
                "is_wake_word": True,
                "label": 1,
                "generation_mode": "optimized",
                "base_sample": True  # 标记为基础样本，后续会通过增强生成变体
            })
        
        self.logger.info(f"正样本生成完成: {len(positive_samples)} 个基础样本")
        self.logger.info(f"  - 每个唤醒词的基础样本数: {base_samples}")
        self.logger.info(f"  - 说话人数量: {len(speakers) if speakers else '自动'}")
        self.logger.info(f"  - 后续将通过增强生成更多变体")
        
        return positive_samples
    
    def generate_negative_samples(self, 
                                negative_texts: Optional[List[str]] = None,
                                negative_audio_dir: Optional[str] = None,
                                speakers: Optional[List[str]] = None) -> List[Dict]:
        """
        生成负样本（非唤醒词）- 优化版本
        
        使用优化的数据生成逻辑：
        1. 每个负样本文本只生成必要的基础TTS音频（通常为1个）
        2. 根据配置限制说话人数量
        3. 避免重复生成相同的音频内容
        
        Args:
            negative_texts: 负样本文本列表
            negative_audio_dir: 负样本音频目录
            speakers: 说话人列表
            
        Returns:
            List[Dict]: 生成的负样本信息
        """
        self.logger.info("开始生成负样本（优化模式）")
        
        negative_samples = []
        
        # 创建负样本目录
        negative_dir = os.path.join(self.config.output_dir, "negative")
        os.makedirs(negative_dir, exist_ok=True)
        
        # 确定实际使用的基础样本数量
        base_samples = self.config.base_samples_per_word or self.config.variations_per_wake_word
        if base_samples > 1:
            self.logger.warning(f"负样本基础样本数量设为 {base_samples}，建议设为1以获得最佳效率")
        
        # 处理说话人列表
        if speakers and self.config.speakers_per_word:
            # 限制说话人数量
            if len(speakers) > self.config.speakers_per_word:
                speakers = speakers[:self.config.speakers_per_word]
                self.logger.info(f"限制负样本说话人数量为 {self.config.speakers_per_word}")
        
        # 方法1: 使用TTS合成负样本文本
        if negative_texts:
            self.logger.info(f"使用TTS合成负样本: {len(negative_texts)} 个文本")
            
            # 限制负样本数量
            if len(negative_texts) > self.config.max_negative_samples:
                negative_texts = random.sample(negative_texts, self.config.max_negative_samples)
            
            # 准备负样本的文本、说话人和元数据（优化版本）
            all_texts = []
            all_speakers = []
            all_metadata = []
            
            available_speakers = speakers or [None]
            
            for word_idx, negative_text in enumerate(negative_texts):
                # 优化：只生成必要的基础样本数量
                for var_idx in range(base_samples):
                    for spk_idx, speaker in enumerate(available_speakers):
                        all_texts.append(negative_text)
                        all_speakers.append(speaker)
                        all_metadata.append({
                            "wake_word": negative_text,
                            "word_index": word_idx,
                            "variation": var_idx,
                            "speaker": speaker,
                            "speaker_index": spk_idx,
                            "label": 0,  # 负样本
                            "sample_type": "neg",  # 负样本标识
                            "generation_mode": "optimized",
                            "base_sample": True
                        })
            
            # 使用batch_synthesize直接生成负样本
            results = self.tts_generator.batch_synthesize(
                texts=all_texts,
                output_dir=negative_dir,
                speakers=all_speakers,
                filename_prefix="negative",
                metadata=all_metadata
            )
            
            # 处理合成结果（优化版本）
            for result in results:
                if result["success"]:
                    # 从metadata中获取信息
                    metadata = result.get("metadata", {})
                    sample = {
                        "text": result["text"],
                        "output_path": result["output_path"],
                        "speaker": result.get("speaker"),
                        "language": result.get("language"),
                        "sample_type": "negative",
                        "is_wake_word": False,
                        "label": 0,
                        "source": "tts",
                        "wake_word_index": metadata.get("word_index", 0),
                        "speaker_index": metadata.get("speaker_index", 0),
                        "variation_index": metadata.get("variation", 0),
                        "generation_mode": metadata.get("generation_mode", "optimized"),
                        "base_sample": metadata.get("base_sample", True)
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
                        "duration": len(audio) / self.config.sample_rate,
                        "generation_mode": "optimized",
                        "base_sample": True  # 音频文件作为基础样本
                    }
                    negative_samples.append(sample)
                    
                except Exception as e:
                    self.logger.error(f"处理负样本音频失败 {audio_file}: {e}")
        
        self.logger.info(f"负样本生成完成: {len(negative_samples)} 个基础样本")
        self.logger.info(f"  - TTS合成样本: {len([s for s in negative_samples if s.get('source') == 'tts'])}")
        self.logger.info(f"  - 音频文件样本: {len([s for s in negative_samples if s.get('source') == 'audio_file'])}")
        self.logger.info(f"  - 基础样本数量: {base_samples}")
        self.logger.info(f"  - 后续将通过增强生成更多变体")
        
        return negative_samples
    
    def apply_systematic_augmentation(self, samples: List[Dict]) -> List[Dict]:
        """
        对样本应用系统化数据增强，为每个样本生成所有可用的处理分支
        
        优化特性：
        1. 避免重复处理相同的音频内容
        2. 使用音频内容哈希进行去重
        3. 缓存增强结果以提高效率
        
        Args:
            samples: 原始样本列表
            
        Returns:
            List[Dict]: 增强后的样本列表（包含所有分支）
        """
        self.logger.info(f"开始系统化数据增强（优化模式），原始样本: {len(samples)}")
        
        # 获取所有可用的处理分支
        augmentation_branches = self.noise_augmenter.get_augmentation_branches()
        self.logger.info(f"可用处理分支: {len(augmentation_branches)}")
        
        augmented_samples = []
        
        # 创建增强目录
        augmented_dir = os.path.join(self.config.output_dir, "augmented")
        os.makedirs(augmented_dir, exist_ok=True)
        
        # 优化：音频内容缓存，避免重复处理相同音频
        audio_cache = {}  # 文件路径 -> 音频数据
        processed_audio_hashes = set()  # 已处理的音频内容哈希
        duplicate_count = 0
        
        for sample_idx, sample in enumerate(samples):
            try:
                # 优化：检查音频缓存
                audio_path = sample["output_path"]
                if audio_path in audio_cache:
                    audio, sr = audio_cache[audio_path]
                else:
                    # 加载原始音频
                    audio, sr = sf.read(audio_path)
                    
                    # 确保单声道
                    if audio.ndim > 1:
                        audio = np.mean(audio, axis=1)
                    
                    # 缓存音频数据
                    audio_cache[audio_path] = (audio, sr)
                
                # 优化：基于样本唯一标识检查是否已处理过相同样本
                if self.config.enable_augmentation_optimization:
                    import hashlib
                    # 创建基于样本内容的唯一标识（文本+说话人+其他关键信息）
                    sample_key = f"{sample.get('text', '')}__{sample.get('speaker', '')}__{sample.get('wake_word', '')}__{sample.get('sample_type', '')}"
                    sample_hash = hashlib.md5(sample_key.encode()).hexdigest()
                    if sample_hash in processed_audio_hashes:
                        duplicate_count += 1
                        self.logger.debug(f"跳过重复样本: {sample_key}")
                        continue
                    processed_audio_hashes.add(sample_hash)
                
                # 为每个处理分支生成样本
                for branch_idx, branch in enumerate(augmentation_branches):
                    # 应用特定的增强分支
                    if branch["name"] == "original":
                        # 原始样本，直接复制
                        augmented_audio = audio.copy()
                        aug_params = {}
                    else:
                        # 应用增强
                        augmented_audio, aug_params = self.noise_augmenter.apply_specific_augmentation(
                            audio, sr, branch["params"]
                        )
                    
                    # 生成增强样本文件名
                    base_name = os.path.splitext(os.path.basename(sample["output_path"]))[0]
                    branch_name = branch["name"]
                    aug_filename = f"{base_name}_{branch_name}.wav"
                    aug_path = os.path.join(augmented_dir, aug_filename)
                    
                    # 保存增强音频
                    sf.write(aug_path, augmented_audio, sr)
                    
                    # 创建增强样本信息
                    aug_sample = sample.copy()
                    aug_sample.update({
                        "output_path": aug_path,
                        "original_sample_index": sample_idx,
                        "augmentation_branch": branch["name"],
                        "augmentation_index": branch_idx,
                        "augmentation_params": aug_params,
                        "augmentation_description": branch["description"],
                        "is_augmented": branch["name"] != "original",
                        "filename": aug_filename
                    })
                    
                    augmented_samples.append(aug_sample)
                
                self.logger.debug(f"样本增强完成 ({sample_idx+1}/{len(samples)})")
                
            except Exception as e:
                self.logger.error(f"样本增强失败 {sample['output_path']}: {e}")
        
        self.logger.info(f"系统化数据增强完成: {len(augmented_samples)} 个样本")
        self.logger.info(f"  - 原始样本: {len(samples)}")
        self.logger.info(f"  - 处理分支数: {len(augmentation_branches)}")
        self.logger.info(f"  - 实际处理样本: {len(samples) - duplicate_count}")
        if duplicate_count > 0:
            self.logger.info(f"  - 跳过重复样本: {duplicate_count} (优化效果)")
        self.logger.info(f"  - 总样本数: {len(augmented_samples)}")
        self.logger.info(f"  - 音频缓存命中: {len(audio_cache)} 个文件")
        
        return augmented_samples
    
    def apply_augmentation(self, samples: List[Dict]) -> List[Dict]:
        """
        对样本应用数据增强（保持向后兼容）
        
        Args:
            samples: 原始样本列表
            
        Returns:
            List[Dict]: 增强后的样本列表
        """
        # 使用新的系统化增强方法
        return self.apply_systematic_augmentation(samples)
    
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
        negative_samples = self.generate_negative_samples(negative_texts, negative_audio_dir, speakers)
        
        # 3. 合并所有样本
        all_samples = positive_samples + negative_samples
        
        # 4. 应用系统化数据增强（包含所有处理分支）
        augmented_samples = self.apply_systematic_augmentation(all_samples)
        
        # 5. 分割数据集
        dataset_splits = self.split_dataset(augmented_samples)
        
        # 6. 计算数据量统计
        augmentation_branches = self.noise_augmenter.get_augmentation_branches()
        positive_count = len([s for s in all_samples if s.get('label') == 1])
        negative_count = len([s for s in all_samples if s.get('label') == 0])
        speaker_count = len(speakers) if speakers else 1
        branch_count = len(augmentation_branches)
        
        # 7. 准备元数据
        metadata = {
            "wake_words": wake_words,
            "speakers": speakers,
            "generation_time": str(np.datetime64('now')),
            "sample_rate": self.config.sample_rate,
            "total_original_samples": len(all_samples),
            "total_augmented_samples": len(augmented_samples),
            "data_volume_calculation": {
                "positive_samples_n": positive_count,
                "negative_samples_m": negative_count,
                "total_samples_n_plus_m": positive_count + negative_count,
                "speakers_k": speaker_count,
                "processing_branches_l": branch_count,
                "expected_total": (positive_count + negative_count) * speaker_count * branch_count,
                "actual_total": len(augmented_samples)
            },
            "processing_branches": [{
                "name": branch["name"],
                "description": branch["description"],
                "params": branch["params"]
            } for branch in augmentation_branches]
        }
        
        # 8. 保存数据集
        dataset_file = self.save_dataset(dataset_splits, metadata)
        
        self.logger.info("完整数据集生成完成")
        self.logger.info(f"  - 原始样本: {len(all_samples)}")
        self.logger.info(f"  - 系统化增强后总样本: {len(augmented_samples)}")
        self.logger.info(f"  - 数据量计算: ({positive_count}+{negative_count}) * {speaker_count} * {branch_count} = {metadata['data_volume_calculation']['expected_total']}")
        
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