# KWS工具集 (Keyword Spotting Utils)

一个用于关键词唤醒(KWS)系统开发和测试的综合工具集，提供数据生成、音频处理、测试控制和性能评估等功能。

## 🚀 主要功能

### 📊 数据生成
- **TTS合成**: 支持Coqui TTS和系统TTS引擎
- **噪声增强**: 背景噪声、房间脉冲响应、音频失真等
- **数据集管理**: 自动分割训练/验证/测试集
- **批量处理**: 并行生成大规模数据集

### 🎵 音频处理
- **格式转换**: 支持WAV、MP3、FLAC等格式
- **音频增强**: 重采样、归一化、静音去除
- **特征提取**: MFCC、梅尔频谱等特征
- **质量分析**: 音频统计和质量评估

### 🧪 测试控制
- **音频播放**: 精确的播放控制和时间戳记录
- **测试调度**: 多任务并行测试执行
- **结果采集**: 自动化测试结果收集
- **报告生成**: 详细的测试报告和统计分析

### ⚙️ 配置管理
- **灵活配置**: YAML格式的配置文件
- **多环境支持**: 开发、测试、生产环境配置
- **参数验证**: 自动配置参数验证和错误提示

## 📁 项目结构

```
VoiceCommand-KWS_utils/
├── kws_utils/                    # 主要工具包
│   ├── data_generator/           # 数据生成模块
│   │   ├── __init__.py
│   │   ├── tts_generator.py      # TTS生成器
│   │   ├── noise_augmenter.py    # 噪声增强器
│   │   ├── data_generator.py     # 数据生成器主类
│   │   └── dataset_manager.py    # 数据集管理器
│   ├── test_controller/          # 测试控制模块
│   │   ├── __init__.py
│   │   ├── audio_player.py       # 音频播放器
│   │   ├── test_controller.py    # 测试控制器
│   │   └── test_scheduler.py     # 测试调度器
│   └── utils/                    # 工具模块
│       ├── __init__.py
│       ├── audio_utils.py        # 音频工具
│       ├── config_manager.py     # 配置管理器
│       ├── logger.py             # 日志管理器
│       └── file_utils.py         # 文件工具
├── configs/                      # 配置文件
│   ├── default_config.yaml       # 默认配置
│   ├── quick_test_config.yaml    # 快速测试配置
│   └── high_quality_config.yaml  # 高质量配置
├── examples/                     # 示例脚本
│   ├── basic_usage.py            # 基础使用示例
│   ├── advanced_data_generation.py # 高级数据生成
│   ├── test_automation.py        # 测试自动化
│   └── batch_processing.py       # 批量处理
├── data/                         # 数据目录
│   ├── datasets/                 # 原始数据
│   ├── generated/                # 生成数据
│   ├── noise/                    # 噪声数据
│   └── rir/                      # 房间脉冲响应
├── output/                       # 输出目录
├── logs/                         # 日志目录
├── requirements.txt              # 依赖包
└── README.md                     # 项目说明
```

## 🛠️ 安装和设置

### 环境要求
- Python 3.8+
- Windows 10/11 (主要支持平台)
- 推荐使用虚拟环境

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd VoiceCommand-KWS_utils
```

2. **创建虚拟环境**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **安装TTS引擎 (可选)**
```bash
# 安装Coqui TTS (推荐)
pip install TTS

# 或使用系统TTS (Windows SAPI)
# 无需额外安装
```

## 🚀 快速开始

### 1. 基础使用示例

```python
from kws_utils.utils import ConfigManager
from kws_utils.data_generator import DataGenerator

# 加载配置
config_manager = ConfigManager("configs/default_config.yaml")
config = config_manager.get_config()

# 创建数据生成器
data_generator = DataGenerator.from_config(config)

# 生成测试数据
positive_texts = ["你好小助手", "打开音乐", "关闭灯光"]
negative_texts = ["今天天气不错", "我要去买东西", "明天有什么安排"]

# 生成正样本
data_generator.generate_positive_samples(positive_texts, "data/positive/")

# 生成负样本
data_generator.generate_negative_samples(negative_texts, "data/negative/")
```

### 2. 音频处理示例

```python
from kws_utils.utils import AudioUtils

# 加载音频
audio_data, sample_rate = AudioUtils.load_audio("input.wav")

# 重采样到16kHz
audio_resampled = AudioUtils.resample_audio(audio_data, sample_rate, 16000)

# 归一化
audio_normalized = AudioUtils.normalize_audio(audio_resampled)

# 保存处理后的音频
AudioUtils.save_audio("output.wav", audio_normalized, 16000)
```

### 3. 测试控制示例

```python
from kws_utils.test_controller import TestController, TestCase

# 创建测试控制器
controller = TestController()

# 创建测试用例
test_case = TestCase(
    id="test_001",
    name="唤醒词测试",
    audio_file="test_audio.wav",
    expected_result=True
)

# 运行测试
result = controller.run_single_test(test_case)
print(f"测试结果: {result.actual_result}, 置信度: {result.confidence}")
```

## 📖 详细使用指南

### 配置文件说明

项目提供三种预设配置：

1. **default_config.yaml**: 标准配置，平衡质量和速度
2. **quick_test_config.yaml**: 快速测试配置，优化速度
3. **high_quality_config.yaml**: 高质量配置，适用于生产环境

#### 主要配置项：

```yaml
# TTS配置
tts:
  engine: "coqui"  # 或 "system"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  language: "zh"
  speed: 1.0

# 音频处理配置
audio:
  sample_rate: 16000
  bit_depth: 16
  channels: 1
  format: "wav"

# 数据增强配置
augmentation:
  background_noise:
    enabled: true
    noise_level: 0.1
  reverb:
    enabled: true
    room_size: 0.5
```

### 数据生成工作流

1. **准备文本数据**
   - 正样本：包含唤醒词的文本
   - 负样本：日常对话文本

2. **配置TTS参数**
   - 选择TTS引擎和模型
   - 设置语音参数（语速、音调等）

3. **设置增强参数**
   - 背景噪声类型和强度
   - 房间脉冲响应
   - 音频失真效果

4. **执行数据生成**
   - 批量TTS合成
   - 应用音频增强
   - 自动数据集分割

### 测试自动化工作流

1. **创建测试用例**
   - 定义音频文件和预期结果
   - 设置测试参数和超时时间

2. **配置测试环境**
   - 音频播放设备
   - 结果采集方式
   - 日志记录级别

3. **执行测试**
   - 自动播放测试音频
   - 记录检测结果和时间戳
   - 收集性能指标

4. **分析结果**
   - 计算准确率、精确率、召回率
   - 生成混淆矩阵
   - 输出详细报告

## 📊 示例脚本

### 运行基础示例
```bash
python examples/basic_usage.py
```

### 运行高级数据生成
```bash
python examples/advanced_data_generation.py
```

### 运行测试自动化
```bash
python examples/test_automation.py
```

### 运行批量处理
```bash
python examples/batch_processing.py
```

## 🔧 API参考

### 主要类和方法

#### DataGenerator
```python
class DataGenerator:
    def __init__(self, config: DataGenerationConfig)
    def generate_positive_samples(self, texts: List[str], output_dir: str) -> bool
    def generate_negative_samples(self, texts: List[str], output_dir: str) -> bool
    def apply_augmentation(self, audio_files: List[str], output_dir: str) -> bool
    def split_dataset(self, data_dir: str, train_ratio: float = 0.7) -> dict
```

#### TestController
```python
class TestController:
    def __init__(self, config: dict = None)
    def run_single_test(self, test_case: TestCase) -> TestResult
    def run_batch_tests(self, test_cases: List[TestCase]) -> List[TestResult]
    def generate_report(self, results: List[TestResult], output_file: str) -> bool
```

#### AudioUtils
```python
class AudioUtils:
    @staticmethod
    def load_audio(file_path: str) -> Tuple[np.ndarray, int]
    @staticmethod
    def save_audio(file_path: str, audio_data: np.ndarray, sample_rate: int) -> bool
    @staticmethod
    def resample_audio(audio_data: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray
    @staticmethod
    def normalize_audio(audio_data: np.ndarray) -> np.ndarray
```

## 🐛 故障排除

### 常见问题

1. **TTS合成失败**
   - 检查TTS引擎是否正确安装
   - 验证模型文件是否存在
   - 确认网络连接（在线模型）

2. **音频播放问题**
   - 检查音频设备驱动
   - 验证音频文件格式
   - 确认文件路径正确

3. **配置文件错误**
   - 验证YAML语法
   - 检查必需参数
   - 确认文件路径存在

4. **内存不足**
   - 减少批量处理大小
   - 降低音频质量设置
   - 增加系统内存

### 日志调试

启用详细日志：
```python
from kws_utils.utils import get_logger

logger = get_logger("debug_session")
logger.set_level("DEBUG")
```

查看日志文件：
```
logs/kws_utils_YYYYMMDD.log
```

## 🤝 贡献指南

1. Fork项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开Pull Request

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持和联系

- 问题报告: [GitHub Issues](https://github.com/your-repo/issues)
- 功能请求: [GitHub Discussions](https://github.com/your-repo/discussions)
- 邮件联系: your-email@example.com

## 🙏 致谢

- [Coqui TTS](https://github.com/coqui-ai/TTS) - 高质量TTS引擎
- [librosa](https://librosa.org/) - 音频分析库
- [PyAudio](https://pypi.org/project/PyAudio/) - 音频播放库

---

**注意**: 本工具集主要用于研究和开发目的，请确保在使用时遵守相关法律法规和隐私政策。