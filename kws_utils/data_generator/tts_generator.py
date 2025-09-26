#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS生成器模块
============

支持多种TTS引擎的语音合成功能，用于生成KWS测试所需的正样本数据。

支持的TTS引擎：
- Piper TTS: 快速本地神经网络TTS（推荐）
- VCTK: 本地VCTK数据集音频文件
- 系统TTS: 操作系统内置TTS（备用方案）
"""

import os
import json
import logging
from typing import List, Dict, Optional, Union
from pathlib import Path
import numpy as np
import soundfile as sf
from dataclasses import dataclass

from ..utils.config_manager import TTSConfig

try:
    import piper
    from piper import PiperVoice
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False
    logging.warning("Piper TTS库未安装，某些功能将不可用")

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False
    logging.warning("pyttsx3库未安装，系统TTS功能将不可用")

try:
    import piper
    import onnxruntime as ort
    import json
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False
    logging.warning("Piper TTS库未安装，VITS2功能将不可用")

try:
    # 原生VITS2支持
    import torch
    import numpy as np
    from scipy.io.wavfile import write
    VITS2_AVAILABLE = True
except ImportError:
    VITS2_AVAILABLE = False
    logging.warning("VITS2依赖库未安装，原生VITS2功能将不可用")


@dataclass
class TTSConfig:
    """TTS配置类"""
    engine: str = "coqui"  # coqui, vits2, styletts2, system
    model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2"
    model_path: Optional[str] = None
    sample_rate: int = 16000
    language: str = "zh"
    speaker: Optional[str] = None
    speed: float = 1.0
    pitch: float = 1.0
    volume: float = 1.0
    device: str = "auto"  # auto, cpu, cuda
    
    @classmethod
    def from_dict(cls, config_dict: Dict) -> 'TTSConfig':
        """从字典创建配置对象"""
        return cls(**config_dict)


class TTSGenerator:
    """TTS生成器主类"""
    
    def __init__(self, config: Optional[TTSConfig] = None):
        """
        初始化TTS生成器
        
        Args:
            config: TTS配置对象
        """
        self.config = config or TTSConfig()
        self.logger = logging.getLogger(__name__)
        self.piper_voice = None
        self.system_tts = None
        
        # 设置设备
        if self.config.device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = self.config.device
            
        self._initialize_engine()
    
    def _initialize_engine(self):
        """初始化TTS引擎"""
        try:
            if self.config.engine == "coqui" and TTS_AVAILABLE:
                self._initialize_coqui_tts()
            elif self.config.engine == "system" and PYTTSX3_AVAILABLE:
                self._initialize_system_tts()
            else:
                self.logger.warning(f"TTS引擎 {self.config.engine} 不可用，回退到系统TTS")
                if PYTTSX3_AVAILABLE:
                    self._initialize_system_tts()
                else:
                    raise RuntimeError("没有可用的TTS引擎")
        except Exception as e:
            self.logger.error(f"TTS引擎初始化失败: {e}")
            raise
    
    def _initialize_piper_tts(self):
        """初始化Piper TTS"""
        try:
            # 检查模型路径
            if not self.config.model_path or not os.path.exists(self.config.model_path):
                raise FileNotFoundError(f"Piper模型文件不存在: {self.config.model_path}")
            
            # 加载Piper语音模型
            self.piper_voice = PiperVoice.load(self.config.model_path)
            
            self.logger.info(f"Piper TTS初始化成功，模型: {self.config.model_path}")
        except Exception as e:
            self.logger.error(f"Piper TTS初始化失败: {e}")
            raise
    
    def _initialize_system_tts(self):
        """初始化系统TTS"""
        try:
            self.system_tts = pyttsx3.init()
            
            # 设置语音参数
            rate = self.system_tts.getProperty('rate')
            self.system_tts.setProperty('rate', int(rate * self.config.speed))
            
            volume = self.system_tts.getProperty('volume')
            self.system_tts.setProperty('volume', self.config.volume)
            
            self.logger.info("系统TTS初始化成功")
        except Exception as e:
            self.logger.error(f"系统TTS初始化失败: {e}")
            raise
    
    def synthesize(self, 
                   text: str, 
                   output_path: str,
                   speaker: Optional[str] = None,
                   language: Optional[str] = None) -> bool:
        """
        合成单个文本
        
        Args:
            text: 要合成的文本
            output_path: 输出文件路径
            speaker: 说话人ID（可选）
            language: 语言代码（可选）
            
        Returns:
            bool: 合成是否成功
        """
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            speaker = speaker or self.config.speaker
            language = language or self.config.language
            
            if self.config.engine == "coqui" and self.tts_engine:
                return self._synthesize_coqui(text, output_path, speaker, language)
            elif self.config.engine == "system" and self.system_tts:
                return self._synthesize_system(text, output_path)
            else:
                self.logger.error("没有可用的TTS引擎")
                return False
                
        except Exception as e:
            self.logger.error(f"合成失败: {e}")
            return False
    
    def _synthesize_piper(self, text: str, output_path: str, 
                         speaker: Optional[str] = None) -> bool:
        """使用Piper TTS合成"""
        try:
            # 创建合成配置
            syn_config = None
            if speaker is not None:
                try:
                    from piper.config import SynthesisConfig
                    speaker_id = int(speaker) if speaker.isdigit() else 0
                    syn_config = SynthesisConfig(speaker_id=speaker_id)
                except (ImportError, ValueError) as e:
                    self.logger.warning(f"无法设置说话人 {speaker}: {e}")
            
            # 生成音频数据
            audio_chunks = list(self.piper_voice.synthesize(text, syn_config=syn_config))
            
            # 合并音频块
            audio_data = b''.join(chunk.audio for chunk in audio_chunks)
            
            # 保存音频文件
            with open(output_path, 'wb') as f:
                f.write(audio_data)
            
            # 验证输出文件
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                self.logger.debug(f"Piper合成成功: {output_path}")
                return True
            else:
                self.logger.error(f"Piper合成失败，文件为空: {output_path}")
                return False
            
        except Exception as e:
            self.logger.error(f"Piper TTS合成失败: {e}")
            return False
    
    def _synthesize_system(self, text: str, output_path: str) -> bool:
        """使用系统TTS合成"""
        try:
            # 系统TTS通常不直接支持文件输出，需要录制
            # 这里提供一个简化的实现
            self.system_tts.save_to_file(text, output_path)
            self.system_tts.runAndWait()
            
            if os.path.exists(output_path):
                self.logger.debug(f"系统TTS合成成功: {output_path}")
                return True
            
            return False
        except Exception as e:
            self.logger.error(f"系统TTS合成失败: {e}")
            return False
    
    def batch_synthesize(self, 
                        texts: List[str],
                        output_dir: str,
                        speakers: Optional[List[str]] = None,
                        languages: Optional[List[str]] = None,
                        filename_prefix: str = "tts") -> List[Dict]:
        """
        批量合成文本
        
        Args:
            texts: 文本列表
            output_dir: 输出目录
            speakers: 说话人列表（可选）
            languages: 语言列表（可选）
            filename_prefix: 文件名前缀
            
        Returns:
            List[Dict]: 合成结果列表，包含文件路径、成功状态等信息
        """
        results = []
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        for i, text in enumerate(texts):
            # 确定说话人和语言
            speaker = speakers[i] if speakers and i < len(speakers) else None
            language = languages[i] if languages and i < len(languages) else None
            
            # 生成输出文件名
            filename = f"{filename_prefix}_{i:04d}.wav"
            output_path = os.path.join(output_dir, filename)
            
            # 合成
            success = self.synthesize(text, output_path, speaker, language)
            
            result = {
                "text": text,
                "output_path": output_path,
                "speaker": speaker,
                "language": language,
                "success": success,
                "index": i
            }
            
            results.append(result)
            
            if success:
                self.logger.info(f"合成完成 ({i+1}/{len(texts)}): {text[:20]}...")
            else:
                self.logger.error(f"合成失败 ({i+1}/{len(texts)}): {text[:20]}...")
        
        # 保存合成结果
        results_file = os.path.join(output_dir, "synthesis_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        success_count = sum(1 for r in results if r["success"])
        self.logger.info(f"批量合成完成: {success_count}/{len(texts)} 成功")
        
        return results
    
    def get_available_speakers(self) -> List[str]:
        """获取可用的说话人列表"""
        if self.config.engine == "coqui" and self.tts_engine:
            if hasattr(self.tts_engine, 'speakers') and self.tts_engine.speakers:
                return list(self.tts_engine.speakers)
        
        return []
    
    def get_available_languages(self) -> List[str]:
        """获取可用的语言列表"""
        # Piper和VCTK主要支持英文
        if self.config.engine in ["piper", "vctk"]:
            return ["en"]
        
        return ["zh", "en"]  # 默认支持中英文
    
    def generate_wake_words(self,
                           wake_words: List[str],
                           output_dir: str,
                           speakers: Optional[List[str]] = None,
                           variations_per_word: int = 5) -> Dict:
        """
        生成唤醒词数据集
        
        Args:
            wake_words: 唤醒词列表
            output_dir: 输出目录
            speakers: 说话人列表
            variations_per_word: 每个唤醒词的变体数量
            
        Returns:
            Dict: 生成结果统计
        """
        all_texts = []
        all_speakers = []
        all_labels = []
        
        available_speakers = speakers or self.get_available_speakers()
        if not available_speakers:
            available_speakers = [None]  # 使用默认说话人
        
        for word_idx, wake_word in enumerate(wake_words):
            for var_idx in range(variations_per_word):
                for spk_idx, speaker in enumerate(available_speakers):
                    all_texts.append(wake_word)
                    all_speakers.append(speaker)
                    all_labels.append({
                        "wake_word": wake_word,
                        "word_index": word_idx,
                        "variation": var_idx,
                        "speaker": speaker,
                        "speaker_index": spk_idx,
                        "label": 1  # 正样本
                    })
        
        # 批量合成
        results = self.batch_synthesize(
            texts=all_texts,
            output_dir=output_dir,
            speakers=all_speakers,
            filename_prefix="wake_word"
        )
        
        # 合并标签信息
        for i, result in enumerate(results):
            result.update(all_labels[i])
        
        # 保存数据集信息
        dataset_info = {
            "wake_words": wake_words,
            "total_samples": len(results),
            "successful_samples": sum(1 for r in results if r["success"]),
            "speakers": available_speakers,
            "variations_per_word": variations_per_word,
            "samples": results
        }
        
        dataset_file = os.path.join(output_dir, "wake_word_dataset.json")
        with open(dataset_file, 'w', encoding='utf-8') as f:
            json.dump(dataset_info, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"唤醒词数据集生成完成: {dataset_info['successful_samples']}/{dataset_info['total_samples']} 样本")
        
        return dataset_info


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="TTS生成器测试")
    parser.add_argument("--text", type=str, default="小爱同学", help="要合成的文本")
    parser.add_argument("--output", type=str, default="test_output.wav", help="输出文件路径")
    parser.add_argument("--engine", type=str, default="coqui", choices=["coqui", "system"], help="TTS引擎")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建TTS生成器
    config = TTSConfig(engine=args.engine)
    tts_gen = TTSGenerator(config)
    
    # 测试合成
    success = tts_gen.synthesize(args.text, args.output)
    
    if success:
        print(f"合成成功: {args.output}")
    else:
        print("合成失败")


if __name__ == "__main__":
    main()