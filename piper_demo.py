#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Piper VCTK模型演示脚本
展示如何使用新下载的en_GB-vctk-medium模型进行语音合成
"""

import os
import sys
import argparse
import logging
import json
from pathlib import Path
import numpy as np
import soundfile as sf

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.logger import get_logger


def synthesize_with_piper(text, speaker_id=0, output_file="output/piper_demo.wav"):
    """使用Piper TTS合成语音"""
    logger = get_logger("piper_demo")
    
    try:
        # 导入piper
        from piper import PiperVoice
        from piper.config import SynthesisConfig
        
        # 模型文件路径
        model_path = project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx"
        config_path = project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx.json"
        
        # 检查文件是否存在
        if not model_path.exists():
            logger.error(f"模型文件不存在: {model_path}")
            return False
        
        if not config_path.exists():
            logger.error(f"配置文件不存在: {config_path}")
            return False
        
        logger.info(f"加载Piper模型: {model_path.name}")
        logger.info(f"说话人ID: {speaker_id}")
        logger.info(f"文本: {text}")
        
        # 加载模型
        voice = PiperVoice.load(str(model_path), str(config_path))
        
        # 合成语音
        logger.info("开始语音合成...")
        
        # 创建输出目录
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 使用SynthesisConfig指定说话人ID
        syn_config = SynthesisConfig(speaker_id=int(speaker_id))
        audio_chunks = voice.synthesize(text, syn_config=syn_config)
        
        # 将音频块拼接为字节并写出WAV
        audio_data = b""
        for chunk in audio_chunks:
            audio_data += chunk.audio_int16_bytes
        if not audio_data:
            logger.error("未生成音频数据")
            return False
        
        # 读取采样率（默认22050）
        sample_rate = 22050
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            sample_rate = int(cfg.get('audio', {}).get('sample_rate', sample_rate))
        except Exception:
            pass
        
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        sf.write(str(output_path), audio_array, sample_rate)
        
        # 验证输出文件
        if output_path.exists():
            file_size = output_path.stat().st_size
            logger.info(f"✓ 语音合成完成: {output_path} ({file_size:,} 字节)")
            if file_size == 0:
                logger.warning("生成的音频文件为空，可能存在问题")
        else:
            logger.error("音频文件未生成")
            return False
            
        return True
        
    except ImportError:
        logger.error("Piper TTS未安装，请运行: pip install piper-tts")
        return False
    except Exception as e:
        logger.error(f"语音合成失败: {e}")
        return False


def generate_all_speakers(text: str = "Hello, this is Piper TTS.", output_dir: str = "data/generated/vctk_all_speakers") -> bool:
    """生成模型支持的全部说话人音频"""
    logger = get_logger("all_speakers")
    try:
        from piper import PiperVoice
        from piper.config import SynthesisConfig
        
        model_path = project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx"
        config_path = project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx.json"
        if not model_path.exists() or not config_path.exists():
            logger.error("Piper模型或配置文件不存在")
            return False
        
        # 读取有效说话人ID集合
        with open(config_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        spk_map = cfg.get('speaker_id_map', {})
        num_speakers = cfg.get('num_speakers')
        if isinstance(spk_map, dict) and spk_map:
            valid_ids = sorted({int(v) for v in spk_map.values() if isinstance(v, int)})
        elif isinstance(num_speakers, int) and num_speakers > 0:
            valid_ids = list(range(0, num_speakers))
        else:
            logger.error("无法解析模型支持的说话人ID范围")
            return False
        
        logger.info(f"将生成 {len(valid_ids)} 个说话人的音频（示例文本）")
        
        # 加载模型
        voice = PiperVoice.load(str(model_path), str(config_path))
        
        # 输出目录
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        
        # 采样率（默认22050）
        sample_rate = 22050
        sample_rate = int(cfg.get('audio', {}).get('sample_rate', sample_rate))
        
        success = 0
        for sid in valid_ids:
            syn_config = SynthesisConfig(speaker_id=sid)
            audio_chunks = voice.synthesize(text, syn_config=syn_config)
            audio_data = b""
            for chunk in audio_chunks:
                audio_data += chunk.audio_int16_bytes
            if not audio_data:
                logger.warning(f"说话人 {sid} 未生成音频数据")
                continue
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            out_file = out_dir / f"speaker_{sid:03d}.wav"
            sf.write(str(out_file), audio_array, sample_rate)
            if out_file.exists() and out_file.stat().st_size > 0:
                success += 1
                logger.info(f"生成: {out_file.name} ({out_file.stat().st_size:,} 字节)")
            else:
                logger.warning(f"说话人 {sid} 文件为空或未生成")
        
        logger.info(f"完成：成功生成 {success}/{len(valid_ids)} 个说话人音频")
        return success == len(valid_ids)
    except Exception as e:
        import traceback
        logger.error(f"生成全部说话人失败: {e}\n{traceback.format_exc()}")
        return False


def test_multiple_speakers():
    """测试多个说话人"""
    logger = get_logger("multi_speaker_test")
    
    test_text = "Hello, this is a test of the Piper VCTK model with multiple speakers."
    test_speakers = [0, 25, 50, 75, 100]  # 测试不同的说话人
    
    logger.info("测试多个说话人...")
    
    success_count = 0
    
    for speaker_id in test_speakers:
        output_file = f"output/piper_demo_speaker_{speaker_id}.wav"
        logger.info(f"\n测试说话人 {speaker_id}...")
        
        if synthesize_with_piper(test_text, speaker_id, output_file):
            success_count += 1
        else:
            logger.error(f"说话人 {speaker_id} 测试失败")
    
    logger.info(f"\n多说话人测试完成: {success_count}/{len(test_speakers)} 成功")
    return success_count == len(test_speakers)


def demo_different_texts():
    """演示不同类型的文本"""
    logger = get_logger("text_demo")
    
    demo_texts = [
        "Hello, world! This is a simple greeting.",
        "The quick brown fox jumps over the lazy dog.",
        "Welcome to the voice command keyword spotting system.",
        "Please say the wake word to activate the assistant.",
        "Testing one, two, three. Can you hear me clearly?"
    ]
    
    logger.info("演示不同文本类型...")
    
    success_count = 0
    
    for i, text in enumerate(demo_texts):
        output_file = f"output/piper_demo_text_{i+1}.wav"
        logger.info(f"\n文本 {i+1}: {text[:50]}...")
        
        if synthesize_with_piper(text, speaker_id=0, output_file=output_file):
            success_count += 1
        else:
            logger.error(f"文本 {i+1} 合成失败")
    
    logger.info(f"\n文本演示完成: {success_count}/{len(demo_texts)} 成功")
    return success_count == len(demo_texts)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Piper VCTK模型演示")
    parser.add_argument("text", nargs='?', default="Hello, this is a test of Piper TTS.",
                       help="要合成的文本")
    parser.add_argument("--speaker", "-s", type=int, default=0,
                       help="说话人ID (0-108)")
    parser.add_argument("--output", "-o", default="output/piper_demo.wav",
                       help="输出文件路径")
    parser.add_argument("--test-speakers", action="store_true",
                       help="测试多个说话人")
    parser.add_argument("--test-texts", action="store_true",
                       help="测试不同文本")
    parser.add_argument("--all-speakers", action="store_true",
                       help="生成全部说话人的示例音频")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="详细输出")
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    
    logger = get_logger("piper_demo")
    logger.info("Piper VCTK模型演示开始...")
    
    # 验证说话人ID范围
    if not 0 <= args.speaker <= 108:
        logger.error(f"说话人ID必须在0-108范围内，当前: {args.speaker}")
        return False
    
    success = True
    
    if args.test_speakers:
        logger.info("\n" + "="*50)
        logger.info("多说话人测试")
        logger.info("="*50)
        success &= test_multiple_speakers()
    
    if args.test_texts:
        logger.info("\n" + "="*50)
        logger.info("多文本测试")
        logger.info("="*50)
        success &= demo_different_texts()
    
    if args.all_speakers:
        logger.info("\n" + "="*50)
        logger.info("全部说话人示例生成")
        logger.info("="*50)
        success &= generate_all_speakers(args.text)
    
    if not args.test_speakers and not args.test_texts and not args.all_speakers:
        # 单个文本合成
        logger.info("\n" + "="*50)
        logger.info("单文本合成")
        logger.info("="*50)
        success = synthesize_with_piper(args.text, args.speaker, args.output)
    
    if success:
        logger.info("\n🎉 演示完成！")
        logger.info("\n使用提示:")
        logger.info("  - 基本使用: python piper_demo.py \"你的文本\"")
        logger.info("  - 指定说话人: python piper_demo.py \"文本\" --speaker 25")
        logger.info("  - 测试多说话人: python piper_demo.py --test-speakers")
        logger.info("  - 测试多文本: python piper_demo.py --test-texts")
        logger.info("  - 说话人范围: 0-108 (共109个说话人)")
    else:
        logger.error("\n❌ 演示失败，请检查配置和依赖。")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)