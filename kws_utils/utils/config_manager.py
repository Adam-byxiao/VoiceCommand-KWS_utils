"""
配置管理模块

提供配置文件加载、保存、验证等功能
"""

import os
import json
import yaml
from typing import Dict, Any, Optional, Union, List
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from copy import deepcopy

logger = logging.getLogger(__name__)


@dataclass
class CoquiConfig:
    """Coqui TTS配置"""
    model_name: str = "tts_models/en/ljspeech/tacotron2-DDC"
    use_gpu: bool = False
    vocoder: Optional[str] = None

@dataclass
class PiperConfig:
    """Piper TTS配置"""
    model_name: str = "en_GB-vctk-medium"
    model_path: str = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx"
    config_path: str = "d:\\work\\Repository\\VoiceCommand-KWS_utils\\model\\piper-standard\\en_GB-vctk-medium.onnx.json"
    speaker_id: int = 0
    multi_speaker: bool = False
    speaker_list: List[int] = None
    
    def __post_init__(self):
        if self.speaker_list is None:
            self.speaker_list = [0, 50, 100, 150, 200]

@dataclass
class SystemConfig:
    """系统TTS配置"""
    voice: str = "default"
    rate: int = 200

@dataclass
class TTSConfig:
    """TTS配置"""
    engine: str = "piper"  # piper, coqui, system
    coqui: CoquiConfig = None
    piper: PiperConfig = None
    system: SystemConfig = None
    language: str = "en"
    speed: float = 1.0
    pitch: float = 1.0
    volume: float = 1.0
    output_sample_rate: int = 16000
    device: str = "auto"
    
    def __post_init__(self):
        # 将嵌套的dict自动转换为对应的配置对象，避免后续属性访问错误
        if isinstance(self.coqui, dict):
            self.coqui = CoquiConfig(**self.coqui)
        if isinstance(self.piper, dict):
            self.piper = PiperConfig(**self.piper)
        if isinstance(self.system, dict):
            self.system = SystemConfig(**self.system)
        
        if self.coqui is None:
            self.coqui = CoquiConfig()
        if self.piper is None:
            self.piper = PiperConfig()
        if self.system is None:
            self.system = SystemConfig()


@dataclass
class AudioConfig:
    """音频配置"""
    sample_rate: int = 16000
    channels: int = 1
    bit_depth: int = 16
    format: str = "wav"
    normalize: bool = True
    target_db: float = -20.0
    trim_silence: bool = True
    silence_threshold_db: float = -40.0


@dataclass
class AugmentationConfig:
    """数据增强配置"""
    enable_noise: bool = True
    noise_level_range: tuple = (0.1, 0.3)
    enable_rir: bool = True
    enable_speed_change: bool = True
    speed_range: tuple = (0.9, 1.1)
    enable_pitch_shift: bool = True
    pitch_range: tuple = (-2, 2)
    enable_compression: bool = True
    compression_ratio_range: tuple = (2, 8)
    advanced_effects: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """初始化后处理"""
        if self.advanced_effects is None:
            self.advanced_effects = {}


@dataclass
class TestConfig:
    """测试配置"""
    test_duration: float = 30.0  # 测试时长(秒)
    inter_test_delay: float = 2.0  # 测试间隔(秒)
    audio_fade_in: float = 0.1  # 淡入时间(秒)
    audio_fade_out: float = 0.1  # 淡出时间(秒)
    volume: float = 0.8  # 播放音量
    record_events: bool = True  # 是否记录事件
    auto_save_results: bool = True  # 是否自动保存结果


@dataclass
class DatasetConfig:
    """数据集配置"""
    positive_samples: int = 100  # 正样本数量
    negative_samples: int = 500  # 负样本数量
    validation_split: float = 0.2  # 验证集比例
    test_split: float = 0.1  # 测试集比例
    min_duration: float = 0.5  # 最小时长(秒)
    max_duration: float = 3.0  # 最大时长(秒)
    augmentation_factor: int = 3  # 增强倍数


@dataclass
class PathConfig:
    """路径配置"""
    data_dir: str = "data"
    datasets_dir: str = "data/datasets"
    generated_dir: str = "data/generated"
    noise_dir: str = "data/noise"
    rir_dir: str = "data/rir"
    output_dir: str = "output"
    logs_dir: str = "logs"
    configs_dir: str = "configs"


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_handler: bool = True
    console_handler: bool = True
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


@dataclass
class KWSConfig:
    """KWS工具完整配置"""
    tts: TTSConfig
    audio: AudioConfig
    augmentation: AugmentationConfig
    test: TestConfig
    dataset: DatasetConfig
    paths: PathConfig
    logging: LoggingConfig
    
    def __post_init__(self):
        """初始化后处理"""
        # 确保路径配置中的目录存在
        for path_attr in ['data_dir', 'datasets_dir', 'generated_dir', 
                         'noise_dir', 'rir_dir', 'output_dir', 'logs_dir', 'configs_dir']:
            path_value = getattr(self.paths, path_attr)
            if path_value:
                os.makedirs(path_value, exist_ok=True)


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file
        self.config: Optional[KWSConfig] = None
        
        if config_file and os.path.exists(config_file):
            self.load_config(config_file)
        else:
            self.config = self.get_default_config()
    
    @staticmethod
    def get_default_config() -> KWSConfig:
        """获取默认配置"""
        return KWSConfig(
            tts=TTSConfig(),
            audio=AudioConfig(),
            augmentation=AugmentationConfig(),
            test=TestConfig(),
            dataset=DatasetConfig(),
            paths=PathConfig(),
            logging=LoggingConfig()
        )
    
    def load_config(self, config_file: str) -> bool:
        """
        加载配置文件
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            bool: 是否加载成功
        """
        try:
            if not os.path.exists(config_file):
                logger.error(f"配置文件不存在: {config_file}")
                return False
            
            file_ext = Path(config_file).suffix.lower()
            
            with open(config_file, 'r', encoding='utf-8') as f:
                if file_ext == '.json':
                    config_data = json.load(f)
                elif file_ext in ['.yaml', '.yml']:
                    config_data = yaml.safe_load(f)
                else:
                    logger.error(f"不支持的配置文件格式: {file_ext}")
                    return False
            
            # 转换为配置对象
            self.config = self._dict_to_config(config_data)
            self.config_file = config_file
            
            logger.info(f"成功加载配置文件: {config_file}")
            return True
            
        except Exception as e:
            logger.error(f"加载配置文件失败: {config_file}, 错误: {str(e)}")
            return False
    
    def save_config(self, config_file: Optional[str] = None, format: str = 'yaml') -> bool:
        """
        保存配置文件
        
        Args:
            config_file: 配置文件路径，None则使用当前文件
            format: 保存格式 ('json' 或 'yaml')
            
        Returns:
            bool: 是否保存成功
        """
        try:
            if not self.config:
                logger.error("没有可保存的配置")
                return False
            
            save_path = config_file or self.config_file
            if not save_path:
                logger.error("未指定保存路径")
                return False
            
            # 确保目录存在
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            # 转换为字典
            config_dict = self._config_to_dict(self.config)
            
            with open(save_path, 'w', encoding='utf-8') as f:
                if format.lower() == 'json':
                    json.dump(config_dict, f, indent=2, ensure_ascii=False)
                else:  # yaml
                    yaml.dump(config_dict, f, default_flow_style=False, 
                             allow_unicode=True, indent=2)
            
            logger.info(f"成功保存配置文件: {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存配置文件失败: {str(e)}")
            return False
    
    def get_config(self) -> KWSConfig:
        """获取当前配置"""
        return self.config or self.get_default_config()
    
    def update_config(self, updates: Dict[str, Any]) -> bool:
        """
        更新配置
        
        Args:
            updates: 更新的配置项
            
        Returns:
            bool: 是否更新成功
        """
        try:
            if not self.config:
                self.config = self.get_default_config()
            
            # 深度更新配置
            self._deep_update(asdict(self.config), updates)
            
            # 重新构建配置对象
            config_dict = asdict(self.config)
            self._deep_update(config_dict, updates)
            self.config = self._dict_to_config(config_dict)
            
            logger.info("配置更新成功")
            return True
            
        except Exception as e:
            logger.error(f"更新配置失败: {str(e)}")
            return False
    
    def validate_config(self) -> tuple[bool, List[str]]:
        """
        验证配置
        
        Returns:
            (is_valid, error_messages): 验证结果和错误信息
        """
        errors = []
        
        if not self.config:
            errors.append("配置为空")
            return False, errors
        
        try:
            # 验证TTS配置
            if self.config.tts.engine not in ['coqui', 'system']:
                errors.append(f"不支持的TTS引擎: {self.config.tts.engine}")
            
            if self.config.tts.speed <= 0:
                errors.append("TTS语速必须大于0")
            
            # 验证音频配置
            if self.config.audio.sample_rate <= 0:
                errors.append("采样率必须大于0")
            
            if self.config.audio.channels not in [1, 2]:
                errors.append("声道数必须是1或2")
            
            # 验证数据集配置
            if self.config.dataset.positive_samples <= 0:
                errors.append("正样本数量必须大于0")
            
            if self.config.dataset.negative_samples <= 0:
                errors.append("负样本数量必须大于0")
            
            if not (0 < self.config.dataset.validation_split < 1):
                errors.append("验证集比例必须在0-1之间")
            
            if not (0 < self.config.dataset.test_split < 1):
                errors.append("测试集比例必须在0-1之间")
            
            # 验证测试配置
            if self.config.test.test_duration <= 0:
                errors.append("测试时长必须大于0")
            
            if not (0 <= self.config.test.volume <= 1):
                errors.append("音量必须在0-1之间")
            
            logger.info(f"配置验证完成，发现 {len(errors)} 个错误")
            return len(errors) == 0, errors
            
        except Exception as e:
            errors.append(f"配置验证异常: {str(e)}")
            return False, errors
    
    def _dict_to_config(self, config_dict: Dict[str, Any]) -> KWSConfig:
        """将字典转换为配置对象"""
        # 处理TTS配置的嵌套结构
        tts_dict = config_dict.get('tts', {})
        tts_config = TTSConfig(
            engine=tts_dict.get('engine', 'piper'),
            language=tts_dict.get('language', 'en'),
            speed=tts_dict.get('speed', 1.0),
            pitch=tts_dict.get('pitch', 1.0),
            volume=tts_dict.get('volume', 1.0),
            output_sample_rate=tts_dict.get('output_sample_rate', 16000),
            device=tts_dict.get('device', 'auto')
        )
        
        # 处理嵌套的引擎配置
        if 'coqui' in tts_dict:
            tts_config.coqui = CoquiConfig(**tts_dict['coqui'])
        if 'piper' in tts_dict:
            # 将 tts_dict 中的顶层键值对合并到 piper_dict 中
            piper_dict = {**tts_dict, **tts_dict['piper']}
            # 移除已经处理过的 piper 键
            if 'piper' in piper_dict:
                del piper_dict['piper']
            tts_config.piper = PiperConfig(**piper_dict)
        if 'system' in tts_dict:
            tts_config.system = SystemConfig(**tts_dict['system'])
        
        return KWSConfig(
            tts=tts_config,
            audio=AudioConfig(**config_dict.get('audio', {})),
            augmentation=AugmentationConfig(**config_dict.get('augmentation', {})),
            test=TestConfig(**config_dict.get('test', {})),
            dataset=DatasetConfig(**config_dict.get('dataset', {})),
            paths=PathConfig(**config_dict.get('paths', {})),
            logging=LoggingConfig(**config_dict.get('logging', {}))
        )
    
    def _config_to_dict(self, config: KWSConfig) -> Dict[str, Any]:
        """将配置对象转换为字典"""
        return asdict(config)
    
    def _deep_update(self, base_dict: Dict[str, Any], update_dict: Dict[str, Any]):
        """深度更新字典"""
        for key, value in update_dict.items():
            if key in base_dict and isinstance(base_dict[key], dict) and isinstance(value, dict):
                self._deep_update(base_dict[key], value)
            else:
                base_dict[key] = value
    
    def get_section(self, section: str) -> Optional[Any]:
        """
        获取配置的某个部分
        
        Args:
            section: 配置部分名称
            
        Returns:
            配置部分对象
        """
        if not self.config:
            return None
        
        return getattr(self.config, section, None)
    
    def create_example_configs(self, output_dir: str = "configs") -> List[str]:
        """
        创建示例配置文件
        
        Args:
            output_dir: 输出目录
            
        Returns:
            创建的配置文件列表
        """
        try:
            os.makedirs(output_dir, exist_ok=True)
            created_files = []
            
            # 默认配置
            default_config = self.get_default_config()
            default_path = os.path.join(output_dir, "default_config.yaml")
            
            temp_manager = ConfigManager()
            temp_manager.config = default_config
            if temp_manager.save_config(default_path, 'yaml'):
                created_files.append(default_path)
            
            # 快速测试配置
            quick_config = deepcopy(default_config)
            quick_config.dataset.positive_samples = 10
            quick_config.dataset.negative_samples = 50
            quick_config.test.test_duration = 10.0
            
            quick_path = os.path.join(output_dir, "quick_test_config.yaml")
            temp_manager.config = quick_config
            if temp_manager.save_config(quick_path, 'yaml'):
                created_files.append(quick_path)
            
            # 高质量配置
            hq_config = deepcopy(default_config)
            hq_config.dataset.positive_samples = 500
            hq_config.dataset.negative_samples = 2000
            hq_config.dataset.augmentation_factor = 5
            hq_config.audio.target_db = -18.0
            
            hq_path = os.path.join(output_dir, "high_quality_config.yaml")
            temp_manager.config = hq_config
            if temp_manager.save_config(hq_path, 'yaml'):
                created_files.append(hq_path)
            
            logger.info(f"创建示例配置文件: {len(created_files)} 个")
            return created_files
            
        except Exception as e:
            logger.error(f"创建示例配置文件失败: {str(e)}")
            return []


def main():
    """测试函数"""
    # 创建配置管理器
    config_manager = ConfigManager()
    
    # 获取默认配置
    config = config_manager.get_config()
    print(f"TTS引擎: {config.tts.engine}")
    print(f"采样率: {config.audio.sample_rate}Hz")
    print(f"正样本数量: {config.dataset.positive_samples}")
    
    # 验证配置
    is_valid, errors = config_manager.validate_config()
    print(f"配置验证: {'通过' if is_valid else '失败'}")
    if errors:
        for error in errors:
            print(f"  - {error}")
    
    # 创建示例配置
    created_files = config_manager.create_example_configs()
    print(f"创建示例配置文件: {len(created_files)} 个")
    
    print("配置管理模块测试完成")


if __name__ == "__main__":
    main()