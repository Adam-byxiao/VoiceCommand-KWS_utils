#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Piper TTS集成示例

本示例展示如何使用KWS工具集成Piper TTS进行关键词唤醒数据生成和测试。
包括:
1. 配置管理
2. 数据生成
3. 测试执行
4. 结果分析
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils import ConfigManager
from kws_utils.utils.logger import setup_logger
from kws_utils.data_generator import DataGenerator
from kws_utils.data_generator.tts_generator import TTSConfig
from kws_utils.data_generator.data_generator import DataGenerationConfig
from kws_utils.test_controller import TestController
from kws_utils.test_controller.test_controller import TestConfig


def setup_example_environment():
    """设置示例环境"""
    # 创建必要的目录
    directories = [
        "output/piper_integration",
        "output/piper_integration/data",
        "output/piper_integration/tests",
        "output/piper_integration/reports",
        "logs"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("✓ 示例环境设置完成")


def create_custom_config() -> Dict[str, Any]:
    """创建自定义Piper TTS配置"""
    config = {
        "tts": {
            "engine": "piper",
            "piper": {
                "model_path": "models/piper/en_US-libritts_r-medium.onnx",
                "config_path": "models/piper/en_US-libritts_r-medium.onnx.json",
                "speaker_id": 0,
                "multi_speaker": True,
                "speaker_list": [0, 50, 100, 150, 200]
            },
            "language": "en",
            "speed": 1.0,
            "volume": 0.8,
            "output_sample_rate": 16000
        },
        "audio": {
            "sample_rate": 16000,
            "channels": 1,
            "bit_depth": 16,
            "format": "wav",
            "normalize": True,
            "target_db": -20.0
        },
        "dataset": {
            "positive_samples": 50,
            "negative_samples": 200,
            "validation_split": 0.2,
            "test_split": 0.1,
            "augmentation_factor": 2
        },
        "paths": {
            "output_dir": "output/piper_integration",
            "data_dir": "output/piper_integration/data",
            "logs_dir": "logs"
        },
        "logging": {
            "level": "INFO",
            "console_handler": True,
            "file_handler": True
        }
    }
    
    return config


def demonstrate_config_management(logger):
    """演示配置管理功能"""
    logger.info("=== 配置管理演示 ===")
    
    # 1. 创建配置管理器
    config_manager = ConfigManager()
    
    # 2. 获取默认配置
    default_config = config_manager.get_default_config()
    logger.info(f"默认TTS引擎: {default_config.tts.engine}")
    
    # 3. 创建自定义配置
    custom_config_dict = create_custom_config()
    
    # 4. 保存自定义配置
    config_file = "output/piper_integration/custom_config.yaml"
    config_manager.config = config_manager._dict_to_config(custom_config_dict)
    success = config_manager.save_config(config_file, 'yaml')
    
    if success:
        logger.info(f"✓ 自定义配置已保存: {config_file}")
    else:
        logger.error("✗ 配置保存失败")
    
    # 5. 重新加载配置
    new_manager = ConfigManager(config_file)
    loaded_config = new_manager.get_config()
    logger.info(f"✓ 配置重新加载完成，TTS引擎: {loaded_config.tts.engine}")
    
    return loaded_config


def demonstrate_data_generation(config, logger):
    """演示数据生成功能"""
    logger.info("=== 数据生成演示 ===")
    
    # 1. 准备测试文本
    wake_words = [
        "hello computer",
        "wake up assistant",
        "start listening",
        "hey device",
        "activate system"
    ]
    
    negative_words = [
        "this is background speech",
        "random conversation",
        "music playing",
        "television audio",
        "phone conversation",
        "street noise",
        "office chatter",
        "kitchen sounds"
    ]
    
    logger.info(f"准备生成 {len(wake_words)} 个唤醒词和 {len(negative_words)} 个负样本")
    
    # 2. 创建TTS配置
    tts_config = TTSConfig(
        engine="piper",
        model_path=config.tts.piper.model_path,
        config_path=config.tts.piper.config_path,
        speaker_id=config.tts.piper.speaker_id,
        language=config.tts.language,
        sample_rate=config.audio.sample_rate
    )
    
    # 3. 创建数据生成配置（使用优化参数）
    gen_config = DataGenerationConfig(
        output_dir=os.path.join(config.paths.output_dir, "generated_data"),
        base_samples_per_word=1,  # 优化：每个唤醒词只生成1个基础样本
        max_negative_samples=len(negative_words),
        sample_rate=config.audio.sample_rate,
        tts_config=tts_config,
        enable_augmentation_optimization=True  # 启用增强优化
    )
    
    # 4. 创建数据生成器
    data_generator = DataGenerator(gen_config)
    
    results = {}
    
    try:
        # 5. 生成正样本
        logger.info("开始生成正样本...")
        positive_dir = os.path.join(gen_config.output_dir, "positive")
        positive_results = data_generator.generate_positive_samples(wake_words, positive_dir)
        results['positive'] = positive_results
        logger.info(f"✓ 正样本生成完成: {len(positive_results)} 个文件")
        
        # 6. 生成负样本
        logger.info("开始生成负样本...")
        negative_dir = os.path.join(gen_config.output_dir, "negative")
        negative_results = data_generator.generate_negative_samples(negative_words, negative_dir)
        results['negative'] = negative_results
        logger.info(f"✓ 负样本生成完成: {len(negative_results)} 个文件")
        
        # 7. 多说话人生成（如果启用）
        if config.tts.piper.multi_speaker:
            logger.info("开始多说话人数据生成...")
            
            for speaker_id in config.tts.piper.speaker_list[:3]:  # 限制为前3个说话人
                logger.info(f"  生成说话人 {speaker_id} 的数据...")
                
                # 更新说话人ID
                speaker_tts_config = TTSConfig(
                    engine="piper",
                    model_path=config.tts.piper.model_path,
                    config_path=config.tts.piper.config_path,
                    speaker_id=speaker_id,
                    language=config.tts.language,
                    sample_rate=config.audio.sample_rate
                )
                
                speaker_gen_config = DataGenerationConfig(
                    output_dir=os.path.join(gen_config.output_dir, f"speaker_{speaker_id:03d}"),
                    variations_per_wake_word=2,
                    max_negative_samples=5,
                    sample_rate=config.audio.sample_rate,
                    tts_config=speaker_tts_config
                )
                
                speaker_generator = DataGenerator(speaker_gen_config)
                
                # 生成少量样本
                speaker_positive = speaker_generator.generate_positive_samples(
                    wake_words[:2], 
                    os.path.join(speaker_gen_config.output_dir, "positive")
                )
                
                results[f'speaker_{speaker_id}_positive'] = speaker_positive
                logger.info(f"    ✓ 说话人 {speaker_id} 正样本: {len(speaker_positive)} 个")
        
        # 8. 保存生成结果
        results_file = os.path.join(config.paths.output_dir, "generation_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✓ 生成结果已保存: {results_file}")
        
    except Exception as e:
        logger.error(f"✗ 数据生成失败: {e}")
        raise
    
    return results


def demonstrate_testing(config, generation_results, logger):
    """演示测试功能"""
    logger.info("=== 测试功能演示 ===")
    
    # 1. 收集生成的音频文件
    test_files = []
    
    for category, files in generation_results.items():
        if isinstance(files, list):
            for file_info in files:
                if 'output_path' in file_info and os.path.exists(file_info['output_path']):
                    test_files.append({
                        'file_path': file_info['output_path'],
                        'category': category,
                        'text': file_info.get('text', ''),
                        'expected_label': 1 if 'positive' in category else 0
                    })
    
    logger.info(f"找到 {len(test_files)} 个测试文件")
    
    if not test_files:
        logger.warning("没有找到测试文件，跳过测试演示")
        return {}
    
    # 2. 创建模拟测试配置（实际使用时需要真实的KWS模型）
    test_config = TestConfig(
        model_path="models/kws_model.onnx",  # 模拟路径
        model_type="onnx",
        threshold=0.5,
        sample_rate=config.audio.sample_rate,
        timeout=10.0
    )
    
    # 3. 模拟测试结果（实际使用时会调用真实的测试控制器）
    logger.info("开始模拟测试...")
    
    test_results = []
    
    for i, test_file in enumerate(test_files[:10]):  # 限制测试文件数量
        # 模拟测试过程
        import random
        processing_time = random.uniform(0.1, 0.5)
        
        # 模拟预测结果（实际情况下会基于真实模型）
        if test_file['expected_label'] == 1:
            # 正样本：高概率检测为正
            prediction = 1 if random.random() > 0.2 else 0
            confidence = random.uniform(0.6, 0.9) if prediction == 1 else random.uniform(0.1, 0.4)
        else:
            # 负样本：高概率检测为负
            prediction = 0 if random.random() > 0.1 else 1
            confidence = random.uniform(0.1, 0.4) if prediction == 0 else random.uniform(0.5, 0.7)
        
        result = {
            'file': test_file['file_path'],
            'category': test_file['category'],
            'text': test_file['text'],
            'expected_label': test_file['expected_label'],
            'prediction': prediction,
            'confidence': confidence,
            'processing_time': processing_time,
            'correct': prediction == test_file['expected_label']
        }
        
        test_results.append(result)
        
        logger.info(f"  测试 {i+1}/{min(10, len(test_files))}: {os.path.basename(test_file['file_path'])} - "
                   f"预测={prediction}, 置信度={confidence:.3f}, 正确={result['correct']}")
        
        time.sleep(0.1)  # 模拟处理时间
    
    # 4. 计算测试统计
    total_tests = len(test_results)
    correct_predictions = sum(1 for r in test_results if r['correct'])
    accuracy = correct_predictions / total_tests if total_tests > 0 else 0
    
    avg_processing_time = sum(r['processing_time'] for r in test_results) / total_tests
    avg_confidence = sum(r['confidence'] for r in test_results) / total_tests
    
    test_summary = {
        'total_tests': total_tests,
        'correct_predictions': correct_predictions,
        'accuracy': accuracy,
        'avg_processing_time': avg_processing_time,
        'avg_confidence': avg_confidence,
        'results': test_results
    }
    
    logger.info(f"✓ 测试完成:")
    logger.info(f"  总测试数: {total_tests}")
    logger.info(f"  正确预测: {correct_predictions}")
    logger.info(f"  准确率: {accuracy:.2%}")
    logger.info(f"  平均处理时间: {avg_processing_time:.3f}s")
    logger.info(f"  平均置信度: {avg_confidence:.3f}")
    
    # 5. 保存测试结果
    test_results_file = os.path.join(config.paths.output_dir, "test_results.json")
    with open(test_results_file, 'w', encoding='utf-8') as f:
        json.dump(test_summary, f, ensure_ascii=False, indent=2)
    
    logger.info(f"✓ 测试结果已保存: {test_results_file}")
    
    return test_summary


def demonstrate_cli_usage(logger):
    """演示CLI工具使用"""
    logger.info("=== CLI工具使用演示 ===")
    
    # 展示CLI命令示例
    cli_examples = [
        {
            "description": "使用Piper TTS生成数据",
            "command": "kws-datagen --wake-words \"hello computer,wake up\" --engine piper --speaker 100 --output-dir output/cli_demo"
        },
        {
            "description": "多说话人数据生成",
            "command": "kws-datagen --wake-words-file wake_words.txt --engine piper --multi-speaker --speakers \"0,50,100\" --variations 5"
        },
        {
            "description": "运行KWS测试",
            "command": "kws-test --test-dir output/cli_demo --model-path models/kws_model.onnx --report --format html"
        },
        {
            "description": "批量模型测试",
            "command": "kws-test --test-dir tests/audio --model-dir models/ --batch --parallel --workers 4"
        },
        {
            "description": "实时测试模式",
            "command": "kws-test --live --model-path models/kws_model.onnx --threshold 0.6"
        },
        {
            "description": "性能基准测试",
            "command": "kws-test --benchmark --test-dir tests/benchmark --iterations 100 --model-path models/kws_model.onnx"
        }
    ]
    
    logger.info("CLI命令示例:")
    for i, example in enumerate(cli_examples, 1):
        logger.info(f"\n{i}. {example['description']}:")
        logger.info(f"   {example['command']}")
    
    # 展示配置文件使用
    logger.info("\n配置文件使用示例:")
    logger.info("1. 创建示例配置:")
    logger.info("   kws config --create-examples --output-dir configs/")
    logger.info("\n2. 验证配置:")
    logger.info("   kws config --validate configs/my_config.yaml")
    logger.info("\n3. 显示当前配置:")
    logger.info("   kws config --show")


def generate_integration_report(config, generation_results, test_results, logger):
    """生成集成报告"""
    logger.info("=== 生成集成报告 ===")
    
    # 统计生成的文件
    total_generated = 0
    generation_summary = {}
    
    for category, files in generation_results.items():
        if isinstance(files, list):
            count = len(files)
            total_generated += count
            generation_summary[category] = count
    
    # 创建报告
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "configuration": {
            "tts_engine": config.tts.engine,
            "sample_rate": config.audio.sample_rate,
            "output_format": config.audio.format
        },
        "data_generation": {
            "total_files": total_generated,
            "categories": generation_summary
        },
        "testing": test_results,
        "files": {
            "config_file": "output/piper_integration/custom_config.yaml",
            "generation_results": "output/piper_integration/generation_results.json",
            "test_results": "output/piper_integration/test_results.json",
            "integration_report": "output/piper_integration/integration_report.json"
        },
        "cli_examples": [
            "kws-datagen --wake-words 'hello computer' --engine piper --speaker 100",
            "kws-test --test-dir output/piper_integration/generated_data --model-path models/kws_model.onnx"
        ]
    }
    
    # 保存报告
    report_file = os.path.join(config.paths.output_dir, "integration_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    logger.info(f"✓ 集成报告已生成: {report_file}")
    
    # 生成文本摘要
    summary_file = os.path.join(config.paths.output_dir, "integration_summary.txt")
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("Piper TTS集成示例 - 执行摘要\n")
        f.write("=" * 40 + "\n\n")
        f.write(f"执行时间: {report['timestamp']}\n")
        f.write(f"TTS引擎: {config.tts.engine}\n")
        f.write(f"采样率: {config.audio.sample_rate} Hz\n\n")
        
        f.write("数据生成结果:\n")
        f.write(f"  总文件数: {total_generated}\n")
        for category, count in generation_summary.items():
            f.write(f"  {category}: {count} 个文件\n")
        
        if test_results:
            f.write(f"\n测试结果:\n")
            f.write(f"  总测试数: {test_results.get('total_tests', 0)}\n")
            f.write(f"  准确率: {test_results.get('accuracy', 0):.2%}\n")
            f.write(f"  平均处理时间: {test_results.get('avg_processing_time', 0):.3f}s\n")
        
        f.write("\n生成的文件:\n")
        for desc, path in report['files'].items():
            f.write(f"  {desc}: {path}\n")
    
    logger.info(f"✓ 执行摘要已生成: {summary_file}")
    
    return report


def main():
    """主函数"""
    print("Piper TTS集成示例")
    print("=" * 50)
    
    # 设置日志
    logger = setup_logger("piper_integration", level="INFO")
    
    try:
        # 1. 设置环境
        setup_example_environment()
        
        # 2. 配置管理演示
        config = demonstrate_config_management(logger)
        
        # 3. 数据生成演示
        generation_results = demonstrate_data_generation(config, logger)
        
        # 4. 测试功能演示
        test_results = demonstrate_testing(config, generation_results, logger)
        
        # 5. CLI使用演示
        demonstrate_cli_usage(logger)
        
        # 6. 生成集成报告
        report = generate_integration_report(config, generation_results, test_results, logger)
        
        print("\n" + "=" * 50)
        print("✓ Piper TTS集成示例执行完成！")
        print(f"\n查看结果:")
        print(f"  配置文件: {config.paths.output_dir}/custom_config.yaml")
        print(f"  生成数据: {config.paths.output_dir}/generated_data/")
        print(f"  测试结果: {config.paths.output_dir}/test_results.json")
        print(f"  集成报告: {config.paths.output_dir}/integration_report.json")
        print(f"  执行摘要: {config.paths.output_dir}/integration_summary.txt")
        
        print(f"\n下一步:")
        print(f"  1. 安装真实的KWS模型进行测试")
        print(f"  2. 使用CLI工具: kws-datagen, kws-test")
        print(f"  3. 根据需要调整配置文件")
        print(f"  4. 集成到您的应用程序中")
        
    except Exception as e:
        logger.error(f"示例执行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())