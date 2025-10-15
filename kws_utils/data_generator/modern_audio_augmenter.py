"""
现代音频增强器 - 基于audiomentations库
使用程序生成的噪声和模拟的房间脉冲响应，不依赖外部数据集
"""

import numpy as np
import librosa
import soundfile as sf
from typing import List, Dict, Any, Optional, Tuple
import random
import os
from pathlib import Path
import logging

try:
    from audiomentations import (
        Compose, AddGaussianNoise, TimeStretch, PitchShift, 
        Shift, Normalize, ClippingDistortion, Mp3Compression,
        AddBackgroundNoise, ApplyImpulseResponse, BandPassFilter,
        HighPassFilter, LowPassFilter, Gain, PolarityInversion
    )
    AUDIOMENTATIONS_AVAILABLE = True
except ImportError:
    AUDIOMENTATIONS_AVAILABLE = False
    logging.warning("audiomentations库未安装，音频增强功能将被禁用")

# 导入RIR处理器
try:
    from .rir_processor import RIRProcessor, RIRConfig
    RIR_PROCESSOR_AVAILABLE = True
except ImportError:
    RIR_PROCESSOR_AVAILABLE = False
    logging.warning("RIR处理器不可用")


class AddSpecificNoise:
    """添加指定的噪声文件"""
    
    def __init__(self, noise_file_path: str, min_snr_in_db: float = 5.0, 
                 max_snr_in_db: float = 20.0, p: float = 1.0):
        self.noise_file_path = noise_file_path
        self.min_snr_in_db = min_snr_in_db
        self.max_snr_in_db = max_snr_in_db
        self.p = p
        self.noise_samples = None
        self.noise_sample_rate = None
        self.last_snr_db = None  # 记录最后使用的信噪比
        
        # 加载噪声文件
        try:
            self.noise_samples, self.noise_sample_rate = librosa.load(noise_file_path, sr=None)
            logging.info(f"成功加载噪声文件: {noise_file_path}")
        except Exception as e:
            logging.error(f"加载噪声文件失败: {noise_file_path}, 错误: {e}")
            self.noise_samples = None
    
    def __call__(self, samples: np.ndarray, sample_rate: int) -> np.ndarray:
        """使增强器可调用"""
        if np.random.random() > self.p:
            return samples
        return self.apply(samples, sample_rate)
    
    def apply(self, samples: np.ndarray, sample_rate: int) -> np.ndarray:
        if self.noise_samples is None:
            return samples
            
        # 重采样噪声到目标采样率
        if self.noise_sample_rate != sample_rate:
            noise_resampled = librosa.resample(
                self.noise_samples, 
                orig_sr=self.noise_sample_rate, 
                target_sr=sample_rate
            )
        else:
            noise_resampled = self.noise_samples
            
        # 如果噪声比音频短，重复噪声
        if len(noise_resampled) < len(samples):
            repeat_times = int(np.ceil(len(samples) / len(noise_resampled)))
            noise_resampled = np.tile(noise_resampled, repeat_times)
        
        # 截取与音频相同长度的噪声
        noise_resampled = noise_resampled[:len(samples)]
        
        # 计算信噪比
        snr_db = np.random.uniform(self.min_snr_in_db, self.max_snr_in_db)
        self.last_snr_db = snr_db  # 记录使用的信噪比
        
        # 计算音频和噪声的RMS
        signal_rms = np.sqrt(np.mean(samples ** 2))
        noise_rms = np.sqrt(np.mean(noise_resampled ** 2))
        
        # 根据SNR调整噪声幅度
        if noise_rms > 0:
            snr_linear = 10 ** (snr_db / 20)
            noise_amplitude = signal_rms / (snr_linear * noise_rms)
            noise_scaled = noise_resampled * noise_amplitude
        else:
            noise_scaled = noise_resampled
            
        # 混合音频和噪声
        mixed_samples = samples + noise_scaled
        
        # 防止溢出
        max_val = np.max(np.abs(mixed_samples))
        if max_val > 1.0:
            mixed_samples = mixed_samples / max_val
            
        return mixed_samples.astype(samples.dtype)

class ModernAudioAugmenter:
    """现代音频增强器，使用audiomentations库进行音频增强"""
    
    def __init__(self, 
                 sample_rate: int = 16000,
                 enable_noise: bool = True,
                 enable_rir: bool = True,
                 enable_distortion: bool = True,
                 enable_compression: bool = True,
                 enable_filtering: bool = True,
                 enable_pitch_shift: bool = True,
                 enable_time_stretch: bool = True,
                 min_pitch_shift: float = -3.0,
                 max_pitch_shift: float = 3.0,
                 min_speed_factor: float = 0.8,
                 max_speed_factor: float = 1.2,
                 # 噪声相关参数
                 noise_ids: List[str] = None,  # 选中的噪声ID列表
                 min_noise_amplitude: float = 0.001,
                 max_noise_amplitude: float = 0.015,
                 # RIR相关参数
                 rir_dir: str = "../data/rir",
                 room_size: str = "all",
                 wet_level: float = 0.5,
                 enable_synthetic_rir: bool = True):
        """
        初始化现代音频增强器
        
        Args:
            sample_rate: 音频采样率
            enable_noise: 是否启用噪声增强
            enable_rir: 是否启用房间脉冲响应增强
            enable_distortion: 是否启用失真增强
            enable_compression: 是否启用压缩增强
            enable_filtering: 是否启用滤波增强
            enable_pitch_shift: 是否启用音调变化增强
            enable_time_stretch: 是否启用时间拉伸增强
            min_pitch_shift: 音调变换最小值（半音）
            max_pitch_shift: 音调变换最大值（半音）
            min_speed_factor: 时间拉伸最小倍率
            max_speed_factor: 时间拉伸最大倍率
            noise_ids: 选中的噪声ID列表
            min_noise_amplitude: 最小噪声振幅
            max_noise_amplitude: 最大噪声振幅
            rir_dir: RIR数据目录路径
            room_size: 房间大小选择 ("all", "small", "medium", "large")
            wet_level: 混响强度 (0.0-1.0)
            enable_synthetic_rir: 是否启用合成RIR
        """
        
        # 噪声ID映射表
        self.NOISE_ID_MAPPING = {
            "0001": "人声噪音",
            "0010": "电话铃声噪音", 
            "0019": "掌声",
            "0040": "手机震动噪音",
            "0042": "雨声"
        }
        
        # 噪声文件基础路径
        self.noise_base_path = Path(__file__).parent.parent.parent / "data" / "datasets" / "noise"
        self.sample_rate = sample_rate
        self.enable_noise = enable_noise and AUDIOMENTATIONS_AVAILABLE
        self.enable_rir = enable_rir and AUDIOMENTATIONS_AVAILABLE
        self.enable_distortion = enable_distortion and AUDIOMENTATIONS_AVAILABLE
        self.enable_compression = enable_compression and AUDIOMENTATIONS_AVAILABLE
        self.enable_filtering = enable_filtering and AUDIOMENTATIONS_AVAILABLE
        self.enable_pitch_shift = enable_pitch_shift and AUDIOMENTATIONS_AVAILABLE
        self.enable_time_stretch = enable_time_stretch and AUDIOMENTATIONS_AVAILABLE
        
        # 存储参数范围
        self.min_pitch_shift = min_pitch_shift
        self.max_pitch_shift = max_pitch_shift
        self.min_speed_factor = min_speed_factor
        self.max_speed_factor = max_speed_factor
        
        # 噪声参数
        self.noise_ids = noise_ids if noise_ids is not None else []
        self.min_noise_amplitude = min_noise_amplitude
        self.max_noise_amplitude = max_noise_amplitude
        
        # RIR参数
        self.rir_dir = rir_dir
        self.room_size = room_size
        self.wet_level = wet_level
        self.enable_synthetic_rir = enable_synthetic_rir
        
        # 初始化RIR处理器
        self.rir_processor = None
        if self.enable_rir and RIR_PROCESSOR_AVAILABLE:
            try:
                rir_config = RIRConfig(
                    rir_dir=rir_dir,
                    enable_synthetic_rir=enable_synthetic_rir,
                    wet_level=wet_level
                )
                self.rir_processor = RIRProcessor(rir_config)
                logging.info(f"RIR处理器初始化成功 - 目录: {rir_dir}")
            except Exception as e:
                logging.warning(f"RIR处理器初始化失败: {e}")
                self.enable_rir = False
        
        if not AUDIOMENTATIONS_AVAILABLE:
            logging.error("audiomentations库未安装，无法使用音频增强功能")
            return
            
        self._init_augmenters()
        
        logging.info(f"现代音频增强器初始化完成 - 采样率: {sample_rate}Hz")
        logging.info(f"启用功能: 噪声={enable_noise}, RIR={enable_rir}, "
                    f"失真={enable_distortion}, 压缩={enable_compression}, 滤波={enable_filtering}")
    
    def _get_noise_file_path(self, noise_id: str) -> Optional[str]:
        """
        根据噪声ID获取对应的噪声文件路径
        
        Args:
            noise_id: 噪声ID (如 "0001", "0010" 等)
            
        Returns:
            str: 噪声文件路径，如果文件不存在则返回None
        """
        # 构建噪声文件路径：直接在data/noise目录下
        noise_filename = f"noise-free-sound-{noise_id}.wav"
        noise_file_path = self.noise_base_path / noise_filename
        
        if noise_file_path.exists():
            return str(noise_file_path)
        else:
            logging.warning(f"噪声文件不存在: {noise_file_path}")
            return None
    
    def _init_augmenters(self):
        """初始化各种音频增强器"""
        self.augmenters = {}
        
        # 1. 噪声增强器
        if self.enable_noise and self.noise_ids:
            # 为每个选中的噪声ID创建对应的增强器
            self.augmenters['noise'] = {}
            for noise_id in self.noise_ids:
                if noise_id in self.NOISE_ID_MAPPING:
                    noise_name = self.NOISE_ID_MAPPING[noise_id]
                    noise_file_path = self._get_noise_file_path(noise_id)
                    
                    if noise_file_path:
                        # 使用真实的噪声文件
                        self.augmenters['noise'][noise_id] = AddSpecificNoise(
                            noise_file_path=noise_file_path,
                            min_snr_in_db=5.0,  # 最小信噪比
                            max_snr_in_db=20.0,  # 最大信噪比
                            p=1.0
                        )
                        logging.info(f"已添加真实噪声文件: {noise_id} - {noise_name} ({noise_file_path})")
                    else:
                        # 如果噪声文件不存在，回退到高斯噪声
                        self.augmenters['noise'][noise_id] = AddGaussianNoise(
                            min_amplitude=self.min_noise_amplitude, 
                            max_amplitude=self.max_noise_amplitude, 
                            p=1.0
                        )
                        logging.warning(f"噪声文件不存在，使用高斯噪声: {noise_id} - {noise_name}")
            
        # 2. 房间脉冲响应增强器（使用合成的脉冲响应）
        if self.enable_rir:
            # 创建合成的房间脉冲响应
            self._create_synthetic_rir()
            
        # 3. 失真增强器
        if self.enable_distortion:
            self.augmenters['distortion'] = Compose([
                ClippingDistortion(min_percentile_threshold=0, max_percentile_threshold=40, p=1.0),
            ])
            
        # 4. 压缩增强器
        if self.enable_compression:
            self.augmenters['compression'] = Compose([
                Mp3Compression(min_bitrate=32, max_bitrate=128, p=1.0),
            ])
            
        # 5. 滤波增强器
        if self.enable_filtering:
            self.augmenters['filtering'] = Compose([
                BandPassFilter(min_center_freq=300, max_center_freq=4000, p=0.5),
                HighPassFilter(min_cutoff_freq=200, max_cutoff_freq=800, p=0.3),
                LowPassFilter(min_cutoff_freq=4000, max_cutoff_freq=7000, p=0.2),
            ])
            
        # 6. 音调变化
        if self.enable_pitch_shift:
            self.augmenters['pitch_shift'] = Compose([
                PitchShift(min_semitones=self.min_pitch_shift, max_semitones=self.max_pitch_shift, p=1.0),
            ])
            
        # 7. 时间拉伸
        if self.enable_time_stretch:
            self.augmenters['time_stretch'] = Compose([
                TimeStretch(min_rate=self.min_speed_factor, max_rate=self.max_speed_factor, p=1.0),
            ])
        
        # 8. 增益调整
        self.augmenters['gain'] = Compose([
            Gain(min_gain_db=-6, max_gain_db=6, p=0.4),
            Normalize(p=0.3),
        ])
    
    def _create_synthetic_rir(self):
        """创建合成的房间脉冲响应"""
        try:
            # 创建不同房间大小的合成RIR
            self.synthetic_rirs = []
            
            # 小房间 (0.1-0.3秒混响)
            for _ in range(5):
                rir = self._generate_synthetic_rir(duration=0.2, rt60=0.2)
                self.synthetic_rirs.append(rir)
                
            # 中等房间 (0.3-0.6秒混响)
            for _ in range(5):
                rir = self._generate_synthetic_rir(duration=0.4, rt60=0.4)
                self.synthetic_rirs.append(rir)
                
            # 大房间 (0.6-1.2秒混响)
            for _ in range(5):
                rir = self._generate_synthetic_rir(duration=0.8, rt60=0.8)
                self.synthetic_rirs.append(rir)
                
            logging.info(f"生成了 {len(self.synthetic_rirs)} 个合成房间脉冲响应")
            
        except Exception as e:
            logging.error(f"创建合成RIR失败: {e}")
            self.enable_rir = False
    
    def _generate_synthetic_rir(self, duration: float, rt60: float) -> np.ndarray:
        """
        生成合成的房间脉冲响应
        
        Args:
            duration: RIR持续时间（秒）
            rt60: 混响时间（秒）
            
        Returns:
            合成的RIR数组
        """
        length = int(duration * self.sample_rate)
        t = np.arange(length) / self.sample_rate
        
        # 指数衰减包络
        decay = np.exp(-6.91 * t / rt60)  # -60dB衰减
        
        # 添加随机噪声作为脉冲响应的基础
        noise = np.random.normal(0, 1, length)
        
        # 应用衰减包络
        rir = noise * decay
        
        # 添加早期反射（简化模型）
        early_reflections = np.zeros_like(rir)
        reflection_times = np.random.uniform(0.005, 0.05, 5)  # 5-50ms的早期反射
        for ref_time in reflection_times:
            ref_idx = int(ref_time * self.sample_rate)
            if ref_idx < length:
                amplitude = np.random.uniform(0.1, 0.5)
                early_reflections[ref_idx] += amplitude
        
        # 合并直达声、早期反射和混响
        rir[0] = 1.0  # 直达声
        rir += early_reflections
        
        # 归一化
        rir = rir / np.max(np.abs(rir))
        
        return rir.astype(np.float32)
    
    def apply_augmentation(self, audio: np.ndarray, augmentation_type: str = "random", noise_id: str = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        对音频应用增强
        
        Args:
            audio: 输入音频数组
            augmentation_type: 增强类型 ("random", "noise", "rir", "distortion", "compression", "filtering", "temporal", "gain")
            noise_id: 指定的噪声ID（仅在augmentation_type为"noise"时有效）
            
        Returns:
            Tuple[增强后的音频数组, 实际使用的参数字典]
        """
        if not AUDIOMENTATIONS_AVAILABLE:
            return audio, {}
            
        try:
            # 确保音频是float32格式
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
                
            # 归一化到[-1, 1]范围
            if np.max(np.abs(audio)) > 0:
                audio = audio / np.max(np.abs(audio))
            
            augmented_audio = audio.copy()
            params = {}
            
            if augmentation_type == "pitch_shift" and self.enable_pitch_shift:
                # 音调变换 - 生成具体的半音数
                semitones = random.uniform(self.min_pitch_shift, self.max_pitch_shift)
                params['semitones'] = round(semitones, 1)
                pitch_shifter = PitchShift(min_semitones=semitones, max_semitones=semitones, p=1.0)
                augmented_audio = pitch_shifter(augmented_audio, sample_rate=self.sample_rate)
                
            elif augmentation_type == "time_stretch" and self.enable_time_stretch:
                # 时间拉伸 - 生成具体的拉伸倍率
                rate = random.uniform(self.min_speed_factor, self.max_speed_factor)
                params['rate'] = round(rate, 2)
                time_stretcher = TimeStretch(min_rate=rate, max_rate=rate, p=1.0)
                augmented_audio = time_stretcher(augmented_audio, sample_rate=self.sample_rate)
                
            elif augmentation_type == "noise" and self.enable_noise:
                # 应用噪声增强
                if self.augmenters.get("noise"):
                    noise_augmenters = self.augmenters["noise"]
                    if noise_id and noise_id in noise_augmenters:
                        # 使用指定的噪声ID
                        noise_augmenter = noise_augmenters[noise_id]
                        augmented_audio = noise_augmenter(augmented_audio, sample_rate=self.sample_rate)
                        params['noise_type'] = 'real_noise'
                        params['noise_id'] = noise_id
                        # 获取信噪比信息
                        if hasattr(noise_augmenter, 'last_snr_db'):
                            params['snr_db'] = round(noise_augmenter.last_snr_db, 1)
                    elif noise_augmenters:
                        # 随机选择一个噪声增强器
                        selected_noise_id = random.choice(list(noise_augmenters.keys()))
                        noise_augmenter = noise_augmenters[selected_noise_id]
                        augmented_audio = noise_augmenter(augmented_audio, sample_rate=self.sample_rate)
                        params['noise_type'] = 'real_noise'
                        params['noise_id'] = selected_noise_id
                        # 获取信噪比信息
                        if hasattr(noise_augmenter, 'last_snr_db'):
                            params['snr_db'] = round(noise_augmenter.last_snr_db, 1)
                    else:
                        # 回退到高斯噪声
                        gaussian_noise = AddGaussianNoise(
                            min_amplitude=self.min_noise_amplitude,
                            max_amplitude=self.max_noise_amplitude,
                            p=1.0
                        )
                        augmented_audio = gaussian_noise(augmented_audio, sample_rate=self.sample_rate)
                        params['noise_type'] = 'gaussian'
                        
            elif augmentation_type in self.augmenters and augmentation_type != "noise":
                # 应用其他类型的增强
                augmented_audio = self.augmenters[augmentation_type](augmented_audio, sample_rate=self.sample_rate)
                
            elif augmentation_type == "rir" and self.enable_rir:
                # 应用RIR增强
                if self.rir_processor:
                    # 使用新的RIR处理器
                    augmented_audio = self.rir_processor.apply_rir(augmented_audio, self.room_size)
                    params['rir_type'] = 'processed'
                    params['room_size'] = self.room_size
                    params['wet_level'] = self.wet_level
                elif hasattr(self, 'synthetic_rirs'):
                    # 回退到旧的合成RIR
                    rir = random.choice(self.synthetic_rirs)
                    augmented_audio = self._apply_rir(augmented_audio, rir)
                    params['rir_type'] = 'synthetic'
            
            # 确保输出在合理范围内
            if np.max(np.abs(augmented_audio)) > 1.0:
                augmented_audio = augmented_audio / np.max(np.abs(augmented_audio))
                
            return augmented_audio, params
            
        except Exception as e:
            logging.error(f"音频增强失败: {e}")
            return audio, {}
    
    def _apply_rir(self, audio: np.ndarray, rir: np.ndarray) -> np.ndarray:
        """应用房间脉冲响应"""
        try:
            # 使用卷积应用RIR
            convolved = np.convolve(audio, rir, mode='full')
            
            # 截取到原始长度
            if len(convolved) > len(audio):
                convolved = convolved[:len(audio)]
            elif len(convolved) < len(audio):
                # 如果卷积结果较短，用零填充
                padded = np.zeros(len(audio))
                padded[:len(convolved)] = convolved
                convolved = padded
                
            return convolved.astype(np.float32)
            
        except Exception as e:
            logging.error(f"应用RIR失败: {e}")
            return audio
    
    def get_augmentation_info(self) -> Dict[str, Any]:
        """获取增强器配置信息"""
        return {
            "sample_rate": self.sample_rate,
            "audiomentations_available": AUDIOMENTATIONS_AVAILABLE,
            "enabled_features": {
                "noise": self.enable_noise,
                "rir": self.enable_rir,
                "distortion": self.enable_distortion,
                "compression": self.enable_compression,
                "filtering": self.enable_filtering,
                "pitch_shift": self.enable_pitch_shift,
                "time_stretch": self.enable_time_stretch
            },
            "synthetic_rirs_count": len(getattr(self, 'synthetic_rirs', []))
        }
    
    def batch_augment(self, audio_files: List[str], output_dir: str, 
                     augmentation_types: List[str] = None) -> List[str]:
        """
        批量增强音频文件
        
        Args:
            audio_files: 输入音频文件路径列表
            output_dir: 输出目录
            augmentation_types: 增强类型列表，None表示使用随机增强
            
        Returns:
            输出文件路径列表
        """
        if not AUDIOMENTATIONS_AVAILABLE:
            logging.warning("audiomentations不可用，跳过批量增强")
            return []
            
        output_files = []
        os.makedirs(output_dir, exist_ok=True)
        
        for i, audio_file in enumerate(audio_files):
            try:
                # 加载音频
                audio, sr = librosa.load(audio_file, sr=self.sample_rate)
                
                # 选择增强类型
                if augmentation_types:
                    aug_type = augmentation_types[i % len(augmentation_types)]
                else:
                    aug_type = "random"
                
                # 应用增强
                augmented_audio = self.apply_augmentation(audio, aug_type)
                
                # 生成输出文件名
                input_name = Path(audio_file).stem
                output_file = os.path.join(output_dir, f"{input_name}_aug_{aug_type}_{i:03d}.wav")
                
                # 保存增强后的音频
                sf.write(output_file, augmented_audio, self.sample_rate)
                output_files.append(output_file)
                
                logging.debug(f"增强完成: {audio_file} -> {output_file}")
                
            except Exception as e:
                logging.error(f"批量增强失败 {audio_file}: {e}")
                
        logging.info(f"批量增强完成，处理了 {len(output_files)} 个文件")
        return output_files


def test_modern_augmenter():
    """测试现代音频增强器"""
    print("测试现代音频增强器...")
    
    # 创建增强器
    augmenter = ModernAudioAugmenter(
        sample_rate=16000,
        enable_noise=True,
        enable_rir=True,
        enable_distortion=True,
        enable_compression=True,
        enable_filtering=True
    )
    
    # 打印配置信息
    info = augmenter.get_augmentation_info()
    print(f"增强器配置: {info}")
    
    # 创建测试音频（1秒的正弦波）
    duration = 1.0
    sample_rate = 16000
    t = np.linspace(0, duration, int(duration * sample_rate))
    test_audio = np.sin(2 * np.pi * 440 * t).astype(np.float32)  # 440Hz正弦波
    
    print(f"原始音频: 长度={len(test_audio)}, 最大值={np.max(np.abs(test_audio)):.3f}")
    
    # 测试不同类型的增强
    augmentation_types = ["noise", "rir", "distortion", "compression", "filtering", "random"]
    
    for aug_type in augmentation_types:
        try:
            augmented = augmenter.apply_augmentation(test_audio, aug_type)
            print(f"{aug_type}增强: 长度={len(augmented)}, 最大值={np.max(np.abs(augmented)):.3f}")
        except Exception as e:
            print(f"{aug_type}增强失败: {e}")
    
    print("测试完成！")


if __name__ == "__main__":
    test_modern_augmenter()