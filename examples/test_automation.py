#!/usr/bin/env python3
"""
测试自动化示例

演示如何使用KWS工具进行自动化测试，包括批量测试、结果分析等
"""

import os
import sys
from pathlib import Path
import time
import json
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.test_controller import (
    TestController, TestCase, TestResult,
    AudioPlayer, TestScheduler, TestTask, TaskPriority
)
from kws_utils.utils import ConfigManager, get_logger, FileUtils


def create_sample_test_cases(audio_dir: Path) -> list:
    """创建示例测试用例"""
    test_cases = []
    
    # 查找音频文件
    audio_files = []
    for ext in ['*.wav', '*.mp3', '*.flac']:
        audio_files.extend(audio_dir.glob(f"**/{ext}"))
    
    # 创建测试用例
    for i, audio_file in enumerate(audio_files[:10]):  # 限制为前10个文件
        # 根据文件名判断是否为正样本
        is_positive = 'positive' in audio_file.name.lower()
        
        test_case = TestCase(
            id=f"test_{i+1:03d}",
            name=f"自动测试 {i+1}",
            audio_file=str(audio_file),
            expected_result=is_positive,
            description=f"测试音频文件: {audio_file.name}",
            timeout=30.0,
            repeat_count=1
        )
        test_cases.append(test_case)
    
    return test_cases


def simulate_kws_detection(audio_file: str) -> dict:
    """模拟KWS检测结果"""
    import random
    
    # 根据文件名模拟不同的检测结果
    is_positive_file = 'positive' in Path(audio_file).name.lower()
    
    # 模拟检测准确率：正样本80%准确率，负样本90%准确率
    if is_positive_file:
        detected = random.random() < 0.8  # 80%检测率
        confidence = random.uniform(0.6, 0.95) if detected else random.uniform(0.1, 0.4)
    else:
        detected = random.random() < 0.1  # 10%误检率
        confidence = random.uniform(0.1, 0.4) if not detected else random.uniform(0.5, 0.8)
    
    response_time = random.uniform(0.3, 1.5)  # 响应时间
    
    return {
        'detected': detected,
        'confidence': confidence,
        'response_time': response_time,
        'timestamp': time.time()
    }


def main():
    """测试自动化示例"""
    # 设置日志
    logger = get_logger("test_automation")
    logger.info("开始测试自动化示例")
    
    try:
        # 1. 加载配置
        config_file = project_root / "configs" / "default_config.yaml"
        config_manager = ConfigManager(str(config_file))
        config = config_manager.get_config()
        
        logger.info(f"加载配置文件: {config_file}")
        
        # 2. 创建输出目录
        output_dir = project_root / "output" / "test_automation"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 3. 查找或创建测试音频
        audio_dir = project_root / "data" / "generated"
        if not audio_dir.exists():
            # 如果没有生成的音频，创建一些示例文件路径
            logger.warning("未找到生成的音频文件，将创建模拟测试用例")
            test_cases = []
            
            # 创建模拟测试用例
            for i in range(5):
                test_case = TestCase(
                    id=f"sim_positive_{i+1}",
                    name=f"模拟正样本测试 {i+1}",
                    audio_file=f"simulated_positive_{i+1}.wav",
                    expected_result=True,
                    description=f"模拟正样本测试用例 {i+1}"
                )
                test_cases.append(test_case)
            
            for i in range(8):
                test_case = TestCase(
                    id=f"sim_negative_{i+1}",
                    name=f"模拟负样本测试 {i+1}",
                    audio_file=f"simulated_negative_{i+1}.wav",
                    expected_result=False,
                    description=f"模拟负样本测试用例 {i+1}"
                )
                test_cases.append(test_case)
        else:
            test_cases = create_sample_test_cases(audio_dir)
        
        logger.info(f"创建了 {len(test_cases)} 个测试用例")
        
        # 4. 创建测试控制器
        test_controller = TestController()
        logger.info("创建测试控制器")
        
        # 5. 创建测试调度器
        scheduler = TestScheduler()
        logger.info("创建测试调度器")
        
        # 6. 添加测试任务到调度器
        logger.info("添加测试任务到调度器...")
        
        for i, test_case in enumerate(test_cases):
            # 设置不同的优先级
            if i < 3:
                priority = TaskPriority.HIGH
            elif i < 7:
                priority = TaskPriority.MEDIUM
            else:
                priority = TaskPriority.LOW
            
            task = TestTask(
                id=f"task_{i+1:03d}",
                name=f"测试任务 {i+1}",
                test_case=test_case,
                priority=priority,
                estimated_duration=30.0
            )
            
            scheduler.add_task(task)
            logger.info(f"  添加任务: {task.name} (优先级: {priority.value})")
        
        # 7. 开始自动化测试
        logger.info("开始自动化测试执行...")
        
        test_results = []
        start_time = time.time()
        
        # 模拟测试执行
        while scheduler.has_pending_tasks():
            # 获取下一个任务
            task = scheduler.get_next_task()
            if not task:
                break
            
            logger.info(f"执行任务: {task.name}")
            
            # 模拟测试执行
            task_start_time = time.time()
            
            try:
                # 模拟KWS检测
                detection_result = simulate_kws_detection(task.test_case.audio_file)
                
                # 创建测试结果
                test_result = TestResult(
                    test_id=task.test_case.id,
                    test_name=task.test_case.name,
                    audio_file=task.test_case.audio_file,
                    expected_result=task.test_case.expected_result,
                    actual_result=detection_result['detected'],
                    confidence=detection_result['confidence'],
                    response_time=detection_result['response_time'],
                    execution_time=time.time() - task_start_time,
                    success=True,
                    error_message=None
                )
                
                test_results.append(test_result)
                
                # 标记任务完成
                scheduler.complete_task(task.id, test_result)
                
                logger.info(f"  任务完成: 检测={detection_result['detected']}, "
                           f"置信度={detection_result['confidence']:.3f}, "
                           f"响应时间={detection_result['response_time']:.3f}s")
                
            except Exception as e:
                logger.error(f"  任务执行失败: {str(e)}")
                
                # 创建失败的测试结果
                test_result = TestResult(
                    test_id=task.test_case.id,
                    test_name=task.test_case.name,
                    audio_file=task.test_case.audio_file,
                    expected_result=task.test_case.expected_result,
                    actual_result=False,
                    confidence=0.0,
                    response_time=0.0,
                    execution_time=time.time() - task_start_time,
                    success=False,
                    error_message=str(e)
                )
                
                test_results.append(test_result)
                scheduler.fail_task(task.id, str(e))
            
            # 模拟测试间隔
            time.sleep(0.1)
        
        total_time = time.time() - start_time
        logger.info(f"自动化测试完成，总耗时: {total_time:.2f}s")
        
        # 8. 分析测试结果
        logger.info("分析测试结果...")
        
        total_tests = len(test_results)
        successful_tests = sum(1 for r in test_results if r.success)
        
        # 计算准确率（仅针对成功的测试）
        successful_results = [r for r in test_results if r.success]
        correct_predictions = sum(1 for r in successful_results 
                                if r.expected_result == r.actual_result)
        
        accuracy = correct_predictions / len(successful_results) if successful_results else 0
        
        # 计算正样本和负样本的性能
        positive_results = [r for r in successful_results if r.expected_result]
        negative_results = [r for r in successful_results if not r.expected_result]
        
        true_positives = sum(1 for r in positive_results if r.actual_result)
        false_negatives = sum(1 for r in positive_results if not r.actual_result)
        true_negatives = sum(1 for r in negative_results if not r.actual_result)
        false_positives = sum(1 for r in negative_results if r.actual_result)
        
        # 计算指标
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        # 计算平均响应时间
        avg_response_time = sum(r.response_time for r in successful_results) / len(successful_results) if successful_results else 0
        avg_confidence = sum(r.confidence for r in successful_results) / len(successful_results) if successful_results else 0
        
        # 9. 生成详细报告
        logger.info("生成测试报告...")
        
        # JSON格式的详细结果
        detailed_results = {
            'test_session': {
                'start_time': datetime.fromtimestamp(start_time).isoformat(),
                'end_time': datetime.fromtimestamp(start_time + total_time).isoformat(),
                'total_duration': total_time,
                'config_file': str(config_file)
            },
            'summary': {
                'total_tests': total_tests,
                'successful_tests': successful_tests,
                'failed_tests': total_tests - successful_tests,
                'accuracy': accuracy,
                'precision': precision,
                'recall': recall,
                'f1_score': f1_score,
                'avg_response_time': avg_response_time,
                'avg_confidence': avg_confidence
            },
            'confusion_matrix': {
                'true_positives': true_positives,
                'false_positives': false_positives,
                'true_negatives': true_negatives,
                'false_negatives': false_negatives
            },
            'test_results': [
                {
                    'test_id': r.test_id,
                    'test_name': r.test_name,
                    'audio_file': r.audio_file,
                    'expected': r.expected_result,
                    'actual': r.actual_result,
                    'confidence': r.confidence,
                    'response_time': r.response_time,
                    'execution_time': r.execution_time,
                    'success': r.success,
                    'error': r.error_message
                }
                for r in test_results
            ]
        }
        
        # 保存JSON报告
        json_report_file = output_dir / "automation_test_results.json"
        FileUtils.write_json_file(str(json_report_file), detailed_results)
        
        # 生成文本报告
        text_report_file = output_dir / "automation_test_report.txt"
        
        with open(text_report_file, 'w', encoding='utf-8') as f:
            f.write("KWS工具自动化测试报告\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"测试时间: {datetime.fromtimestamp(start_time).strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总耗时: {total_time:.2f}秒\n")
            f.write(f"配置文件: {config_file}\n\n")
            
            f.write("测试概要:\n")
            f.write(f"  总测试数: {total_tests}\n")
            f.write(f"  成功测试: {successful_tests}\n")
            f.write(f"  失败测试: {total_tests - successful_tests}\n")
            f.write(f"  准确率: {accuracy:.3f} ({accuracy*100:.1f}%)\n")
            f.write(f"  精确率: {precision:.3f} ({precision*100:.1f}%)\n")
            f.write(f"  召回率: {recall:.3f} ({recall*100:.1f}%)\n")
            f.write(f"  F1分数: {f1_score:.3f}\n")
            f.write(f"  平均响应时间: {avg_response_time:.3f}秒\n")
            f.write(f"  平均置信度: {avg_confidence:.3f}\n\n")
            
            f.write("混淆矩阵:\n")
            f.write(f"  真正例 (TP): {true_positives}\n")
            f.write(f"  假正例 (FP): {false_positives}\n")
            f.write(f"  真负例 (TN): {true_negatives}\n")
            f.write(f"  假负例 (FN): {false_negatives}\n\n")
            
            f.write("详细测试结果:\n")
            for i, result in enumerate(test_results, 1):
                status = "✓" if result.success else "✗"
                match = "✓" if result.expected_result == result.actual_result else "✗"
                
                f.write(f"  {i:2d}. {status} {result.test_name}\n")
                f.write(f"      音频: {os.path.basename(result.audio_file)}\n")
                f.write(f"      预期: {result.expected_result}, 实际: {result.actual_result} {match}\n")
                f.write(f"      置信度: {result.confidence:.3f}, 响应时间: {result.response_time:.3f}s\n")
                if result.error_message:
                    f.write(f"      错误: {result.error_message}\n")
                f.write("\n")
        
        logger.info(f"测试报告已保存:")
        logger.info(f"  详细结果 (JSON): {json_report_file}")
        logger.info(f"  测试报告 (文本): {text_report_file}")
        
        # 输出总结
        logger.info("自动化测试完成!")
        logger.info(f"  总测试数: {total_tests}")
        logger.info(f"  准确率: {accuracy:.1%}")
        logger.info(f"  平均响应时间: {avg_response_time:.3f}s")
        
    except Exception as e:
        logger.exception(f"自动化测试失败: {str(e)}")


if __name__ == "__main__":
    main()