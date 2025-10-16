# VoiceCommand-KWS工具集

一个专业的关键词唤醒(KWS)系统测试工具集，提供完整的数据生成、音频处理和测试功能。支持多种TTS引擎、音频增强技术和自动化测试流程。

## ✨ 主要特性

### 🎯 数据生成
- **多引擎TTS支持**: Piper等主流TTS引擎
- **智能音频增强**: 噪声添加、RIR混响、音量调节、音调变换
- **自动化数据集**: 正负样本自动生成和管理
- **批量处理**: 高效的大规模音频数据生成

### 🎵 音频处理
- **实时音频流**: 支持实时音频流处理和播放
- **丰富音频效果**: 混响、噪声、音调、速度调节等
- **格式兼容**: 支持WAV、MP3、FLAC等多种格式
- **质量优化**: 音频质量检测和自动优化

### 🧪 测试控制
- **自动化测试**: 完整的KWS模型测试和评估流程
- **性能分析**: 详细的准确率、召回率等性能指标
- **批量测试**: 支持大规模测试数据并行处理
- **实时监控**: 测试过程可视化监控和日志记录

### 🖥️ 用户界面
- **现代化GUI**: 基于wxPython的现代化桌面应用
- **Web界面**: Streamlit构建的Web应用界面
- **命令行工具**: 完整的CLI工具支持
- **可视化控制**: 直观的参数配置和结果展示

### ⚙️ 配置管理
- **YAML配置**: 灵活的YAML格式配置文件
- **预设模板**: 多种场景的预设配置模板
- **参数验证**: 自动配置参数验证和错误提示
- **动态更新**: 支持配置文件热更新

## 🚀 快速开始

## 🔧 核心功能详解

### 数据生成器
- **多引擎TTS**: 支持Piper、VCTK、系统TTS等多种引擎
- **音频增强**: 噪声添加、混响效果、音调变换、速度调节
- **批量生成**: 支持大规模并行数据生成
- **格式支持**: WAV、MP3、FLAC等多种音频格式

### 测试控制器
- **自动化测试**: 完整的KWS模型测试流程
- **性能评估**: 准确率、召回率、F1分数等指标
- **实时监控**: 测试过程可视化和日志记录
- **批量处理**: 支持大规模测试数据处理

### 音频处理工具
- **实时处理**: 支持实时音频流处理
- **效果处理**: 混响、噪声、音调、速度等效果
- **质量分析**: 音频质量检测和统计分析
- **格式转换**: 多种音频格式之间的转换

## 📱 应用界面

### 现代化桌面GUI
基于wxPython构建的现代化桌面应用，提供：
- 直观的参数配置界面
- 实时音频播放和监控
- 可视化的测试结果展示
- 完整的TTS和音频处理功能

### Web应用界面
基于Streamlit构建的Web应用，包含：
- **主界面**: 统一的工具导航和概览
- **数据生成工具**: 可视化的数据生成配置
- **TTS播报工具**: 文本转语音和批量处理

## 📋 使用示例

### 基础数据生成
```python
from kws_utils.data_generator import DataGenerator
from kws_utils.utils import ConfigManager

# 加载配置
config = ConfigManager("configs/piper_config.yaml").get_config()
generator = DataGenerator.from_config(config)

# 生成唤醒词数据
wake_words = ["你好小助手", "打开音乐", "关闭灯光"]
generator.generate_positive_samples(
    texts=wake_words,
    output_dir="data/positive",
    num_samples_per_text=50
)

# 生成负样本数据
normal_texts = ["今天天气不错", "我要去买东西", "明天有什么安排"]
generator.generate_negative_samples(
    texts=normal_texts,
    output_dir="data/negative",
    num_samples_per_text=100
)
```

### 音频增强处理
```python
from kws_utils.data_generator import ModernAudioAugmenter

# 创建音频增强器
augmenter = ModernAudioAugmenter()

# 添加噪声效果
augmented_audio = augmenter.add_noise(
    audio_data, 
    noise_type="white", 
    snr_db=10
)

# 添加混响效果
reverb_audio = augmenter.add_reverb(
    audio_data,
    room_size="medium",
    wet_level=0.3
)
```

### 自动化测试
```python
from kws_utils.test_controller import TestController

# 创建测试控制器
controller = TestController(
    model_path="models/kws_model.onnx",
    test_data_dir="data/test_audio"
)

# 运行测试
results = controller.run_batch_test(
    output_dir="results/test_results",
    generate_report=True
)

print(f"测试完成，准确率: {results.accuracy:.2%}")
```

## 🎯 配置管理

### 预设配置
项目提供多种预设配置文件：
- `default_config.yaml`: 默认配置，适合快速开始
- `piper_config.yaml`: Piper TTS专用配置
- `high_quality_config.yaml`: 高质量音频生成配置
- `quick_test_config.yaml`: 快速测试配置

### 自定义配置
```yaml
# 示例配置文件
tts:
  engine: "piper"
  model_path: "model/piper-standard"
  voice: "zh_CN-huayan-medium"

audio:
  sample_rate: 16000
  channels: 1
  bit_depth: 16

augmentation:
  noise:
    enabled: true
    types: ["white", "pink", "brown"]
    snr_range: [5, 20]
  
  reverb:
    enabled: true
    room_sizes: ["small", "medium", "large"]
    wet_level_range: [0.1, 0.5]

dataset:
  positive_samples: 1000
  negative_samples: 2000
  train_ratio: 0.7
  val_ratio: 0.15
  test_ratio: 0.15
```

## 📁 项目结构

```
VoiceCommand-KWS_utils/
├── app/                          # 🖥️ 应用程序
│   ├── main.py                   # Streamlit Web主界面
│   ├── modern_kws_gui.py         # 现代化桌面GUI (wxPython)
│   ├── kws_data_generator_ui.py  # 数据生成Web界面
│   ├── tts_broadcast_ui.py       # TTS播报Web界面
│   ├── piper_tts_app.py          # Piper TTS应用
│   ├── real_audio_app.py         # 真实语音处理应用
│   ├── real_audio_processor.py   # 真实语音处理器
│   └── rir_gui_integration.py    # RIR混响GUI集成
├── kws_utils/                    # 🛠️ 核心工具包
│   ├── data_generator/           # 数据生成模块
│   │   ├── tts_generator.py      # TTS生成器
│   │   ├── noise_augmenter.py    # 噪声增强器
│   │   ├── modern_audio_augmenter.py # 现代音频增强器
│   │   ├── rir_processor.py      # RIR混响处理器
│   │   ├── data_generator.py     # 数据生成器主类
│   │   ├── dataset_manager.py    # 数据集管理器
│   │   └── audio_effects.py      # 音频效果处理
│   ├── test_controller/          # 测试控制模块
│   │   ├── audio_player.py       # 音频播放器
│   │   ├── test_controller.py    # 测试控制器
│   │   ├── test_scheduler.py     # 测试调度器
│   │   └── cli.py                # 测试命令行接口
│   ├── utils/                    # 通用工具模块
│   │   ├── audio_utils.py        # 音频处理工具
│   │   ├── config_manager.py     # 配置管理器
│   │   ├── logger.py             # 日志管理器
│   │   └── file_utils.py         # 文件操作工具
│   └── cli.py                    # 主命令行接口
├── configs/                      # ⚙️ 配置文件
│   ├── default_config.yaml       # 默认配置
│   ├── piper_config.yaml         # Piper TTS配置
│   ├── vctk_config.yaml          # VCTK配置
│   ├── high_quality_config.yaml  # 高质量配置
│   ├── quick_test_config.yaml    # 快速测试配置
│   ├── real_audio_config.yaml    # 真实音频配置
│   └── vits_vctk_config.yaml     # VITS VCTK配置
├── data/                         # 📁 数据目录
│   ├── datasets/                 # 数据集存储
│   ├── generated/                # 生成的数据
│   ├── noise/                    # 噪声文件
│   ├── rir/                      # 房间脉冲响应
│   └── test_audio/               # 测试音频文件
├── examples/                     # 📚 示例代码
│   ├── basic_usage.py            # 基础使用示例
│   ├── advanced_data_generation.py # 高级数据生成
│   ├── batch_processing.py       # 批量处理示例
│   ├── piper_integration_example.py # Piper集成示例
│   ├── real_audio_processing_example.py # 真实音频处理示例
│   └── test_automation.py        # 测试自动化示例
├── docs/                         # 📖 文档
│   ├── User_Guide.md             # 用户使用指南
│   ├── Configuration.md          # 配置参数说明
│   └── API_Reference.md          # API参考文档
├── model/                        # 🤖 模型文件
│   └── piper-standard/           # Piper模型目录
├── logs/                         # 📝 日志文件
├── tests/                        # 🧪 测试代码
├── requirements.txt              # 📦 Python依赖包
├── setup.py                      # 🔧 安装配置脚本
├── generate_vits_config.py       # VITS配置生成器
├── piper_demo.py                 # Piper演示脚本
├── preprocess_noise_files.py     # 噪声文件预处理工具
└── README.md                     # 📋 项目说明文档
```

## 🚀 安装指南

### 环境要求
- **Python**: 3.8+ (推荐3.9+)
- **操作系统**: Windows 10+, macOS 10.15+, Ubuntu 18.04+
- **内存**: 最少4GB RAM (推荐8GB+)
- **存储**: 至少2GB可用空间
- **音频设备**: 支持音频播放的设备

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/Adam-byxiao/VoiceCommand-KWS_utils.git
cd VoiceCommand-KWS_utils
```

2. **创建虚拟环境** (推荐)
```bash
# 使用conda
conda create -n kws-utils python=3.9
conda activate kws-utils

# 或使用venv
python -m venv kws-env
source kws-env/bin/activate  # Linux/macOS
# kws-env\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置环境**
```bash
# 创建必要目录
mkdir -p data/generated logs output

# 下载Piper模型（可选）
# 将模型文件放置到 model/piper-standard/ 目录
```

5. **验证安装**
```bash
python -c "import kws_utils; print('安装成功!')"
```

## 🖥️ 启动应用

### 现代化桌面GUI
```bash
cd app
python modern_kws_gui.py
```

### Web应用界面
```bash
cd app
python main.py
# 或使用 streamlit run main.py
```

### 命令行工具
```bash
# 查看帮助
kws --help

# 生成测试数据
kws generate --config configs/default_config.yaml --output data/generated

# 运行测试
kws test --model-path your_model.onnx --test-dir data/test_audio
```

## 📚 详细文档

- **[用户指南](docs/User_Guide.md)**: 详细的使用说明和教程
- **[配置说明](docs/Configuration.md)**: 配置参数详细说明
- **[API参考](docs/API_Reference.md)**: 完整的API文档
- **[Piper使用指南](PIPER_USAGE.md)**: Piper TTS使用说明

## 🔧 核心依赖

### 音频处理
- **soundfile**: 音频文件读写
- **librosa**: 音频信号处理
- **pydub**: 音频格式转换
- **pygame**: 音频播放控制
- **scipy**: 科学计算和信号处理

### TTS引擎
- **piper-tts**: 高质量神经网络TTS
- **pyttsx3**: 系统TTS接口

### GUI框架
- **wxPython**: 现代化桌面GUI
- **streamlit**: Web应用框架
- **tkinter**: 基础GUI组件

### 数据处理
- **numpy**: 数值计算
- **pandas**: 数据分析
- **pyyaml**: 配置文件解析

## ❓ 常见问题

### 安装问题
**Q: 安装依赖时出现错误？**
A: 请确保Python版本>=3.8，并尝试升级pip：`pip install --upgrade pip`

**Q: 音频播放没有声音？**
A: 检查系统音频设备，确保pygame能正常初始化：
```python
import pygame
pygame.mixer.init()
```

### 使用问题
**Q: TTS生成的音频质量不好？**
A: 尝试使用高质量配置：`configs/high_quality_config.yaml`

**Q: 数据生成速度慢？**
A: 可以调整配置中的并行处理参数，或使用快速测试配置

### 配置问题
**Q: 如何添加自定义噪声文件？**
A: 将噪声文件放入`data/noise/`目录，支持WAV、MP3等格式

**Q: 如何更换TTS语音？**
A: 修改配置文件中的`tts.voice`参数，或下载其他Piper模型

## 🤝 贡献指南

我们欢迎社区贡献！请遵循以下步骤：

1. **Fork项目** 到你的GitHub账户
2. **创建功能分支**: `git checkout -b feature/amazing-feature`
3. **提交更改**: `git commit -m 'Add amazing feature'`
4. **推送分支**: `git push origin feature/amazing-feature`
5. **创建Pull Request**

### 开发规范
- 遵循PEP 8编码规范
- 添加适当的注释和文档
- 编写单元测试
- 确保代码通过所有测试

## 📄 许可证

本项目采用MIT许可证 - 详见 [LICENSE](LICENSE) 文件

## 📞 联系方式

- **项目主页**: https://github.com/Adam-byxiao/VoiceCommand-KWS_utils
- **问题反馈**: https://github.com/Adam-byxiao/VoiceCommand-KWS_utils/issues
- **讨论区**: https://github.com/Adam-byxiao/VoiceCommand-KWS_utils/discussions

## 🙏 致谢

感谢以下开源项目的支持：
- [Piper TTS](https://github.com/rhasspy/piper) - 高质量神经网络TTS
- [Streamlit](https://streamlit.io/) - 快速Web应用开发
- [wxPython](https://wxpython.org/) - 跨平台GUI工具包
- [LibROSA](https://librosa.org/) - 音频分析库
- [NumPy](https://numpy.org/) - 科学计算基础

## ⭐ Star History

如果这个项目对你有帮助，请给我们一个Star！⭐

---

**免责声明**: 本工具集仅用于研究和开发目的，请遵守相关法律法规和使用条款。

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