#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试控制命令行接口

专门用于KWS测试管理的命令行工具，支持测试执行、结果分析和报告生成
"""

import argparse
import sys
import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils import ConfigManager
from kws_utils.utils.logger import setup_logger
from kws_utils.test_controller import TestController
from kws_utils.test_controller.test_controller import TestConfig


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="kws-test",
        description="KWS测试控制工具 - 执行关键词唤醒测试",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 运行基本测试
  kws-test --test-dir tests/audio --model-path models/kws_model.onnx
  
  # 批量测试多个模型
  kws-test --test-dir tests/audio --model-dir models/ --batch
  
  # 运行性能基准测试
  kws-test --benchmark --test-dir tests/benchmark --iterations 100
  
  # 生成详细报告
  kws-test --test-dir tests/audio --model-path models/kws_model.onnx --report --output-dir results/
  
  # 实时测试模式
  kws-test --live --model-path models/kws_model.onnx --threshold 0.5
        """
    )
    
    # 基本参数
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="配置文件路径"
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
        help="日志级别"
    )
    
    # 测试模式
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--test-dir",
        type=str,
        help="测试音频文件目录"
    )
    mode_group.add_argument(
        "--live",
        action="store_true",
        help="实时测试模式（从麦克风输入）"
    )
    mode_group.add_argument(
        "--benchmark",
        action="store_true",
        help="性能基准测试模式"
    )
    
    # 模型配置
    model_group = parser.add_argument_group("模型配置")
    model_group.add_argument(
        "--model-path",
        type=str,
        help="KWS模型文件路径"
    )
    model_group.add_argument(
        "--model-dir",
        type=str,
        help="模型目录（批量测试）"
    )
    model_group.add_argument(
        "--model-type",
        choices=["onnx", "tflite", "pytorch", "tensorflow"],
        default="onnx",
        help="模型类型"
    )
    model_group.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="检测阈值"
    )
    model_group.add_argument(
        "--window-size",
        type=int,
        default=1024,
        help="音频窗口大小"
    )
    model_group.add_argument(
        "--hop-length",
        type=int,
        default=512,
        help="跳跃长度"
    )
    
    # 测试配置
    test_group = parser.add_argument_group("测试配置")
    test_group.add_argument(
        "--batch",
        action="store_true",
        help="批量测试模式"
    )
    test_group.add_argument(
        "--parallel",
        action="store_true",
        help="并行测试"
    )
    test_group.add_argument(
        "--workers",
        type=int,
        default=4,
        help="并行工作进程数"
    )
    test_group.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="单个测试超时时间（秒）"
    )
    test_group.add_argument(
        "--iterations",
        type=int,
        default=1,
        help="测试迭代次数"
    )
    
    # 音频配置
    audio_group = parser.add_argument_group("音频配置")
    audio_group.add_argument(
        "--sample-rate",
        type=int,
        default=16000,
        help="采样率"
    )
    audio_group.add_argument(
        "--channels",
        type=int,
        default=1,
        help="音频通道数"
    )
    audio_group.add_argument(
        "--duration",
        type=float,
        help="测试音频时长（秒）"
    )
    
    # 输出配置
    output_group = parser.add_argument_group("输出配置")
    output_group.add_argument(
        "--output-dir", "-o",
        type=str,
        default="output/test_results",
        help="输出目录"
    )
    output_group.add_argument(
        "--report",
        action="store_true",
        help="生成详细测试报告"
    )
    output_group.add_argument(
        "--format",
        choices=["json", "csv", "html", "txt"],
        default="json",
        help="报告格式"
    )
    output_group.add_argument(
        "--save-audio",
        action="store_true",
        help="保存测试音频文件"
    )
    
    # 过滤和标签
    filter_group = parser.add_argument_group("过滤和标签")
    filter_group.add_argument(
        "--labels",
        type=str,
        help="标签文件路径（JSON格式）"
    )
    filter_group.add_argument(
        "--include-patterns",
        type=str,
        help="包含文件模式，用逗号分隔"
    )
    filter_group.add_argument(
        "--exclude-patterns",
        type=str,
        help="排除文件模式，用逗号分隔"
    )
    filter_group.add_argument(
        "--min-duration",
        type=float,
        help="最小音频时长（秒）"
    )
    filter_group.add_argument(
        "--max-duration",
        type=float,
        help="最大音频时长（秒）"
    )
    
    return parser


def load_labels(labels_file: str) -> Dict[str, Any]:
    """加载标签文件"""
    try:
        with open(labels_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        raise ValueError(f"无法读取标签文件 {labels_file}: {e}")


def find_audio_files(test_dir: str, include_patterns: Optional[List[str]] = None, 
                    exclude_patterns: Optional[List[str]] = None) -> List[str]:
    """查找音频文件"""
    import glob
    import fnmatch
    
    audio_extensions = ['.wav', '.mp3', '.flac', '.m4a', '.ogg']
    audio_files = []
    
    for ext in audio_extensions:
        pattern = os.path.join(test_dir, '**', f'*{ext}')
        files = glob.glob(pattern, recursive=True)
        audio_files.extend(files)
    
    # 应用包含模式
    if include_patterns:
        filtered_files = []
        for file in audio_files:
            for pattern in include_patterns:
                if fnmatch.fnmatch(os.path.basename(file), pattern):
                    filtered_files.append(file)
                    break
        audio_files = filtered_files
    
    # 应用排除模式
    if exclude_patterns:
        filtered_files = []
        for file in audio_files:
            exclude = False
            for pattern in exclude_patterns:
                if fnmatch.fnmatch(os.path.basename(file), pattern):
                    exclude = True
                    break
            if not exclude:
                filtered_files.append(file)
        audio_files = filtered_files
    
    return sorted(audio_files)


def filter_by_duration(audio_files: List[str], min_duration: Optional[float] = None,
                      max_duration: Optional[float] = None) -> List[str]:
    """根据时长过滤音频文件"""
    if not min_duration and not max_duration:
        return audio_files
    
    try:
        import librosa
    except ImportError:
        raise ImportError("需要安装librosa库来进行时长过滤")
    
    filtered_files = []
    for file in audio_files:
        try:
            duration = librosa.get_duration(filename=file)
            if min_duration and duration < min_duration:
                continue
            if max_duration and duration > max_duration:
                continue
            filtered_files.append(file)
        except Exception:
            # 如果无法获取时长，跳过该文件
            continue
    
    return filtered_files


def create_test_config(args) -> TestConfig:
    """根据参数创建测试配置"""
    config = TestConfig(
        model_path=args.model_path,
        model_type=args.model_type,
        threshold=args.threshold,
        sample_rate=args.sample_rate,
        window_size=args.window_size,
        hop_length=args.hop_length,
        timeout=args.timeout
    )
    
    return config


def run_file_tests(args, logger, audio_files: List[str], labels: Optional[Dict] = None):
    """运行文件测试"""
    test_config = create_test_config(args)
    test_controller = TestController(test_config)
    
    logger.info(f"开始测试 {len(audio_files)} 个音频文件")
    
    results = []
    
    for i, audio_file in enumerate(audio_files):
        logger.info(f"测试进度: {i+1}/{len(audio_files)} - {os.path.basename(audio_file)}")
        
        try:
            # 获取真实标签
            true_label = None
            if labels and audio_file in labels:
                true_label = labels[audio_file]
            
            # 运行测试
            for iteration in range(args.iterations):
                start_time = time.time()
                result = test_controller.test_audio_file(audio_file)
                end_time = time.time()
                
                test_result = {
                    'file': audio_file,
                    'iteration': iteration + 1,
                    'prediction': result.get('prediction', 0),
                    'confidence': result.get('confidence', 0.0),
                    'processing_time': end_time - start_time,
                    'true_label': true_label,
                    'timestamp': time.time()
                }
                
                results.append(test_result)
                
                if args.verbose:
                    logger.info(f"  迭代 {iteration+1}: 预测={test_result['prediction']}, "
                              f"置信度={test_result['confidence']:.3f}, "
                              f"时间={test_result['processing_time']:.3f}s")
        
        except Exception as e:
            logger.error(f"测试文件 {audio_file} 失败: {e}")
            results.append({
                'file': audio_file,
                'error': str(e),
                'timestamp': time.time()
            })
    
    return results


def run_batch_tests(args, logger, audio_files: List[str], labels: Optional[Dict] = None):
    """运行批量测试（多个模型）"""
    if not args.model_dir:
        raise ValueError("批量测试需要指定模型目录")
    
    # 查找模型文件
    model_files = []
    for ext in ['.onnx', '.tflite', '.pt', '.pth', '.pb']:
        pattern = os.path.join(args.model_dir, f'*{ext}')
        model_files.extend(glob.glob(pattern))
    
    if not model_files:
        raise ValueError(f"在 {args.model_dir} 中没有找到模型文件")
    
    logger.info(f"找到 {len(model_files)} 个模型文件")
    
    all_results = {}
    
    for model_file in model_files:
        logger.info(f"测试模型: {os.path.basename(model_file)}")
        
        # 为每个模型创建单独的配置
        model_args = argparse.Namespace(**vars(args))
        model_args.model_path = model_file
        
        # 运行测试
        model_results = run_file_tests(model_args, logger, audio_files, labels)
        all_results[os.path.basename(model_file)] = model_results
    
    return all_results


def run_live_test(args, logger):
    """运行实时测试"""
    test_config = create_test_config(args)
    test_controller = TestController(test_config)
    
    logger.info("开始实时测试模式（按Ctrl+C退出）")
    
    try:
        import pyaudio
        import numpy as np
    except ImportError:
        raise ImportError("实时测试需要安装pyaudio库")
    
    # 音频参数
    chunk_size = args.window_size
    sample_rate = args.sample_rate
    
    # 初始化音频流
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=pyaudio.paFloat32,
        channels=args.channels,
        rate=sample_rate,
        input=True,
        frames_per_buffer=chunk_size
    )
    
    logger.info(f"开始录音... (采样率: {sample_rate}, 窗口大小: {chunk_size})")
    
    results = []
    
    try:
        while True:
            # 读取音频数据
            data = stream.read(chunk_size)
            audio_data = np.frombuffer(data, dtype=np.float32)
            
            # 运行检测
            start_time = time.time()
            result = test_controller.test_audio_data(audio_data)
            end_time = time.time()
            
            prediction = result.get('prediction', 0)
            confidence = result.get('confidence', 0.0)
            
            # 记录结果
            test_result = {
                'prediction': prediction,
                'confidence': confidence,
                'processing_time': end_time - start_time,
                'timestamp': time.time()
            }
            results.append(test_result)
            
            # 输出检测结果
            if prediction > 0 or args.verbose:
                status = "检测到唤醒词!" if prediction > 0 else "未检测到"
                logger.info(f"{status} - 置信度: {confidence:.3f}, 处理时间: {test_result['processing_time']:.3f}s")
    
    except KeyboardInterrupt:
        logger.info("停止实时测试")
    
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
    
    return results


def run_benchmark(args, logger):
    """运行性能基准测试"""
    if not args.test_dir:
        raise ValueError("基准测试需要指定测试目录")
    
    # 查找测试文件
    audio_files = find_audio_files(args.test_dir)
    if not audio_files:
        raise ValueError(f"在 {args.test_dir} 中没有找到音频文件")
    
    # 限制文件数量以进行基准测试
    if len(audio_files) > 100:
        audio_files = audio_files[:100]
        logger.info(f"基准测试限制为前100个文件")
    
    test_config = create_test_config(args)
    test_controller = TestController(test_config)
    
    logger.info(f"开始基准测试，迭代次数: {args.iterations}")
    
    all_times = []
    results = []
    
    for iteration in range(args.iterations):
        logger.info(f"基准测试迭代 {iteration + 1}/{args.iterations}")
        
        iteration_times = []
        
        for audio_file in audio_files:
            start_time = time.time()
            result = test_controller.test_audio_file(audio_file)
            end_time = time.time()
            
            processing_time = end_time - start_time
            iteration_times.append(processing_time)
            
            results.append({
                'file': audio_file,
                'iteration': iteration + 1,
                'processing_time': processing_time,
                'prediction': result.get('prediction', 0),
                'confidence': result.get('confidence', 0.0)
            })
        
        all_times.extend(iteration_times)
        avg_time = sum(iteration_times) / len(iteration_times)
        logger.info(f"  平均处理时间: {avg_time:.3f}s")
    
    # 计算统计信息
    import statistics
    
    benchmark_stats = {
        'total_files': len(audio_files),
        'total_iterations': args.iterations,
        'total_tests': len(results),
        'avg_processing_time': statistics.mean(all_times),
        'median_processing_time': statistics.median(all_times),
        'min_processing_time': min(all_times),
        'max_processing_time': max(all_times),
        'std_processing_time': statistics.stdev(all_times) if len(all_times) > 1 else 0
    }
    
    logger.info("基准测试完成:")
    logger.info(f"  平均处理时间: {benchmark_stats['avg_processing_time']:.3f}s")
    logger.info(f"  中位数处理时间: {benchmark_stats['median_processing_time']:.3f}s")
    logger.info(f"  最小处理时间: {benchmark_stats['min_processing_time']:.3f}s")
    logger.info(f"  最大处理时间: {benchmark_stats['max_processing_time']:.3f}s")
    logger.info(f"  标准差: {benchmark_stats['std_processing_time']:.3f}s")
    
    return {'results': results, 'stats': benchmark_stats}


def generate_report(args, logger, results: Dict[str, Any]):
    """生成测试报告"""
    if not args.report:
        return
    
    logger.info("生成测试报告...")
    
    from kws_utils.test_controller.report_generator import ReportGenerator
    
    report_generator = ReportGenerator()
    
    # 生成报告
    report_file = os.path.join(args.output_dir, f"test_report.{args.format}")
    
    if args.format == "json":
        report_generator.generate_json_report(results, report_file)
    elif args.format == "csv":
        report_generator.generate_csv_report(results, report_file)
    elif args.format == "html":
        report_generator.generate_html_report(results, report_file)
    elif args.format == "txt":
        report_generator.generate_text_report(results, report_file)
    
    logger.info(f"测试报告已生成: {report_file}")


def main():
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logger("kws-test", level=args.log_level)
    
    try:
        # 验证参数
        if not args.live and not args.benchmark and not args.model_path and not args.model_dir:
            logger.error("必须指定模型路径（--model-path 或 --model-dir）")
            return 1
        
        # 创建输出目录
        os.makedirs(args.output_dir, exist_ok=True)
        
        # 加载标签（如果提供）
        labels = None
        if args.labels:
            labels = load_labels(args.labels)
            logger.info(f"加载了 {len(labels)} 个标签")
        
        # 运行测试
        results = None
        
        if args.live:
            # 实时测试
            results = run_live_test(args, logger)
        
        elif args.benchmark:
            # 基准测试
            results = run_benchmark(args, logger)
        
        else:
            # 文件测试
            # 查找音频文件
            include_patterns = args.include_patterns.split(',') if args.include_patterns else None
            exclude_patterns = args.exclude_patterns.split(',') if args.exclude_patterns else None
            
            audio_files = find_audio_files(args.test_dir, include_patterns, exclude_patterns)
            
            if not audio_files:
                logger.error(f"在 {args.test_dir} 中没有找到音频文件")
                return 1
            
            # 根据时长过滤
            audio_files = filter_by_duration(audio_files, args.min_duration, args.max_duration)
            
            logger.info(f"找到 {len(audio_files)} 个音频文件")
            
            if args.batch:
                results = run_batch_tests(args, logger, audio_files, labels)
            else:
                results = run_file_tests(args, logger, audio_files, labels)
        
        # 保存结果
        results_file = os.path.join(args.output_dir, "test_results.json")
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        # 生成报告
        generate_report(args, logger, results)
        
        logger.info(f"测试完成！")
        logger.info(f"输出目录: {args.output_dir}")
        logger.info(f"结果文件: {results_file}")
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())