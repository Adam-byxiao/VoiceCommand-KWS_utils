# API参考文档

## 概述

本文档详细描述了KWS工具集的所有API接口，包括类、方法、参数和返回值。

## 目录

- [数据生成模块](#数据生成模块)
- [测试控制模块](#测试控制模块)
- [工具模块](#工具模块)
- [配置管理](#配置管理)
- [异常处理](#异常处理)

---

## 数据生成模块

### TTSGenerator

TTS语音合成器，支持多种TTS引擎。

#### 类定义

```python
class TTSGenerator:
    def __init__(self, config: TTSConfig)
```

#### 方法

##### `synthesize_text(text: str, output_path: str, **kwargs) -> bool`

合成单个文本为语音文件。

**参数:**
- `text` (str): 要合成的文本
- `output_path` (str): 输出音频文件路径
- `**kwargs`: 额外参数（语速、音调等）

**返回值:**
- `bool`: 合成是否成功

**示例:**
```python
tts = TTSGenerator(config)
success = tts.synthesize_text("你好世界", "output.wav", speed=1.2)
```

##### `batch_synthesize(texts: List[str], output_dir: str, **kwargs) -> List[str]`

批量合成文本列表。

**参数:**
- `texts` (List[str]): 文本列表
- `output_dir` (str): 输出目录
- `**kwargs`: 额外参数

**返回值:**
- `List[str]`: 成功生成的音频文件路径列表

##### `get_available_voices() -> List[str]`

获取可用的语音列表。

**返回值:**
- `List[str]`: 可用语音名称列表

---

### NoiseAugmenter

音频噪声增强器，用于添加背景噪声和环境效果。

#### 类定义

```python
class NoiseAugmenter:
    def __init__(self, config: AugmentationConfig)
```

#### 方法

##### `add_background_noise(audio_path: str, output_path: str, noise_type: str = "random", snr_db: float = 10.0) -> bool`

添加背景噪声。

**参数:**
- `audio_path` (str): 输入音频文件路径
- `output_path` (str): 输出音频文件路径
- `noise_type` (str): 噪声类型 ("random", "cafe", "street", "office")
- `snr_db` (float): 信噪比(dB)

**返回值:**
- `bool`: 处理是否成功

##### `apply_reverb(audio_path: str, output_path: str, room_size: float = 0.5, damping: float = 0.5) -> bool`

应用混响效果。

**参数:**
- `audio_path` (str): 输入音频文件路径
- `output_path` (str): 输出音频文件路径
- `room_size` (float): 房间大小 (0.0-1.0)
- `damping` (float): 阻尼系数 (0.0-1.0)

**返回值:**
- `bool`: 处理是否成功

##### `batch_augment(audio_files: List[str], output_dir: str, augmentation_types: List[str]) -> List[str]`

批量音频增强。

**参数:**
- `audio_files` (List[str]): 输入音频文件列表
- `output_dir` (str): 输出目录
- `augmentation_types` (List[str]): 增强类型列表

**返回值:**
- `List[str]`: 处理后的音频文件路径列表

---

### DataGenerator

数据生成器主类，整合TTS合成和音频增强功能。

#### 类定义

```python
class DataGenerator:
    def __init__(self, tts_generator: TTSGenerator, noise_augmenter: NoiseAugmenter, config: DataGenerationConfig)
    
    @classmethod
    def from_config(cls, config: dict) -> 'DataGenerator'
```

#### 方法

##### `generate_positive_samples(texts: List[str], output_dir: str, num_variations: int = 1) -> bool`

生成正样本（包含唤醒词）。

**参数:**
- `texts` (List[str]): 唤醒词文本列表
- `output_dir` (str): 输出目录
- `num_variations` (int): 每个文本的变体数量

**返回值:**
- `bool`: 生成是否成功

##### `generate_negative_samples(texts: List[str], output_dir: str, num_variations: int = 1) -> bool`

生成负样本（不包含唤醒词）。

**参数:**
- `texts` (List[str]): 负样本文本列表
- `output_dir` (str): 输出目录
- `num_variations` (int): 每个文本的变体数量

**返回值:**
- `bool`: 生成是否成功

##### `generate_dataset(positive_texts: List[str], negative_texts: List[str], output_dir: str, split_ratios: dict = None) -> dict`

生成完整数据集。

**参数:**
- `positive_texts` (List[str]): 正样本文本列表
- `negative_texts` (List[str]): 负样本文本列表
- `output_dir` (str): 输出目录
- `split_ratios` (dict): 数据集分割比例 {"train": 0.7, "val": 0.15, "test": 0.15}

**返回值:**
- `dict`: 数据集统计信息

---

### DatasetManager

数据集管理器，负责数据集的组织、分割和元数据管理。

#### 类定义

```python
class DatasetManager:
    def __init__(self, config: DatasetConfig)
```

#### 方法

##### `split_dataset(data_dir: str, split_ratios: dict, output_dir: str) -> dict`

分割数据集为训练/验证/测试集。

**参数:**
- `data_dir` (str): 数据目录
- `split_ratios` (dict): 分割比例
- `output_dir` (str): 输出目录

**返回值:**
- `dict`: 分割结果统计

##### `create_manifest(data_dir: str, output_file: str) -> bool`

创建数据集清单文件。

**参数:**
- `data_dir` (str): 数据目录
- `output_file` (str): 清单文件路径

**返回值:**
- `bool`: 创建是否成功

---

## 测试控制模块

### AudioPlayer

音频播放器，提供精确的音频播放控制。

#### 类定义

```python
class AudioPlayer:
    def __init__(self, config: AudioConfig = None)
```

#### 方法

##### `play_audio(file_path: str, blocking: bool = True, volume: float = 1.0) -> PlaybackInfo`

播放音频文件。

**参数:**
- `file_path` (str): 音频文件路径
- `blocking` (bool): 是否阻塞播放
- `volume` (float): 音量 (0.0-1.0)

**返回值:**
- `PlaybackInfo`: 播放信息对象

##### `play_audio_with_callback(file_path: str, callback: Callable, callback_delay: float = 0.0) -> PlaybackInfo`

播放音频并在指定时间执行回调。

**参数:**
- `file_path` (str): 音频文件路径
- `callback` (Callable): 回调函数
- `callback_delay` (float): 回调延迟时间(秒)

**返回值:**
- `PlaybackInfo`: 播放信息对象

##### `stop_playback() -> bool`

停止当前播放。

**返回值:**
- `bool`: 停止是否成功

---

### TestController

测试控制器主类，管理测试执行流程。

#### 类定义

```python
class TestController:
    def __init__(self, config: dict = None)
```

#### 方法

##### `run_single_test(test_case: TestCase) -> TestResult`

运行单个测试用例。

**参数:**
- `test_case` (TestCase): 测试用例对象

**返回值:**
- `TestResult`: 测试结果对象

##### `run_batch_tests(test_cases: List[TestCase], parallel: bool = False) -> List[TestResult]`

运行批量测试用例。

**参数:**
- `test_cases` (List[TestCase]): 测试用例列表
- `parallel` (bool): 是否并行执行

**返回值:**
- `List[TestResult]`: 测试结果列表

##### `generate_report(results: List[TestResult], output_file: str, format: str = "json") -> bool`

生成测试报告。

**参数:**
- `results` (List[TestResult]): 测试结果列表
- `output_file` (str): 输出文件路径
- `format` (str): 报告格式 ("json", "csv", "html")

**返回值:**
- `bool`: 生成是否成功

---

### TestScheduler

测试调度器，管理多任务测试执行。

#### 类定义

```python
class TestScheduler:
    def __init__(self, config: SchedulerConfig = None)
```

#### 方法

##### `add_task(task: TestTask) -> str`

添加测试任务。

**参数:**
- `task` (TestTask): 测试任务对象

**返回值:**
- `str`: 任务ID

##### `start_scheduler() -> bool`

启动调度器。

**返回值:**
- `bool`: 启动是否成功

##### `get_task_status(task_id: str) -> TaskStatus`

获取任务状态。

**参数:**
- `task_id` (str): 任务ID

**返回值:**
- `TaskStatus`: 任务状态枚举

---

## 工具模块

### AudioUtils

音频处理工具类。

#### 静态方法

##### `load_audio(file_path: str) -> Tuple[np.ndarray, int]`

加载音频文件。

**参数:**
- `file_path` (str): 音频文件路径

**返回值:**
- `Tuple[np.ndarray, int]`: (音频数据, 采样率)

##### `save_audio(file_path: str, audio_data: np.ndarray, sample_rate: int, bit_depth: int = 16) -> bool`

保存音频文件。

**参数:**
- `file_path` (str): 输出文件路径
- `audio_data` (np.ndarray): 音频数据
- `sample_rate` (int): 采样率
- `bit_depth` (int): 位深度

**返回值:**
- `bool`: 保存是否成功

##### `resample_audio(audio_data: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray`

重采样音频。

**参数:**
- `audio_data` (np.ndarray): 原始音频数据
- `orig_sr` (int): 原始采样率
- `target_sr` (int): 目标采样率

**返回值:**
- `np.ndarray`: 重采样后的音频数据

##### `normalize_audio(audio_data: np.ndarray, target_level: float = -20.0) -> np.ndarray`

归一化音频。

**参数:**
- `audio_data` (np.ndarray): 音频数据
- `target_level` (float): 目标电平(dB)

**返回值:**
- `np.ndarray`: 归一化后的音频数据

---

### ConfigManager

配置管理器。

#### 类定义

```python
class ConfigManager:
    def __init__(self, config_path: str = None)
```

#### 方法

##### `load_config(config_path: str) -> dict`

加载配置文件。

**参数:**
- `config_path` (str): 配置文件路径

**返回值:**
- `dict`: 配置字典

##### `save_config(config: dict, output_path: str) -> bool`

保存配置文件。

**参数:**
- `config` (dict): 配置字典
- `output_path` (str): 输出路径

**返回值:**
- `bool`: 保存是否成功

##### `validate_config(config: dict) -> Tuple[bool, List[str]]`

验证配置文件。

**参数:**
- `config` (dict): 配置字典

**返回值:**
- `Tuple[bool, List[str]]`: (是否有效, 错误信息列表)

---

### Logger

日志管理器。

#### 类定义

```python
class Logger:
    def __init__(self, name: str, config: LogConfig = None)
```

#### 方法

##### `info(message: str, **kwargs) -> None`

记录信息级别日志。

##### `warning(message: str, **kwargs) -> None`

记录警告级别日志。

##### `error(message: str, **kwargs) -> None`

记录错误级别日志。

##### `debug(message: str, **kwargs) -> None`

记录调试级别日志。

---

## 数据类型

### TestCase

测试用例数据类。

```python
@dataclass
class TestCase:
    id: str
    name: str
    audio_file: str
    expected_result: bool
    timeout: float = 10.0
    metadata: dict = None
```

### TestResult

测试结果数据类。

```python
@dataclass
class TestResult:
    test_case_id: str
    actual_result: bool
    confidence: float
    response_time: float
    timestamp: datetime
    error_message: str = None
```

### PlaybackInfo

播放信息数据类。

```python
@dataclass
class PlaybackInfo:
    file_path: str
    start_time: datetime
    duration: float
    volume: float
    success: bool
```

---

## 异常处理

### KWSUtilsError

基础异常类。

```python
class KWSUtilsError(Exception):
    """KWS工具集基础异常"""
    pass
```

### TTSError

TTS相关异常。

```python
class TTSError(KWSUtilsError):
    """TTS合成异常"""
    pass
```

### AudioError

音频处理异常。

```python
class AudioError(KWSUtilsError):
    """音频处理异常"""
    pass
```

### ConfigError

配置相关异常。

```python
class ConfigError(KWSUtilsError):
    """配置文件异常"""
    pass
```

---

## 使用示例

### 完整工作流示例

```python
from kws_utils.data_generator import DataGenerator
from kws_utils.test_controller import TestController
from kws_utils.utils import ConfigManager, get_logger

# 1. 加载配置
config_manager = ConfigManager("configs/default_config.yaml")
config = config_manager.get_config()

# 2. 设置日志
logger = get_logger("kws_workflow")

# 3. 生成测试数据
data_generator = DataGenerator.from_config(config)
positive_texts = ["你好小助手", "打开音乐"]
negative_texts = ["今天天气不错", "我要去买东西"]

dataset_info = data_generator.generate_dataset(
    positive_texts=positive_texts,
    negative_texts=negative_texts,
    output_dir="data/generated"
)

# 4. 创建测试用例
test_controller = TestController(config)
test_cases = test_controller.create_test_cases_from_dataset("data/generated")

# 5. 执行测试
results = test_controller.run_batch_tests(test_cases)

# 6. 生成报告
test_controller.generate_report(results, "output/test_report.json")

logger.info(f"测试完成，共执行 {len(results)} 个测试用例")
```

---

## 版本信息

- **当前版本**: 1.0.0
- **最后更新**: 2024年
- **兼容性**: Python 3.8+

---

## 更多信息

- [用户指南](User_Guide.md)
- [配置参考](Configuration.md)
- [故障排除](Troubleshooting.md)