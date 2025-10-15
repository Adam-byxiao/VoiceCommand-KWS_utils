# KWS工具集 (Keyword Spotting Utils)

一个用于关键词唤醒(KWS)系统开发和测试的综合工具集，提供数据生成、音频处理、测试控制和性能评估等功能。

## 🚀 主要功能

### 📊 数据生成
- **TTS合成**: 支持Coqui TTS、Piper TTS和系统TTS引擎
- **多说话人支持**: Piper VCTK模型提供109个不同说话人
- **噪声增强**: 背景噪声、房间脉冲响应、音频失真等
- **数据集管理**: 自动分割训练/验证/测试集
- **批量处理**: 并行生成大规模数据集

### 🎵 音频处理
- **格式转换**: 支持WAV、MP3、FLAC等格式
- **音频增强**: 重采样、归一化、静音去除
- **特征提取**: MFCC、梅尔频谱等特征
- **质量分析**: 音频统计和质量评估
- **音频拼接**: 自动拼接TTS样本，生成完整测试音频
- **序列文档**: 生成详细的播放顺序和时间轴信息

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
├── app/                          # 主要应用程序
│   ├── piper_tts_app.py          # Piper TTS语音合成应用
│   ├── vctk_tts_app.py           # VCTK数据集TTS应用
│   ├── real_audio_app.py         # 真实语音数据处理应用
│   ├── real_audio_processor.py   # 真实语音处理器核心模块
│   └── README.md                 # 应用程序说明
├── kws_utils/                    # 主要工具包
│   ├── data_generator/           # 数据生成模块
│   │   ├── __init__.py
│   │   ├── tts_generator.py      # TTS生成器
│   │   ├── noise_augmenter.py    # 噪声增强器
│   │   ├── data_generator.py     # 数据生成器主类
│   │   ├── dataset_manager.py    # 数据集管理器
│   │   └── audio_effects.py      # 音频效果处理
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
│       ├── file_utils.py         # 文件工具
│       └── analyze_audio.py      # 音频分析工具
├── configs/                      # 配置文件
│   ├── default_config.yaml       # 默认配置
│   ├── quick_test_config.yaml    # 快速测试配置
│   ├── high_quality_config.yaml  # 高质量配置
│   ├── piper_config.yaml         # Piper TTS配置
│   ├── real_audio_config.yaml    # 真实语音配置
│   ├── vctk_config.yaml          # VCTK配置
│   └── vits_vctk_config.yaml     # VITS-VCTK配置
├── examples/                     # 示例脚本
│   ├── basic_usage.py            # 基础使用示例
│   ├── advanced_data_generation.py # 高级数据生成
│   ├── test_automation.py        # 测试自动化
│   ├── batch_processing.py       # 批量处理
│   ├── piper_integration_example.py # Piper集成示例
│   ├── piper_tts_example.py      # Piper TTS示例
│   └── real_audio_processing_example.py # 真实语音处理示例
├── docs/                         # 文档目录
│   ├── API_Reference.md          # API参考文档
│   ├── Configuration.md          # 配置说明文档
│   └── User_Guide.md             # 用户指南
├── data/                         # 数据目录
│   ├── datasets/                 # 原始数据
│   ├── noise/                    # 噪声数据
│   └── rir/                      # 房间脉冲响应
├── tests/                        # 测试目录
├── logs/                         # 日志目录
├── generate_vits_config.py       # VITS配置生成脚本
├── PIPER_USAGE.md               # Piper TTS使用指南
├── requirements.txt              # 依赖包
├── setup.py                      # 安装配置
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
git clone https://github.com/Adam-byxiao/VoiceCommand-KWS_utils.git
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

# 安装Piper TTS (推荐用于多说话人合成)
pip install piper-tts

```

## 🎵 Piper TTS 集成

### 模型信息

本项目集成了高质量的Piper TTS模型，支持多说话人语音合成：

#### 标准Piper VCTK模型
- **模型名称**: en_GB-vctk-medium
- **语言**: 英国英语 (en_GB)
- **数据集**: VCTK (Voice Cloning Toolkit)
- **说话人数量**: 109个不同说话人 (ID: 0-108)
- **采样率**: 22,050 Hz
- **音频格式**: 16位单声道WAV
- **模型大小**: 63.2 MB
- **质量等级**: 中等质量 (medium)

#### 模型下载链接
- **ONNX模型文件**: [en_GB-vctk-medium.onnx](https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_GB/vctk/medium/en_GB-vctk-medium.onnx)
- **配置文件**: [en_GB-vctk-medium.onnx.json](https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_GB/vctk/medium/en_GB-vctk-medium.onnx.json)
- **模型卡片**: [MODEL_CARD](https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_GB/vctk/medium/MODEL_CARD)

#### 技术规格
```yaml
模型架构: VITS (Variational Inference with adversarial learning for end-to-end Text-to-Speech)
推理引擎: ONNX Runtime
音频参数:
  - 采样率: 22050 Hz
  - 位深度: 16 bit
  - 声道数: 1 (单声道)
  - 音频长度: 实时或更快
性能指标:
  - 模型加载时间: ~1-2秒
  - 合成速度: 实时或更快
  - 内存使用: ~200MB
  - 支持文本长度: 建议单次不超过1000字符
```

### 快速使用

#### 1. 基本语音合成
```bash
# 使用默认说话人 (ID: 0)
python piper_demo.py "Hello, this is a test."

# 指定说话人ID
python piper_demo.py "Welcome to Piper TTS!" --speaker 50

# 自定义输出文件
python piper_demo.py "Hello world!" --speaker 25 --output my_voice.wav
```

#### 2. Python API使用
```python
from piper import PiperVoice, SynthesisConfig

# 加载模型
voice = PiperVoice.load("model/piper-standard/en_GB-vctk-medium.onnx", 
                       "model/piper-standard/en_GB-vctk-medium.onnx.json")

# 创建合成配置
syn_config = SynthesisConfig(
    speaker_id=0,           # 说话人ID (0-108)
    length_scale=1.0,       # 语速控制 (0.5-2.0)
    noise_scale=0.667,      # 噪声控制
    noise_w_scale=0.8,      # 噪声宽度控制
    volume=1.0              # 音量控制
)

# 合成语音
audio_data = b""
for audio_chunk in voice.synthesize("Hello, world!", syn_config=syn_config):
    audio_data += audio_chunk.audio_int16_bytes

# 保存音频文件
import wave
with wave.open("output.wav", 'wb') as wav_file:
    wav_file.setnchannels(1)
    wav_file.setsampwidth(2)
    wav_file.setframerate(22050)
    wav_file.writeframes(audio_data)
```

#### 3. 批量测试
```bash
# 运行完整的Piper模型测试
python test_standard_piper.py
```

### 说话人选择指南

Piper VCTK模型包含109个不同的说话人，涵盖：
- **性别**: 男性和女性声音
- **口音**: 不同的英国英语口音
- **年龄**: 不同年龄段的声音特征
- **语调**: 多样化的语调和语速

推荐说话人ID：
- **清晰男声**: 0, 5, 10, 15, 20
- **清晰女声**: 25, 30, 35, 40, 45
- **年轻声音**: 50, 55, 60, 65, 70
- **成熟声音**: 75, 80, 85, 90, 95

### 许可证信息
- **Piper TTS**: MIT License
- **VCTK数据集**: 遵循原始数据集许可证
- **模型使用**: 允许商业和非商业使用

详细使用指南请参考: [PIPER_USAGE.md](PIPER_USAGE.md)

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

### 4. 音频拼接功能

新增的音频拼接功能可以将所有TTS生成的唤醒词样本拼接成完整的测试音频文件，并生成详细的播放顺序文档。

#### 功能特点
- **自动拼接**: 将正向和负向样本分别拼接成 `all_positive.wav` 和 `all_negative.wav`
- **总拼接文件**: 生成包含所有样本的 `all_prompts.wav` 文件
- **序列文档**: 生成JSON格式的播放顺序文档，包含时间轴和内容信息
- **智能处理**: 自动重采样、单声道转换、添加静音间隔

#### 输出文件结构
```
output/
├── 时间戳目录/
│   ├── positive/
│   │   ├── all_positive.wav           # 正向拼接音频
│   │   └── all_positive_sequence.json # 正向序列文档
│   ├── negative/
│   │   ├── all_negative.wav           # 负向拼接音频
│   │   └── all_negative_sequence.json # 负向序列文档
│   ├── all_prompts.wav                # 总拼接音频
│   └── all_prompts_sequence.json      # 总序列文档
```

#### 序列文档格式
```json
{
  "audio_file": "all_prompts.wav",
  "total_duration": 45.6,
  "sample_rate": 22050,
  "segments": [
    {
      "index": 1,
      "start_time": 0.0,
      "end_time": 1.2,
      "duration": 1.2,
      "text": "Hey Vibe",
      "speaker_id": 0,
      "sample_type": "positive"
    }
  ]
}
```

#### 使用方法
1. 在GUI界面中输入正向和负向文本
2. 点击"开始生成"按钮进行批量生成
3. 系统自动生成拼接音频和序列文档
4. 使用 `all_prompts.wav` 进行快速测试播放

详细使用说明请参考：[音频拼接功能使用指南.md](音频拼接功能使用指南.md)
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
  engine: "piper"  # "piper", "coqui", 或 "system"
  model_path: "model/piper-standard/en_GB-vctk-medium.onnx"
  config_path: "model/piper-standard/en_GB-vctk-medium.onnx.json"
  speaker_id: 0    # Piper模型说话人ID (0-108)
  language: "en_GB"
  speed: 1.0
  
  # Coqui TTS配置 (当engine为"coqui"时)
  # model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  # language: "zh"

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

- 问题报告: [GitHub Issues](https://github.com/Adam-byxiao/VoiceCommand-KWS_utils/issues)
- 功能请求: [GitHub Discussions](https://github.com/Adam-byxiao/VoiceCommand-KWS_utils/discussions)
- 邮件联系: your-email@example.com

## 🙏 致谢

- [Piper TTS](https://github.com/rhasspy/piper) - 快速、本地化的神经网络文本转语音系统
- [VITS2](https://github.com/daniilrobnikov/vits2) - 改进的变分推理文本转语音模型
- [Rhasspy](https://rhasspy.readthedocs.io/) - 开源语音助手工具包
- [VCTK数据集](https://datashare.ed.ac.uk/handle/10283/3443) - 英语多说话人语音数据集
- [librosa](https://librosa.org/) - 音频分析库
- [PyAudio](https://pypi.org/project/PyAudio/) - 音频播放库

---

**注意**: 本工具集主要用于研究和开发目的，请确保在使用时遵守相关法律法规和隐私政策。