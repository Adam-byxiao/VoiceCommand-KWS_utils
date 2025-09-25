#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试调度器模块
==============

用于管理和调度多个KWS测试任务，包括：
- 测试任务队列管理
- 批量测试执行
- 测试计划调度
- 资源管理和优化
"""

import os
import time
import json
import logging
import threading
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timedelta
from queue import Queue, Empty, PriorityQueue
import uuid

from .test_controller import TestController, TestConfig, TestState


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 3
    NORMAL = 2
    HIGH = 1
    URGENT = 0


class TaskState(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class TestTask:
    """测试任务"""
    id: str
    name: str
    test_file: str
    config: TestConfig
    priority: TaskPriority = TaskPriority.NORMAL
    scheduled_time: Optional[datetime] = None
    max_retries: int = 3
    retry_count: int = 0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def __lt__(self, other):
        """用于优先级队列排序"""
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.scheduled_time < other.scheduled_time if self.scheduled_time and other.scheduled_time else True


@dataclass
class TaskResult:
    """任务结果"""
    task_id: str
    task_name: str
    state: TaskState
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: float = 0.0
    test_results: Dict[str, Any] = None
    error_message: str = ""
    retry_count: int = 0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.test_results is None:
            self.test_results = {}
        if self.metadata is None:
            self.metadata = {}


@dataclass
class SchedulerConfig:
    """调度器配置"""
    max_concurrent_tasks: int = 1  # 最大并发任务数
    task_timeout: float = 3600.0  # 任务超时时间（秒）
    retry_delay: float = 60.0  # 重试延迟（秒）
    auto_cleanup: bool = True  # 自动清理完成的任务
    cleanup_interval: float = 300.0  # 清理间隔（秒）
    save_results: bool = True  # 保存结果
    results_dir: str = "scheduler_results"  # 结果目录


class TestScheduler:
    """测试调度器主类"""
    
    def __init__(self, config: Optional[SchedulerConfig] = None):
        """
        初始化测试调度器
        
        Args:
            config: 调度器配置
        """
        self.config = config or SchedulerConfig()
        self.logger = logging.getLogger(__name__)
        
        # 任务管理
        self.task_queue = PriorityQueue()
        self.running_tasks = {}  # task_id -> (task, controller, thread)
        self.completed_tasks = {}  # task_id -> TaskResult
        self.task_history = []  # 所有任务历史
        
        # 调度器状态
        self.is_running = False
        self.scheduler_thread = None
        self.cleanup_thread = None
        
        # 事件回调
        self.event_callbacks = []
        
        # 控制事件
        self._stop_event = threading.Event()
        
        # 创建结果目录
        if self.config.save_results:
            os.makedirs(self.config.results_dir, exist_ok=True)
    
    def add_task(self, task: TestTask) -> str:
        """
        添加测试任务
        
        Args:
            task: 测试任务
            
        Returns:
            str: 任务ID
        """
        if not task.id:
            task.id = str(uuid.uuid4())
        
        # 验证任务
        if not os.path.exists(task.test_file):
            self.logger.error(f"测试文件不存在: {task.test_file}")
            return ""
        
        # 添加到队列
        self.task_queue.put(task)
        
        self.logger.info(f"任务已添加: {task.id} - {task.name}")
        self._notify_event("task_added", {"task": asdict(task)})
        
        return task.id
    
    def create_task(self, 
                   name: str,
                   test_file: str,
                   config: Optional[TestConfig] = None,
                   priority: TaskPriority = TaskPriority.NORMAL,
                   scheduled_time: Optional[datetime] = None,
                   metadata: Optional[Dict] = None) -> str:
        """
        创建并添加测试任务
        
        Args:
            name: 任务名称
            test_file: 测试文件路径
            config: 测试配置
            priority: 任务优先级
            scheduled_time: 计划执行时间
            metadata: 元数据
            
        Returns:
            str: 任务ID
        """
        task = TestTask(
            id=str(uuid.uuid4()),
            name=name,
            test_file=test_file,
            config=config or TestConfig(),
            priority=priority,
            scheduled_time=scheduled_time,
            metadata=metadata or {}
        )
        
        return self.add_task(task)
    
    def start_scheduler(self):
        """启动调度器"""
        if self.is_running:
            self.logger.warning("调度器已在运行")
            return
        
        self.is_running = True
        self._stop_event.clear()
        
        # 启动调度线程
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop)
        self.scheduler_thread.start()
        
        # 启动清理线程
        if self.config.auto_cleanup:
            self.cleanup_thread = threading.Thread(target=self._cleanup_loop)
            self.cleanup_thread.start()
        
        self.logger.info("测试调度器已启动")
        self._notify_event("scheduler_started", {})
    
    def stop_scheduler(self):
        """停止调度器"""
        if not self.is_running:
            return
        
        self.is_running = False
        self._stop_event.set()
        
        # 停止所有运行中的任务
        for task_id, (task, controller, thread) in self.running_tasks.items():
            self.logger.info(f"停止任务: {task_id}")
            controller.stop_test()
        
        # 等待线程结束
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5.0)
        
        if self.cleanup_thread and self.cleanup_thread.is_alive():
            self.cleanup_thread.join(timeout=2.0)
        
        self.logger.info("测试调度器已停止")
        self._notify_event("scheduler_stopped", {})
    
    def _scheduler_loop(self):
        """调度器主循环"""
        while self.is_running and not self._stop_event.is_set():
            try:
                # 检查是否可以启动新任务
                if len(self.running_tasks) < self.config.max_concurrent_tasks:
                    # 获取下一个任务
                    task = self._get_next_task()
                    if task:
                        self._start_task(task)
                
                # 检查运行中的任务
                self._check_running_tasks()
                
                # 短暂休眠
                time.sleep(1.0)
                
            except Exception as e:
                self.logger.error(f"调度器循环错误: {e}")
                time.sleep(5.0)
    
    def _get_next_task(self) -> Optional[TestTask]:
        """获取下一个要执行的任务"""
        try:
            # 从队列中获取任务
            task = self.task_queue.get_nowait()
            
            # 检查是否到了执行时间
            if task.scheduled_time and task.scheduled_time > datetime.now():
                # 还没到时间，重新放回队列
                self.task_queue.put(task)
                return None
            
            return task
            
        except Empty:
            return None
    
    def _start_task(self, task: TestTask):
        """启动任务"""
        try:
            self.logger.info(f"启动任务: {task.id} - {task.name}")
            
            # 创建测试控制器
            controller = TestController(task.config)
            
            # 添加事件回调
            def on_test_event(event_type, data):
                self._notify_event("task_event", {
                    "task_id": task.id,
                    "event_type": event_type,
                    "data": data
                })
            
            controller.add_event_callback(on_test_event)
            
            # 加载测试用例
            if not controller.load_test_cases(task.test_file):
                self._handle_task_failure(task, "加载测试用例失败")
                return
            
            # 启动测试线程
            test_thread = threading.Thread(
                target=self._run_task,
                args=(task, controller)
            )
            test_thread.start()
            
            # 记录运行中的任务
            self.running_tasks[task.id] = (task, controller, test_thread)
            
            # 创建任务结果
            result = TaskResult(
                task_id=task.id,
                task_name=task.name,
                state=TaskState.RUNNING,
                start_time=datetime.now(),
                retry_count=task.retry_count
            )
            self.completed_tasks[task.id] = result
            
            self._notify_event("task_started", {"task": asdict(task)})
            
        except Exception as e:
            self.logger.error(f"启动任务失败: {e}")
            self._handle_task_failure(task, str(e))
    
    def _run_task(self, task: TestTask, controller: TestController):
        """运行任务（在单独线程中）"""
        try:
            # 启动测试
            session_id = f"{task.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            if not controller.start_test(session_id):
                self._handle_task_failure(task, "启动测试失败")
                return
            
            # 等待测试完成
            start_time = time.time()
            while controller.state in [TestState.RUNNING, TestState.PAUSED]:
                # 检查超时
                if time.time() - start_time > self.config.task_timeout:
                    controller.stop_test()
                    self._handle_task_failure(task, "任务超时")
                    return
                
                # 检查停止信号
                if self._stop_event.is_set():
                    controller.stop_test()
                    self._handle_task_cancellation(task)
                    return
                
                time.sleep(1.0)
            
            # 处理测试结果
            if controller.state == TestState.COMPLETED:
                self._handle_task_completion(task, controller)
            elif controller.state == TestState.FAILED:
                self._handle_task_failure(task, "测试执行失败")
            elif controller.state == TestState.CANCELLED:
                self._handle_task_cancellation(task)
            
        except Exception as e:
            self.logger.error(f"任务执行错误: {e}")
            self._handle_task_failure(task, str(e))
    
    def _handle_task_completion(self, task: TestTask, controller: TestController):
        """处理任务完成"""
        try:
            # 获取测试结果
            summary = controller.get_results_summary()
            
            # 保存结果
            if self.config.save_results:
                output_dir = os.path.join(self.config.results_dir, task.id)
                controller.export_results(output_dir)
            
            # 更新任务结果
            result = self.completed_tasks[task.id]
            result.state = TaskState.COMPLETED
            result.end_time = datetime.now()
            result.duration = (result.end_time - result.start_time).total_seconds()
            result.test_results = summary
            
            # 从运行列表中移除
            if task.id in self.running_tasks:
                del self.running_tasks[task.id]
            
            self.logger.info(f"任务完成: {task.id} - {task.name}")
            self._notify_event("task_completed", {
                "task": asdict(task),
                "result": asdict(result)
            })
            
        except Exception as e:
            self.logger.error(f"处理任务完成错误: {e}")
    
    def _handle_task_failure(self, task: TestTask, error_message: str):
        """处理任务失败"""
        try:
            # 检查是否需要重试
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                
                # 延迟后重新添加到队列
                retry_time = datetime.now() + timedelta(seconds=self.config.retry_delay)
                task.scheduled_time = retry_time
                
                self.task_queue.put(task)
                
                self.logger.info(f"任务将重试: {task.id} - 第{task.retry_count}次重试")
                self._notify_event("task_retry_scheduled", {
                    "task": asdict(task),
                    "retry_time": retry_time.isoformat()
                })
            else:
                # 标记为失败
                result = self.completed_tasks.get(task.id)
                if result:
                    result.state = TaskState.FAILED
                    result.end_time = datetime.now()
                    if result.start_time:
                        result.duration = (result.end_time - result.start_time).total_seconds()
                    result.error_message = error_message
                
                self.logger.error(f"任务失败: {task.id} - {error_message}")
                self._notify_event("task_failed", {
                    "task": asdict(task),
                    "error": error_message
                })
            
            # 从运行列表中移除
            if task.id in self.running_tasks:
                del self.running_tasks[task.id]
                
        except Exception as e:
            self.logger.error(f"处理任务失败错误: {e}")
    
    def _handle_task_cancellation(self, task: TestTask):
        """处理任务取消"""
        try:
            result = self.completed_tasks.get(task.id)
            if result:
                result.state = TaskState.CANCELLED
                result.end_time = datetime.now()
                if result.start_time:
                    result.duration = (result.end_time - result.start_time).total_seconds()
            
            # 从运行列表中移除
            if task.id in self.running_tasks:
                del self.running_tasks[task.id]
            
            self.logger.info(f"任务已取消: {task.id}")
            self._notify_event("task_cancelled", {"task": asdict(task)})
            
        except Exception as e:
            self.logger.error(f"处理任务取消错误: {e}")
    
    def _check_running_tasks(self):
        """检查运行中的任务"""
        completed_tasks = []
        
        for task_id, (task, controller, thread) in self.running_tasks.items():
            if not thread.is_alive():
                completed_tasks.append(task_id)
        
        # 清理已完成的任务
        for task_id in completed_tasks:
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
    
    def _cleanup_loop(self):
        """清理循环"""
        while self.is_running and not self._stop_event.is_set():
            try:
                self._cleanup_completed_tasks()
                time.sleep(self.config.cleanup_interval)
            except Exception as e:
                self.logger.error(f"清理循环错误: {e}")
    
    def _cleanup_completed_tasks(self):
        """清理已完成的任务"""
        # 这里可以实现清理逻辑，比如删除旧的结果文件等
        # 目前只是记录日志
        completed_count = len([r for r in self.completed_tasks.values() 
                              if r.state in [TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED]])
        
        if completed_count > 0:
            self.logger.debug(f"已完成任务数: {completed_count}")
    
    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 取消是否成功
        """
        # 检查是否在运行中
        if task_id in self.running_tasks:
            task, controller, thread = self.running_tasks[task_id]
            controller.stop_test()
            self.logger.info(f"取消运行中的任务: {task_id}")
            return True
        
        # 检查是否在队列中
        # 注意：PriorityQueue 不支持直接删除，这里需要特殊处理
        # 简单的方法是标记任务为取消状态
        if task_id in self.completed_tasks:
            result = self.completed_tasks[task_id]
            if result.state == TaskState.PENDING:
                result.state = TaskState.CANCELLED
                self.logger.info(f"取消待执行的任务: {task_id}")
                return True
        
        return False
    
    def get_status(self) -> Dict:
        """获取调度器状态"""
        pending_count = self.task_queue.qsize()
        running_count = len(self.running_tasks)
        completed_count = len([r for r in self.completed_tasks.values() 
                              if r.state in [TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED]])
        
        return {
            "is_running": self.is_running,
            "pending_tasks": pending_count,
            "running_tasks": running_count,
            "completed_tasks": completed_count,
            "total_tasks": pending_count + running_count + completed_count,
            "max_concurrent": self.config.max_concurrent_tasks
        }
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        if task_id in self.completed_tasks:
            result = self.completed_tasks[task_id]
            return asdict(result)
        return None
    
    def list_tasks(self, state_filter: Optional[TaskState] = None) -> List[Dict]:
        """列出任务"""
        tasks = []
        
        for result in self.completed_tasks.values():
            if state_filter is None or result.state == state_filter:
                tasks.append(asdict(result))
        
        return tasks
    
    def add_event_callback(self, callback: Callable[[str, Dict], None]):
        """添加事件回调函数"""
        self.event_callbacks.append(callback)
    
    def _notify_event(self, event_type: str, data: Dict):
        """通知事件"""
        for callback in self.event_callbacks:
            try:
                callback(event_type, data)
            except Exception as e:
                self.logger.error(f"事件回调错误: {e}")


def main():
    """测试函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="测试调度器测试")
    parser.add_argument("--test-files", type=str, nargs="+", required=True, help="测试文件列表")
    parser.add_argument("--output-dir", type=str, default="scheduler_test", help="输出目录")
    parser.add_argument("--max-concurrent", type=int, default=1, help="最大并发数")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建调度器配置
    config = SchedulerConfig(
        max_concurrent_tasks=args.max_concurrent,
        results_dir=args.output_dir,
        task_timeout=300.0
    )
    
    # 创建调度器
    scheduler = TestScheduler(config)
    
    # 添加事件回调
    def on_event(event_type, data):
        print(f"事件: {event_type}")
        if event_type in ["task_completed", "task_failed"]:
            print(f"  任务: {data.get('task', {}).get('name', 'Unknown')}")
    
    scheduler.add_event_callback(on_event)
    
    # 添加测试任务
    for i, test_file in enumerate(args.test_files):
        task_id = scheduler.create_task(
            name=f"Test_{i+1}",
            test_file=test_file,
            priority=TaskPriority.NORMAL
        )
        print(f"添加任务: {task_id} - {test_file}")
    
    # 启动调度器
    print("启动调度器...")
    scheduler.start_scheduler()
    
    try:
        # 等待所有任务完成
        while True:
            status = scheduler.get_status()
            print(f"状态: 待执行={status['pending_tasks']}, 运行中={status['running_tasks']}, 已完成={status['completed_tasks']}")
            
            if status['pending_tasks'] == 0 and status['running_tasks'] == 0:
                break
            
            time.sleep(5.0)
        
        print("所有任务完成")
        
        # 显示结果
        tasks = scheduler.list_tasks()
        for task in tasks:
            print(f"任务: {task['task_name']} - 状态: {task['state']} - 时长: {task['duration']:.1f}s")
    
    except KeyboardInterrupt:
        print("用户中断")
    
    finally:
        # 停止调度器
        scheduler.stop_scheduler()


if __name__ == "__main__":
    main()