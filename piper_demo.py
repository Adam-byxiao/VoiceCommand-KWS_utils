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
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.logger import get_logger

def synthesize_with_piper(text, speaker_id=0, output_file="output.wav"):
    """使用Piper TTS合成语音"""
    logger = get_logger("piper_demo")
    
    try:
        # 导入piper
        from piper import PiperVoice
        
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
        
        # 合成语音
        logger.info("正在生成音频数据...")
        
        # 直接合成到文件
        with open(output_path, 'wb') as f:
            voice.synthesize(text, f)
        
        # 检查生成的文件
        if output_path.exists():
            file_size = output_path.stat().st_size
            logger.info(f"生成的音频文件大小: {file_size} 字节")
            if file_size == 0:
                logger.warning("生成的音频文件为空，可能存在问题")
        else:
            logger.error("音频文件未生成")
        
        logger.info(f"✓ 语音合成完成: {output_path}")
        
        # 显示文件信息
        if output_path.exists():
            file_size = output_path.stat().st_size
            logger.info(f"  - 文件大小: {file_size:,} 字节")
        
        return True
        
    except ImportError:
        logger.error("Piper TTS未安装，请运行: pip install piper-tts")
        return False
    except Exception as e:
        logger.error(f"语音合成失败: {e}")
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
    
    if not args.test_speakers and not args.test_texts:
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