#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频效果处理器
================

提供丰富的音频效果处理功能，用于增强KWS训练数据的多样性。

主要功能：
- 多种变速算法（时域拉伸、PSOLA等）
- 音调变化（基频调整、共振峰保持）
- 声场处理（混响、回声、房间模拟）
- 高级噪音处理（频谱噪音、环境噪音）
- 音频失真和压缩效果
"""

import os
import logging
import random
from typing import List, Dict, Optional, Union, Tuple, Any
import numpy as np
import soundfile as sf
import librosa
from scipy import signal
from dataclasses import dataclass

try:
    import pyroomacoustics as pra
    PYROOMACOUSTICS_AVAILABLE = True
except ImportError:
    PYROOMACOUSTICS_AVAILABLE = False

try:
    import audiomentations as A
    AUDIOMENTATIONS_AVAILABLE = True
except ImportError:
    AUDIOMENTATIONS_AVAILABLE = False

try:
    import pedalboard
    PEDALBOARD_AVAILABLE = True
except ImportError:
    PEDALBOARD_AVAILABLE = False


@dataclass
class AudioEffectsConfig:
    """音频效果配置类"""
    # 变速配置
    speed_range: Tuple[float, float] = (0.8, 1.2)
    speed_methods: List[str] = None  # ["librosa", "phase_vocoder", "wsola"]
    
    # 音调配置
    pitch_range: Tuple[float, float] = (-3.0, 3.0)  # 半音
    pitch_methods: List[str] = None  # ["librosa", "psola", "formant_preserve"]
    
    # 混响配置
    reverb_types: List[str] = None  # ["room", "hall", "plate", "spring"]
    reverb_wet_range: Tuple[float, float] = (0.1, 0.4)
    reverb_room_size_range: Tuple[float, float] = (0.2, 0.8)
    
    # 回声配置
    echo_delay_range: Tuple[float, float] = (0.1, 0.5)  # 秒
    echo_decay_range: Tuple[float, float] = (0.2, 0.6)
    
    # 噪音配置
    noise_types: List[str] = None  # ["white", "pink", "brown", "environmental"]
    snr_range: Tuple[float, float] = (10.0, 25.0)
    
    # 失真配置
    distortion_types: List[str] = None  # ["overdrive", "bitcrush", "saturation"]
    distortion_amount_range: Tuple[float, float] = (0.1, 0.3)
    
    # 压缩配置
    compression_ratio_range: Tuple[float, float] = (2.0, 6.0)
    compression_threshold_range: Tuple[float, float] = (-20.0, -10.0)
    
    # 采样率
    sample_rate: int = 16000
    
    def __post_init__(self):
        """设置默认值"""
        if self.speed_methods is None:
            self.speed_methods = ["librosa", "phase_vocoder"]
        if self.pitch_methods is None:
            self.pitch_methods = ["librosa"]
        if self.reverb_types is None:
            self.reverb_types = ["room", "hall"]
        if self.noise_types is None:
            self.noise_types = ["white", "pink", "environmental"]
        if self.distortion_types is None:
            self.distortion_types = ["overdrive", "saturation"]


class AudioEffectsProcessor:
    """音频效果处理器主类"""
    
    def __init__(self, config: Optional[AudioEffectsConfig] = None):
        """
        初始化音频效果处理器
        
        Args:
            config: 效果配置对象
        """
        self.config = config or AudioEffectsConfig()
        self.logger = logging.getLogger(__name__)
        
        # 初始化pedalboard效果器（如果可用）
        self.pedalboard_effects = self._init_pedalboard_effects() if PEDALBOARD_AVAILABLE else None
        
        self.logger.info("音频效果处理器初始化完成")
    
    def _init_pedalboard_effects(self) -> Dict[str, Any]:
        """初始化pedalboard效果器"""
        if not PEDALBOARD_AVAILABLE:
            return {}
        
        try:
            from pedalboard import Reverb, Delay, Distortion, Compressor, Gain
            
            effects = {
                "reverb": Reverb,
                "delay": Delay,
                "distortion": Distortion,
                "compressor": Compressor,
                "gain": Gain
            }
            
            self.logger.info("Pedalboard效果器初始化成功")
            return effects
            
        except Exception as e:
            self.logger.warning(f"Pedalboard效果器初始化失败: {e}")
            return {}
    
    def change_speed_advanced(self, 
                            audio: np.ndarray, 
                            sr: int, 
                            speed_factor: float,
                            method: str = "librosa") -> np.ndarray:
        """
        高级变速处理
        
        Args:
            audio: 输入音频
            sr: 采样率
            speed_factor: 速度因子
            method: 变速方法
            
        Returns:
            np.ndarray: 变速后的音频
        """
        try:
            if method == "librosa":
                # 使用librosa的时间拉伸
                return librosa.effects.time_stretch(audio, rate=speed_factor)
            
            elif method == "phase_vocoder":
                # 使用相位声码器
                hop_length = 512
                stft = librosa.stft(audio, hop_length=hop_length)
                stft_stretch = librosa.phase_vocoder(stft, rate=speed_factor, hop_length=hop_length)
                return librosa.istft(stft_stretch, hop_length=hop_length)
            
            elif method == "wsola" and AUDIOMENTATIONS_AVAILABLE:
                # 使用WSOLA算法（通过audiomentations）
                augmenter = A.TimeStretch(min_rate=speed_factor, max_rate=speed_factor, p=1.0)
                return augmenter(samples=audio, sample_rate=sr)
            
            else:
                # 回退到基本方法
                return librosa.effects.time_stretch(audio, rate=speed_factor)
                
        except Exception as e:
            self.logger.error(f"变速处理失败 (method={method}): {e}")
            return audio
    
    def change_pitch_advanced(self, 
                            audio: np.ndarray, 
                            sr: int, 
                            pitch_shift: float,
                            method: str = "librosa") -> np.ndarray:
        """
        高级音调变化处理
        
        Args:
            audio: 输入音频
            sr: 采样率
            pitch_shift: 音调偏移（半音）
            method: 变调方法
            
        Returns:
            np.ndarray: 变调后的音频
        """
        try:
            if method == "librosa":
                # 使用librosa的音调变换
                return librosa.effects.pitch_shift(audio, sr=sr, n_steps=pitch_shift)
            
            elif method == "psola":
                # PSOLA算法（简化实现）
                # 这里使用librosa作为替代，实际PSOLA需要更复杂的实现
                return librosa.effects.pitch_shift(audio, sr=sr, n_steps=pitch_shift)
            
            elif method == "formant_preserve":
                # 保持共振峰的音调变换
                # 使用时域拉伸+重采样的组合
                speed_factor = 2 ** (-pitch_shift / 12.0)
                stretched = librosa.effects.time_stretch(audio, rate=speed_factor)
                # 重采样回原始长度
                target_length = len(audio)
                if len(stretched) != target_length:
                    stretched = librosa.resample(stretched, 
                                                orig_sr=sr, 
                                                target_sr=int(sr * len(stretched) / target_length))
                    stretched = librosa.resample(stretched, orig_sr=int(sr * len(stretched) / target_length), target_sr=sr)
                return stretched[:target_length] if len(stretched) > target_length else np.pad(stretched, (0, target_length - len(stretched)))
            
            else:
                return librosa.effects.pitch_shift(audio, sr=sr, n_steps=pitch_shift)
                
        except Exception as e:
            self.logger.error(f"变调处理失败 (method={method}): {e}")
            return audio
    
    def add_reverb(self, 
                  audio: np.ndarray, 
                  sr: int,
                  reverb_type: str = "room",
                  wet_level: float = 0.3,
                  room_size: float = 0.5) -> np.ndarray:
        """
        添加混响效果
        
        Args:
            audio: 输入音频
            sr: 采样率
            reverb_type: 混响类型
            wet_level: 湿声比例
            room_size: 房间大小
            
        Returns:
            np.ndarray: 添加混响后的音频
        """
        try:
            if self.pedalboard_effects and "reverb" in self.pedalboard_effects:
                # 使用pedalboard的混响
                reverb = self.pedalboard_effects["reverb"](
                    room_size=room_size,
                    wet_level=wet_level
                )
                return reverb(audio, sr)
            
            elif PYROOMACOUSTICS_AVAILABLE:
                # 使用pyroomacoustics模拟房间混响
                return self._simulate_room_reverb(audio, sr, reverb_type, room_size, wet_level)
            
            else:
                # 简单的卷积混响
                return self._simple_reverb(audio, sr, wet_level, room_size)
                
        except Exception as e:
            self.logger.error(f"混响处理失败: {e}")
            return audio
    
    def _simulate_room_reverb(self, 
                            audio: np.ndarray, 
                            sr: int,
                            reverb_type: str,
                            room_size: float,
                            wet_level: float) -> np.ndarray:
        """
        使用pyroomacoustics模拟房间混响
        """
        try:
            # 根据混响类型设置房间参数
            if reverb_type == "room":
                room_dims = [4 + room_size * 6, 3 + room_size * 4, 2.5 + room_size * 1.5]
                absorption = 0.2 + room_size * 0.3
            elif reverb_type == "hall":
                room_dims = [15 + room_size * 20, 10 + room_size * 15, 8 + room_size * 4]
                absorption = 0.1 + room_size * 0.2
            else:
                room_dims = [6, 4, 3]
                absorption = 0.3
            
            # 创建房间
            room = pra.ShoeBox(room_dims, fs=sr, absorption=absorption)
            
            # 添加声源和麦克风
            source_pos = [room_dims[0] * 0.3, room_dims[1] * 0.5, room_dims[2] * 0.5]
            mic_pos = [room_dims[0] * 0.7, room_dims[1] * 0.5, room_dims[2] * 0.5]
            
            room.add_source(source_pos, signal=audio)
            room.add_microphone(mic_pos)
            
            # 模拟
            room.simulate()
            
            # 获取混响音频
            reverb_audio = room.mic_array.signals[0, :]
            
            # 调整长度
            if len(reverb_audio) > len(audio):
                reverb_audio = reverb_audio[:len(audio)]
            else:
                reverb_audio = np.pad(reverb_audio, (0, len(audio) - len(reverb_audio)))
            
            # 混合干湿声
            return (1 - wet_level) * audio + wet_level * reverb_audio
            
        except Exception as e:
            self.logger.error(f"房间混响模拟失败: {e}")
            return self._simple_reverb(audio, sr, wet_level, room_size)
    
    def _simple_reverb(self, 
                      audio: np.ndarray, 
                      sr: int,
                      wet_level: float,
                      room_size: float) -> np.ndarray:
        """
        简单的卷积混响
        """
        try:
            # 生成简单的脉冲响应
            reverb_time = 0.5 + room_size * 1.5  # 混响时间
            ir_length = int(reverb_time * sr)
            
            # 创建指数衰减的脉冲响应
            t = np.arange(ir_length) / sr
            ir = np.exp(-t * (3 + room_size * 2)) * np.random.normal(0, 0.1, ir_length)
            
            # 添加一些早期反射
            early_reflections = [0.05, 0.08, 0.12, 0.18]
            for delay in early_reflections:
                delay_samples = int(delay * sr)
                if delay_samples < ir_length:
                    ir[delay_samples] += 0.3 * np.exp(-delay * 5)
            
            # 归一化
            ir = ir / np.max(np.abs(ir))
            
            # 卷积
            reverb_audio = signal.convolve(audio, ir, mode='full')[:len(audio)]
            
            # 混合干湿声
            return (1 - wet_level) * audio + wet_level * reverb_audio
            
        except Exception as e:
            self.logger.error(f"简单混响处理失败: {e}")
            return audio
    
    def add_echo(self, 
                audio: np.ndarray, 
                sr: int,
                delay: float = 0.3,
                decay: float = 0.4) -> np.ndarray:
        """
        添加回声效果
        
        Args:
            audio: 输入音频
            sr: 采样率
            delay: 延迟时间（秒）
            decay: 衰减系数
            
        Returns:
            np.ndarray: 添加回声后的音频
        """
        try:
            delay_samples = int(delay * sr)
            
            if delay_samples >= len(audio):
                return audio
            
            # 创建延迟音频
            delayed_audio = np.zeros_like(audio)
            delayed_audio[delay_samples:] = audio[:-delay_samples] * decay
            
            # 混合原始音频和延迟音频
            echo_audio = audio + delayed_audio
            
            # 防止溢出
            max_val = np.max(np.abs(echo_audio))
            if max_val > 1.0:
                echo_audio = echo_audio / max_val
            
            return echo_audio
            
        except Exception as e:
            self.logger.error(f"回声处理失败: {e}")
            return audio
    
    def add_noise_advanced(self, 
                          audio: np.ndarray, 
                          sr: int,
                          noise_type: str = "white",
                          snr_db: float = 15.0) -> np.ndarray:
        """
        添加高级噪音
        
        Args:
            audio: 输入音频
            sr: 采样率
            noise_type: 噪音类型
            snr_db: 信噪比
            
        Returns:
            np.ndarray: 添加噪音后的音频
        """
        try:
            if noise_type == "white":
                noise = np.random.normal(0, 1, len(audio))
            elif noise_type == "pink":
                noise = self._generate_pink_noise(len(audio))
            elif noise_type == "brown":
                noise = self._generate_brown_noise(len(audio))
            elif noise_type == "environmental":
                noise = self._generate_environmental_noise(len(audio), sr)
            else:
                noise = np.random.normal(0, 1, len(audio))
            
            # 计算噪音增益
            audio_power = np.mean(audio ** 2)
            noise_power = np.mean(noise ** 2)
            
            if noise_power > 0:
                snr_linear = 10 ** (snr_db / 10)
                noise_gain = np.sqrt(audio_power / (noise_power * snr_linear))
                noise = noise * noise_gain
            
            # 混合音频和噪音
            noisy_audio = audio + noise
            
            # 防止溢出
            max_val = np.max(np.abs(noisy_audio))
            if max_val > 1.0:
                noisy_audio = noisy_audio / max_val
            
            return noisy_audio
            
        except Exception as e:
            self.logger.error(f"噪音处理失败: {e}")
            return audio
    
    def _generate_pink_noise(self, length: int) -> np.ndarray:
        """生成粉红噪音"""
        # 简化的粉红噪音生成
        white_noise = np.random.normal(0, 1, length)
        
        # 使用简单的滤波器近似粉红噪音
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
        a = [1, -2.494956002, 2.017265875, -0.522189400]
        
        pink_noise = signal.lfilter(b, a, white_noise)
        return pink_noise / np.std(pink_noise)
    
    def _generate_brown_noise(self, length: int) -> np.ndarray:
        """生成棕色噪音"""
        white_noise = np.random.normal(0, 1, length)
        brown_noise = np.cumsum(white_noise)
        return brown_noise / np.std(brown_noise)
    
    def _generate_environmental_noise(self, length: int, sr: int) -> np.ndarray:
        """生成环境噪音（模拟）"""
        # 模拟环境噪音：低频隆隆声 + 中频嘶嘶声
        t = np.arange(length) / sr
        
        # 低频成分（空调、交通等）
        low_freq = np.sin(2 * np.pi * 60 * t) * 0.3
        low_freq += np.sin(2 * np.pi * 120 * t) * 0.2
        
        # 中频成分（电器噪音等）
        mid_freq = np.random.normal(0, 0.1, length)
        mid_freq = signal.lfilter([1], [1, -0.95], mid_freq)  # 低通滤波
        
        # 高频成分（嘶嘶声）
        high_freq = np.random.normal(0, 0.05, length)
        
        env_noise = low_freq + mid_freq + high_freq
        return env_noise / np.std(env_noise)
    
    def apply_random_effects(self, 
                           audio: np.ndarray, 
                           sr: int,
                           effect_probabilities: Optional[Dict[str, float]] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        随机应用多种音频效果
        
        Args:
            audio: 输入音频
            sr: 采样率
            effect_probabilities: 效果应用概率
            
        Returns:
            Tuple[np.ndarray, Dict]: (处理后的音频, 应用的效果参数)
        """
        if effect_probabilities is None:
            effect_probabilities = {
                "speed": 0.4,
                "pitch": 0.3,
                "reverb": 0.3,
                "echo": 0.2,
                "noise": 0.5
            }
        
        processed_audio = audio.copy()
        applied_effects = {}
        
        try:
            # 变速
            if random.random() < effect_probabilities.get("speed", 0):
                speed_factor = random.uniform(*self.config.speed_range)
                method = random.choice(self.config.speed_methods)
                processed_audio = self.change_speed_advanced(processed_audio, sr, speed_factor, method)
                applied_effects["speed"] = {"factor": speed_factor, "method": method}
            
            # 变调
            if random.random() < effect_probabilities.get("pitch", 0):
                pitch_shift = random.uniform(*self.config.pitch_range)
                method = random.choice(self.config.pitch_methods)
                processed_audio = self.change_pitch_advanced(processed_audio, sr, pitch_shift, method)
                applied_effects["pitch"] = {"shift": pitch_shift, "method": method}
            
            # 混响
            if random.random() < effect_probabilities.get("reverb", 0):
                reverb_type = random.choice(self.config.reverb_types)
                wet_level = random.uniform(*self.config.reverb_wet_range)
                room_size = random.uniform(*self.config.reverb_room_size_range)
                processed_audio = self.add_reverb(processed_audio, sr, reverb_type, wet_level, room_size)
                applied_effects["reverb"] = {"type": reverb_type, "wet_level": wet_level, "room_size": room_size}
            
            # 回声
            if random.random() < effect_probabilities.get("echo", 0):
                delay = random.uniform(*self.config.echo_delay_range)
                decay = random.uniform(*self.config.echo_decay_range)
                processed_audio = self.add_echo(processed_audio, sr, delay, decay)
                applied_effects["echo"] = {"delay": delay, "decay": decay}
            
            # 噪音
            if random.random() < effect_probabilities.get("noise", 0):
                noise_type = random.choice(self.config.noise_types)
                snr_db = random.uniform(*self.config.snr_range)
                processed_audio = self.add_noise_advanced(processed_audio, sr, noise_type, snr_db)
                applied_effects["noise"] = {"type": noise_type, "snr_db": snr_db}
            
            return processed_audio, applied_effects
            
        except Exception as e:
            self.logger.error(f"随机效果应用失败: {e}")
            return audio, {}


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="音频效果处理器测试")
    parser.add_argument("--input", type=str, required=True, help="输入音频文件")
    parser.add_argument("--output", type=str, default="effects_output.wav", help="输出文件路径")
    parser.add_argument("--effect", type=str, choices=["speed", "pitch", "reverb", "echo", "noise", "random"], 
                       default="random", help="要应用的效果")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建效果处理器
    processor = AudioEffectsProcessor()
    
    # 加载音频
    audio, sr = sf.read(args.input)
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    
    # 应用效果
    if args.effect == "random":
        processed_audio, effects = processor.apply_random_effects(audio, sr)
        print(f"应用的效果: {effects}")
    elif args.effect == "speed":
        processed_audio = processor.change_speed_advanced(audio, sr, 1.1)
    elif args.effect == "pitch":
        processed_audio = processor.change_pitch_advanced(audio, sr, 2.0)
    elif args.effect == "reverb":
        processed_audio = processor.add_reverb(audio, sr)
    elif args.effect == "echo":
        processed_audio = processor.add_echo(audio, sr)
    elif args.effect == "noise":
        processed_audio = processor.add_noise_advanced(audio, sr)
    else:
        processed_audio = audio
    
    # 保存结果
    sf.write(args.output, processed_audio, sr)
    print(f"效果处理完成: {args.output}")


if __name__ == "__main__":
    main()