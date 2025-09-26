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
        self.vctk_speakers = {}  # VCTK说话人信息
        self.vctk_audio_files = {}  # VCTK音频文件映射
            
        self._initialize_engine()
    
    def _initialize_engine(self):
        """初始化TTS引擎"""
        try:
            if self.config.engine == "piper" and PIPER_AVAILABLE:
                self._initialize_piper_tts()
            elif self.config.engine == "vctk":
                self._initialize_vctk_tts()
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
    
    def _initialize_vctk_tts(self):
        """初始化VCTK TTS"""
        try:
            # 检查VCTK路径
            if not self.config.vctk_txt_dir or not self.config.vctk_wav_dir:
                raise ValueError("VCTK路径未配置")
            
            txt_dir = Path(self.config.vctk_txt_dir)
            wav_dir = Path(self.config.vctk_wav_dir)
            
            if not txt_dir.exists() or not wav_dir.exists():
                raise FileNotFoundError(f"VCTK目录不存在: {txt_dir} 或 {wav_dir}")
            
            # 加载说话人信息
            self._load_vctk_speaker_info()
            
            # 扫描可用的音频文件
            self._scan_vctk_audio_files()
            
            self.logger.info(f"VCTK TTS初始化成功，加载了 {len(self.vctk_speakers)} 个说话人")
        except Exception as e:
            self.logger.error(f"VCTK TTS初始化失败: {e}")
            raise
    
    def _load_vctk_speaker_info(self):
        """加载VCTK说话人信息"""
        if not self.config.speaker_info_path:
            return
        
        speaker_info_path = Path(self.config.speaker_info_path)
        if not speaker_info_path.exists():
            self.logger.warning(f"说话人信息文件不存在: {speaker_info_path}")
            return
        
        try:
            with open(speaker_info_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 跳过标题行
            for line in lines[1:]:
                parts = line.strip().split()
                if len(parts) >= 4:
                    speaker_id = parts[0]
                    age = parts[1]
                    gender = parts[2]
                    accent = ' '.join(parts[3:])
                    
                    self.vctk_speakers[speaker_id] = {
                        'age': age,
                        'gender': gender,
                        'accent': accent
                    }
        except Exception as e:
            self.logger.warning(f"加载说话人信息失败: {e}")
    
    def _scan_vctk_audio_files(self):
        """扫描VCTK音频文件"""
        txt_dir = Path(self.config.vctk_txt_dir)
        wav_dir = Path(self.config.vctk_wav_dir)
        
        for speaker_dir in txt_dir.iterdir():
            if speaker_dir.is_dir():
                speaker_id = speaker_dir.name
                self.vctk_audio_files[speaker_id] = {}
                
                # 扫描该说话人的文本文件
                for txt_file in speaker_dir.glob("*.txt"):
                    file_id = txt_file.stem
                    wav_file = wav_dir / speaker_id / f"{file_id}.wav"
                    
                    if wav_file.exists():
                        # 读取文本内容
                        try:
                            with open(txt_file, 'r', encoding='utf-8') as f:
                                text = f.read().strip()
                            
                            self.vctk_audio_files[speaker_id][file_id] = {
                                'text': text,
                                'wav_path': str(wav_file),
                                'txt_path': str(txt_file)
                            }
                        except Exception as e:
                            self.logger.warning(f"读取文件失败 {txt_file}: {e}")
        
        total_files = sum(len(files) for files in self.vctk_audio_files.values())
        self.logger.info(f"扫描到 {len(self.vctk_audio_files)} 个说话人，共 {total_files} 个音频文件")
    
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
            
            if self.config.engine == "piper" and self.piper_voice:
                return self._synthesize_piper(text, output_path, speaker)
            elif self.config.engine == "vctk":
                return self._synthesize_vctk(text, output_path, speaker)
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
    
    def _synthesize_vctk(self, text: str, output_path: str, speaker: Optional[str] = None) -> bool:
        """使用VCTK数据集合成（实际是复制匹配的音频文件）"""
        try:
            # 使用指定的说话人或默认说话人
            target_speaker = speaker or self.config.speaker or "p225"
            
            if target_speaker not in self.vctk_audio_files:
                self.logger.error(f"说话人 {target_speaker} 不存在于VCTK数据集中")
                return False
            
            # 查找最匹配的文本
            best_match = self._find_best_text_match(text, target_speaker)
            
            if not best_match:
                self.logger.error(f"未找到匹配的文本: {text}")
                return False
            
            # 复制音频文件
            import shutil
            source_path = best_match['wav_path']
            shutil.copy2(source_path, output_path)
            
            self.logger.info(f"VCTK合成成功: {target_speaker} - {best_match['text'][:50]}...")
            return True
            
        except Exception as e:
            self.logger.error(f"VCTK合成失败: {e}")
            return False
    
    def _find_best_text_match(self, target_text: str, speaker: str) -> Optional[Dict]:
        """查找最匹配的文本"""
        if speaker not in self.vctk_audio_files:
            return None
        
        target_text_lower = target_text.lower().strip()
        speaker_files = self.vctk_audio_files[speaker]
        
        # 首先尝试精确匹配
        for file_id, file_info in speaker_files.items():
            if file_info['text'].lower().strip() == target_text_lower:
                return file_info
        
        # 如果没有精确匹配，尝试包含匹配
        for file_id, file_info in speaker_files.items():
            if target_text_lower in file_info['text'].lower():
                return file_info
        
        # 如果还是没有匹配，尝试关键词匹配
        target_words = set(target_text_lower.split())
        best_score = 0
        best_match = None
        
        for file_id, file_info in speaker_files.items():
            file_words = set(file_info['text'].lower().split())
            common_words = target_words.intersection(file_words)
            score = len(common_words) / max(len(target_words), 1)
            
            if score > best_score and score > 0.3:  # 至少30%的词匹配
                best_score = score
                best_match = file_info
        
        # 如果还是没有匹配，返回第一个可用的文件
        if not best_match and speaker_files:
            best_match = next(iter(speaker_files.values()))
            self.logger.warning(f"未找到匹配文本，使用随机文件: {best_match['text'][:50]}...")
        
        return best_match
    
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
        if self.config.engine == "piper" and self.piper_voice:
            try:
                # Piper模型的说话人信息
                if hasattr(self.piper_voice, 'speakers') and self.piper_voice.speakers:
                    return list(self.piper_voice.speakers.keys())
                elif hasattr(self.piper_voice, 'config') and hasattr(self.piper_voice.config, 'num_speakers'):
                    # 如果是多说话人模型，返回说话人ID列表
                    num_speakers = self.piper_voice.config.num_speakers
                    return [str(i) for i in range(num_speakers)]
            except Exception as e:
                self.logger.warning(f"获取Piper说话人列表失败: {e}")
        elif self.config.engine == "vctk":
            return list(self.vctk_speakers.keys()) if self.vctk_speakers else []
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