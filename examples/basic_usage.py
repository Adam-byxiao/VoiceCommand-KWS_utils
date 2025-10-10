#!/usr/bin/env python3
"""
KWS工具基本使用示例

演示如何使用KWS工具进行基本的数据生成和测试
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.test_controller import TestController, TestCase
from kws_utils.utils import ConfigManager
from kws_utils.utils.logger import get_logger


def main():
    """基本使用示例"""
    # 设置日志
    logger = get_logger("basic_example")
    logger.info("开始KWS工具基本使用示例")
    
    try:
        # 1. 加载配置
        config_file = project_root / "configs" / "quick_test_config.yaml"
        config_manager = ConfigManager(str(config_file))
        config = config_manager.get_config()
        
        logger.info(f"加载配置文件: {config_file}")
        
        # 2. 创建数据生成配置（使用优化参数）
        from kws_utils.data_generator.tts_generator import TTSConfig
        
        # 配置使用系统TTS引擎，避免需要同意服务条款的问题
        tts_config = TTSConfig(
            engine="system",  # 使用系统TTS引擎
            output_sample_rate=16000,
            language="zh"
        )
        
        data_gen_config = DataGenerationConfig(
            output_dir=str(project_root / "output" / "basic_example"),
            base_samples_per_word=1,  # 优化：每个唤醒词只生成1个基础样本
            max_negative_samples=2,      # 最多2个负样本
            sample_rate=16000,
            tts_config=tts_config,
            enable_augmentation_optimization=True  # 启用增强优化
        )
        
        logger.info("创建数据生成配置（优化模式）")
        logger.info(f"  - 输出目录: {data_gen_config.output_dir}")
        logger.info(f"  - 采样率: {data_gen_config.sample_rate}")
        logger.info(f"  - TTS引擎: {tts_config.engine}")
        logger.info(f"  - 基础样本数/词: {data_gen_config.base_samples_per_word}")
        logger.info(f"  - 增强优化: {data_gen_config.enable_augmentation_optimization}")
        
        # 3. 检查是否已有生成的音频文件
        output_dir = Path(data_gen_config.output_dir)
        positive_dir = output_dir / "positive"
        existing_audio_files = []
        
        if positive_dir.exists():
            existing_audio_files = list(positive_dir.glob("*.wav"))
            logger.info(f"发现已存在的音频文件: {len(existing_audio_files)} 个")
        
        if len(existing_audio_files) >= 2:
            # 使用已存在的音频文件
            logger.info("使用已存在的音频文件，跳过生成步骤")
            dataset_path = str(output_dir)
        else:
            # 需要生成新的音频文件
            try:
                import signal
                import time
                
                def timeout_handler(signum, frame):
                    raise TimeoutError("数据生成超时")
                
                # 设置超时（Windows上signal可能不可用，使用try-except）
                try:
                    signal.signal(signal.SIGALRM, timeout_handler)
                    signal.alarm(60)  # 60秒超时
                except:
                    pass  # Windows上可能不支持SIGALRM
                
                data_generator = DataGenerator(data_gen_config)
                logger.info("数据生成器创建成功")
                
                # 生成测试数据
                logger.info("开始生成测试数据...")
                wake_words = ["你好", "小助手"]  # 使用中文唤醒词，适合系统TTS
                negative_texts = ["再见", "测试", "样本"]
                
                dataset_path = data_generator.generate_complete_dataset(
                    wake_words=wake_words,
                    negative_texts=negative_texts
                )
                
                try:
                    signal.alarm(0)  # 取消超时
                except:
                    pass
                
                if dataset_path:
                    logger.info(f"数据生成完成:")
                    logger.info(f"  - 数据集路径: {dataset_path}")
                    logger.info(f"  - 输出目录: {data_gen_config.output_dir}")
                else:
                    logger.error("数据生成失败")
                    dataset_path = str(output_dir) if output_dir.exists() else None
                    
            except (Exception, TimeoutError) as e:
                logger.error(f"数据生成失败: {e}")
                logger.info("将使用演示模式继续运行...")
                dataset_path = str(output_dir) if output_dir.exists() else None
        
        # 4. 创建测试用例
        test_cases = []
        
        if dataset_path and os.path.exists(dataset_path):
            # 如果数据生成成功，尝试使用实际生成的音频文件
            logger.info("尝试加载实际生成的音频文件...")
            try:
                import json
                with open(dataset_path, 'r', encoding='utf-8') as f:
                    dataset_info = json.load(f)
                
                # 使用实际生成的正样本
                positive_samples = dataset_info.get('train', []) + dataset_info.get('val', [])
                positive_samples = [s for s in positive_samples if s.get('label') == 1][:3]
                
                for i, sample in enumerate(positive_samples):
                    test_case = TestCase(
                        id=f"positive_{i+1}",
                        file_path=sample['file_path'],
                        expected_result="detected",
                        wake_word=sample.get('wake_word', '你好'),
                        metadata={
                            "name": f"正样本测试 {i+1}",
                            "description": f"测试正样本音频文件: {os.path.basename(sample['file_path'])}"
                        }
                    )
                    test_cases.append(test_case)
                
                # 使用实际生成的负样本
                negative_samples = [s for s in positive_samples if s.get('label') == 0][:3]
                for i, sample in enumerate(negative_samples):
                    test_case = TestCase(
                        id=f"negative_{i+1}",
                        file_path=sample['file_path'],
                        expected_result="not_detected",
                        metadata={
                            "name": f"负样本测试 {i+1}",
                            "description": f"测试负样本音频文件: {os.path.basename(sample['file_path'])}"
                        }
                    )
                    test_cases.append(test_case)
                    
            except Exception as e:
                logger.warning(f"无法加载实际音频文件: {e}")
                dataset_path = None
        
        # 如果没有实际音频文件，使用演示用例
        if not test_cases:
            logger.info("使用演示测试用例...")
            for i in range(3):
                test_case = TestCase(
                    id=f"positive_{i+1}",
                    file_path=f"example_audio_{i+1}.wav",  # 示例文件路径
                    expected_result="detected",
                    wake_word="你好",
                    metadata={
                        "name": f"正样本测试 {i+1}",
                        "description": f"测试正样本音频文件: example_audio_{i+1}.wav"
                    }
                )
                test_cases.append(test_case)
            
            # 添加负样本测试用例
            for i in range(3):
                test_case = TestCase(
                    id=f"negative_{i+1}",
                    file_path=f"negative_audio_{i+1}.wav",  # 示例文件路径
                    expected_result="not_detected",
                    metadata={
                        "name": f"负样本测试 {i+1}",
                        "description": f"测试负样本音频文件: negative_audio_{i+1}.wav"
                    }
                )
                test_cases.append(test_case)
        
        logger.info(f"创建了 {len(test_cases)} 个测试用例")
        
        # 5. 运行测试（模拟）
        test_controller = TestController()
        
        logger.info("开始运行测试...")
        for test_case in test_cases:
            test_name = test_case.metadata.get('name', f'测试 {test_case.id}')
            logger.info(f"运行测试: {test_name}")
            
            # 这里只是演示，实际使用时需要连接真实的KWS设备
            # result = test_controller.run_test(test_case)
            
            # 模拟测试结果
            import random
            simulated_result = {
                'test_id': test_case.id,
                'detected': random.choice([True, False]),
                'confidence': random.uniform(0.1, 0.9),
                'response_time': random.uniform(0.5, 2.0),
                'audio_file': test_case.file_path
            }
            
            logger.info(f"  测试结果: 检测={simulated_result['detected']}, "
                       f"置信度={simulated_result['confidence']:.2f}, "
                       f"响应时间={simulated_result['response_time']:.2f}s")
        
        # 6. 生成报告
        output_dir = project_root / "output" / "basic_example"
        output_dir.mkdir(parents=True, exist_ok=True)  # 创建输出目录
        report_file = output_dir / "test_report.txt"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("KWS工具基本使用示例 - 测试报告\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"配置文件: {config_file}\n")
            f.write(f"生成时间: 2025-09-24 17:41:51\n")
            f.write(f"测试用例数量: {len(test_cases)}\n")
            f.write(f"输出目录: {data_gen_config.output_dir}\n")
            f.write(f"采样率: {data_gen_config.sample_rate}\n\n")
            
            f.write("测试用例列表:\n")
            for test_case in test_cases:
                test_name = test_case.metadata.get('name', f'测试 {test_case.id}')
                test_description = test_case.metadata.get('description', '无描述')
                f.write(f"  - {test_name}: {test_description}\n")
        
        logger.info(f"测试报告已保存: {report_file}")
        logger.info("基本使用示例完成")
        
    except Exception as e:
        logger.exception(f"示例运行失败: {str(e)}")


if __name__ == "__main__":
    main()