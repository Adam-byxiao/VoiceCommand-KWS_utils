#!/usr/bin/env python3
"""
简单的Piper测试，不使用说话人ID
"""

import os
import logging
from pathlib import Path

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from piper import PiperVoice
    
    # 模型路径
    model_path = "model/vits-vctk/vits-vctk.onnx"
    
    logger.info(f"加载模型: {model_path}")
    
    # 检查模型文件
    if not os.path.exists(model_path):
        logger.error(f"模型文件不存在: {model_path}")
        exit(1)
    
    # 加载模型
    voice = PiperVoice.load(model_path)
    logger.info("模型加载成功")
    
    # 测试文本
    text = "Hello, this is a test."
    
    # 创建输出目录
    output_dir = Path("output/piper_simple_test")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        logger.info("开始合成语音（不指定说话人）")
        
        # 合成语音（不指定说话人）
        audio_chunks = list(voice.synthesize(text))
        logger.info(f"生成了 {len(audio_chunks)} 个音频块")
        
        # 合并音频数据
        audio_data = b''.join(chunk.audio for chunk in audio_chunks)
        logger.info(f"音频数据大小: {len(audio_data)} bytes")
        
        # 保存文件
        output_file = output_dir / "test_default.wav"
        with open(output_file, 'wb') as f:
            f.write(audio_data)
        
        logger.info(f"✓ 保存成功: {output_file}")
        
    except Exception as e:
        logger.error(f"✗ 合成失败: {e}")
        import traceback
        traceback.print_exc()
    
    logger.info("测试完成")
    
except ImportError as e:
    logger.error(f"导入失败: {e}")
except Exception as e:
    logger.error(f"测试失败: {e}")
    import traceback
    traceback.print_exc()