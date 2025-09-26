"""
日志管理模块

提供统一的日志配置和管理功能
"""

import os
import logging
import logging.handlers
from typing import Optional, Dict, Any
from pathlib import Path
import sys
from datetime import datetime


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""
    
    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
        'RESET': '\033[0m'      # 重置
    }
    
    def format(self, record):
        # 添加颜色
        if hasattr(record, 'levelname') and record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)


class Logger:
    """日志管理器"""
    
    def __init__(self, name: str = "kws_utils", config: Optional[Dict[str, Any]] = None):
        """
        初始化日志管理器
        
        Args:
            name: 日志器名称
            config: 日志配置
        """
        self.name = name
        self.config = config or self._get_default_config()
        self.logger = None
        self._setup_logger()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认日志配置"""
        return {
            'level': 'INFO',
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'date_format': '%Y-%m-%d %H:%M:%S',
            'file_handler': True,
            'console_handler': True,
            'max_file_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5,
            'logs_dir': 'logs',
            'colored_console': True
        }
    
    def _setup_logger(self):
        """设置日志器"""
        try:
            # 创建日志器
            self.logger = logging.getLogger(self.name)
            self.logger.setLevel(getattr(logging, self.config['level'].upper()))
            
            # 清除现有处理器
            self.logger.handlers.clear()
            
            # 创建格式化器
            formatter = logging.Formatter(
                self.config['format'],
                datefmt=self.config.get('date_format', '%Y-%m-%d %H:%M:%S')
            )
            
            # 控制台处理器
            if self.config.get('console_handler', True):
                console_handler = logging.StreamHandler(sys.stdout)
                
                if self.config.get('colored_console', True):
                    colored_formatter = ColoredFormatter(
                        self.config['format'],
                        datefmt=self.config.get('date_format', '%Y-%m-%d %H:%M:%S')
                    )
                    console_handler.setFormatter(colored_formatter)
                else:
                    console_handler.setFormatter(formatter)
                
                self.logger.addHandler(console_handler)
            
            # 文件处理器
            if self.config.get('file_handler', True):
                logs_dir = self.config.get('logs_dir', 'logs')
                os.makedirs(logs_dir, exist_ok=True)
                
                log_file = os.path.join(logs_dir, f"{self.name}.log")
                
                # 使用RotatingFileHandler进行日志轮转
                file_handler = logging.handlers.RotatingFileHandler(
                    log_file,
                    maxBytes=self.config.get('max_file_size', 10 * 1024 * 1024),
                    backupCount=self.config.get('backup_count', 5),
                    encoding='utf-8'
                )
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)
            
            # 防止日志重复
            self.logger.propagate = False
            
        except Exception as e:
            print(f"设置日志器失败: {str(e)}")
            # 创建基本的日志器
            self.logger = logging.getLogger(self.name)
            self.logger.setLevel(logging.INFO)
            
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(console_handler)
    
    def get_logger(self) -> logging.Logger:
        """获取日志器实例"""
        return self.logger
    
    def debug(self, message: str, *args, **kwargs):
        """记录调试信息"""
        self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """记录信息"""
        self.logger.info(message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """记录警告"""
        self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """记录错误"""
        self.logger.error(message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """记录严重错误"""
        self.logger.critical(message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """记录异常信息"""
        self.logger.exception(message, *args, **kwargs)
    
    def set_level(self, level: str):
        """设置日志级别"""
        try:
            self.logger.setLevel(getattr(logging, level.upper()))
            self.config['level'] = level.upper()
            self.info(f"日志级别已设置为: {level.upper()}")
        except AttributeError:
            self.error(f"无效的日志级别: {level}")
    
    def add_file_handler(self, file_path: str, level: Optional[str] = None):
        """添加文件处理器"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # 创建文件处理器
            file_handler = logging.handlers.RotatingFileHandler(
                file_path,
                maxBytes=self.config.get('max_file_size', 10 * 1024 * 1024),
                backupCount=self.config.get('backup_count', 5),
                encoding='utf-8'
            )
            
            # 设置级别
            if level:
                file_handler.setLevel(getattr(logging, level.upper()))
            
            # 设置格式
            formatter = logging.Formatter(
                self.config['format'],
                datefmt=self.config.get('date_format', '%Y-%m-%d %H:%M:%S')
            )
            file_handler.setFormatter(formatter)
            
            # 添加到日志器
            self.logger.addHandler(file_handler)
            self.info(f"添加文件处理器: {file_path}")
            
        except Exception as e:
            self.error(f"添加文件处理器失败: {str(e)}")
    
    def create_child_logger(self, child_name: str) -> 'Logger':
        """创建子日志器"""
        full_name = f"{self.name}.{child_name}"
        child_config = self.config.copy()
        return Logger(full_name, child_config)
    
    def log_performance(self, operation: str, duration: float, **kwargs):
        """记录性能信息"""
        extra_info = " ".join([f"{k}={v}" for k, v in kwargs.items()])
        message = f"性能统计 - {operation}: {duration:.3f}s"
        if extra_info:
            message += f" ({extra_info})"
        self.info(message)
    
    def log_system_info(self):
        """记录系统信息"""
        import platform
        import psutil
        
        self.info("=== 系统信息 ===")
        self.info(f"操作系统: {platform.system()} {platform.release()}")
        self.info(f"Python版本: {platform.python_version()}")
        self.info(f"CPU核心数: {psutil.cpu_count()}")
        self.info(f"内存总量: {psutil.virtual_memory().total / (1024**3):.1f}GB")
        self.info(f"可用内存: {psutil.virtual_memory().available / (1024**3):.1f}GB")
        self.info("================")
    
    def create_session_log(self, session_id: Optional[str] = None) -> str:
        """创建会话日志文件"""
        try:
            if not session_id:
                session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            logs_dir = self.config.get('logs_dir', 'logs')
            session_dir = os.path.join(logs_dir, 'sessions')
            os.makedirs(session_dir, exist_ok=True)
            
            session_log_file = os.path.join(session_dir, f"session_{session_id}.log")
            self.add_file_handler(session_log_file)
            
            self.info(f"创建会话日志: {session_log_file}")
            return session_log_file
            
        except Exception as e:
            self.error(f"创建会话日志失败: {str(e)}")
            return ""


# 全局日志器实例
_global_logger = None


def get_logger(name: str = "kws_utils", config: Optional[Dict[str, Any]] = None) -> Logger:
    """
    获取日志器实例
    
    Args:
        name: 日志器名称
        config: 日志配置
        
    Returns:
        Logger实例
    """
    global _global_logger
    
    if _global_logger is None or _global_logger.name != name:
        _global_logger = Logger(name, config)
    
    return _global_logger


def setup_logging(config: Dict[str, Any]):
    """
    设置全局日志配置
    
    Args:
        config: 日志配置
    """
    global _global_logger
    _global_logger = Logger("kws_utils", config)


def setup_logger(name: str = "kws_utils", 
                 level: str = "INFO", 
                 log_file: Optional[str] = None,
                 console: bool = True,
                 colored: bool = True) -> Logger:
    """
    设置并返回日志器实例（兼容函数）
    
    Args:
        name: 日志器名称
        level: 日志级别
        log_file: 日志文件路径
        console: 是否输出到控制台
        colored: 是否使用彩色输出
        
    Returns:
        Logger实例
    """
    config = {
        'level': level,
        'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        'date_format': '%Y-%m-%d %H:%M:%S',
        'file_handler': log_file is not None,
        'console_handler': console,
        'colored_console': colored,
        'logs_dir': 'logs' if log_file is None else os.path.dirname(log_file) or 'logs'
    }
    
    logger = Logger(name, config)
    
    # 如果指定了日志文件，添加文件处理器
    if log_file:
        logger.add_file_handler(log_file)
    
    return logger


class LogContext:
    """日志上下文管理器"""
    
    def __init__(self, logger: Logger, operation: str, level: str = "INFO"):
        """
        初始化日志上下文
        
        Args:
            logger: 日志器实例
            operation: 操作名称
            level: 日志级别
        """
        self.logger = logger
        self.operation = operation
        self.level = level.upper()
        self.start_time = None
    
    def __enter__(self):
        """进入上下文"""
        import time
        self.start_time = time.time()
        
        log_method = getattr(self.logger, self.level.lower())
        log_method(f"开始 {self.operation}")
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文"""
        import time
        duration = time.time() - self.start_time
        
        log_method = getattr(self.logger, self.level.lower())
        
        if exc_type is None:
            log_method(f"完成 {self.operation} (耗时: {duration:.3f}s)")
        else:
            self.logger.error(f"失败 {self.operation} (耗时: {duration:.3f}s): {str(exc_val)}")
        
        return False  # 不抑制异常


def main():
    """测试函数"""
    # 创建日志器
    logger = get_logger("test_logger")
    
    # 测试不同级别的日志
    logger.debug("这是调试信息")
    logger.info("这是普通信息")
    logger.warning("这是警告信息")
    logger.error("这是错误信息")
    logger.critical("这是严重错误信息")
    
    # 测试性能日志
    logger.log_performance("测试操作", 1.234, samples=100, accuracy=0.95)
    
    # 测试上下文管理器
    with LogContext(logger, "测试操作"):
        import time
        time.sleep(0.1)
        logger.info("执行测试操作中...")
    
    # 创建子日志器
    child_logger = logger.create_child_logger("子模块")
    child_logger.info("这是子模块的日志")
    
    print("日志模块测试完成")


if __name__ == "__main__":
    main()