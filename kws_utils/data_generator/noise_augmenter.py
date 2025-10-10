#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
噪声增强器模块
==============

用于对音频数据进行各种噪声增强和环境模拟，提高KWS系统的鲁棒性测试。

支持的增强类型：
- 背景噪声叠加（MUSAN数据集）
- 房间脉冲响应模拟（RIR）
- 音频失真和压缩
- 动态范围调整
- 语速和音调变化
"""

import os
import json
import logging
import random
from typing import List, Dict, Optional, Union, Tuple
from pathlib import Path
import numpy as np
import soundfile as sf
import librosa
from scipy import signal
from dataclasses import dataclass

try:
    import audiomentations as A
    AUDIOMENTATIONS_AVAILABLE = True
except ImportError:
    AUDIOMENTATIONS_AVAILABLE = False
    logging.warning("audiomentations库未安装，某些增强功能将不可用")

try:
    import pyroomacoustics as pra
    PYROOMACOUSTICS_AVAILABLE = True
except ImportError:
    PYROOMACOUSTICS_AVAILABLE = False
    logging.warning("pyroomacoustics库未安装，房间声学模拟功能将不可用")


@dataclass
class AugmentationConfig:
    """音频增强配置类"""
    # 噪声相关
    noise_dir: Optional[str] = None
    snr_range: Tuple[float, float] = (5.0, 20.0)
    noise_types: List[str] = None  # ["music", "speech", "noise"]
    
    # RIR相关
    rir_dir: Optional[str] = None
    room_sizes: List[str] = None  # ["small", "medium", "large"]
    
    # 音频处理
    sample_rate: int = 16000
    normalize: bool = True
    
    # 基本增强开关
    enable_noise: bool = True
    enable_rir: bool = True
    enable_speed_change: bool = True
    enable_pitch_shift: bool = True
    enable_compression: bool = True
    
    # 增强概率
    noise_prob: float = 0.8
    rir_prob: float = 0.3
    distortion_prob: float = 0.2
    speed_change_prob: float = 0.3
    
    # 参数范围
    speed_range: Tuple[float, float] = (0.8, 1.2)
    pitch_range: Tuple[float, float] = (-2.0, 2.0)  # 半音
    volume_range: Tuple[float, float] = (0.7, 1.3)
    
    # 高级音频效果配置（可选）
    advanced_effects: Optional[Dict] = None
    
    # UI新增的RIR配置
    rir_types: List[str] = None  # ["real_rirs", "simulated_rirs"]
    rir_probability: float = 0.3
    rir_wet_level: float = 0.5
    rir_room_size: str = "all"  # "all", "small", "medium", "large"
    
    # UI新增的背景噪音配置
    enable_background_noise: bool = False
    noise_probability: float = 0.4
    noise_fade: bool = True
    
    # 组合效果配置
    effect_order: str = "RIR → 噪音"  # "RIR → 噪音" 或 "噪音 → RIR"
    combined_probability: float = 0.2
    
    @classmethod
    def from_dict(cls, config_dict: Dict) -> 'AugmentationConfig':
        """从字典创建配置对象"""
        return cls(**config_dict)


class NoiseAugmenter:
    """噪声增强器主类"""
    
    def __init__(self, config: Optional[AugmentationConfig] = None):
        """
        初始化噪声增强器
        
        Args:
            config: 增强配置对象
        """
        self.config = config or AugmentationConfig()
        self.logger = logging.getLogger(__name__)
        
        # 加载噪声和RIR数据
        self.noise_files = self._load_noise_files()
        self.rir_files = self._load_rir_files()
        
        # 初始化audiomentations增强器
        self.augmenter = self._create_augmenter() if AUDIOMENTATIONS_AVAILABLE else None
        
        # 初始化高级音频效果处理器
        try:
            from .audio_effects import AudioEffectsProcessor, AudioEffectsConfig
            effects_config = AudioEffectsConfig(
                speed_range=self.config.speed_range,
                pitch_range=self.config.pitch_range,
                sample_rate=self.config.sample_rate
            )
            self.effects_processor = AudioEffectsProcessor(effects_config)
        except ImportError:
            self.logger.warning("音频效果处理器模块未找到，将使用基础音频处理功能")
            self.effects_processor = None
        
        self.logger.info(f"噪声增强器初始化完成，噪声文件: {len(self.noise_files)}, RIR文件: {len(self.rir_files)}")
    
    def _load_noise_files(self) -> Dict[str, List[str]]:
        """加载噪声文件"""
        noise_files = {"music": [], "speech": [], "noise": []}
        
        if not self.config.noise_dir or not os.path.exists(self.config.noise_dir):
            self.logger.warning("噪声目录不存在，跳过噪声文件加载")
            return noise_files
        
        try:
            for root, dirs, files in os.walk(self.config.noise_dir):
                for file in files:
                    if file.lower().endswith(('.wav', '.mp3', '.flac', '.m4a')):
                        file_path = os.path.join(root, file)
                        
                        # 根据目录结构分类噪声类型
                        if "music" in root.lower():
                            noise_files["music"].append(file_path)
                        elif "speech" in root.lower():
                            noise_files["speech"].append(file_path)
                        else:
                            noise_files["noise"].append(file_path)
            
            total_files = sum(len(files) for files in noise_files.values())
            self.logger.info(f"加载噪声文件: 音乐{len(noise_files['music'])}, "
                           f"语音{len(noise_files['speech'])}, 噪声{len(noise_files['noise'])}")
            
        except Exception as e:
            self.logger.error(f"加载噪声文件失败: {e}")
        
        return noise_files
    
    def _load_rir_files(self) -> List[str]:
        """加载RIR文件"""
        rir_files = []
        
        if not self.config.rir_dir or not os.path.exists(self.config.rir_dir):
            self.logger.warning("RIR目录不存在，跳过RIR文件加载")
            return rir_files
        
        try:
            for root, dirs, files in os.walk(self.config.rir_dir):
                for file in files:
                    if file.lower().endswith(('.wav', '.flac')):
                        rir_files.append(os.path.join(root, file))
            
            self.logger.info(f"加载RIR文件: {len(rir_files)}")
            
        except Exception as e:
            self.logger.error(f"加载RIR文件失败: {e}")
        
        return rir_files
    
    def _create_augmenter(self):
        """创建audiomentations增强器"""
        if not AUDIOMENTATIONS_AVAILABLE:
            return None
        
        transforms = []
        
        # 添加各种增强变换
        if self.config.speed_change_prob > 0:
            transforms.append(
                A.TimeStretch(
                    min_rate=self.config.speed_range[0],
                    max_rate=self.config.speed_range[1],
                    p=self.config.speed_change_prob
                )
            )
        
        if self.config.distortion_prob > 0:
            transforms.extend([
                A.AddGaussianNoise(min_amplitude=0.001, max_amplitude=0.015, p=self.config.distortion_prob),
                A.Gain(min_gain_db=-6, max_gain_db=6, p=self.config.distortion_prob),
                A.Mp3Compression(min_bitrate=32, max_bitrate=128, p=self.config.distortion_prob * 0.5),
            ])
        
        return A.Compose(transforms) if transforms else None
    
    def add_noise(self, 
                  audio: np.ndarray, 
                  sr: int,
                  snr_db: Optional[float] = None,
                  noise_type: Optional[str] = None) -> np.ndarray:
        """
        添加背景噪声
        
        Args:
            audio: 输入音频
            sr: 采样率
            snr_db: 信噪比（dB），None则随机选择
            noise_type: 噪声类型，None则随机选择
            
        Returns:
            np.ndarray: 增强后的音频
        """
        if not self.noise_files or not any(self.noise_files.values()):
            self.logger.warning("没有可用的噪声文件")
            return audio
        
        try:
            # 选择噪声类型
            if noise_type is None:
                available_types = [t for t, files in self.noise_files.items() if files]
                if not available_types:
                    return audio
                noise_type = random.choice(available_types)
            
            if noise_type not in self.noise_files or not self.noise_files[noise_type]:
                self.logger.warning(f"噪声类型 {noise_type} 不可用")
                return audio
            
            # 选择噪声文件
            noise_file = random.choice(self.noise_files[noise_type])
            
            # 加载噪声
            noise, noise_sr = sf.read(noise_file)
            
            # 重采样噪声到目标采样率
            if noise_sr != sr:
                noise = librosa.resample(noise, orig_sr=noise_sr, target_sr=sr)
            
            # 确保噪声是单声道
            if noise.ndim > 1:
                noise = np.mean(noise, axis=1)
            
            # 调整噪声长度
            if len(noise) < len(audio):
                # 噪声太短，重复或循环
                repeat_times = int(np.ceil(len(audio) / len(noise)))
                noise = np.tile(noise, repeat_times)
            
            # 截取与音频相同长度的噪声
            noise = noise[:len(audio)]
            
            # 计算信噪比
            if snr_db is None:
                snr_db = random.uniform(*self.config.snr_range)
            
            # 计算噪声增益
            audio_power = np.mean(audio ** 2)
            noise_power = np.mean(noise ** 2)
            
            if noise_power > 0:
                snr_linear = 10 ** (snr_db / 10)
                noise_gain = np.sqrt(audio_power / (noise_power * snr_linear))
                noise = noise * noise_gain
            
            # 混合音频和噪声
            mixed_audio = audio + noise
            
            # 防止溢出
            max_val = np.max(np.abs(mixed_audio))
            if max_val > 1.0:
                mixed_audio = mixed_audio / max_val
            
            return mixed_audio
            
        except Exception as e:
            self.logger.error(f"添加噪声失败: {e}")
            return audio
    
    def apply_rir(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """
        应用房间脉冲响应
        
        Args:
            audio: 输入音频
            sr: 采样率
            
        Returns:
            np.ndarray: 应用RIR后的音频
        """
        if not self.rir_files:
            self.logger.warning("没有可用的RIR文件")
            return audio
        
        try:
            # 随机选择RIR文件
            rir_file = random.choice(self.rir_files)
            
            # 加载RIR
            rir, rir_sr = sf.read(rir_file)
            
            # 重采样RIR到目标采样率
            if rir_sr != sr:
                rir = librosa.resample(rir, orig_sr=rir_sr, target_sr=sr)
            
            # 确保RIR是单声道
            if rir.ndim > 1:
                rir = rir[:, 0]  # 取第一个声道
            
            # 归一化RIR
            rir = rir / np.max(np.abs(rir))
            
            # 卷积
            convolved = signal.convolve(audio, rir, mode='full')
            
            # 截取原始长度
            convolved = convolved[:len(audio)]
            
            # 归一化
            max_val = np.max(np.abs(convolved))
            if max_val > 0:
                convolved = convolved / max_val
            
            return convolved
            
        except Exception as e:
            self.logger.error(f"应用RIR失败: {e}")
            return audio
    
    def change_speed(self, audio: np.ndarray, sr: int, speed_factor: Optional[float] = None) -> np.ndarray:
        """
        改变音频速度
        
        Args:
            audio: 输入音频
            sr: 采样率
            speed_factor: 速度因子，None则随机选择
            
        Returns:
            np.ndarray: 变速后的音频
        """
        if speed_factor is None:
            speed_factor = random.uniform(*self.config.speed_range)
        
        try:
            # 优先使用高级音频效果处理器
             if self.effects_processor:
                 return self.effects_processor.change_speed_advanced(audio, sr, speed_factor)
             else:
                 # 使用librosa进行时间拉伸
                 stretched = librosa.effects.time_stretch(audio, rate=speed_factor)
                 return stretched
        except Exception as e:
            self.logger.error(f"变速失败: {e}")
            return audio
    
    def change_pitch(self, audio: np.ndarray, sr: int, pitch_shift: Optional[float] = None) -> np.ndarray:
        """
        改变音频音调
        
        Args:
            audio: 输入音频
            sr: 采样率
            pitch_shift: 音调偏移（半音），None则随机选择
            
        Returns:
            np.ndarray: 变调后的音频
        """
        if pitch_shift is None:
            pitch_shift = random.uniform(*self.config.pitch_range)
        
        try:
            # 优先使用高级音频效果处理器
             if self.effects_processor:
                 return self.effects_processor.change_pitch_advanced(audio, sr, pitch_shift)
             else:
                 # 使用librosa进行音调变换
                 shifted = librosa.effects.pitch_shift(audio, sr=sr, n_steps=pitch_shift)
                 return shifted
        except Exception as e:
            self.logger.error(f"变调失败: {e}")
            return audio
    
    def augment_audio(self, 
                     audio: np.ndarray, 
                     sr: int,
                     augmentation_params: Optional[Dict] = None) -> Tuple[np.ndarray, Dict]:
        """
        对音频进行综合增强
        
        Args:
            audio: 输入音频
            sr: 采样率
            augmentation_params: 增强参数，None则随机选择
            
        Returns:
            Tuple[np.ndarray, Dict]: (增强后的音频, 应用的增强参数)
        """
        augmented = audio.copy()
        applied_params = {}
        
        try:
            # 添加噪声
            if random.random() < self.config.noise_prob:
                snr_db = augmentation_params.get('snr_db') if augmentation_params else None
                noise_type = augmentation_params.get('noise_type') if augmentation_params else None
                
                augmented = self.add_noise(augmented, sr, snr_db, noise_type)
                applied_params['noise'] = {'snr_db': snr_db, 'noise_type': noise_type}
            
            # 应用RIR
            if random.random() < self.config.rir_prob:
                augmented = self.apply_rir(augmented, sr)
                applied_params['rir'] = True
            
            # 变速
            if random.random() < self.config.speed_change_prob:
                speed_factor = augmentation_params.get('speed_factor') if augmentation_params else None
                augmented = self.change_speed(augmented, sr, speed_factor)
                applied_params['speed_factor'] = speed_factor
            
            # 使用高级音频效果处理器进行额外增强
            if self.effects_processor and random.random() < self.config.distortion_prob:
                # 应用混响效果
                if random.random() < 0.4:
                    augmented = self.effects_processor.add_reverb(augmented, sr)
                    applied_params['reverb_advanced'] = True
                
                # 应用回声效果
                if random.random() < 0.3:
                    augmented = self.effects_processor.add_echo(augmented, sr)
                    applied_params['echo'] = True
                
                # 应用高级噪音
                if random.random() < 0.3:
                    augmented = self.effects_processor.add_noise_advanced(augmented, sr)
                    applied_params['noise_advanced'] = True
            
            # 使用audiomentations进行其他增强
            if self.augmenter and random.random() < self.config.distortion_prob:
                # 确保音频在正确的范围内
                augmented = np.clip(augmented, -1.0, 1.0)
                augmented = self.augmenter(samples=augmented, sample_rate=sr)
                applied_params['audiomentations'] = True
            
            # 归一化
            if self.config.normalize:
                max_val = np.max(np.abs(augmented))
                if max_val > 0:
                    augmented = augmented / max_val
            
            return augmented, applied_params
            
        except Exception as e:
            self.logger.error(f"音频增强失败: {e}")
            return audio, {}
    
    def get_augmentation_branches(self) -> List[Dict]:
        """
        获取所有可用的数据处理分支
        
        Returns:
            List[Dict]: 处理分支列表，每个分支包含名称和参数
        """
        branches = [
            {"name": "original", "params": {}, "description": "原始音频"},
            {"name": "noise_low", "params": {"snr_db": 15.0, "noise_type": "noise"}, "description": "低噪声"},
            {"name": "noise_high", "params": {"snr_db": 5.0, "noise_type": "noise"}, "description": "高噪声"},
            {"name": "music_bg", "params": {"snr_db": 10.0, "noise_type": "music"}, "description": "音乐背景"},
            {"name": "speech_bg", "params": {"snr_db": 8.0, "noise_type": "speech"}, "description": "语音背景"},
            {"name": "rir_small", "params": {"apply_rir": True, "room_size": "small"}, "description": "小房间混响"},
            {"name": "rir_large", "params": {"apply_rir": True, "room_size": "large"}, "description": "大房间混响"},
            {"name": "speed_slow", "params": {"speed_factor": 0.9}, "description": "慢速"},
            {"name": "speed_fast", "params": {"speed_factor": 1.1}, "description": "快速"},
            {"name": "pitch_low", "params": {"pitch_shift": -1.0}, "description": "低音调"},
            {"name": "pitch_high", "params": {"pitch_shift": 1.0}, "description": "高音调"},
            {"name": "combined_1", "params": {"snr_db": 12.0, "noise_type": "noise", "speed_factor": 0.95}, "description": "噪声+慢速"},
            {"name": "combined_2", "params": {"snr_db": 8.0, "noise_type": "music", "pitch_shift": 0.5}, "description": "音乐+音调变化"}
        ]
        
        # 检查噪声文件是否可用
        has_noise_files = self.noise_files and any(self.noise_files.values())
        
        # 根据配置过滤可用的分支
        available_branches = []
        for branch in branches:
            if branch["name"] == "original":
                available_branches.append(branch)
            elif "noise" in branch["name"] and self.config.enable_noise and has_noise_files:
                # 检查特定噪声类型是否可用
                noise_type = branch["params"].get("noise_type")
                if noise_type and noise_type in self.noise_files and self.noise_files[noise_type]:
                    available_branches.append(branch)
                elif not noise_type and has_noise_files:
                    available_branches.append(branch)
            elif "rir" in branch["name"] and self.config.enable_rir:
                available_branches.append(branch)
            elif "speed" in branch["name"] and self.config.enable_speed_change:
                available_branches.append(branch)
            elif "pitch" in branch["name"] and self.config.enable_pitch_shift:
                available_branches.append(branch)
            elif "combined" in branch["name"]:
                # 组合效果需要检查所有相关功能是否启用
                params = branch["params"]
                # 检查噪声相关参数
                needs_noise = "snr_db" in params or "noise_type" in params
                noise_available = not needs_noise or (self.config.enable_noise and has_noise_files)
                if needs_noise and "noise_type" in params:
                    noise_type = params["noise_type"]
                    noise_available = (noise_type in self.noise_files and 
                                     self.noise_files[noise_type] and 
                                     self.config.enable_noise)
                
                if (noise_available and
                    ("speed_factor" not in params or self.config.enable_speed_change) and
                    ("pitch_shift" not in params or self.config.enable_pitch_shift)):
                    available_branches.append(branch)
        
        return available_branches
    
    def apply_specific_augmentation(self, 
                                  audio: np.ndarray, 
                                  sr: int,
                                  branch_params: Dict) -> Tuple[np.ndarray, Dict]:
        """
        应用特定的数据增强分支
        
        Args:
            audio: 输入音频
            sr: 采样率
            branch_params: 分支参数
            
        Returns:
            Tuple[np.ndarray, Dict]: (增强后的音频, 应用的参数)
        """
        augmented = audio.copy()
        applied_params = branch_params.copy()
        
        try:
            # 应用噪声
            if "snr_db" in branch_params:
                snr_db = branch_params["snr_db"]
                noise_type = branch_params.get("noise_type", "noise")
                augmented = self.add_noise(augmented, sr, snr_db, noise_type)
            
            # 应用RIR
            if branch_params.get("apply_rir", False):
                augmented = self.apply_rir(augmented, sr)
            
            # 应用变速
            if "speed_factor" in branch_params:
                speed_factor = branch_params["speed_factor"]
                augmented = self.change_speed(augmented, sr, speed_factor)
            
            # 应用音调变化
            if "pitch_shift" in branch_params:
                pitch_shift = branch_params["pitch_shift"]
                augmented = self.change_pitch(augmented, sr, pitch_shift)
            
            # 归一化
            if self.config.normalize:
                max_val = np.max(np.abs(augmented))
                if max_val > 0:
                    augmented = augmented / max_val
            
            return augmented, applied_params
            
        except Exception as e:
            self.logger.error(f"特定增强失败: {e}")
            return audio, {}
    
    def batch_augment(self, 
                     input_files: List[str],
                     output_dir: str,
                     augmentations_per_file: int = 3) -> List[Dict]:
        """
        批量增强音频文件
        
        Args:
            input_files: 输入文件列表
            output_dir: 输出目录
            augmentations_per_file: 每个文件的增强版本数量
            
        Returns:
            List[Dict]: 增强结果列表
        """
        results = []
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        for file_idx, input_file in enumerate(input_files):
            try:
                # 加载原始音频
                audio, sr = sf.read(input_file)
                
                # 确保是单声道
                if audio.ndim > 1:
                    audio = np.mean(audio, axis=1)
                
                # 重采样到目标采样率
                if sr != self.config.sample_rate:
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=self.config.sample_rate)
                    sr = self.config.sample_rate
                
                # 生成多个增强版本
                for aug_idx in range(augmentations_per_file):
                    # 增强音频
                    augmented, params = self.augment_audio(audio, sr)
                    
                    # 生成输出文件名
                    base_name = os.path.splitext(os.path.basename(input_file))[0]
                    output_filename = f"{base_name}_aug_{aug_idx:02d}.wav"
                    output_path = os.path.join(output_dir, output_filename)
                    
                    # 保存增强后的音频
                    sf.write(output_path, augmented, sr)
                    
                    result = {
                        "original_file": input_file,
                        "output_file": output_path,
                        "file_index": file_idx,
                        "augmentation_index": aug_idx,
                        "augmentation_params": params,
                        "sample_rate": sr,
                        "duration": len(augmented) / sr
                    }
                    
                    results.append(result)
                    
                    self.logger.debug(f"增强完成: {output_filename}")
                
                self.logger.info(f"文件增强完成 ({file_idx+1}/{len(input_files)}): {os.path.basename(input_file)}")
                
            except Exception as e:
                self.logger.error(f"文件增强失败 {input_file}: {e}")
        
        # 保存增强结果
        results_file = os.path.join(output_dir, "augmentation_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"批量增强完成: {len(results)} 个增强文件")
        
        return results


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="噪声增强器测试")
    parser.add_argument("--input", type=str, required=True, help="输入音频文件")
    parser.add_argument("--output", type=str, default="augmented_output.wav", help="输出文件路径")
    parser.add_argument("--noise-dir", type=str, help="噪声文件目录")
    parser.add_argument("--rir-dir", type=str, help="RIR文件目录")
    parser.add_argument("--snr", type=float, default=10.0, help="信噪比(dB)")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建增强器
    config = AugmentationConfig(
        noise_dir=args.noise_dir,
        rir_dir=args.rir_dir,
        snr_range=(args.snr, args.snr)
    )
    augmenter = NoiseAugmenter(config)
    
    # 加载音频
    audio, sr = sf.read(args.input)
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    
    # 增强音频
    augmented, params = augmenter.augment_audio(audio, sr)
    
    # 保存结果
    sf.write(args.output, augmented, sr)
    
    print(f"增强完成: {args.output}")
    print(f"应用的增强: {params}")


if __name__ == "__main__":
    main()