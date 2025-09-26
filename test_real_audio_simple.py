#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的真实音频处理器测试脚本

测试新的真实音频处理工作流的基本功能
"""

import os
import sys
import logging
import tempfile
import numpy as np
import soundfile as sf
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from real_audio_processor import RealAudioProcessor

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def create_test_audio(output_path: str, duration: float = 2.0, sample_rate: int = 16000):
    """
    创建测试音频文件
    
    Args:
        output_path: 输出文件路径
        duration: 音频时长（秒）
        sample_rate: 采样率
    """
    # 生成简单的正弦波音频
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    frequency = 440  # A4音符
    audio = 0.3 * np.sin(2 * np.pi * frequency * t)
    
    # 保存音频文件
    sf.write(output_path, audio, sample_rate)
    return output_path

def test_processor_initialization():
    """
    测试处理器初始化
    """
    logger = logging.getLogger(__name__)
    logger.info("测试处理器初始化...")
    
    try:
        processor = RealAudioProcessor()
        logger.info("✓ 处理器初始化成功")
        return True
    except Exception as e:
        logger.error(f"✗ 处理器初始化失败: {e}")
        return False

def test_single_file_processing():
    """
    测试单文件处理
    """
    logger = logging.getLogger(__name__)
    logger.info("测试单文件处理...")
    
    try:
        # 创建临时目录和测试文件
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建测试音频
            test_audio_path = os.path.join(temp_dir, "test_audio.wav")
            create_test_audio(test_audio_path)
            
            # 创建输出目录
            output_dir = os.path.join(temp_dir, "output")
            
            # 初始化处理器
            processor = RealAudioProcessor()
            
            # 处理音频（只测试速度变化）
            results = processor.process_single_audio(
                input_path=test_audio_path,
                output_dir=output_dir,
                effect_types=["speed"]
            )
            
            # 验证结果
            if "speed" in results and len(results["speed"]) > 0:
                logger.info(f"✓ 单文件处理成功，生成了 {len(results['speed'])} 个速度变化文件")
                
                # 检查文件是否存在
                for file_path in results["speed"]:
                    if os.path.exists(file_path):
                        logger.info(f"  - 文件存在: {os.path.basename(file_path)}")
                    else:
                        logger.warning(f"  - 文件不存在: {os.path.basename(file_path)}")
                
                return True
            else:
                logger.error("✗ 单文件处理失败：未生成预期的文件")
                return False
                
    except Exception as e:
        logger.error(f"✗ 单文件处理测试失败: {e}")
        return False

def test_multiple_effects():
    """
    测试多种效果
    """
    logger = logging.getLogger(__name__)
    logger.info("测试多种效果处理...")
    
    try:
        # 创建临时目录和测试文件
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建测试音频
            test_audio_path = os.path.join(temp_dir, "test_audio.wav")
            create_test_audio(test_audio_path)
            
            # 创建输出目录
            output_dir = os.path.join(temp_dir, "output")
            
            # 初始化处理器
            processor = RealAudioProcessor()
            
            # 处理音频（测试多种效果）
            results = processor.process_single_audio(
                input_path=test_audio_path,
                output_dir=output_dir,
                effect_types=["speed", "pitch", "reverb"]
            )
            
            # 验证结果
            expected_effects = ["speed", "pitch", "reverb"]
            success = True
            
            for effect in expected_effects:
                if effect in results and len(results[effect]) > 0:
                    logger.info(f"✓ {effect} 效果处理成功，生成了 {len(results[effect])} 个文件")
                else:
                    logger.error(f"✗ {effect} 效果处理失败")
                    success = False
            
            return success
                
    except Exception as e:
        logger.error(f"✗ 多种效果测试失败: {e}")
        return False

def test_custom_parameters():
    """
    测试自定义参数
    """
    logger = logging.getLogger(__name__)
    logger.info("测试自定义参数...")
    
    try:
        # 创建临时目录和测试文件
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建测试音频
            test_audio_path = os.path.join(temp_dir, "test_audio.wav")
            create_test_audio(test_audio_path)
            
            # 创建输出目录
            output_dir = os.path.join(temp_dir, "output")
            
            # 初始化处理器
            processor = RealAudioProcessor()
            
            # 自定义参数
            custom_params = {
                "speed_factors": [0.9, 1.1],  # 只生成两个速度变化文件
                "pitch_shifts": [-1.0, 1.0]   # 只生成两个音调变化文件
            }
            
            # 处理音频
            results = processor.process_single_audio(
                input_path=test_audio_path,
                output_dir=output_dir,
                effect_types=["speed", "pitch"],
                custom_params=custom_params
            )
            
            # 验证结果
            if ("speed" in results and len(results["speed"]) == 2 and
                "pitch" in results and len(results["pitch"]) == 2):
                logger.info("✓ 自定义参数测试成功")
                return True
            else:
                logger.error("✗ 自定义参数测试失败：生成的文件数量不符合预期")
                return False
                
    except Exception as e:
        logger.error(f"✗ 自定义参数测试失败: {e}")
        return False

def test_batch_processing():
    """
    测试批量处理
    """
    logger = logging.getLogger(__name__)
    logger.info("测试批量处理...")
    
    try:
        # 创建临时目录和测试文件
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建输入目录
            input_dir = os.path.join(temp_dir, "input")
            os.makedirs(input_dir)
            
            # 创建多个测试音频文件
            test_files = []
            for i in range(3):
                test_file = os.path.join(input_dir, f"test_audio_{i+1}.wav")
                create_test_audio(test_file, duration=1.0)  # 短一些的音频
                test_files.append(test_file)
            
            # 创建输出目录
            output_dir = os.path.join(temp_dir, "output")
            
            # 初始化处理器
            processor = RealAudioProcessor()
            
            # 批量处理（只测试速度变化以节省时间）
            results = processor.process_batch_audio(
                input_dir=input_dir,
                output_dir=output_dir,
                effect_types=["speed"],
                file_pattern="*.wav"
            )
            
            # 验证结果
            if len(results) == 3:  # 应该处理了3个文件
                total_generated = sum(len(file_results.get("speed", [])) for file_results in results.values())
                logger.info(f"✓ 批量处理成功，处理了 {len(results)} 个文件，生成了 {total_generated} 个输出文件")
                return True
            else:
                logger.error(f"✗ 批量处理失败：预期处理3个文件，实际处理了 {len(results)} 个")
                return False
                
    except Exception as e:
        logger.error(f"✗ 批量处理测试失败: {e}")
        return False

def main():
    """
    运行所有测试
    """
    logger = setup_logging()
    logger.info("开始真实音频处理器测试")
    logger.info("=" * 50)
    
    tests = [
        ("处理器初始化", test_processor_initialization),
        ("单文件处理", test_single_file_processing),
        ("多种效果处理", test_multiple_effects),
        ("自定义参数", test_custom_parameters),
        ("批量处理", test_batch_processing)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n运行测试: {test_name}")
        logger.info("-" * 30)
        
        if test_func():
            passed += 1
        
        logger.info("-" * 30)
    
    logger.info("\n" + "=" * 50)
    logger.info(f"测试完成: {passed}/{total} 个测试通过")
    
    if passed == total:
        logger.info("🎉 所有测试都通过了！真实音频处理器工作正常。")
        return 0
    else:
        logger.warning(f"⚠️  有 {total - passed} 个测试失败。")
        return 1

if __name__ == "__main__":
    sys.exit(main())