"""
音频处理工具模块

提供音频文件处理、格式转换、特征提取等功能
"""

import os
import numpy as np
import librosa
import soundfile as sf
from typing import Tuple, Optional, List, Dict, Any
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class AudioFormat:
    """音频格式配置"""
    def __init__(self, sample_rate: int = 16000, channels: int = 1, 
                 bit_depth: int = 16, format: str = 'wav'):
        self.sample_rate = sample_rate
        self.channels = channels
        self.bit_depth = bit_depth
        self.format = format


class AudioUtils:
    """音频处理工具类"""
    
    def __init__(self, default_format: Optional[AudioFormat] = None):
        """
        初始化音频工具
        
        Args:
            default_format: 默认音频格式配置
        """
        self.default_format = default_format or AudioFormat()
    
    def load_audio(self, file_path: str, target_sr: Optional[int] = None) -> Tuple[np.ndarray, int]:
        """
        加载音频文件
        
        Args:
            file_path: 音频文件路径
            target_sr: 目标采样率，None则使用原始采样率
            
        Returns:
            (audio_data, sample_rate): 音频数据和采样率
        """
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"音频文件不存在: {file_path}")
            
            # 使用librosa加载音频
            audio_data, sr = librosa.load(file_path, sr=target_sr, mono=True)
            
            logger.info(f"成功加载音频: {file_path}, 采样率: {sr}, 时长: {len(audio_data)/sr:.2f}s")
            return audio_data, sr
            
        except Exception as e:
            logger.error(f"加载音频文件失败: {file_path}, 错误: {str(e)}")
            raise
    
    def save_audio(self, audio_data: np.ndarray, file_path: str, 
                   sample_rate: int, format: Optional[str] = None) -> bool:
        """
        保存音频文件
        
        Args:
            audio_data: 音频数据
            file_path: 保存路径
            sample_rate: 采样率
            format: 音频格式
            
        Returns:
            bool: 是否保存成功
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # 使用soundfile保存
            sf.write(file_path, audio_data, sample_rate)
            
            logger.info(f"成功保存音频: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存音频文件失败: {file_path}, 错误: {str(e)}")
            return False
    
    def resample_audio(self, audio_data: np.ndarray, orig_sr: int, 
                      target_sr: int) -> np.ndarray:
        """
        重采样音频
        
        Args:
            audio_data: 原始音频数据
            orig_sr: 原始采样率
            target_sr: 目标采样率
            
        Returns:
            重采样后的音频数据
        """
        if orig_sr == target_sr:
            return audio_data
        
        try:
            resampled = librosa.resample(audio_data, orig_sr=orig_sr, target_sr=target_sr)
            logger.info(f"音频重采样: {orig_sr}Hz -> {target_sr}Hz")
            return resampled
            
        except Exception as e:
            logger.error(f"音频重采样失败: {str(e)}")
            raise
    
    def normalize_audio(self, audio_data: np.ndarray, target_db: float = -20.0) -> np.ndarray:
        """
        音频归一化
        
        Args:
            audio_data: 音频数据
            target_db: 目标音量(dB)
            
        Returns:
            归一化后的音频数据
        """
        try:
            # 计算RMS
            rms = np.sqrt(np.mean(audio_data ** 2))
            if rms == 0:
                return audio_data
            
            # 计算当前dB
            current_db = 20 * np.log10(rms)
            
            # 计算增益
            gain_db = target_db - current_db
            gain_linear = 10 ** (gain_db / 20)
            
            # 应用增益
            normalized = audio_data * gain_linear
            
            # 防止削波
            max_val = np.max(np.abs(normalized))
            if max_val > 1.0:
                normalized = normalized / max_val * 0.95
            
            logger.info(f"音频归一化: {current_db:.1f}dB -> {target_db:.1f}dB")
            return normalized
            
        except Exception as e:
            logger.error(f"音频归一化失败: {str(e)}")
            return audio_data
    
    def trim_silence(self, audio_data: np.ndarray, sample_rate: int,
                    threshold_db: float = -40.0, frame_length: int = 2048,
                    hop_length: int = 512) -> np.ndarray:
        """
        去除音频首尾静音
        
        Args:
            audio_data: 音频数据
            sample_rate: 采样率
            threshold_db: 静音阈值(dB)
            frame_length: 帧长度
            hop_length: 跳跃长度
            
        Returns:
            去除静音后的音频数据
        """
        try:
            # 使用librosa的trim函数
            trimmed, _ = librosa.effects.trim(
                audio_data, 
                top_db=-threshold_db,
                frame_length=frame_length,
                hop_length=hop_length
            )
            
            logger.info(f"去除静音: {len(audio_data)} -> {len(trimmed)} 采样点")
            return trimmed
            
        except Exception as e:
            logger.error(f"去除静音失败: {str(e)}")
            return audio_data
    
    def extract_features(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """
        提取音频特征
        
        Args:
            audio_data: 音频数据
            sample_rate: 采样率
            
        Returns:
            特征字典
        """
        try:
            features = {}
            
            # 基本统计特征
            features['duration'] = len(audio_data) / sample_rate
            features['rms'] = np.sqrt(np.mean(audio_data ** 2))
            features['max_amplitude'] = np.max(np.abs(audio_data))
            features['zero_crossing_rate'] = np.mean(librosa.feature.zero_crossing_rate(audio_data))
            
            # MFCC特征
            mfcc = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            features['mfcc_mean'] = np.mean(mfcc, axis=1)
            features['mfcc_std'] = np.std(mfcc, axis=1)
            
            # 频谱质心
            spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            features['spectral_centroid_mean'] = np.mean(spectral_centroids)
            features['spectral_centroid_std'] = np.std(spectral_centroids)
            
            # 频谱带宽
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)
            features['spectral_bandwidth_mean'] = np.mean(spectral_bandwidth)
            features['spectral_bandwidth_std'] = np.std(spectral_bandwidth)
            
            logger.info("成功提取音频特征")
            return features
            
        except Exception as e:
            logger.error(f"提取音频特征失败: {str(e)}")
            return {}
    
    def get_audio_info(self, file_path: str) -> Dict[str, Any]:
        """
        获取音频文件信息
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            音频信息字典
        """
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"音频文件不存在: {file_path}")
            
            # 使用soundfile获取信息
            info = sf.info(file_path)
            
            audio_info = {
                'file_path': file_path,
                'file_size': os.path.getsize(file_path),
                'duration': info.duration,
                'sample_rate': info.samplerate,
                'channels': info.channels,
                'frames': info.frames,
                'format': info.format,
                'subtype': info.subtype
            }
            
            logger.info(f"获取音频信息: {file_path}")
            return audio_info
            
        except Exception as e:
            logger.error(f"获取音频信息失败: {file_path}, 错误: {str(e)}")
            return {}
    
    def batch_convert(self, input_dir: str, output_dir: str, 
                     target_format: AudioFormat) -> List[str]:
        """
        批量转换音频格式
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            target_format: 目标格式
            
        Returns:
            转换成功的文件列表
        """
        try:
            input_path = Path(input_dir)
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            converted_files = []
            audio_extensions = ['.wav', '.mp3', '.flac', '.m4a', '.ogg']
            
            for file_path in input_path.rglob('*'):
                if file_path.suffix.lower() in audio_extensions:
                    try:
                        # 加载音频
                        audio_data, sr = self.load_audio(str(file_path), target_format.sample_rate)
                        
                        # 生成输出文件路径
                        relative_path = file_path.relative_to(input_path)
                        output_file = output_path / relative_path.with_suffix(f'.{target_format.format}')
                        output_file.parent.mkdir(parents=True, exist_ok=True)
                        
                        # 保存转换后的音频
                        if self.save_audio(audio_data, str(output_file), target_format.sample_rate):
                            converted_files.append(str(output_file))
                            
                    except Exception as e:
                        logger.error(f"转换文件失败: {file_path}, 错误: {str(e)}")
            
            logger.info(f"批量转换完成: {len(converted_files)} 个文件")
            return converted_files
            
        except Exception as e:
            logger.error(f"批量转换失败: {str(e)}")
            return []


def main():
    """测试函数"""
    # 创建音频工具实例
    audio_utils = AudioUtils()
    
    # 测试音频格式
    format_config = AudioFormat(sample_rate=16000, channels=1, format='wav')
    print(f"默认音频格式: {format_config.sample_rate}Hz, {format_config.channels}声道")
    
    print("音频工具模块测试完成")


if __name__ == "__main__":
    main()