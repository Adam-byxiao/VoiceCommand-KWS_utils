#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实音频处理工作流

此脚本用于对输入的真实音频文件应用高级音频效果，生成扩张的音频数据集
支持的效果包括：速度变化、音调变化、混响、回声、噪音等
"""

import os
import sys
import logging
import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Any
import soundfile as sf
import numpy as np
import glob

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.audio_effects import AudioEffectsProcessor, AudioEffectsConfig
from kws_utils.data_generator.noise_augmenter import NoiseAugmenter
from kws_utils.data_generator.noise_augmenter import AugmentationConfig as NoiseAugmentationConfig

class RealAudioProcessor:
    """
    真实音频处理器
    
    用于对真实音频文件应用各种音频效果和增强
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化音频处理器
        
        Args:
            config_path: 配置文件路径（可选）
        """
        self.logger = logging.getLogger(__name__)
        
        # 使用简化的默认配置
        self.augmentation_config = NoiseAugmentationConfig(
            noise_dir="data/noise",
            rir_dir="data/rir",
            speed_range=(0.8, 1.2),
            pitch_range=(-3, 3),
            sample_rate=16000,
            enable_noise=True,
            enable_rir=True,
            enable_speed_change=True,
            enable_pitch_shift=True,
            enable_compression=True
        )
        
        # 初始化音频效果处理器
        self.effects_config = AudioEffectsConfig()
        self.effects_processor = AudioEffectsProcessor(self.effects_config)
        
        # 初始化噪音增强器
        self.noise_augmenter = NoiseAugmenter(self.augmentation_config)
        self.noise_augmenter.effects_processor = self.effects_processor
        
        self.logger.info("真实音频处理器初始化完成")
    
    def process_single_audio(self, 
                           input_path: str, 
                           output_dir: str,
                           effect_types: List[str] = None,
                           custom_params: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
        """
        处理单个音频文件
        
        Args:
            input_path: 输入音频文件路径
            output_dir: 输出目录
            effect_types: 要应用的效果类型列表 ["speed", "pitch", "reverb", "echo", "noise"]
            custom_params: 自定义参数字典
            
        Returns:
            Dict[str, List[str]]: 每种效果类型对应的生成文件列表
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"输入文件不存在: {input_path}")
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 默认效果类型
        if effect_types is None:
            effect_types = ["speed", "pitch", "reverb", "echo", "noise"]
        
        # 加载音频
        audio, sr = sf.read(input_path)
        if len(audio.shape) > 1:
            audio = audio[:, 0]  # 转为单声道
        
        # 重采样到目标采样率
        if sr != self.effects_config.sample_rate:
            import librosa
            audio = librosa.resample(audio, orig_sr=sr, target_sr=self.effects_config.sample_rate)
            sr = self.effects_config.sample_rate
        
        results = {}
        base_name = Path(input_path).stem
        
        # 应用速度变化
        if "speed" in effect_types:
            speed_files = self._apply_speed_effects(audio, sr, output_dir, base_name, custom_params)
            results["speed"] = speed_files
        
        # 应用音调变化
        if "pitch" in effect_types:
            pitch_files = self._apply_pitch_effects(audio, sr, output_dir, base_name, custom_params)
            results["pitch"] = pitch_files
        
        # 应用混响
        if "reverb" in effect_types:
            reverb_files = self._apply_reverb_effects(audio, sr, output_dir, base_name, custom_params)
            results["reverb"] = reverb_files
        
        # 应用回声
        if "echo" in effect_types:
            echo_files = self._apply_echo_effects(audio, sr, output_dir, base_name, custom_params)
            results["echo"] = echo_files
        
        # 应用噪音
        if "noise" in effect_types:
            noise_files = self._apply_noise_effects(audio, sr, output_dir, base_name, custom_params)
            results["noise"] = noise_files
        
        return results
    
    def _apply_speed_effects(self, audio: np.ndarray, sr: int, output_dir: str, 
                           base_name: str, custom_params: Optional[Dict] = None) -> List[str]:
        """
        应用速度变化效果
        """
        speed_factors = [0.85, 0.95, 1.05, 1.15]
        if custom_params and "speed_factors" in custom_params:
            speed_factors = custom_params["speed_factors"]
        
        generated_files = []
        
        for factor in speed_factors:
            try:
                modified_audio = self.effects_processor.change_speed_advanced(
                    audio, sr, speed_factor=factor
                )
                
                output_file = os.path.join(output_dir, f"{base_name}_speed_{factor}.wav")
                sf.write(output_file, modified_audio, sr)
                generated_files.append(output_file)
                
                self.logger.info(f"生成速度变化文件: {os.path.basename(output_file)}")
                
            except Exception as e:
                self.logger.error(f"速度变化处理失败 (factor={factor}): {e}")
        
        return generated_files
    
    def _apply_pitch_effects(self, audio: np.ndarray, sr: int, output_dir: str,
                           base_name: str, custom_params: Optional[Dict] = None) -> List[str]:
        """
        应用音调变化效果
        """
        pitch_shifts = [-2.0, -1.0, 1.0, 2.0]
        if custom_params and "pitch_shifts" in custom_params:
            pitch_shifts = custom_params["pitch_shifts"]
        
        generated_files = []
        
        for shift in pitch_shifts:
            try:
                modified_audio = self.effects_processor.change_pitch_advanced(
                    audio, sr, pitch_shift=shift
                )
                
                output_file = os.path.join(output_dir, f"{base_name}_pitch_{shift:+.1f}.wav")
                sf.write(output_file, modified_audio, sr)
                generated_files.append(output_file)
                
                self.logger.info(f"生成音调变化文件: {os.path.basename(output_file)}")
                
            except Exception as e:
                self.logger.error(f"音调变化处理失败 (shift={shift}): {e}")
        
        return generated_files
    
    def _apply_reverb_effects(self, audio: np.ndarray, sr: int, output_dir: str,
                            base_name: str, custom_params: Optional[Dict] = None) -> List[str]:
        """
        应用混响效果
        """
        reverb_configs = [
            {"reverb_type": "room", "wet_level": 0.3, "room_size": 0.5},
            {"reverb_type": "hall", "wet_level": 0.4, "room_size": 0.8}
        ]
        if custom_params and "reverb_configs" in custom_params:
            reverb_configs = custom_params["reverb_configs"]
        
        generated_files = []
        
        for i, config in enumerate(reverb_configs):
            try:
                modified_audio = self.effects_processor.add_reverb(
                    audio, sr, **config
                )
                
                output_file = os.path.join(output_dir, f"{base_name}_reverb_{i+1}.wav")
                sf.write(output_file, modified_audio, sr)
                generated_files.append(output_file)
                
                self.logger.info(f"生成混响文件: {os.path.basename(output_file)}")
                
            except Exception as e:
                self.logger.error(f"混响处理失败 (config={config}): {e}")
        
        return generated_files
    
    def _apply_echo_effects(self, audio: np.ndarray, sr: int, output_dir: str,
                          base_name: str, custom_params: Optional[Dict] = None) -> List[str]:
        """
        应用回声效果
        """
        echo_configs = [
            {"delay": 0.2, "decay": 0.3},
            {"delay": 0.4, "decay": 0.5}
        ]
        if custom_params and "echo_configs" in custom_params:
            echo_configs = custom_params["echo_configs"]
        
        generated_files = []
        
        for i, config in enumerate(echo_configs):
            try:
                modified_audio = self.effects_processor.add_echo(
                    audio, sr, **config
                )
                
                output_file = os.path.join(output_dir, f"{base_name}_echo_{i+1}.wav")
                sf.write(output_file, modified_audio, sr)
                generated_files.append(output_file)
                
                self.logger.info(f"生成回声文件: {os.path.basename(output_file)}")
                
            except Exception as e:
                self.logger.error(f"回声处理失败 (config={config}): {e}")
        
        return generated_files
    
    def _apply_noise_effects(self, audio: np.ndarray, sr: int, output_dir: str,
                           base_name: str, custom_params: Optional[Dict] = None) -> List[str]:
        """
        应用噪音效果
        """
        noise_configs = [
            {"noise_type": "white", "snr_db": 15.0},
            {"noise_type": "pink", "snr_db": 12.0},
            {"noise_type": "environmental", "snr_db": 10.0}
        ]
        if custom_params and "noise_configs" in custom_params:
            noise_configs = custom_params["noise_configs"]
        
        generated_files = []
        
        for config in noise_configs:
            try:
                modified_audio = self.effects_processor.add_noise_advanced(
                    audio, sr, **config
                )
                
                noise_type = config["noise_type"]
                snr = config["snr_db"]
                output_file = os.path.join(output_dir, f"{base_name}_noise_{noise_type}_{snr}db.wav")
                sf.write(output_file, modified_audio, sr)
                generated_files.append(output_file)
                
                self.logger.info(f"生成噪音文件: {os.path.basename(output_file)}")
                
            except Exception as e:
                self.logger.error(f"噪音处理失败 (config={config}): {e}")
        
        return generated_files
    
    def process_batch_audio(self, 
                          input_dir: str, 
                          output_dir: str,
                          effect_types: List[str] = None,
                          file_pattern: str = "*.wav",
                          custom_params: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, List[str]]]:
        """
        批量处理音频文件
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            effect_types: 要应用的效果类型列表
            file_pattern: 文件匹配模式
            custom_params: 自定义参数字典
            
        Returns:
            Dict[str, Dict[str, List[str]]]: 每个输入文件对应的处理结果
        """
        if not os.path.exists(input_dir):
            raise FileNotFoundError(f"输入目录不存在: {input_dir}")
        
        # 查找音频文件
        audio_files = glob.glob(os.path.join(input_dir, file_pattern))
        
        if not audio_files:
            self.logger.warning(f"在目录 {input_dir} 中未找到匹配 {file_pattern} 的文件")
            return {}
        
        self.logger.info(f"找到 {len(audio_files)} 个音频文件进行处理")
        
        results = {}
        
        for audio_file in audio_files:
            try:
                self.logger.info(f"处理文件: {os.path.basename(audio_file)}")
                
                file_results = self.process_single_audio(
                    input_path=audio_file,
                    output_dir=output_dir,
                    effect_types=effect_types,
                    custom_params=custom_params
                )
                
                results[audio_file] = file_results
                
            except Exception as e:
                self.logger.error(f"处理文件 {audio_file} 失败: {e}")
                results[audio_file] = {}
        
        return results
    
    def generate_processing_report(self, results: Dict[str, Any], output_path: str) -> None:
        """
        生成处理报告
        
        Args:
            results: 处理结果
            output_path: 报告输出路径
        """
        report = {
            "processing_summary": {
                "total_input_files": len(results),
                "total_output_files": 0,
                "effects_applied": set()
            },
            "file_details": []
        }
        
        for input_file, file_results in results.items():
            file_detail = {
                "input_file": input_file,
                "effects": {}
            }
            
            for effect_type, generated_files in file_results.items():
                file_detail["effects"][effect_type] = {
                    "count": len(generated_files),
                    "files": [os.path.basename(f) for f in generated_files]
                }
                report["processing_summary"]["total_output_files"] += len(generated_files)
                report["processing_summary"]["effects_applied"].add(effect_type)
            
            report["file_details"].append(file_detail)
        
        # 转换set为list以便JSON序列化
        report["processing_summary"]["effects_applied"] = list(report["processing_summary"]["effects_applied"])
        
        # 保存报告
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"处理报告已保存到: {output_path}")

def main():
    """
    命令行入口
    """
    parser = argparse.ArgumentParser(description="真实音频处理工具")
    parser.add_argument("--input", "-i", required=True, help="输入音频文件或目录")
    parser.add_argument("--output", "-o", required=True, help="输出目录")
    parser.add_argument("--effects", "-e", nargs="+", 
                       choices=["speed", "pitch", "reverb", "echo", "noise"],
                       default=["speed", "pitch", "reverb", "echo", "noise"],
                       help="要应用的效果类型")
    parser.add_argument("--pattern", "-p", default="*.wav", help="文件匹配模式（批量处理时）")
    parser.add_argument("--report", "-r", help="生成处理报告的路径")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    # 设置日志
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger(__name__)
    
    try:
        # 创建处理器
        processor = RealAudioProcessor()
        
        # 处理音频
        if os.path.isfile(args.input):
            # 单文件处理
            logger.info(f"处理单个文件: {args.input}")
            results = {args.input: processor.process_single_audio(
                input_path=args.input,
                output_dir=args.output,
                effect_types=args.effects
            )}
        else:
            # 批量处理
            logger.info(f"批量处理目录: {args.input}")
            results = processor.process_batch_audio(
                input_dir=args.input,
                output_dir=args.output,
                effect_types=args.effects,
                file_pattern=args.pattern
            )
        
        # 生成报告
        if args.report:
            processor.generate_processing_report(results, args.report)
        
        # 输出统计信息
        total_output_files = sum(sum(len(files) for files in file_results.values()) 
                               for file_results in results.values())
        logger.info(f"处理完成！")
        logger.info(f"输入文件: {len(results)} 个")
        logger.info(f"输出文件: {total_output_files} 个")
        logger.info(f"输出目录: {args.output}")
        
    except Exception as e:
        logger.error(f"处理失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()