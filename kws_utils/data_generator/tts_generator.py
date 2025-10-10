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
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logging.warning("PyTorch未安装，某些功能将不可用")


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
            self.device = "cuda" if TORCH_AVAILABLE and torch.cuda.is_available() else "cpu"
        else:
            self.device = self.config.device
            
        self._initialize_engine()
    
    def _initialize_engine(self):
        """初始化TTS引擎"""
        try:
            if self.config.engine == "piper" and PIPER_AVAILABLE:
                self._initialize_piper_tts()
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
            # 获取Piper配置
            if hasattr(self.config, 'piper') and self.config.piper:
                piper_config = self.config.piper
                model_path = piper_config.model_path
            else:
                # 兼容旧的配置方式
                model_path = getattr(self.config, 'model_path', None)
            
            # 检查模型路径
            if not model_path or not os.path.exists(model_path):
                raise FileNotFoundError(f"Piper模型文件不存在: {model_path}")
            
            # 加载Piper语音模型
            self.piper_voice = PiperVoice.load(model_path)
            
            self.logger.info(f"Piper TTS初始化成功，模型: {model_path}")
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
            
            speaker = speaker or getattr(self.config, 'speaker', None)
            language = language or getattr(self.config, 'language', None)
            
            if self.config.engine == "piper" and self.piper_voice:
                return self._synthesize_piper(text, output_path, speaker)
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
            from piper.config import SynthesisConfig
            
            # 确定说话人ID
            speaker_id = None
            if speaker is not None:
                try:
                    # 处理speaker可能是int或str的情况
                    if isinstance(speaker, int):
                        speaker_id = speaker
                    elif isinstance(speaker, str) and speaker.isdigit():
                        speaker_id = int(speaker)
                    else:
                        speaker_id = int(speaker)
                except (ValueError, TypeError):
                    self.logger.warning(f"无效的说话人ID: {speaker}")
            elif hasattr(self.config, 'piper') and self.config.piper and hasattr(self.config.piper, 'speaker_id'):
                speaker_id = self.config.piper.speaker_id
            
            # 创建合成配置
            if speaker_id is not None:
                syn_config = SynthesisConfig(speaker_id=speaker_id)
                audio_chunks = self.piper_voice.synthesize(text, syn_config=syn_config)
            else:
                audio_chunks = self.piper_voice.synthesize(text)
            
            # 迭代获取音频块并合并
            audio_data = b""
            for audio_chunk in audio_chunks:
                audio_data += audio_chunk.audio_int16_bytes
            
            # 验证音频数据
            if not audio_data:
                self.logger.error("Piper合成失败，没有生成音频数据")
                return False
            
            # 将原始音频字节数据转换为numpy数组
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # 获取采样率（从Piper配置或默认值）
            sample_rate = 22050  # Piper模型的默认采样率
            if hasattr(self.config, 'piper') and self.config.piper and hasattr(self.config.piper, 'sample_rate'):
                sample_rate = self.config.piper.sample_rate
            elif hasattr(self.config, 'output_sample_rate'):
                sample_rate = self.config.output_sample_rate
            
            # 使用soundfile保存为WAV格式
            sf.write(output_path, audio_array, sample_rate)
            
            # 验证输出文件
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                self.logger.debug(f"Piper合成成功: {output_path} ({len(audio_data)} bytes)")
                return True
            else:
                self.logger.error(f"Piper合成失败，文件为空: {output_path}")
                return False
            
        except Exception as e:
            import traceback
            self.logger.error(f"Piper TTS合成失败: {e}")
            self.logger.error(f"详细错误信息: {traceback.format_exc()}")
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
                        filename_prefix: str = "tts",
                        metadata: Optional[List[Dict]] = None) -> List[Dict]:
        """
        批量合成文本
        
        Args:
            texts: 文本列表
            output_dir: 输出目录
            speakers: 说话人列表（可选）
            languages: 语言列表（可选）
            filename_prefix: 文件名前缀
            metadata: 每个样本的元数据列表（用于生成详细文件名）
            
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
            
            # 生成详细的输出文件名
            if metadata and i < len(metadata):
                meta = metadata[i]
                sample_type = meta.get('sample_type', 'unknown')
                word_idx = meta.get('word_index', i)
                speaker_idx = meta.get('speaker_index', 0)
                variation_idx = meta.get('variation', 0)
                wake_word = meta.get('wake_word', 'unknown')
                
                # 清理唤醒词名称用于文件名
                clean_word = ''.join(c for c in wake_word if c.isalnum() or c in '-_')
                
                filename = f"{sample_type}_{clean_word}_w{word_idx:02d}_s{speaker_idx:02d}_v{variation_idx:02d}.wav"
            else:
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
                "index": i,
                "filename": filename
            }
            
            # 添加元数据信息
            if metadata and i < len(metadata):
                result.update(metadata[i])
            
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
        elif self.config.engine == "piper":
            # 对于Piper VCTK模型，返回一些默认的说话人ID
            if hasattr(self.config, 'piper') and self.config.piper and self.config.piper.multi_speaker:
                # 如果配置了说话人列表，使用配置的列表
                if hasattr(self.config.piper, 'speaker_list') and self.config.piper.speaker_list:
                    return [str(spk) for spk in self.config.piper.speaker_list]
                # 否则返回VCTK模型的一些默认说话人ID
                return ["0", "25", "50", "75", "100"]
            else:
                # 单说话人模型
                return [str(self.config.piper.speaker_id if hasattr(self.config, 'piper') and self.config.piper else 0)]
        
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
                           variations_per_word: int = 1) -> Dict:
        """
        生成唤醒词数据集 - 优化版本
        
        使用优化的生成策略：
        1. 默认每个唤醒词只生成1个基础TTS样本（推荐）
        2. 避免重复生成相同内容的音频
        3. 后续通过增强生成更多变体
        
        Args:
            wake_words: 唤醒词列表
            output_dir: 输出目录
            speakers: 说话人列表
            variations_per_word: 每个唤醒词的基础样本数量（推荐设为1）
            
        Returns:
            Dict: 生成结果统计
        """
        all_texts = []
        all_speakers = []
        all_labels = []
        
        available_speakers = speakers or self.get_available_speakers()
        if not available_speakers:
            available_speakers = [None]  # 使用默认说话人
        
        # 优化提示
        if variations_per_word > 1:
            self.logger.warning(f"variations_per_word设为{variations_per_word}，建议设为1以获得最佳效率")
        
        # 添加优化日志
        self.logger.info(f"生成唤醒词数据集（优化模式）:")
        self.logger.info(f"  - 唤醒词数量: {len(wake_words)}")
        self.logger.info(f"  - 基础样本数/词: {variations_per_word}")
        self.logger.info(f"  - 说话人数量: {len(available_speakers)}")
        self.logger.info(f"  - 预计基础样本总数: {len(wake_words) * variations_per_word * len(available_speakers)}")
        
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
                        "label": 1,  # 正样本
                        "sample_type": "pos",  # 正样本标识
                        "generation_mode": "optimized",
                        "base_sample": True  # 标记为基础样本
                    })
                    
                    # 添加详细调试日志
                    self.logger.debug(f"添加基础样本: {wake_word} (word_idx={word_idx}, var_idx={var_idx}, spk_idx={spk_idx}, speaker={speaker})")
        
        # 批量合成
        results = self.batch_synthesize(
            texts=all_texts,
            output_dir=output_dir,
            speakers=all_speakers,
            filename_prefix="wake_word",
            metadata=all_labels
        )
        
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