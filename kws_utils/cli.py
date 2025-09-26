#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KWS工具集主命令行接口

提供统一的命令行入口，支持数据生成、测试执行、配置管理等功能
"""

import argparse
import sys
import os
from pathlib import Path
from typing import List, Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils import ConfigManager
from kws_utils.utils.logger import setup_logger
from kws_utils.data_generator import DataGenerator
from kws_utils.test_controller import TestController


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="kws-test",
        description="KWS工具集 - 关键词唤醒测试工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  kws-test generate --wake-words "你好小助手,打开音乐" --engine piper
  kws-test test --test-dir data/test --config configs/default_config.yaml
  kws-test config --create-examples
  kws-test info --show-engines
        """
    )
    
    # 全局参数
    parser.add_argument(
        "--config", "-c",
        type=str,
        default="configs/default_config.yaml",
        help="配置文件路径 (默认: configs/default_config.yaml)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="启用详细输出"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)"
    )
    
    # 子命令
    subparsers = parser.add_subparsers(
        dest="command",
        help="可用命令",
        metavar="COMMAND"
    )
    
    # 数据生成命令
    gen_parser = subparsers.add_parser(
        "generate", 
        aliases=["gen"],
        help="生成测试数据"
    )
    gen_parser.add_argument(
        "--wake-words", "-w",
        type=str,
        required=True,
        help="唤醒词列表，用逗号分隔"
    )
    gen_parser.add_argument(
        "--negative-words", "-n",
        type=str,
        help="负样本文本，用逗号分隔"
    )
    gen_parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default="output/generated",
        help="输出目录 (默认: output/generated)"
    )
    gen_parser.add_argument(
        "--engine",
        choices=["system", "coqui", "piper"],
        default="system",
        help="TTS引擎 (默认: system)"
    )
    gen_parser.add_argument(
        "--speaker",
        type=str,
        help="说话人ID (仅Piper引擎)"
    )
    gen_parser.add_argument(
        "--variations",
        type=int,
        default=3,
        help="每个唤醒词的变体数量 (默认: 3)"
    )
    gen_parser.add_argument(
        "--sample-rate",
        type=int,
        default=16000,
        help="采样率 (默认: 16000)"
    )
    
    # 测试执行命令
    test_parser = subparsers.add_parser(
        "test",
        help="执行测试"
    )
    test_parser.add_argument(
        "--test-dir", "-t",
        type=str,
        required=True,
        help="测试数据目录"
    )
    test_parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default="output/test_results",
        help="测试结果输出目录 (默认: output/test_results)"
    )
    test_parser.add_argument(
        "--method",
        choices=["manual", "callback"],
        default="manual",
        help="结果采集方法 (默认: manual)"
    )
    test_parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="检测超时时间(秒) (默认: 5.0)"
    )
    
    # 配置管理命令
    config_parser = subparsers.add_parser(
        "config",
        help="配置管理"
    )
    config_parser.add_argument(
        "--create-examples",
        action="store_true",
        help="创建示例配置文件"
    )
    config_parser.add_argument(
        "--validate",
        action="store_true",
        help="验证配置文件"
    )
    config_parser.add_argument(
        "--show",
        action="store_true",
        help="显示当前配置"
    )
    
    # 信息查看命令
    info_parser = subparsers.add_parser(
        "info",
        help="查看系统信息"
    )
    info_parser.add_argument(
        "--show-engines",
        action="store_true",
        help="显示可用的TTS引擎"
    )
    info_parser.add_argument(
        "--show-config",
        action="store_true",
        help="显示配置文件位置"
    )
    info_parser.add_argument(
        "--version",
        action="store_true",
        help="显示版本信息"
    )
    
    return parser


def handle_generate_command(args, config_manager):
    """处理数据生成命令"""
    logger = setup_logger("kws-generate", level=args.log_level)
    
    try:
        # 解析唤醒词
        wake_words = [w.strip() for w in args.wake_words.split(",")]
        negative_words = []
        if args.negative_words:
            negative_words = [w.strip() for w in args.negative_words.split(",")]
        
        # 更新配置
        config = config_manager.get_config()
        config.tts.engine = args.engine
        config.tts.sample_rate = args.sample_rate
        
        if args.speaker and args.engine == "piper":
            config.tts.speaker_id = int(args.speaker) if args.speaker.isdigit() else 0
        
        # 生成数据
        from kws_utils.data_generator.data_generator import DataGenerationConfig
        from kws_utils.data_generator.tts_generator import TTSConfig
        
        # 创建TTS配置
        tts_config = TTSConfig(
            engine=args.engine,
            language=config.tts.language,
            sample_rate=args.sample_rate
        )
        
        if args.engine == "piper":
            tts_config.model_path = config.tts.piper.model_path
            tts_config.config_path = config.tts.piper.config_path
            if args.speaker:
                tts_config.speaker_id = int(args.speaker) if args.speaker.isdigit() else 0
            else:
                tts_config.speaker_id = config.tts.piper.speaker_id
        
        gen_config = DataGenerationConfig(
            output_dir=args.output_dir,
            variations_per_wake_word=args.variations,
            max_negative_samples=len(negative_words) if negative_words else 10,
            sample_rate=args.sample_rate,
            tts_config=tts_config
        )
        
        # 创建数据生成器
        data_generator = DataGenerator(gen_config)
        
        logger.info(f"开始生成数据，使用{args.engine}引擎")
        logger.info(f"唤醒词: {wake_words}")
        logger.info(f"输出目录: {args.output_dir}")
        
        # 生成正样本
        positive_results = data_generator.generate_positive_samples(
            wake_words, 
            os.path.join(args.output_dir, "positive")
        )
        
        # 生成负样本
        if negative_words:
            negative_results = data_generator.generate_negative_samples(
                negative_words,
                os.path.join(args.output_dir, "negative")
            )
        
        logger.info("数据生成完成！")
        logger.info(f"正样本: {len(positive_results)} 个")
        if negative_words:
            logger.info(f"负样本: {len(negative_results)} 个")
        
    except Exception as e:
        logger.error(f"数据生成失败: {e}")
        return 1
    
    return 0


def handle_test_command(args, config_manager):
    """处理测试执行命令"""
    logger = setup_logger("kws-test", level=args.log_level)
    
    try:
        # 检查测试目录
        if not os.path.exists(args.test_dir):
            logger.error(f"测试目录不存在: {args.test_dir}")
            return 1
        
        # 获取配置
        config = config_manager.get_config()
        config.test.result_collection_method = args.method
        config.test.detection_timeout = args.timeout
        
        # 创建测试控制器
        test_controller = TestController(config)
        
        logger.info(f"开始执行测试")
        logger.info(f"测试目录: {args.test_dir}")
        logger.info(f"结果目录: {args.output_dir}")
        
        # 创建测试用例
        test_cases = test_controller.create_test_cases_from_directory(args.test_dir)
        
        if not test_cases:
            logger.warning("未找到测试用例")
            return 1
        
        logger.info(f"找到 {len(test_cases)} 个测试用例")
        
        # 执行测试
        results = test_controller.run_batch_tests(test_cases)
        
        # 生成报告
        os.makedirs(args.output_dir, exist_ok=True)
        report_file = os.path.join(args.output_dir, "test_report.json")
        test_controller.generate_report(results, report_file)
        
        # 统计结果
        passed = sum(1 for r in results if r.success)
        total = len(results)
        
        logger.info(f"测试完成: {passed}/{total} 通过")
        logger.info(f"报告文件: {report_file}")
        
    except Exception as e:
        logger.error(f"测试执行失败: {e}")
        return 1
    
    return 0


def handle_config_command(args, config_manager):
    """处理配置管理命令"""
    logger = setup_logger("kws-config", level=args.log_level)
    
    try:
        if args.create_examples:
            created_files = config_manager.create_example_configs()
            logger.info(f"创建了 {len(created_files)} 个示例配置文件:")
            for file in created_files:
                logger.info(f"  - {file}")
        
        elif args.validate:
            is_valid, errors = config_manager.validate_config()
            if is_valid:
                logger.info("配置验证通过")
            else:
                logger.error("配置验证失败:")
                for error in errors:
                    logger.error(f"  - {error}")
                return 1
        
        elif args.show:
            config = config_manager.get_config()
            logger.info("当前配置:")
            logger.info(f"  TTS引擎: {config.tts.engine}")
            logger.info(f"  采样率: {config.audio.sample_rate}Hz")
            logger.info(f"  输出目录: {config.paths.output_dir}")
            logger.info(f"  日志级别: {config.logging.level}")
        
        else:
            logger.info("请指定配置操作: --create-examples, --validate, 或 --show")
    
    except Exception as e:
        logger.error(f"配置操作失败: {e}")
        return 1
    
    return 0


def handle_info_command(args):
    """处理信息查看命令"""
    logger = setup_logger("kws-info", level=args.log_level)
    
    try:
        if args.show_engines:
            logger.info("可用的TTS引擎:")
            logger.info("  - system: 系统内置TTS (快速，质量一般)")
            logger.info("  - coqui: Coqui TTS (高质量，需要下载模型)")
            logger.info("  - piper: Piper TTS (高质量，支持多说话人)")
        
        elif args.show_config:
            config_dir = Path("configs")
            logger.info(f"配置文件目录: {config_dir.absolute()}")
            if config_dir.exists():
                config_files = list(config_dir.glob("*.yaml"))
                logger.info(f"找到 {len(config_files)} 个配置文件:")
                for file in config_files:
                    logger.info(f"  - {file.name}")
            else:
                logger.warning("配置目录不存在")
        
        elif args.version:
            logger.info("KWS工具集 v0.1.0")
            logger.info("关键词唤醒测试工具")
        
        else:
            logger.info("请指定信息查看选项: --show-engines, --show-config, 或 --version")
    
    except Exception as e:
        logger.error(f"信息查看失败: {e}")
        return 1
    
    return 0


def main():
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()
    
    # 如果没有指定命令，显示帮助
    if not args.command:
        parser.print_help()
        return 0
    
    try:
        # 初始化配置管理器
        config_manager = ConfigManager(args.config if os.path.exists(args.config) else None)
        
        # 根据命令执行相应操作
        if args.command in ["generate", "gen"]:
            return handle_generate_command(args, config_manager)
        elif args.command == "test":
            return handle_test_command(args, config_manager)
        elif args.command == "config":
            return handle_config_command(args, config_manager)
        elif args.command == "info":
            return handle_info_command(args)
        else:
            print(f"未知命令: {args.command}")
            return 1
    
    except KeyboardInterrupt:
        print("\n操作被用户中断")
        return 1
    except Exception as e:
        print(f"执行失败: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())