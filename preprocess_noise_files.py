#!/usr/bin/env python3
"""
噪声文件预处理脚本
用于对特定噪声文件进行预处理，如截取特定时间段的音频内容
"""

import os
import sys
import shutil
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NoiseFilePreprocessor:
    """噪声文件预处理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.source_noise_dir = self.project_root / "data" / "noise"
        self.target_noise_dir = self.project_root / "data" / "datasets" / "noise"
        
        # 确保目标目录存在
        self.target_noise_dir.mkdir(parents=True, exist_ok=True)
        
        # 噪声文件处理配置
        self.noise_processing_config = {
            "0019": {
                "description": "掌声",
                "start_time": 1.0,  # 从1秒开始截取
                "duration": None,   # None表示截取到文件末尾
                "fade_in": 0.1,     # 淡入时间（秒）
                "fade_out": 0.1     # 淡出时间（秒）
            }
            # 可以在这里添加更多噪声文件的处理配置
        }
    
    def copy_all_noise_files(self):
        """将所有噪声文件复制到datasets/noise目录"""
        logger.info("开始复制噪声文件...")
        
        if not self.source_noise_dir.exists():
            logger.error(f"源噪声目录不存在: {self.source_noise_dir}")
            return False
        
        copied_count = 0
        for noise_file in self.source_noise_dir.glob("*.wav"):
            target_file = self.target_noise_dir / noise_file.name
            
            # 如果目标文件已存在，跳过
            if target_file.exists():
                logger.info(f"文件已存在，跳过: {noise_file.name}")
                continue
            
            try:
                shutil.copy2(noise_file, target_file)
                logger.info(f"复制文件: {noise_file.name}")
                copied_count += 1
            except Exception as e:
                logger.error(f"复制文件失败 {noise_file.name}: {e}")
        
        logger.info(f"复制完成，共复制 {copied_count} 个文件")
        return True
    
    def apply_fade(self, audio, sample_rate, fade_in_duration=0.1, fade_out_duration=0.1):
        """为音频添加淡入淡出效果"""
        fade_in_samples = int(fade_in_duration * sample_rate)
        fade_out_samples = int(fade_out_duration * sample_rate)
        
        # 确保淡入淡出样本数不超过音频长度
        fade_in_samples = min(fade_in_samples, len(audio) // 4)
        fade_out_samples = min(fade_out_samples, len(audio) // 4)
        
        # 应用淡入
        if fade_in_samples > 0:
            fade_in_curve = np.linspace(0, 1, fade_in_samples)
            audio[:fade_in_samples] *= fade_in_curve
        
        # 应用淡出
        if fade_out_samples > 0:
            fade_out_curve = np.linspace(1, 0, fade_out_samples)
            audio[-fade_out_samples:] *= fade_out_curve
        
        return audio
    
    def process_specific_noise_file(self, noise_id):
        """处理特定的噪声文件"""
        if noise_id not in self.noise_processing_config:
            logger.warning(f"噪声ID {noise_id} 没有配置处理参数")
            return False
        
        config = self.noise_processing_config[noise_id]
        source_file = self.source_noise_dir / f"noise-free-sound-{noise_id}.wav"
        target_file = self.target_noise_dir / f"noise-free-sound-{noise_id}.wav"
        
        if not source_file.exists():
            logger.error(f"源文件不存在: {source_file}")
            return False
        
        try:
            logger.info(f"开始处理噪声文件: {noise_id} - {config['description']}")
            
            # 加载音频文件
            audio, sample_rate = librosa.load(str(source_file), sr=None)
            original_duration = len(audio) / sample_rate
            
            logger.info(f"原始音频信息: 时长 {original_duration:.2f}秒, 采样率 {sample_rate}Hz")
            
            # 计算截取的起始和结束样本点
            start_sample = int(config['start_time'] * sample_rate)
            
            if config['duration'] is not None:
                end_sample = start_sample + int(config['duration'] * sample_rate)
            else:
                end_sample = len(audio)
            
            # 确保不超出音频范围
            start_sample = max(0, min(start_sample, len(audio)))
            end_sample = max(start_sample, min(end_sample, len(audio)))
            
            # 截取音频
            processed_audio = audio[start_sample:end_sample].copy()
            processed_duration = len(processed_audio) / sample_rate
            
            logger.info(f"截取音频: 从 {config['start_time']:.1f}秒 开始, 时长 {processed_duration:.2f}秒")
            
            # 应用淡入淡出效果
            if config.get('fade_in', 0) > 0 or config.get('fade_out', 0) > 0:
                processed_audio = self.apply_fade(
                    processed_audio, 
                    sample_rate,
                    config.get('fade_in', 0),
                    config.get('fade_out', 0)
                )
                logger.info(f"应用淡入淡出效果: 淡入 {config.get('fade_in', 0)}秒, 淡出 {config.get('fade_out', 0)}秒")
            
            # 保存处理后的音频
            sf.write(str(target_file), processed_audio, sample_rate)
            
            logger.info(f"✓ 成功处理并保存: {target_file}")
            logger.info(f"  处理前: {original_duration:.2f}秒")
            logger.info(f"  处理后: {processed_duration:.2f}秒")
            logger.info(f"  文件大小: {target_file.stat().st_size} 字节")
            
            return True
            
        except Exception as e:
            logger.error(f"处理噪声文件失败 {noise_id}: {e}")
            return False
    
    def process_all_configured_files(self):
        """处理所有配置的噪声文件"""
        logger.info("开始处理所有配置的噪声文件...")
        
        success_count = 0
        total_count = len(self.noise_processing_config)
        
        for noise_id in self.noise_processing_config:
            if self.process_specific_noise_file(noise_id):
                success_count += 1
        
        logger.info(f"处理完成: {success_count}/{total_count} 个文件处理成功")
        return success_count == total_count
    
    def list_noise_files(self):
        """列出所有可用的噪声文件"""
        logger.info("=== 源噪声目录文件列表 ===")
        if self.source_noise_dir.exists():
            for noise_file in sorted(self.source_noise_dir.glob("*.wav")):
                file_size = noise_file.stat().st_size
                logger.info(f"  {noise_file.name} ({file_size} 字节)")
        else:
            logger.warning(f"源噪声目录不存在: {self.source_noise_dir}")
        
        logger.info("=== 目标噪声目录文件列表 ===")
        if self.target_noise_dir.exists():
            for noise_file in sorted(self.target_noise_dir.glob("*.wav")):
                file_size = noise_file.stat().st_size
                logger.info(f"  {noise_file.name} ({file_size} 字节)")
        else:
            logger.warning(f"目标噪声目录不存在: {self.target_noise_dir}")
    
    def analyze_audio_file(self, file_path):
        """分析音频文件的基本信息"""
        try:
            audio, sample_rate = librosa.load(str(file_path), sr=None)
            duration = len(audio) / sample_rate
            
            logger.info(f"音频文件分析: {file_path.name}")
            logger.info(f"  时长: {duration:.2f}秒")
            logger.info(f"  采样率: {sample_rate}Hz")
            logger.info(f"  样本数: {len(audio)}")
            logger.info(f"  最大振幅: {np.max(np.abs(audio)):.4f}")
            logger.info(f"  RMS: {np.sqrt(np.mean(audio**2)):.4f}")
            
            return True
        except Exception as e:
            logger.error(f"分析音频文件失败: {e}")
            return False

def main():
    """主函数"""
    preprocessor = NoiseFilePreprocessor()
    
    if len(sys.argv) < 2:
        print("用法:")
        print("  python preprocess_noise_files.py copy          # 复制所有噪声文件")
        print("  python preprocess_noise_files.py process       # 处理所有配置的噪声文件")
        print("  python preprocess_noise_files.py process 0019  # 处理特定噪声文件")
        print("  python preprocess_noise_files.py list          # 列出所有噪声文件")
        print("  python preprocess_noise_files.py analyze 0019  # 分析特定噪声文件")
        return
    
    command = sys.argv[1].lower()
    
    if command == "copy":
        preprocessor.copy_all_noise_files()
    
    elif command == "process":
        if len(sys.argv) > 2:
            # 处理特定文件
            noise_id = sys.argv[2]
            preprocessor.process_specific_noise_file(noise_id)
        else:
            # 处理所有配置的文件
            preprocessor.process_all_configured_files()
    
    elif command == "list":
        preprocessor.list_noise_files()
    
    elif command == "analyze":
        if len(sys.argv) > 2:
            noise_id = sys.argv[2]
            source_file = preprocessor.source_noise_dir / f"noise-free-sound-{noise_id}.wav"
            target_file = preprocessor.target_noise_dir / f"noise-free-sound-{noise_id}.wav"
            
            logger.info("=== 分析源文件 ===")
            if source_file.exists():
                preprocessor.analyze_audio_file(source_file)
            else:
                logger.error(f"源文件不存在: {source_file}")
            
            logger.info("=== 分析处理后文件 ===")
            if target_file.exists():
                preprocessor.analyze_audio_file(target_file)
            else:
                logger.warning(f"处理后文件不存在: {target_file}")
        else:
            logger.error("请指定要分析的噪声ID")
    
    else:
        logger.error(f"未知命令: {command}")

if __name__ == "__main__":
    main()