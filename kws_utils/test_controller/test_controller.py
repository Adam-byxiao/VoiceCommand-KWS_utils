#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试控制器模块
==============

用于KWS测试的主控制器，包括：
- 测试流程控制
- 结果采集和记录
- 测试报告生成
- 自动化测试执行
"""

import os
import time
import json
import logging
import threading
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
import pandas as pd
from datetime import datetime

from .audio_player import AudioPlayer, AudioConfig, PlaybackEvent, PlaybackState


class TestState(Enum):
    """测试状态枚举"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TestCase:
    """测试用例"""
    id: str
    file_path: str
    expected_result: str  # detected, not_detected
    wake_word: str = ""
    speaker: str = ""
    label: int = 0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class TestResult:
    """测试结果"""
    test_case_id: str
    file_path: str
    expected_result: str
    actual_result: str = ""
    detection_time: float = 0.0
    confidence: float = 0.0
    start_time: float = 0.0
    end_time: float = 0.0
    duration: float = 0.0
    success: bool = False
    error_message: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class TestConfig:
    """测试配置"""
    # 音频配置
    audio_config: AudioConfig = None
    
    # 测试参数
    inter_test_delay: float = 1.0  # 测试间隔（秒）
    detection_timeout: float = 5.0  # 检测超时（秒）
    max_retries: int = 3  # 最大重试次数
    
    # 结果采集
    result_collection_method: str = "manual"  # manual, serial, log, callback
    result_collection_config: Dict[str, Any] = None
    
    # 报告配置
    generate_detailed_report: bool = True
    save_intermediate_results: bool = True
    
    def __post_init__(self):
        if self.audio_config is None:
            self.audio_config = AudioConfig()
        if self.result_collection_config is None:
            self.result_collection_config = {}


class TestController:
    """测试控制器主类"""
    
    def __init__(self, config: Optional[TestConfig] = None):
        """
        初始化测试控制器
        
        Args:
            config: 测试配置
        """
        self.config = config or TestConfig()
        self.logger = logging.getLogger(__name__)
        
        # 测试状态
        self.state = TestState.IDLE
        self.current_test_index = 0
        self.total_tests = 0
        
        # 测试数据
        self.test_cases = []
        self.test_results = []
        self.test_session_id = None
        
        # 音频播放器
        self.audio_player = AudioPlayer(self.config.audio_config)
        
        # 结果采集
        self.result_collectors = {}
        self.pending_results = {}
        
        # 事件回调
        self.event_callbacks = []
        
        # 控制线程
        self._test_thread = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        
        # 初始化结果采集器
        self._init_result_collectors()
        
        # 设置音频播放器事件回调
        self.audio_player.add_event_callback(self._on_audio_event)
    
    def _init_result_collectors(self):
        """初始化结果采集器"""
        method = self.config.result_collection_method
        
        if method == "manual":
            self.logger.info("使用手动结果采集模式")
        elif method == "serial":
            self._init_serial_collector()
        elif method == "log":
            self._init_log_collector()
        elif method == "callback":
            self._init_callback_collector()
        else:
            self.logger.warning(f"未知的结果采集方法: {method}")
    
    def _init_serial_collector(self):
        """初始化串口结果采集器"""
        # 这里暂时跳过，因为需要设备端配合
        self.logger.info("串口结果采集器暂未实现")
    
    def _init_log_collector(self):
        """初始化日志结果采集器"""
        # 这里暂时跳过，因为需要设备端配合
        self.logger.info("日志结果采集器暂未实现")
    
    def _init_callback_collector(self):
        """初始化回调结果采集器"""
        self.logger.info("回调结果采集器已初始化")
    
    def load_test_cases(self, test_file: str) -> bool:
        """
        加载测试用例
        
        Args:
            test_file: 测试用例文件路径
            
        Returns:
            bool: 加载是否成功
        """
        try:
            if not os.path.exists(test_file):
                self.logger.error(f"测试文件不存在: {test_file}")
                return False
            
            with open(test_file, 'r', encoding='utf-8') as f:
                test_data = json.load(f)
            
            # 解析测试用例
            self.test_cases = []
            for i, item in enumerate(test_data):
                test_case = TestCase(
                    id=item.get("id", f"test_{i:04d}"),
                    file_path=item["file"],
                    expected_result=item["expected_result"],
                    wake_word=item.get("wake_word", ""),
                    speaker=item.get("speaker", ""),
                    label=item.get("label", 0),
                    metadata=item.get("metadata", {})
                )
                self.test_cases.append(test_case)
            
            self.total_tests = len(self.test_cases)
            self.logger.info(f"加载了 {self.total_tests} 个测试用例")
            
            return True
            
        except Exception as e:
            self.logger.error(f"加载测试用例失败: {e}")
            return False
    
    def start_test(self, session_id: Optional[str] = None) -> bool:
        """
        开始测试
        
        Args:
            session_id: 测试会话ID
            
        Returns:
            bool: 测试是否开始成功
        """
        if self.state != TestState.IDLE:
            self.logger.error("测试已在运行中")
            return False
        
        if not self.test_cases:
            self.logger.error("没有加载测试用例")
            return False
        
        # 初始化测试会话
        self.test_session_id = session_id or f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.current_test_index = 0
        self.test_results = []
        
        # 重置控制事件
        self._stop_event.clear()
        self._pause_event.clear()
        
        # 启动测试线程
        self.state = TestState.RUNNING
        self._test_thread = threading.Thread(target=self._run_tests)
        self._test_thread.start()
        
        self.logger.info(f"测试开始: {self.test_session_id}")
        self._notify_event("test_started", {"session_id": self.test_session_id})
        
        return True
    
    def _run_tests(self):
        """运行测试（在单独线程中）"""
        try:
            for i, test_case in enumerate(self.test_cases):
                if self._stop_event.is_set():
                    self.state = TestState.CANCELLED
                    break
                
                # 检查暂停
                while self._pause_event.is_set() and not self._stop_event.is_set():
                    time.sleep(0.1)
                
                if self._stop_event.is_set():
                    self.state = TestState.CANCELLED
                    break
                
                self.current_test_index = i
                
                # 执行单个测试
                result = self._execute_test_case(test_case)
                self.test_results.append(result)
                
                # 保存中间结果
                if self.config.save_intermediate_results:
                    self._save_intermediate_results()
                
                # 通知测试完成
                self._notify_event("test_case_completed", {
                    "test_case": asdict(test_case),
                    "result": asdict(result),
                    "progress": (i + 1) / self.total_tests
                })
                
                # 测试间隔
                if i < len(self.test_cases) - 1:  # 不是最后一个测试
                    time.sleep(self.config.inter_test_delay)
            
            # 测试完成
            if self.state == TestState.RUNNING:
                self.state = TestState.COMPLETED
                self.logger.info("所有测试完成")
                self._notify_event("test_completed", {"session_id": self.test_session_id})
            
        except Exception as e:
            self.logger.error(f"测试执行错误: {e}")
            self.state = TestState.FAILED
            self._notify_event("test_failed", {"error": str(e)})
    
    def _execute_test_case(self, test_case: TestCase) -> TestResult:
        """
        执行单个测试用例
        
        Args:
            test_case: 测试用例
            
        Returns:
            TestResult: 测试结果
        """
        result = TestResult(
            test_case_id=test_case.id,
            file_path=test_case.file_path,
            expected_result=test_case.expected_result,
            start_time=time.time()
        )
        
        try:
            self.logger.info(f"执行测试: {test_case.id} - {test_case.file_path}")
            
            # 检查文件是否存在
            if not os.path.exists(test_case.file_path):
                result.error_message = f"音频文件不存在: {test_case.file_path}"
                result.success = False
                return result
            
            # 播放音频
            play_start_time = time.time()
            if not self.audio_player.play(test_case.file_path):
                result.error_message = "音频播放失败"
                result.success = False
                return result
            
            # 等待播放完成并采集结果
            detection_result = self._collect_test_result(test_case, result)
            
            # 等待播放完成
            while self.audio_player.get_state() == PlaybackState.PLAYING:
                time.sleep(0.01)
            
            result.end_time = time.time()
            result.duration = result.end_time - result.start_time
            
            # 处理检测结果
            if detection_result:
                result.actual_result = detection_result.get("result", "not_detected")
                result.detection_time = detection_result.get("detection_time", 0.0)
                result.confidence = detection_result.get("confidence", 0.0)
                result.metadata.update(detection_result.get("metadata", {}))
            else:
                result.actual_result = "not_detected"
            
            # 判断测试是否成功
            result.success = (result.actual_result == result.expected_result)
            
            self.logger.info(f"测试结果: {test_case.id} - 期望: {result.expected_result}, 实际: {result.actual_result}, 成功: {result.success}")
            
        except Exception as e:
            result.error_message = str(e)
            result.success = False
            result.end_time = time.time()
            result.duration = result.end_time - result.start_time
            self.logger.error(f"测试执行错误: {e}")
        
        return result
    
    def _collect_test_result(self, test_case: TestCase, result: TestResult) -> Optional[Dict]:
        """
        采集测试结果
        
        Args:
            test_case: 测试用例
            result: 测试结果对象
            
        Returns:
            Optional[Dict]: 检测结果
        """
        method = self.config.result_collection_method
        
        if method == "manual":
            return self._collect_manual_result(test_case)
        elif method == "callback":
            return self._collect_callback_result(test_case)
        elif method == "serial":
            return self._collect_serial_result(test_case)
        elif method == "log":
            return self._collect_log_result(test_case)
        else:
            self.logger.warning(f"未知的结果采集方法: {method}")
            return None
    
    def _collect_manual_result(self, test_case: TestCase) -> Optional[Dict]:
        """手动结果采集（模拟）"""
        # 这里模拟手动输入结果
        # 在实际使用中，可以通过GUI或命令行接口获取用户输入
        
        # 简单模拟：根据期望结果返回结果
        import random
        
        # 模拟检测准确率（90%）
        accuracy = 0.9
        is_correct = random.random() < accuracy
        
        if is_correct:
            actual_result = test_case.expected_result
        else:
            actual_result = "detected" if test_case.expected_result == "not_detected" else "not_detected"
        
        detection_time = random.uniform(0.5, 2.0) if actual_result == "detected" else 0.0
        confidence = random.uniform(0.7, 0.95) if actual_result == "detected" else random.uniform(0.1, 0.3)
        
        return {
            "result": actual_result,
            "detection_time": detection_time,
            "confidence": confidence,
            "metadata": {
                "collection_method": "manual_simulation"
            }
        }
    
    def _collect_callback_result(self, test_case: TestCase) -> Optional[Dict]:
        """回调结果采集"""
        # 等待外部回调提供结果
        test_id = test_case.id
        timeout = self.config.detection_timeout
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            if test_id in self.pending_results:
                result = self.pending_results.pop(test_id)
                return result
            time.sleep(0.01)
        
        # 超时，返回未检测到
        return {
            "result": "not_detected",
            "detection_time": 0.0,
            "confidence": 0.0,
            "metadata": {
                "collection_method": "callback",
                "timeout": True
            }
        }
    
    def _collect_serial_result(self, test_case: TestCase) -> Optional[Dict]:
        """串口结果采集（暂未实现）"""
        self.logger.warning("串口结果采集暂未实现")
        return None
    
    def _collect_log_result(self, test_case: TestCase) -> Optional[Dict]:
        """日志结果采集（暂未实现）"""
        self.logger.warning("日志结果采集暂未实现")
        return None
    
    def submit_result(self, test_case_id: str, result: Dict):
        """
        提交测试结果（用于回调模式）
        
        Args:
            test_case_id: 测试用例ID
            result: 检测结果
        """
        self.pending_results[test_case_id] = result
        self.logger.info(f"收到测试结果: {test_case_id}")
    
    def pause_test(self):
        """暂停测试"""
        if self.state == TestState.RUNNING:
            self._pause_event.set()
            self.state = TestState.PAUSED
            self.logger.info("测试已暂停")
            self._notify_event("test_paused", {})
    
    def resume_test(self):
        """恢复测试"""
        if self.state == TestState.PAUSED:
            self._pause_event.clear()
            self.state = TestState.RUNNING
            self.logger.info("测试已恢复")
            self._notify_event("test_resumed", {})
    
    def stop_test(self):
        """停止测试"""
        if self.state in [TestState.RUNNING, TestState.PAUSED]:
            self._stop_event.set()
            self._pause_event.clear()
            
            # 停止音频播放
            self.audio_player.stop()
            
            # 等待测试线程结束
            if self._test_thread and self._test_thread.is_alive():
                self._test_thread.join(timeout=2.0)
            
            self.state = TestState.CANCELLED
            self.logger.info("测试已停止")
            self._notify_event("test_stopped", {})
    
    def get_progress(self) -> Dict:
        """获取测试进度"""
        return {
            "state": self.state.value,
            "current_test": self.current_test_index,
            "total_tests": self.total_tests,
            "progress": self.current_test_index / self.total_tests if self.total_tests > 0 else 0.0,
            "completed_tests": len(self.test_results),
            "session_id": self.test_session_id
        }
    
    def get_results_summary(self) -> Dict:
        """获取结果摘要"""
        if not self.test_results:
            return {}
        
        total = len(self.test_results)
        successful = sum(1 for r in self.test_results if r.success)
        failed = total - successful
        
        # 按期望结果分类统计
        positive_cases = [r for r in self.test_results if r.expected_result == "detected"]
        negative_cases = [r for r in self.test_results if r.expected_result == "not_detected"]
        
        true_positives = sum(1 for r in positive_cases if r.actual_result == "detected")
        false_negatives = sum(1 for r in positive_cases if r.actual_result == "not_detected")
        true_negatives = sum(1 for r in negative_cases if r.actual_result == "not_detected")
        false_positives = sum(1 for r in negative_cases if r.actual_result == "detected")
        
        # 计算指标
        accuracy = successful / total if total > 0 else 0.0
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        # 计算平均检测时间
        detection_times = [r.detection_time for r in self.test_results if r.actual_result == "detected" and r.detection_time > 0]
        avg_detection_time = sum(detection_times) / len(detection_times) if detection_times else 0.0
        
        return {
            "total_tests": total,
            "successful": successful,
            "failed": failed,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "true_positives": true_positives,
            "false_positives": false_positives,
            "true_negatives": true_negatives,
            "false_negatives": false_negatives,
            "avg_detection_time": avg_detection_time,
            "session_id": self.test_session_id
        }
    
    def export_results(self, output_dir: str) -> str:
        """
        导出测试结果
        
        Args:
            output_dir: 输出目录
            
        Returns:
            str: 结果文件路径
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # 导出详细结果
        results_data = [asdict(result) for result in self.test_results]
        results_file = os.path.join(output_dir, f"{self.test_session_id}_results.json")
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump({
                "session_id": self.test_session_id,
                "config": asdict(self.config),
                "summary": self.get_results_summary(),
                "results": results_data
            }, f, ensure_ascii=False, indent=2)
        
        # 导出CSV格式
        if self.test_results:
            df = pd.DataFrame(results_data)
            csv_file = os.path.join(output_dir, f"{self.test_session_id}_results.csv")
            df.to_csv(csv_file, index=False, encoding='utf-8')
        
        # 导出音频播放事件
        events_file = os.path.join(output_dir, f"{self.test_session_id}_audio_events.json")
        self.audio_player.export_events(events_file)
        
        self.logger.info(f"测试结果导出到: {output_dir}")
        return results_file
    
    def _save_intermediate_results(self):
        """保存中间结果"""
        if self.test_session_id and self.test_results:
            temp_file = f"temp_{self.test_session_id}_results.json"
            try:
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump([asdict(r) for r in self.test_results], f, ensure_ascii=False, indent=2)
            except Exception as e:
                self.logger.error(f"保存中间结果失败: {e}")
    
    def add_event_callback(self, callback: Callable[[str, Dict], None]):
        """
        添加事件回调函数
        
        Args:
            callback: 回调函数，参数为(event_type, data)
        """
        self.event_callbacks.append(callback)
    
    def _notify_event(self, event_type: str, data: Dict):
        """通知事件"""
        for callback in self.event_callbacks:
            try:
                callback(event_type, data)
            except Exception as e:
                self.logger.error(f"事件回调错误: {e}")
    
    def _on_audio_event(self, event: PlaybackEvent):
        """音频事件处理"""
        self._notify_event("audio_event", {
            "timestamp": event.timestamp,
            "event_type": event.event_type,
            "file_path": event.file_path,
            "position": event.position
        })


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="测试控制器测试")
    parser.add_argument("--test-file", type=str, required=True, help="测试用例文件")
    parser.add_argument("--output-dir", type=str, default="test_results", help="输出目录")
    parser.add_argument("--method", type=str, default="manual", choices=["manual", "callback"], help="结果采集方法")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建测试配置
    config = TestConfig(
        result_collection_method=args.method,
        inter_test_delay=0.5,
        detection_timeout=3.0
    )
    
    # 创建测试控制器
    controller = TestController(config)
    
    # 添加事件回调
    def on_event(event_type, data):
        print(f"事件: {event_type} - {data}")
    
    controller.add_event_callback(on_event)
    
    # 加载测试用例
    if not controller.load_test_cases(args.test_file):
        print("加载测试用例失败")
        return
    
    # 开始测试
    print("开始测试...")
    if controller.start_test():
        # 等待测试完成
        while controller.state in [TestState.RUNNING, TestState.PAUSED]:
            progress = controller.get_progress()
            print(f"进度: {progress['progress']*100:.1f}% ({progress['current_test']}/{progress['total_tests']})")
            time.sleep(1.0)
        
        # 显示结果
        summary = controller.get_results_summary()
        print(f"\n测试完成:")
        print(f"  总测试数: {summary['total_tests']}")
        print(f"  成功: {summary['successful']}")
        print(f"  失败: {summary['failed']}")
        print(f"  准确率: {summary['accuracy']*100:.1f}%")
        print(f"  精确率: {summary['precision']*100:.1f}%")
        print(f"  召回率: {summary['recall']*100:.1f}%")
        print(f"  F1分数: {summary['f1_score']*100:.1f}%")
        
        # 导出结果
        results_file = controller.export_results(args.output_dir)
        print(f"结果文件: {results_file}")
    else:
        print("测试启动失败")


if __name__ == "__main__":
    main()