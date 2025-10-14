"""
优化的数据生成器
消除冗余变体生成，提高效率和逻辑清晰度
"""

import os
import json
import random
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import numpy as np
import soundfile as sf

from .tts_generator import TTSGenerator
from .noise_augmenter import NoiseAugmenter
from .modern_audio_augmenter import ModernAudioAugmenter
from ..utils.logger import get_logger


class OptimizedDataGenerationConfig:
    """优化的数据生成配置"""
    
    def __init__(self,
                 output_dir: str,
                 base_samples_per_word: int = 1,  # 每个唤醒词的基础样本数量
                 speakers_per_word: int = 3,      # 每个唤醒词使用的说话人数量
                 max_negative_samples: int = 100,
                 sample_rate: int = 22050,
                 tts_config=None,
                 augmentation_config=None,
                 enable_augmentation: bool = True,
                 augmentation_strategy: str = "all_branches"):  # "all_branches", "random_selection", "custom"
        
        self.output_dir = output_dir
        self.base_samples_per_word = base_samples_per_word
        self.speakers_per_word = speakers_per_word
        self.max_negative_samples = max_negative_samples
        self.sample_rate = sample_rate
        self.tts_config = tts_config
        self.augmentation_config = augmentation_config
        self.enable_augmentation = enable_augmentation
        self.augmentation_strategy = augmentation_strategy


class OptimizedDataGenerator:
    """优化的数据生成器"""
    
    def __init__(self, config: OptimizedDataGenerationConfig):
        self.config = config
        self.logger = get_logger(__name__)
        
        # 初始化TTS生成器
        self.tts_generator = TTSGenerator(config.tts_config)
        
        # 初始化音频增强器
        if config.enable_augmentation:
            # 优先使用现代音频增强器
            try:
                self.modern_augmenter = ModernAudioAugmenter(
                    sample_rate=config.sample_rate,
                    enable_noise=True,
                    enable_rir=True,
                    enable_distortion=True,
                    enable_compression=True,
                    enable_filtering=True,
                    noise_prob=0.4,
                    rir_prob=0.3,
                    distortion_prob=0.2,
                    compression_prob=0.25,
                    filtering_prob=0.3
                )
                self.use_modern_augmenter = True
                self.logger.info("使用现代音频增强器 (audiomentations)")
            except Exception as e:
                self.logger.warning(f"现代音频增强器初始化失败: {e}")
                self.modern_augmenter = None
                self.use_modern_augmenter = False
            
            # 备用传统增强器
            if config.augmentation_config:
                self.noise_augmenter = NoiseAugmenter(config.augmentation_config)
            else:
                self.noise_augmenter = None
        else:
            self.modern_augmenter = None
            self.noise_augmenter = None
            self.use_modern_augmenter = False
        
        self.logger.info("优化数据生成器初始化完成")
    
    def generate_dataset(self,
                        wake_words: List[str],
                        negative_texts: Optional[List[str]] = None,
                        negative_audio_dir: Optional[str] = None,
                        speakers: Optional[List[str]] = None) -> Dict:
        """
        生成完整数据集
        
        Args:
            wake_words: 唤醒词列表
            negative_texts: 负样本文本列表
            negative_audio_dir: 负样本音频目录
            speakers: 说话人列表
            
        Returns:
            Dict: 生成结果统计
        """
        self.logger.info("开始生成优化数据集")
        # 入口参数日志
        self.logger.info(f"[generate_dataset] wake_words={wake_words}, negative_texts={negative_texts}, negative_audio_dir={negative_audio_dir}, speakers={speakers}")
        # 创建输出目录
        os.makedirs(self.config.output_dir, exist_ok=True)
        # 第一阶段：生成基础音频样本
        base_positive_samples = self._generate_base_positive_samples(wake_words, speakers)
        base_negative_samples = self._generate_base_negative_samples(negative_texts, negative_audio_dir, speakers)
        self.logger.info(f"[generate_dataset] 基础样本统计: 正样本={len(base_positive_samples)}, 负样本={len(base_negative_samples)}")
        all_base_samples = base_positive_samples + base_negative_samples
        # 第二阶段：应用音频增强
        if self.config.enable_augmentation and self.noise_augmenter:
            self.logger.info("[generate_dataset] 开始应用音频增强")
            final_samples = self._apply_augmentation_to_samples(all_base_samples)
        else:
            self.logger.info("[generate_dataset] 未启用增强，直接复制基础样本")
            final_samples = self._copy_base_samples_to_final(all_base_samples)
        # 生成数据集统计
        dataset_stats = self._generate_dataset_statistics(final_samples)
        # 保存数据集信息
        self._save_dataset_info(dataset_stats, final_samples)
        self.logger.info(f"优化数据集生成完成: {dataset_stats['total_samples']} 个样本")
        return dataset_stats
    
    def _generate_base_positive_samples(self, wake_words: List[str], speakers: Optional[List[str]]) -> List[Dict]:
        """生成基础正样本（不重复）"""
        self.logger.info("生成基础正样本")
        base_positive_dir = os.path.join(self.config.output_dir, "base_positive")
        os.makedirs(base_positive_dir, exist_ok=True)
        available_speakers = speakers or self.tts_generator.get_available_speakers()
        if not available_speakers:
            available_speakers = [None]
        self.logger.info(f"基础正样本使用说话人列表: {available_speakers}")
        if speakers is None and len(available_speakers) > self.config.speakers_per_word:
            available_speakers = available_speakers[:self.config.speakers_per_word]
        self.logger.debug(f"[positive] 实际遍历说话人列表: {available_speakers}")
        base_samples = []
        for word_idx, wake_word in enumerate(wake_words):
            for base_idx in range(self.config.base_samples_per_word):
                for spk_idx, speaker in enumerate(available_speakers):
                    clean_word = ''.join(c for c in wake_word if c.isalnum() or c in '-_')
                    filename = f"pos_{clean_word}_w{word_idx:02d}_b{base_idx:02d}_s{spk_idx:02d}.wav"
                    output_path = os.path.join(base_positive_dir, filename)
                    self.logger.debug(f"[positive] 合成: word='{wake_word}', speaker={speaker}, 输出='{output_path}'")
                    success = self.tts_generator.synthesize(wake_word, output_path, speaker)
                    if success:
                        sample_info = {
                            "text": wake_word,
                            "output_path": output_path,
                            "filename": filename,
                            "wake_word": wake_word,
                            "word_index": word_idx,
                            "base_index": base_idx,
                            "speaker": speaker,
                            "speaker_index": spk_idx,
                            "sample_type": "positive",
                            "is_wake_word": True,
                            "label": 1,
                            "is_base_sample": True,
                            "success": True
                        }
                        base_samples.append(sample_info)
                        self.logger.debug(f"基础正样本生成成功: {filename}")
                    else:
                        self.logger.error(f"基础正样本生成失败: {wake_word} - {speaker}")
        self.logger.info(f"基础正样本生成完成: {len(base_samples)} 个样本")
        return base_samples
    
    def _generate_base_negative_samples(self, 
                                      negative_texts: Optional[List[str]], 
                                      negative_audio_dir: Optional[str],
                                      speakers: Optional[List[str]]) -> List[Dict]:
        """生成基础负样本（不重复）"""
        self.logger.info("生成基础负样本")
        base_negative_dir = os.path.join(self.config.output_dir, "base_negative")
        os.makedirs(base_negative_dir, exist_ok=True)
        base_samples = []
        # 方法1: TTS合成负样本
        if negative_texts:
            available_speakers = speakers or self.tts_generator.get_available_speakers()
            if not available_speakers:
                available_speakers = [None]
            self.logger.info(f"基础负样本使用说话人列表: {available_speakers}")
            speaker_iter = available_speakers[:self.config.speakers_per_word] if speakers is None else available_speakers
            for word_idx, negative_text in enumerate(negative_texts):
                for spk_idx, speaker in enumerate(speaker_iter):
                    clean_text = ''.join(c for c in negative_text if c.isalnum() or c in '-_')
                    filename = f"neg_{clean_text}_w{word_idx:02d}_s{spk_idx:02d}.wav"
                    output_path = os.path.join(base_negative_dir, filename)
                    self.logger.debug(f"[negative] 合成: text='{negative_text}', speaker={speaker}, 输出='{output_path}'")
                    success = self.tts_generator.synthesize(negative_text, output_path, speaker)
                    if success:
                        sample_info = {
                            "text": negative_text,
                            "output_path": output_path,
                            "filename": filename,
                            "wake_word": negative_text,
                            "word_index": word_idx,
                            "speaker": speaker,
                            "speaker_index": spk_idx,
                            "sample_type": "negative",
                            "is_wake_word": False,
                            "label": 0,
                            "is_base_sample": True,
                            "success": True
                        }
                        base_samples.append(sample_info)
                    else:
                        self.logger.error(f"基础负样本生成失败: {negative_text} - {speaker}")
        # 方法2: 复制现有音频文件
        if negative_audio_dir and os.path.exists(negative_audio_dir):
            self.logger.info(f"[negative] 复制现有负样本: 来源='{negative_audio_dir}'")
            self._copy_existing_negative_audio(negative_audio_dir, base_negative_dir, base_samples)
        self.logger.info(f"基础负样本生成完成: {len(base_samples)} 个样本")
        return base_samples
    
    def _copy_existing_negative_audio(self, source_dir: str, target_dir: str, base_samples: List[Dict]):
        """复制现有的负样本音频文件"""
        audio_files = []
        for ext in ['.wav', '.mp3', '.flac', '.m4a']:
            audio_files.extend(Path(source_dir).rglob(f'*{ext}'))
        
        # 限制文件数量
        if len(audio_files) > self.config.max_negative_samples:
            audio_files = random.sample(audio_files, self.config.max_negative_samples)
        
        for i, audio_file in enumerate(audio_files):
            try:
                # 加载音频
                audio, sr = sf.read(str(audio_file))
                
                # 确保单声道
                if audio.ndim > 1:
                    audio = np.mean(audio, axis=1)
                
                # 重采样到目标采样率
                if sr != self.config.sample_rate:
                    import librosa
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=self.config.sample_rate)
                
                # 保存到目标目录
                filename = f"neg_audio_{i:04d}.wav"
                output_path = os.path.join(target_dir, filename)
                sf.write(output_path, audio, self.config.sample_rate)
                
                sample_info = {
                    "text": f"audio_file_{i}",
                    "output_path": output_path,
                    "filename": filename,
                    "original_file": str(audio_file),
                    "sample_type": "negative",
                    "is_wake_word": False,
                    "label": 0,
                    "is_base_sample": True,
                    "success": True
                }
                base_samples.append(sample_info)
                
            except Exception as e:
                self.logger.error(f"复制音频文件失败 {audio_file}: {e}")
    
    def _apply_augmentation_to_samples(self, base_samples: List[Dict]) -> List[Dict]:
        """对基础样本应用音频增强"""
        self.logger.info("开始应用音频增强")
        
        augmented_dir = os.path.join(self.config.output_dir, "augmented")
        os.makedirs(augmented_dir, exist_ok=True)
        
        final_samples = []
        
        if self.use_modern_augmenter and self.modern_augmenter:
            # 使用现代音频增强器
            self.logger.info("使用现代音频增强器进行增强")
            
            # 定义增强类型
            augmentation_types = [
                ("original", "原始音频"),
                ("noise", "噪声增强"),
                ("rir", "房间脉冲响应增强"),
                ("distortion", "失真增强"),
                ("compression", "压缩增强"),
                ("filtering", "滤波增强"),
                ("random", "随机混合增强")
            ]
            
            for sample_idx, base_sample in enumerate(base_samples):
                try:
                    # 加载基础音频
                    audio, sr = sf.read(base_sample["output_path"])
                    
                    # 对每种增强类型进行处理
                    for aug_idx, (aug_type, aug_desc) in enumerate(augmentation_types):
                        
                        # 应用增强
                        if aug_type == "original":
                            augmented_audio = audio.copy()
                            aug_params = {"type": "original"}
                        else:
                            augmented_audio = self.modern_augmenter.apply_augmentation(audio, aug_type)
                            aug_params = {"type": aug_type, "description": aug_desc}
                        
                        # 生成增强样本文件名
                        base_name = os.path.splitext(base_sample["filename"])[0]
                        aug_filename = f"{base_name}_{aug_type}.wav"
                        aug_path = os.path.join(augmented_dir, aug_filename)
                        
                        # 保存增强音频
                        sf.write(aug_path, augmented_audio, sr)
                        
                        # 创建增强样本信息
                        aug_sample = base_sample.copy()
                        aug_sample.update({
                            "output_path": aug_path,
                            "filename": aug_filename,
                            "base_sample_index": sample_idx,
                            "augmentation_branch": aug_type,
                            "augmentation_index": aug_idx,
                            "augmentation_params": aug_params,
                            "augmentation_description": aug_desc,
                            "is_augmented": aug_type != "original",
                            "is_base_sample": False,
                            "augmenter_type": "modern"
                        })
                        
                        final_samples.append(aug_sample)
                        
                except Exception as e:
                    self.logger.error(f"现代增强器处理失败 {base_sample['filename']}: {e}")
                    
        elif self.noise_augmenter:
            # 使用传统音频增强器
            self.logger.info("使用传统音频增强器进行增强")
            
            # 获取增强分支
            augmentation_branches = self.noise_augmenter.get_augmentation_branches()
            self.logger.info(f"可用增强分支: {len(augmentation_branches)}")
            
            for sample_idx, base_sample in enumerate(base_samples):
                try:
                    # 加载基础音频
                    audio, sr = sf.read(base_sample["output_path"])
                    
                    # 对每个增强分支进行处理
                    for branch_idx, branch in enumerate(augmentation_branches):
                        
                        # 应用增强
                        if branch["name"] == "original":
                            augmented_audio = audio.copy()
                            aug_params = {}
                        else:
                            augmented_audio, aug_params = self.noise_augmenter.apply_specific_augmentation(
                                audio, sr, branch["params"]
                            )
                        
                        # 生成增强样本文件名
                        base_name = os.path.splitext(base_sample["filename"])[0]
                        aug_filename = f"{base_name}_{branch['name']}.wav"
                        aug_path = os.path.join(augmented_dir, aug_filename)
                        
                        # 保存增强音频
                        sf.write(aug_path, augmented_audio, sr)
                        
                        # 创建增强样本信息
                        aug_sample = base_sample.copy()
                        aug_sample.update({
                            "output_path": aug_path,
                            "filename": aug_filename,
                            "base_sample_index": sample_idx,
                            "augmentation_branch": branch["name"],
                            "augmentation_index": branch_idx,
                            "augmentation_params": aug_params,
                            "augmentation_description": branch["description"],
                            "is_augmented": branch["name"] != "original",
                            "is_base_sample": False,
                            "augmenter_type": "traditional"
                        })
                        
                        final_samples.append(aug_sample)
                        
                except Exception as e:
                    self.logger.error(f"传统增强器处理失败 {base_sample['filename']}: {e}")
        else:
            # 没有增强器可用，直接复制基础样本
            self.logger.warning("没有可用的音频增强器，直接复制基础样本")
            final_samples = self._copy_base_samples_to_final(base_samples)
        
        self.logger.info(f"音频增强完成: {len(base_samples)} → {len(final_samples)} 个样本")
        return final_samples
    
    def _copy_base_samples_to_final(self, base_samples: List[Dict]) -> List[Dict]:
        """如果不启用增强，将基础样本复制到最终目录"""
        final_dir = os.path.join(self.config.output_dir, "final")
        os.makedirs(final_dir, exist_ok=True)
        
        final_samples = []
        
        for sample in base_samples:
            # 复制文件到最终目录
            final_filename = sample["filename"]
            final_path = os.path.join(final_dir, final_filename)
            
            try:
                import shutil
                shutil.copy2(sample["output_path"], final_path)
                
                final_sample = sample.copy()
                final_sample.update({
                    "output_path": final_path,
                    "is_base_sample": False,
                    "is_augmented": False
                })
                
                final_samples.append(final_sample)
                
            except Exception as e:
                self.logger.error(f"复制文件失败 {sample['filename']}: {e}")
        
        return final_samples
    
    def _generate_dataset_statistics(self, final_samples: List[Dict]) -> Dict:
        """生成数据集统计信息"""
        stats = {
            "total_samples": len(final_samples),
            "positive_samples": len([s for s in final_samples if s["label"] == 1]),
            "negative_samples": len([s for s in final_samples if s["label"] == 0]),
            "augmented_samples": len([s for s in final_samples if s.get("is_augmented", False)]),
            "original_samples": len([s for s in final_samples if not s.get("is_augmented", False)]),
            "speakers": list(set(s.get("speaker") for s in final_samples if s.get("speaker"))),
            # 修正：speakers_used 从最终样本聚合，避免未定义变量
            "speakers_used": list(set(s.get("speaker") for s in final_samples if s.get("speaker"))),
            "wake_words": list(set(s.get("wake_word") for s in final_samples if s.get("is_wake_word", False))),
            "augmentation_branches": list(set(s.get("augmentation_branch") for s in final_samples if s.get("augmentation_branch")))
        }
        
        return stats
    
    def _save_dataset_info(self, stats: Dict, samples: List[Dict]):
        """保存数据集信息"""
        dataset_info = {
            "config": {
                "base_samples_per_word": self.config.base_samples_per_word,
                "speakers_per_word": self.config.speakers_per_word,
                "enable_augmentation": self.config.enable_augmentation,
                "augmentation_strategy": self.config.augmentation_strategy
            },
            "statistics": stats,
            "samples": samples
        }
        
        info_file = os.path.join(self.config.output_dir, "optimized_dataset_info.json")
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump(dataset_info, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"数据集信息已保存: {info_file}")