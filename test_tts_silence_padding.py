#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试TTS空白填充功能
==================

验证TTS生成的音频是否在首尾正确添加了0.8秒的空白内容
"""

import os
import sys
import logging
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent))

from kws_utils.data_generator.tts_generator import TTSGenerator
from kws_utils.utils.config_manager import TTSConfig

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def analyze_audio_silence(audio_file: str, sample_rate: int, silence_threshold: float = 0.01):
    """
    分析音频文件的静音部分
    
    Args:
        audio_file: 音频文件路径
        sample_rate: 采样率
        silence_threshold: 静音阈值
        
    Returns:
        dict: 包含静音分析结果的字典
    """
    try:
        # 加载音频
        audio_data, sr = sf.read(audio_file)
        
        # 确保是单声道
        if len(audio_data.shape) > 1:
            audio_data = audio_data[:, 0]
        
        # 计算绝对值
        abs_audio = np.abs(audio_data)
        
        # 找到开头的静音部分
        start_silence_samples = 0
        for i, sample in enumerate(abs_audio):
            if sample > silence_threshold:
                start_silence_samples = i
                break
        
        # 找到结尾的静音部分
        end_silence_samples = 0
        for i in range(len(abs_audio) - 1, -1, -1):
            if abs_audio[i] > silence_threshold:
                end_silence_samples = len(abs_audio) - 1 - i
                break
        
        # 转换为时间
        start_silence_duration = start_silence_samples / sr
        end_silence_duration = end_silence_samples / sr
        total_duration = len(audio_data) / sr
        
        return {
            'total_duration': total_duration,
            'start_silence_duration': start_silence_duration,
            'end_silence_duration': end_silence_duration,
            'start_silence_samples': start_silence_samples,
            'end_silence_samples': end_silence_samples,
            'sample_rate': sr,
            'total_samples': len(audio_data)
        }
        
    except Exception as e:
        return {'error': str(e)}

def test_tts_silence_padding():
    """测试TTS空白填充功能"""
    logger = setup_logging()
    
    logger.info("=== 开始测试TTS空白填充功能 ===")
    
    # 创建测试输出目录
    test_output_dir = Path("test_tts_silence_output")
    test_output_dir.mkdir(exist_ok=True)
    
    try:
        # 配置TTS
        tts_config = TTSConfig(
            engine="piper",
            output_sample_rate=22050
        )
        
        # 设置Piper特定配置
        tts_config.piper.model_path = "model/piper-standard/en_GB-vctk-medium.onnx"
        tts_config.piper.config_path = "model/piper-standard/en_GB-vctk-medium.onnx.json"
        
        # 初始化TTS生成器
        logger.info("初始化TTS生成器...")
        tts_generator = TTSGenerator(tts_config)
        
        # 测试文本
        test_texts = [
            "hello",
            "wake up",
            "hey assistant",
            "good morning"
        ]
        
        results = []
        
        for i, text in enumerate(test_texts):
            logger.info(f"测试文本 {i+1}/{len(test_texts)}: '{text}'")
            
            # 生成音频文件
            output_file = test_output_dir / f"test_{i+1:02d}_{text.replace(' ', '_')}.wav"
            
            logger.info(f"生成音频: {output_file}")
            success = tts_generator.synthesize(text, str(output_file))
            
            if success and output_file.exists():
                logger.info(f"✅ 音频生成成功: {output_file}")
                
                # 分析音频静音
                analysis = analyze_audio_silence(str(output_file), tts_config.output_sample_rate)
                
                if 'error' not in analysis:
                    logger.info(f"📊 音频分析结果:")
                    logger.info(f"   总时长: {analysis['total_duration']:.3f}秒")
                    logger.info(f"   开头静音: {analysis['start_silence_duration']:.3f}秒")
                    logger.info(f"   结尾静音: {analysis['end_silence_duration']:.3f}秒")
                    logger.info(f"   采样率: {analysis['sample_rate']}Hz")
                    
                    # 检查是否符合预期（0.8秒空白）
                    expected_silence = 0.8
                    start_ok = abs(analysis['start_silence_duration'] - expected_silence) < 0.1
                    end_ok = abs(analysis['end_silence_duration'] - expected_silence) < 0.1
                    
                    if start_ok and end_ok:
                        logger.info("✅ 空白填充正常！")
                        status = "正常"
                    else:
                        logger.warning("⚠️ 空白填充可能有问题")
                        status = "异常"
                    
                    results.append({
                        'text': text,
                        'file': str(output_file),
                        'analysis': analysis,
                        'status': status
                    })
                else:
                    logger.error(f"❌ 音频分析失败: {analysis['error']}")
                    results.append({
                        'text': text,
                        'file': str(output_file),
                        'error': analysis['error'],
                        'status': "分析失败"
                    })
            else:
                logger.error(f"❌ 音频生成失败: {text}")
                results.append({
                    'text': text,
                    'file': str(output_file),
                    'error': "生成失败",
                    'status': "生成失败"
                })
        
        # 输出总结
        logger.info("\n=== 测试结果总结 ===")
        for result in results:
            logger.info(f"文本: '{result['text']}' - 状态: {result['status']}")
            if 'analysis' in result:
                analysis = result['analysis']
                logger.info(f"  开头静音: {analysis['start_silence_duration']:.3f}s, 结尾静音: {analysis['end_silence_duration']:.3f}s")
        
        # 统计
        normal_count = len([r for r in results if r['status'] == '正常'])
        total_count = len(results)
        logger.info(f"\n📈 成功率: {normal_count}/{total_count} ({normal_count/total_count*100:.1f}%)")
        
        return results
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return []

def cleanup_test_files():
    """清理测试文件"""
    logger = logging.getLogger(__name__)
    test_output_dir = Path("test_tts_silence_output")
    
    if test_output_dir.exists():
        logger.info("清理测试文件...")
        for file in test_output_dir.glob("*.wav"):
            file.unlink()
            logger.info(f"删除: {file}")
        
        test_output_dir.rmdir()
        logger.info("清理完成")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "cleanup":
        cleanup_test_files()
    else:
        test_tts_silence_padding()