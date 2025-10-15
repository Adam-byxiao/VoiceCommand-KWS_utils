"""
改进的RIR（房间脉冲响应）处理器
支持按房间大小和类型选择，以及合成RIR生成
"""

import os
import json
import logging
import random
import numpy as np
import soundfile as sf
import librosa
from typing import List, Dict, Optional, Tuple, Union
from pathlib import Path
from dataclasses import dataclass
from scipy import signal

# 尝试导入pyroomacoustics用于合成RIR
try:
    import pyroomacoustics as pra
    PYROOMACOUSTICS_AVAILABLE = True
except ImportError:
    PYROOMACOUSTICS_AVAILABLE = False
    logging.warning("pyroomacoustics库未安装，合成RIR功能将不可用")


@dataclass
class RIRConfig:
    """RIR配置类"""
    rir_dir: Optional[str] = None
    room_sizes: List[str] = None  # ["small", "medium", "large"]
    rir_types: List[str] = None   # ["real_rirs", "simulated_rirs"]
    sample_rate: int = 16000
    
    # RIR应用参数
    rir_probability: float = 0.3
    wet_level: float = 0.5  # 混响强度
    
    # 合成RIR参数
    enable_synthetic_rir: bool = True
    synthetic_rir_count: int = 15  # 每种房间类型生成的合成RIR数量
    
    def __post_init__(self):
        if self.room_sizes is None:
            self.room_sizes = ["small", "medium", "large"]
        if self.rir_types is None:
            self.rir_types = ["simulated_rirs"]
        
        # 将相对路径转换为绝对路径
        if self.rir_dir is not None:
            self.rir_dir = os.path.abspath(self.rir_dir)


class RIRProcessor:
    """改进的RIR处理器"""
    
    def __init__(self, config: Optional[RIRConfig] = None):
        self.config = config or RIRConfig()
        self.logger = logging.getLogger(__name__)
        
        # RIR文件存储
        self.rir_files = {
            "small": [],
            "medium": [],
            "large": [],
            "all": []
        }
        
        # 合成RIR存储
        self.synthetic_rirs = {
            "small": [],
            "medium": [],
            "large": []
        }
        
        # 房间信息存储
        self.room_info = {}
        
        # 初始化
        self._load_rir_files()
        if self.config.enable_synthetic_rir:
            self._generate_synthetic_rirs()
    
    def _load_rir_files(self):
        """加载RIR文件"""
        if not self.config.rir_dir or not os.path.exists(self.config.rir_dir):
            self.logger.warning(f"RIR目录不存在: {self.config.rir_dir}")
            return
        
        try:
            # 加载不同房间大小的RIR文件
            for room_size in ["small", "medium", "large"]:
                room_dir = os.path.join(self.config.rir_dir, f"{room_size}room")
                if os.path.exists(room_dir):
                    self._load_room_rirs(room_dir, room_size)
                    self._load_room_info(room_dir, room_size)
            
            # 统计总数
            total_rirs = sum(len(files) for files in self.rir_files.values() if isinstance(files, list))
            self.logger.info(f"总共加载真实RIR文件: {total_rirs}")
            
            if total_rirs == 0:
                self.logger.warning("未找到任何真实RIR文件，将仅使用合成RIR")
            
        except Exception as e:
            self.logger.error(f"加载RIR文件失败: {e}")
    
    def _load_room_rirs(self, room_dir: str, room_size: str):
        """加载特定房间大小的RIR文件"""
        try:
            rir_list_file = os.path.join(room_dir, "rir_list")
            
            if os.path.exists(rir_list_file):
                # 从rir_list文件加载
                loaded_count = self._load_from_rir_list(rir_list_file, room_size)
                self.logger.info(f"从rir_list加载{room_size}房间RIR: {loaded_count}个")
            else:
                # 直接扫描目录
                loaded_count = self._scan_directory_for_rirs(room_dir, room_size)
                self.logger.info(f"从目录扫描加载{room_size}房间RIR: {loaded_count}个")
        except Exception as e:
            self.logger.error(f"加载{room_size}房间RIR时出错: {e}")
    
    def _load_from_rir_list(self, rir_list_file: str, room_size: str) -> int:
        """从rir_list文件加载RIR路径，返回加载的文件数量"""
        loaded_count = 0
        try:
            with open(rir_list_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            rir_dir = os.path.dirname(rir_list_file)
            
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                # 解析rir_list行格式: --rir-id ID --room-id ROOM_ID PATH
                # 提取实际的文件路径（最后一个部分）
                parts = line.split()
                if len(parts) < 3:
                    continue
                
                # 找到文件路径（通常是最后一个不以--开头的部分）
                file_path = None
                for part in reversed(parts):
                    if not part.startswith('--') and (part.endswith('.wav') or part.endswith('.flac')):
                        file_path = part
                        break
                
                if not file_path:
                    continue
                
                if room_size not in self.rir_files:
                    self.rir_files[room_size] = []
                
                # 处理RIRS_NOISES路径前缀，映射到实际结构
                if file_path.startswith('RIRS_NOISES/'):
                    # 解析路径: RIRS_NOISES/simulated_rirs/largeroom/Room001/Room001-00001.wav
                    # 映射到实际结构: largeroom/Room001/Room001-00001.wav
                    path_parts = file_path.split('/')
                    if len(path_parts) >= 4 and path_parts[1] == 'simulated_rirs':
                        # 提取房间类型、房间名和文件名
                        room_type = path_parts[2]  # smallroom, mediumroom, largeroom
                        room_name = path_parts[3]  # Room001, Room002, etc.
                        file_name = path_parts[4]  # Room001-00001.wav
                        
                        # 映射到实际目录结构
                        mapped_path = os.path.join(self.config.rir_dir, room_type, room_name, file_name)
                        # 规范化路径分隔符
                        mapped_path = os.path.normpath(mapped_path)
                        self.rir_files[room_size].append(mapped_path)
                        loaded_count += 1
                    else:
                        # 其他RIRS_NOISES路径，直接映射
                        relative_path = file_path.replace('RIRS_NOISES/', '')
                        mapped_path = os.path.join(self.config.rir_dir, relative_path)
                        mapped_path = os.path.normpath(mapped_path)
                        self.rir_files[room_size].append(mapped_path)
                        loaded_count += 1
                else:
                    # 直接使用原始路径
                    full_path = os.path.join(self.config.rir_dir, file_path)
                    full_path = os.path.normpath(full_path)
                    self.rir_files[room_size].append(full_path)
                    loaded_count += 1
                    
        except Exception as e:
            self.logger.error(f"读取rir_list文件失败: {e}")
        
        return loaded_count
    
    def _scan_directory_for_rirs(self, room_dir: str, room_size: str):
        """扫描目录查找RIR文件"""
        try:
            for root, dirs, files in os.walk(room_dir):
                for file in files:
                    if file.lower().endswith(('.wav', '.flac')):
                        file_path = os.path.join(root, file)
                        self.rir_files[room_size].append(file_path)
                        self.rir_files["all"].append(file_path)
            
            self.logger.info(f"扫描目录加载{room_size}房间RIR: {len(self.rir_files[room_size])}")
            
        except Exception as e:
            self.logger.error(f"扫描目录失败: {e}")
    
    def _load_room_info(self, room_dir: str, room_size: str):
        """加载房间信息"""
        room_info_file = os.path.join(room_dir, "room_info")
        
        if not os.path.exists(room_info_file):
            return
        
        try:
            with open(room_info_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        parts = line.split()
                        if len(parts) >= 8:
                            room_name = parts[0]
                            room_info = {
                                "length": float(parts[1]),
                                "width": float(parts[2]),
                                "height": float(parts[3]),
                                "receiver_x": float(parts[4]),
                                "receiver_y": float(parts[5]),
                                "receiver_z": float(parts[6]),
                                "absorption": float(parts[7]),
                                "size": room_size
                            }
                            self.room_info[room_name] = room_info
            
            self.logger.info(f"加载{room_size}房间信息: {len([r for r in self.room_info.values() if r['size'] == room_size])}")
            
        except Exception as e:
            self.logger.error(f"加载房间信息失败: {e}")
    
    def _generate_synthetic_rirs(self):
        """生成合成RIR"""
        try:
            # 为每种房间大小生成合成RIR
            room_configs = {
                "small": {"rt60_range": (0.1, 0.3), "room_size_range": (2, 8)},
                "medium": {"rt60_range": (0.3, 0.6), "room_size_range": (8, 20)},
                "large": {"rt60_range": (0.6, 1.2), "room_size_range": (20, 40)}
            }
            
            for room_size, config in room_configs.items():
                for _ in range(self.config.synthetic_rir_count):
                    rir = self._create_synthetic_rir(
                        rt60_range=config["rt60_range"],
                        room_size_range=config["room_size_range"]
                    )
                    self.synthetic_rirs[room_size].append(rir)
            
            total_synthetic = sum(len(rirs) for rirs in self.synthetic_rirs.values())
            self.logger.info(f"生成合成RIR总数: {total_synthetic}")
            
        except Exception as e:
            self.logger.error(f"生成合成RIR失败: {e}")
    
    def _create_synthetic_rir(self, rt60_range: Tuple[float, float], 
                            room_size_range: Tuple[float, float]) -> np.ndarray:
        """创建单个合成RIR"""
        # 随机参数
        rt60 = random.uniform(*rt60_range)
        room_size = random.uniform(*room_size_range)
        
        # RIR长度（基于RT60）
        duration = min(rt60 * 3, 2.0)  # 最大2秒
        length = int(duration * self.config.sample_rate)
        
        # 时间轴
        t = np.arange(length) / self.config.sample_rate
        
        # 指数衰减包络
        decay = np.exp(-6.91 * t / rt60)  # -60dB衰减
        
        # 基础噪声
        noise = np.random.normal(0, 1, length)
        
        # 应用衰减
        rir = noise * decay
        
        # 添加直达声
        rir[0] = 1.0
        
        # 添加早期反射
        num_reflections = random.randint(3, 8)
        for _ in range(num_reflections):
            delay = random.uniform(0.005, 0.05)  # 5-50ms
            delay_samples = int(delay * self.config.sample_rate)
            if delay_samples < length:
                amplitude = random.uniform(0.1, 0.5) * np.exp(-delay * 10)
                rir[delay_samples] += amplitude
        
        # 归一化
        rir = rir / np.max(np.abs(rir))
        
        return rir.astype(np.float32)
    
    def get_available_room_sizes(self) -> List[str]:
        """获取可用的房间大小"""
        available = []
        for size in ["small", "medium", "large"]:
            if (self.rir_files[size] or 
                (self.config.enable_synthetic_rir and self.synthetic_rirs[size])):
                available.append(size)
        return available
    
    def get_rir_count(self, room_size: str = "all") -> int:
        """获取RIR数量"""
        real_count = len(self.rir_files.get(room_size, []))
        synthetic_count = len(self.synthetic_rirs.get(room_size, [])) if room_size != "all" else 0
        
        if room_size == "all":
            synthetic_count = sum(len(rirs) for rirs in self.synthetic_rirs.values())
        
        return real_count + synthetic_count
    
    def select_rir(self, room_size: str = "all") -> Optional[np.ndarray]:
        """选择RIR"""
        # 收集可用的RIR
        available_rirs = []
        
        # 确定要搜索的房间大小
        if room_size == "all":
            search_sizes = self.get_available_room_sizes()
        else:
            search_sizes = [room_size]
        
        # 从指定的房间大小中收集RIR
        for size in search_sizes:
            # 添加真实RIR文件
            if size in self.rir_files and self.rir_files[size]:
                available_rirs.extend([("file", path) for path in self.rir_files[size]])
            
            # 添加合成RIR
            if (self.config.enable_synthetic_rir and 
                size in self.synthetic_rirs and 
                self.synthetic_rirs[size]):
                available_rirs.extend([("synthetic", rir) for rir in self.synthetic_rirs[size]])
        
        if not available_rirs:
            self.logger.warning(f"没有可用的{room_size}房间RIR")
            return None
        
        # 随机选择
        rir_type, rir_data = random.choice(available_rirs)
        
        if rir_type == "file":
            return self._load_rir_file(rir_data)
        else:
            return rir_data
    
    def _load_rir_file(self, file_path: str) -> Optional[np.ndarray]:
        """加载RIR文件"""
        try:
            rir, sr = sf.read(file_path)
            
            # 重采样到目标采样率
            if sr != self.config.sample_rate:
                rir = librosa.resample(rir, orig_sr=sr, target_sr=self.config.sample_rate)
            
            # 确保单声道
            if rir.ndim > 1:
                rir = rir[:, 0]
            
            # 归一化
            rir = rir / np.max(np.abs(rir))
            
            return rir.astype(np.float32)
            
        except Exception as e:
            self.logger.error(f"加载RIR文件失败 {file_path}: {e}")
            return None
    
    def apply_rir(self, audio: np.ndarray, room_size: str = "all", 
                  wet_level: Optional[float] = None) -> np.ndarray:
        """应用RIR到音频"""
        if wet_level is None:
            wet_level = self.config.wet_level
        
        # 选择RIR
        rir = self.select_rir(room_size)
        if rir is None:
            self.logger.warning("无法获取RIR，返回原始音频")
            return audio
        
        try:
            # 卷积应用RIR
            convolved = signal.convolve(audio, rir, mode='full')
            
            # 截取到原始长度
            if len(convolved) > len(audio):
                convolved = convolved[:len(audio)]
            elif len(convolved) < len(audio):
                # 如果卷积结果较短，用零填充
                padded = np.zeros(len(audio))
                padded[:len(convolved)] = convolved
                convolved = padded
            
            # 混合干湿声
            dry_level = 1.0 - wet_level
            mixed = dry_level * audio + wet_level * convolved
            
            # 防止溢出
            max_val = np.max(np.abs(mixed))
            if max_val > 1.0:
                mixed = mixed / max_val
            
            return mixed.astype(np.float32)
            
        except Exception as e:
            self.logger.error(f"应用RIR失败: {e}")
            return audio
    
    def get_room_info_summary(self) -> Dict:
        """获取房间信息摘要"""
        summary = {
            "total_rooms": len(self.room_info),
            "room_sizes": {},
            "rir_counts": {}
        }
        
        # 统计房间大小分布
        for room_info in self.room_info.values():
            size = room_info["size"]
            if size not in summary["room_sizes"]:
                summary["room_sizes"][size] = 0
            summary["room_sizes"][size] += 1
        
        # 统计RIR数量
        for size in ["small", "medium", "large", "all"]:
            summary["rir_counts"][size] = self.get_rir_count(size)
        
        return summary
    
    def get_summary(self) -> str:
        """获取RIR处理器摘要信息"""
        total_real_rirs = sum(len(rirs) for size, rirs in self.rir_files.items() if size != "all")
        total_synthetic_rirs = sum(len(rirs) for rirs in self.synthetic_rirs.values())
        
        summary_lines = [
            f"RIR处理器摘要:",
            f"  真实RIR文件: {total_real_rirs}",
            f"  合成RIR: {total_synthetic_rirs}",
            f"  房间大小分布:"
        ]
        
        for size in ["small", "medium", "large"]:
            real_count = len(self.rir_files.get(size, []))
            synthetic_count = len(self.synthetic_rirs.get(size, []))
            summary_lines.append(f"    {size}: 真实={real_count}, 合成={synthetic_count}")
        
        return "\n".join(summary_lines)


def main():
    """测试RIR处理器"""
    # 配置日志
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置
    config = RIRConfig(
        rir_dir="d:/work/Repository/VoiceCommand-KWS_utils/data/rir",
        enable_synthetic_rir=True,
        synthetic_rir_count=5
    )
    
    # 创建处理器
    processor = RIRProcessor(config)
    
    # 显示摘要
    summary = processor.get_room_info_summary()
    print("RIR处理器摘要:")
    print(f"总房间数: {summary['total_rooms']}")
    print(f"房间大小分布: {summary['room_sizes']}")
    print(f"RIR数量: {summary['rir_counts']}")
    
    # 测试RIR应用
    test_audio = np.random.randn(16000)  # 1秒测试音频
    
    for room_size in ["small", "medium", "large"]:
        if processor.get_rir_count(room_size) > 0:
            reverb_audio = processor.apply_rir(test_audio, room_size)
            print(f"{room_size}房间混响测试完成，输出长度: {len(reverb_audio)}")


if __name__ == "__main__":
    main()