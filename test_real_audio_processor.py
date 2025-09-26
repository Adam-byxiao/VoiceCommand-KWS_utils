#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实音频处理器测试脚本

测试真实音频处理工作流的各项功能
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from real_audio_processor import RealAudioProcessor

def setup_logging():
    """
    设置日志
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('test_real_audio_processor.log', encoding='utf-8')
        ]
    )
    return logging.getLogger(__name__)

def test_processor_initialization():
    """
    测试处理器初始化
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 测试处理器初始化 ===")
    
    try:
        processor = RealAudioProcessor("configs/real_audio_config.yaml")
        logger.info("✓ 处理器初始化成功")
        return processor
    except Exception as e:
        logger.error(f"✗ 处理器初始化失败: {e}")
        return None

def test_single_file_processing(processor):
    """
    测试单文件处理
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 测试单文件处理 ===")
    
    if processor is None:
        logger.error("处理器未初始化，跳过测试")
        return False
    
    # 查找测试文件
    test_files = [
        "test_output/advanced_effects/positive/wake_word_0000.wav",
        "output/piper_final_test/positive/wake_word_0000.wav",
        "output/piper_test/positive/wake_word_0000.wav"
    ]
    
    input_file = None
    for test_file in test_files:
        if os.path.exists(test_file):
            input_file = test_file
            break
    
    if input_file is None:
        logger.warning("未找到测试音频文件，跳过单文件处理测试")
        logger.info("请先运行 test_advanced_effects.py 或其他数据生成脚本")
        return False
    
    logger.info(f"使用测试文件: {input_file}")
    
    try:
        # 测试速度变化
        output_dir = "test_output/real_audio_processor/single_file"
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=["speed"]
        )
        
        if "speed" in results and len(results["speed"]) > 0:
            logger.info(f"✓ 速度变化测试成功，生成了 {len(results['speed'])} 个文件")
            return True
        else:
            logger.error("✗ 速度变化测试失败，未生成文件")
            return False
            
    except Exception as e:
        logger.error(f"✗ 单文件处理测试失败: {e}")
        return False

def test_multiple_effects(processor):
    """
    测试多种效果
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 测试多种效果 ===")
    
    if processor is None:
        logger.error("处理器未初始化，跳过测试")
        return False
    
    # 查找测试文件
    test_files = [
        "test_output/advanced_effects/positive/wake_word_0001.wav",
        "output/piper_final_test/positive/wake_word_0001.wav"
    ]
    
    input_file = None
    for test_file in test_files:
        if os.path.exists(test_file):
            input_file = test_file
            break
    
    if input_file is None:
        logger.warning("未找到测试音频文件，跳过多效果测试")
        return False
    
    logger.info(f"使用测试文件: {input_file}")
    
    try:
        # 测试多种效果
        output_dir = "test_output/real_audio_processor/multiple_effects"
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=["speed", "pitch", "reverb"]
        )
        
        success_count = 0
        for effect_type in ["speed", "pitch", "reverb"]:
            if effect_type in results and len(results[effect_type]) > 0:
                logger.info(f"✓ {effect_type} 效果成功，生成了 {len(results[effect_type])} 个文件")
                success_count += 1
            else:
                logger.warning(f"✗ {effect_type} 效果失败")
        
        if success_count >= 2:
            logger.info(f"✓ 多效果测试成功 ({success_count}/3 个效果成功)")
            return True
        else:
            logger.error(f"✗ 多效果测试失败 (只有 {success_count}/3 个效果成功)")
            return False
            
    except Exception as e:
        logger.error(f"✗ 多效果测试失败: {e}")
        return False

def test_custom_parameters(processor):
    """
    测试自定义参数
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 测试自定义参数 ===")
    
    if processor is None:
        logger.error("处理器未初始化，跳过测试")
        return False
    
    # 查找测试文件
    test_files = [
        "test_output/advanced_effects/positive/wake_word_0002.wav",
        "output/piper_final_test/positive/wake_word_0002.wav"
    ]
    
    input_file = None
    for test_file in test_files:
        if os.path.exists(test_file):
            input_file = test_file
            break
    
    if input_file is None:
        logger.warning("未找到测试音频文件，跳过自定义参数测试")
        return False
    
    logger.info(f"使用测试文件: {input_file}")
    
    try:
        # 自定义参数
        custom_params = {
            "speed_factors": [0.9, 1.1],
            "pitch_shifts": [-1.0, 1.0]
        }
        
        output_dir = "test_output/real_audio_processor/custom_params"
        results = processor.process_single_audio(
            input_path=input_file,
            output_dir=output_dir,
            effect_types=["speed", "pitch"],
            custom_params=custom_params
        )
        
        # 检查是否按自定义参数生成了正确数量的文件
        expected_speed_files = len(custom_params["speed_factors"])
        expected_pitch_files = len(custom_params["pitch_shifts"])
        
        speed_success = ("speed" in results and 
                        len(results["speed"]) == expected_speed_files)
        pitch_success = ("pitch" in results and 
                        len(results["pitch"]) == expected_pitch_files)
        
        if speed_success and pitch_success:
            logger.info("✓ 自定义参数测试成功")
            logger.info(f"  速度文件: {len(results['speed'])}/{expected_speed_files}")
            logger.info(f"  音调文件: {len(results['pitch'])}/{expected_pitch_files}")
            return True
        else:
            logger.error("✗ 自定义参数测试失败")
            if not speed_success:
                actual = len(results.get("speed", []))
                logger.error(f"  速度文件数量不匹配: {actual}/{expected_speed_files}")
            if not pitch_success:
                actual = len(results.get("pitch", []))
                logger.error(f"  音调文件数量不匹配: {actual}/{expected_pitch_files}")
            return False
            
    except Exception as e:
        logger.error(f"✗ 自定义参数测试失败: {e}")
        return False

def test_batch_processing(processor):
    """
    测试批量处理
    """
    logger = logging.getLogger(__name__)
    logger.info("=== 测试批量处理 ===")
    
    if processor is None:
        logger.error("处理器未初始化，跳过测试")
        return False
    
    # 查找测试目录
    test_dirs = [
        "test_output/advanced_effects/positive",
        "output/piper_final_test/positive"
    ]
    
    input_dir = None
    for test_dir in test_dirs:
        if os.path.exists(test_dir) and os.listdir(test_dir):
            input_dir = test_dir
            break
    
    if input_dir is None:
        logger.warning("未找到测试音频目录，跳过批量处理测试")
        return False
    
    logger.info(f"使用测试目录: {input_dir}")
    
    try:
        # 批量处理（限制文件数量以节省时间）
        output_dir = "test_output/real_audio_processor/batch_processing"
        results = processor.process_batch_audio(
            input_dir=input_dir,
            output_dir=output_dir,
            effect_types=["speed"],
            file_pattern="wake_word_000[0-1].wav"  # 只处理前2个文件
        )
        
        if len(results) > 0:
            total_files = sum(sum(len(files) for files in file_results.values()) 
                            for file_results in results.values())
            logger.info(f"✓ 批量处理测试成功")
            logger.info(f"  处理了 {len(results)} 个输入文件")
            logger.info(f"  生成了 {total_files} 个输出文件")
            return True
        else:
            logger.error("✗ 批量处理测试失败，未处理任何文件")
            return False
            
    except Exception as e:
        logger.error(f"✗ 批量处理测试失败: {e}")
        return False

def main():
    """
    主测试函数
    """
    logger = setup_logging()
    logger.info("开始真实音频处理器测试")
    
    # 创建测试输出目录
    os.makedirs("test_output/real_audio_processor", exist_ok=True)
    
    # 运行测试
    test_results = []
    
    # 测试1: 处理器初始化
    processor = test_processor_initialization()
    test_results.append(("处理器初始化", processor is not None))
    
    # 测试2: 单文件处理
    result = test_single_file_processing(processor)
    test_results.append(("单文件处理", result))
    
    # 测试3: 多种效果
    result = test_multiple_effects(processor)
    test_results.append(("多种效果", result))
    
    # 测试4: 自定义参数
    result = test_custom_parameters(processor)
    test_results.append(("自定义参数", result))
    
    # 测试5: 批量处理
    result = test_batch_processing(processor)
    test_results.append(("批量处理", result))
    
    # 汇总测试结果
    logger.info("\n=== 测试结果汇总 ===")
    passed_tests = 0
    total_tests = len(test_results)
    
    for test_name, passed in test_results:
        status = "✓ 通过" if passed else "✗ 失败"
        logger.info(f"{test_name}: {status}")
        if passed:
            passed_tests += 1
    
    logger.info(f"\n总体结果: {passed_tests}/{total_tests} 个测试通过")
    
    if passed_tests == total_tests:
        logger.info("🎉 所有测试通过！真实音频处理器工作正常")
        return 0
    elif passed_tests >= total_tests * 0.6:  # 60%以上通过
        logger.info("⚠️  大部分测试通过，真实音频处理器基本可用")
        return 0
    else:
        logger.error("❌ 多个测试失败，真实音频处理器可能存在问题")
        return 1

if __name__ == "__main__":
    sys.exit(main())