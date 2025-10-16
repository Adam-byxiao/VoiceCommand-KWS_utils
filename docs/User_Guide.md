# VoiceCommand-KWS工具集 用户指南

欢迎使用VoiceCommand-KWS工具集！本指南将帮助您快速上手并充分利用这个强大的关键词唤醒系统开发工具。

## 📋 目录

1. [🚀 快速入门](#-快速入门)
2. [🖥️ 应用界面使用](#️-应用界面使用)
3. [📊 数据生成](#-数据生成)
4. [🧪 测试执行](#-测试执行)
5. [⚙️ 配置管理](#️-配置管理)
6. [🎵 音频处理](#-音频处理)
7. [🔧 高级功能](#-高级功能)
8. [💡 最佳实践](#-最佳实践)
9. [❓ 常见问题](#-常见问题)

---

## 🚀 快速入门

### 第一个示例：生成测试数据

让我们从一个简单的例子开始，使用Python API生成KWS测试数据。

```python
from kws_utils.data_generator import DataGenerator
from kws_utils.utils import ConfigManager

# 1. 加载配置
config_manager = ConfigManager("configs/default_config.yaml")
config = config_manager.get_config()

# 2. 创建数据生成器
generator = DataGenerator.from_config(config)

# 3. 定义唤醒词和普通语音
wake_words = ["你好小助手", "打开音乐", "关闭灯光"]
normal_speech = ["今天天气不错", "我要去买东西", "明天有什么安排"]

# 4. 生成正样本（唤醒词）
print("正在生成唤醒词数据...")
generator.generate_positive_samples(
    texts=wake_words,
    output_dir="data/positive",
    num_samples_per_text=50
)

# 5. 生成负样本（普通语音）
print("正在生成负样本数据...")
generator.generate_negative_samples(
    texts=normal_speech,
    output_dir="data/negative",
    num_samples_per_text=100
)

print("✅ 数据生成完成！")
```

### 使用GUI界面（推荐新手）

如果您更喜欢图形界面，可以直接启动GUI应用：

#### 现代化桌面GUI
```bash
cd app
python modern_kws_gui.py
```

#### Web界面
```bash
cd app
python main.py
```

### 命令行快速使用

```bash
# 生成测试数据
kws generate --config configs/piper_config.yaml --output data/generated

# 运行模型测试
kws test --model-path your_model.onnx --test-dir data/test_audio

# 查看帮助信息
kws --help
```

---

## 🖥️ 应用界面使用

### 现代化桌面GUI

现代化桌面GUI提供了最完整的功能体验，适合日常开发使用。

#### 启动应用
```bash
cd app
python modern_kws_gui.py
```

#### 主要功能模块

**1. 数据生成模块**
- 📝 文本输入：支持批量输入唤醒词和负样本文本
- 🎵 TTS配置：选择语音引擎、语音人、语速等参数
- 🔊 音频增强：添加噪声、混响、音量变化等效果
- 📊 批量生成：一键生成大量训练数据

**2. 音频处理模块**
- 🎛️ 实时音频处理：支持麦克风输入和文件处理
- 🔧 音频效果：噪声添加、音量调节、格式转换
- 📈 频谱分析：实时显示音频频谱和特征
- 💾 批量处理：支持文件夹批量音频处理

**3. 测试控制模块**
- 🧪 模型测试：加载ONNX模型进行KWS测试
- 📋 测试用例管理：创建、编辑、执行测试用例
- 📊 结果分析：详细的测试报告和性能指标
- 🔄 自动化测试：支持批量测试和定时测试

#### 使用技巧
- 使用 `Ctrl+S` 快速保存当前配置
- 使用 `F5` 刷新音频设备列表
- 右键点击音频文件可快速预览
- 支持拖拽文件到应用窗口

### Web界面（Streamlit）

Web界面提供了简洁的操作体验，适合快速原型开发。

#### 启动应用
```bash
cd app
python main.py
```

#### 功能特点
- 🌐 浏览器访问：无需安装客户端
- 📱 响应式设计：支持移动设备访问
- 🔄 实时更新：参数调整实时生效
- 📊 可视化图表：直观的数据展示

### 命令行界面

命令行界面适合自动化脚本和批处理任务。

#### 基本命令
```bash
# 查看所有可用命令
kws --help

# 数据生成
kws generate --help

# 测试执行
kws test --help

# 配置管理
kws config --help
```

---

## 📊 数据生成

### TTS引擎配置

#### Piper TTS（推荐）

Piper是一个快速、轻量级的TTS引擎，特别适合中文语音合成。

```yaml
# configs/piper_config.yaml
tts:
  engine: "piper"
  model_path: "models/piper/zh_CN-huayan-medium.onnx"
  config_path: "models/piper/zh_CN-huayan-medium.onnx.json"
  speed: 1.0
  noise_scale: 0.667
  noise_w: 0.8
```

```python
from kws_utils.data_generator import PiperTTSGenerator

# 创建Piper TTS生成器
tts_generator = PiperTTSGenerator(
    model_path="models/piper/zh_CN-huayan-medium.onnx",
    config_path="models/piper/zh_CN-huayan-medium.onnx.json"
)

# 合成语音
success = tts_generator.synthesize_text(
    text="你好小助手",
    output_path="output/hello.wav",
    speed=1.2,
    noise_scale=0.667
)
```

#### Coqui TTS

```yaml
# configs/coqui_config.yaml
tts:
  engine: "coqui"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  language: "zh"
  speed: 1.0
  pitch: 0.0
  volume: 1.0
```

#### 系统TTS

```yaml
# configs/system_tts_config.yaml
tts:
  engine: "system"
  voice: "zh-CN-XiaoxiaoNeural"  # Windows SAPI语音
  speed: 1.0
  volume: 1.0
```

### 音频增强配置

#### 噪声增强

```python
from kws_utils.data_generator import NoiseAugmenter

# 创建噪声增强器
augmenter = NoiseAugmenter(
    noise_dir="data/noise",
    rir_dir="data/rir"
)

# 添加不同类型的背景噪声
noise_configs = [
    {"type": "cafe", "snr_range": [10, 20]},
    {"type": "street", "snr_range": [5, 15]},
    {"type": "office", "snr_range": [15, 25]},
    {"type": "home", "snr_range": [20, 30]}
]

for config in noise_configs:
    augmenter.add_background_noise(
        audio_path="clean_audio.wav",
        output_path=f"noisy_{config['type']}.wav",
        noise_type=config["type"],
        snr_db=random.uniform(*config["snr_range"])
    )
```

#### 混响效果

```python
# 应用不同房间的混响效果
reverb_configs = [
    {"room_size": 0.3, "damping": 0.5, "name": "small_room"},
    {"room_size": 0.7, "damping": 0.3, "name": "large_room"},
    {"room_size": 0.9, "damping": 0.1, "name": "hall"}
]

for config in reverb_configs:
    augmenter.apply_reverb(
        audio_path="clean_audio.wav",
        output_path=f"reverb_{config['name']}.wav",
        room_size=config["room_size"],
        damping=config["damping"]
    )
```

### 批量数据生成

#### 完整数据集生成

```python
from kws_utils.data_generator import DataGenerator

# 创建数据生成器
generator = DataGenerator.from_config(config)

# 定义唤醒词和负样本
wake_words = [
    "你好小助手", "打开音乐", "关闭灯光", "设置闹钟",
    "播放新闻", "查看天气", "发送消息", "拨打电话"
]

negative_texts = [
    "今天天气不错", "我要去买东西", "明天有什么安排",
    "这个电影很好看", "我们去吃饭吧", "工作进展如何"
]

# 生成完整数据集
dataset_info = generator.generate_complete_dataset(
    positive_texts=wake_words,
    negative_texts=negative_texts,
    output_dir="data/kws_dataset",
    samples_per_text=100,
    augmentation_factor=3,  # 每个样本生成3个增强版本
    split_ratios={"train": 0.7, "val": 0.15, "test": 0.15}
)

print(f"✅ 数据集生成完成:")
print(f"📊 训练集: {dataset_info['train']['count']} 个样本")
print(f"📊 验证集: {dataset_info['val']['count']} 个样本") 
print(f"📊 测试集: {dataset_info['test']['count']} 个样本")
```

#### 多语音人生成

```python
# 使用多个语音人生成数据
speakers = [
    {"name": "xiaoxiao", "gender": "female"},
    {"name": "yunyang", "gender": "male"},
    {"name": "xiaoyi", "gender": "female"}
]

for speaker in speakers:
    generator.set_speaker(speaker["name"])
    
    # 为每个语音人生成数据
    generator.generate_positive_samples(
        texts=wake_words,
        output_dir=f"data/speakers/{speaker['name']}/positive",
        num_samples_per_text=50
    )
```

---

## 🧪 测试执行

### 模型加载与配置

#### 加载ONNX模型

```python
from kws_utils.test_controller import KWSModelTester

# 创建模型测试器
tester = KWSModelTester(
    model_path="models/kws_model.onnx",
    threshold=0.5,
    sample_rate=16000
)

# 验证模型加载
if tester.is_model_loaded():
    print("✅ 模型加载成功")
    print(f"📊 输入形状: {tester.get_input_shape()}")
    print(f"📊 输出形状: {tester.get_output_shape()}")
```

### 创建测试用例

#### 手动创建测试用例

```python
from kws_utils.test_controller import TestCase

# 创建单个测试用例
test_case = TestCase(
    id="wake_word_001",
    name="唤醒词检测测试",
    audio_file="data/test/wake_word.wav",
    expected_result=True,
    timeout=5.0,
    metadata={
        "speaker": "female",
        "noise_level": "low",
        "environment": "quiet"
    }
)
```

#### 从数据集批量创建

```python
from kws_utils.test_controller import TestController

controller = TestController()

# 从目录自动创建测试用例
test_cases = controller.create_test_cases_from_directory(
    data_dir="data/test",
    positive_pattern="*positive*",
    negative_pattern="*negative*",
    recursive=True
)

print(f"📋 创建了 {len(test_cases)} 个测试用例")

# 按类别分组
positive_cases = [tc for tc in test_cases if tc.expected_result]
negative_cases = [tc for tc in test_cases if not tc.expected_result]

print(f"✅ 正样本: {len(positive_cases)} 个")
print(f"❌ 负样本: {len(negative_cases)} 个")
```

### 执行测试

#### 单个测试

```python
# 运行单个测试
result = controller.run_single_test(test_case)

print(f"🎯 测试结果: {'通过' if result.passed else '失败'}")
print(f"📊 置信度: {result.confidence:.3f}")
print(f"⏱️ 响应时间: {result.response_time:.3f}秒")
print(f"🔊 音频时长: {result.audio_duration:.2f}秒")
```

#### 批量测试

```python
# 运行批量测试
results = controller.run_batch_tests(
    test_cases=test_cases,
    parallel=True,
    max_workers=4,
    progress_callback=lambda i, total: print(f"进度: {i}/{total}")
)

# 统计结果
passed = sum(1 for r in results if r.passed)
failed = len(results) - passed

print(f"📊 测试完成:")
print(f"✅ 通过: {passed}/{len(results)} ({passed/len(results)*100:.1f}%)")
print(f"❌ 失败: {failed}/{len(results)} ({failed/len(results)*100:.1f}%)")
```

#### 性能测试

```python
# 运行性能基准测试
benchmark_results = controller.run_performance_benchmark(
    test_cases=test_cases[:100],  # 使用前100个测试用例
    iterations=5,
    warmup_iterations=2
)

print(f"⚡ 性能测试结果:")
print(f"📊 平均响应时间: {benchmark_results['avg_response_time']:.3f}秒")
print(f"📊 最大响应时间: {benchmark_results['max_response_time']:.3f}秒")
print(f"📊 最小响应时间: {benchmark_results['min_response_time']:.3f}秒")
print(f"📊 吞吐量: {benchmark_results['throughput']:.1f} 样本/秒")
```

### 测试报告生成

#### 详细报告

```python
from kws_utils.test_controller import TestReporter

# 创建报告生成器
reporter = TestReporter()

# 生成详细报告
report = reporter.generate_detailed_report(
    results=results,
    output_dir="reports",
    include_plots=True,
    include_audio_analysis=True
)

print(f"📄 报告已生成: {report['html_path']}")
print(f"📊 图表已保存: {report['plots_dir']}")
```

#### 性能分析

```python
# 生成性能分析报告
performance_report = reporter.analyze_performance(
    results=results,
    group_by=["speaker", "noise_level", "environment"]
)

# 显示关键指标
for group, metrics in performance_report.items():
    print(f"📊 {group}:")
    print(f"  准确率: {metrics['accuracy']:.3f}")
    print(f"  精确率: {metrics['precision']:.3f}")
    print(f"  召回率: {metrics['recall']:.3f}")
    print(f"  F1分数: {metrics['f1_score']:.3f}")
```

---

## 🎵 音频处理

### 实时音频处理

#### 麦克风输入处理

```python
from kws_utils.audio_processor import RealTimeAudioProcessor

# 创建实时音频处理器
processor = RealTimeAudioProcessor(
    sample_rate=16000,
    chunk_size=1024,
    channels=1
)

# 开始实时处理
def audio_callback(audio_data):
    # 应用音频效果
    processed = processor.apply_effects(audio_data, effects=[
        {"type": "noise_reduction", "strength": 0.5},
        {"type": "volume_normalize", "target_db": -20},
        {"type": "high_pass_filter", "cutoff": 80}
    ])
    
    # 检测唤醒词
    detection_result = tester.detect_wake_word(processed)
    if detection_result.detected:
        print(f"🎯 检测到唤醒词! 置信度: {detection_result.confidence:.3f}")

# 启动实时处理
processor.start_stream(callback=audio_callback)
```

#### 文件批量处理

```python
from kws_utils.audio_processor import BatchAudioProcessor

# 创建批量处理器
batch_processor = BatchAudioProcessor()

# 定义处理流水线
pipeline = [
    {"type": "resample", "target_rate": 16000},
    {"type": "normalize", "method": "peak"},
    {"type": "trim_silence", "threshold": 0.01},
    {"type": "apply_gain", "gain_db": 3.0}
]

# 批量处理音频文件
results = batch_processor.process_directory(
    input_dir="data/raw_audio",
    output_dir="data/processed_audio",
    pipeline=pipeline,
    file_pattern="*.wav",
    parallel=True
)

print(f"✅ 处理完成: {len(results)} 个文件")
```

### 音频特征提取

#### MFCC特征

```python
from kws_utils.audio_processor import FeatureExtractor

# 创建特征提取器
extractor = FeatureExtractor()

# 提取MFCC特征
mfcc_features = extractor.extract_mfcc(
    audio_path="audio.wav",
    n_mfcc=13,
    n_fft=2048,
    hop_length=512
)

print(f"📊 MFCC特征形状: {mfcc_features.shape}")
```

#### 频谱特征

```python
# 提取梅尔频谱
mel_spectrogram = extractor.extract_mel_spectrogram(
    audio_path="audio.wav",
    n_mels=80,
    fmin=80,
    fmax=8000
)

# 可视化频谱
extractor.plot_spectrogram(
    mel_spectrogram,
    output_path="spectrogram.png",
    title="梅尔频谱图"
)
```

---

## ⚙️ 配置管理

### 配置文件结构

#### 主配置文件

```yaml
# configs/default_config.yaml
project:
  name: "KWS测试项目"
  version: "1.0.0"
  output_dir: "data/output"

tts:
  engine: "piper"
  model_path: "models/piper/zh_CN-huayan-medium.onnx"
  config_path: "models/piper/zh_CN-huayan-medium.onnx.json"
  speed: 1.0
  noise_scale: 0.667

audio:
  sample_rate: 16000
  channels: 1
  bit_depth: 16
  format: "wav"

augmentation:
  noise_dir: "data/noise"
  rir_dir: "data/rir"
  snr_range: [5, 25]
  volume_range: [0.7, 1.3]

testing:
  model_path: "models/kws_model.onnx"
  threshold: 0.5
  batch_size: 32
  timeout: 5.0
```

#### 环境特定配置

```yaml
# configs/production_config.yaml
extends: "default_config.yaml"

project:
  output_dir: "/data/production/output"

tts:
  speed: 1.2  # 生产环境使用更快语速

testing:
  threshold: 0.7  # 生产环境使用更高阈值
  batch_size: 64
```

### 配置管理API

#### 加载和使用配置

```python
from kws_utils.utils import ConfigManager

# 加载配置
config_manager = ConfigManager("configs/default_config.yaml")
config = config_manager.get_config()

# 访问配置项
tts_config = config.tts
audio_config = config.audio

print(f"TTS引擎: {tts_config.engine}")
print(f"采样率: {audio_config.sample_rate}")
```

#### 动态配置更新

```python
# 运行时更新配置
config_manager.update_config({
    "tts.speed": 1.5,
    "testing.threshold": 0.6
})

# 保存配置
config_manager.save_config("configs/updated_config.yaml")
```

#### 配置验证

```python
# 验证配置完整性
validation_result = config_manager.validate_config()

if validation_result.is_valid:
    print("✅ 配置验证通过")
else:
    print("❌ 配置验证失败:")
    for error in validation_result.errors:
        print(f"  - {error}")
```

---

## 🔧 高级功能

### 自定义插件开发

#### 创建TTS插件

```python
from kws_utils.data_generator import BaseTTSEngine

class CustomTTSEngine(BaseTTSEngine):
    def __init__(self, config):
        super().__init__(config)
        self.engine_name = "custom_tts"
    
    def synthesize(self, text, output_path, **kwargs):
        # 实现自定义TTS逻辑
        try:
            # 您的TTS实现代码
            success = self._generate_audio(text, output_path)
            return success
        except Exception as e:
            self.logger.error(f"TTS合成失败: {e}")
            return False
    
    def _generate_audio(self, text, output_path):
        # 具体的音频生成逻辑
        pass

# 注册插件
from kws_utils.data_generator import TTSEngineRegistry
TTSEngineRegistry.register("custom", CustomTTSEngine)
```

#### 创建音频效果插件

```python
from kws_utils.audio_processor import BaseAudioEffect

class CustomReverbEffect(BaseAudioEffect):
    def __init__(self, room_size=0.5, damping=0.5):
        self.room_size = room_size
        self.damping = damping
    
    def apply(self, audio_data, sample_rate):
        # 实现自定义混响效果
        processed_audio = self._apply_reverb(
            audio_data, 
            self.room_size, 
            self.damping
        )
        return processed_audio
    
    def _apply_reverb(self, audio, room_size, damping):
        # 混响算法实现
        pass

# 使用自定义效果
effect = CustomReverbEffect(room_size=0.8, damping=0.3)
processed_audio = effect.apply(audio_data, sample_rate=16000)
```

### 分布式处理

#### 多进程数据生成

```python
from kws_utils.data_generator import DistributedDataGenerator
from multiprocessing import Pool

# 创建分布式生成器
distributed_generator = DistributedDataGenerator(
    config=config,
    num_workers=8
)

# 大规模数据生成
texts = ["唤醒词{}".format(i) for i in range(1000)]

results = distributed_generator.generate_parallel(
    texts=texts,
    output_dir="data/large_dataset",
    samples_per_text=100
)

print(f"✅ 生成完成: {sum(results)} 个音频文件")
```

#### 集群测试

```python
from kws_utils.test_controller import ClusterTestController

# 配置集群节点
cluster_config = {
    "nodes": [
        {"host": "192.168.1.10", "port": 8080},
        {"host": "192.168.1.11", "port": 8080},
        {"host": "192.168.1.12", "port": 8080}
    ],
    "load_balancer": "round_robin"
}

# 创建集群测试控制器
cluster_controller = ClusterTestController(cluster_config)

# 分布式测试执行
results = cluster_controller.run_distributed_tests(
    test_cases=large_test_suite,
    chunk_size=100
)
```

### 模型优化

#### 模型量化

```python
from kws_utils.model_optimizer import ModelQuantizer

# 创建量化器
quantizer = ModelQuantizer()

# 量化ONNX模型
quantized_model_path = quantizer.quantize_model(
    model_path="models/kws_model.onnx",
    output_path="models/kws_model_quantized.onnx",
    quantization_mode="dynamic",  # 或 "static"
    calibration_data="data/calibration"
)

print(f"✅ 量化模型已保存: {quantized_model_path}")

# 比较性能
original_size = quantizer.get_model_size("models/kws_model.onnx")
quantized_size = quantizer.get_model_size(quantized_model_path)

print(f"📊 原始模型大小: {original_size:.2f} MB")
print(f"📊 量化模型大小: {quantized_size:.2f} MB")
print(f"📊 压缩比: {original_size/quantized_size:.2f}x")
```

---

## 💡 最佳实践

### 数据质量保证

#### 音频质量检查

```python
from kws_utils.quality_control import AudioQualityChecker

# 创建质量检查器
quality_checker = AudioQualityChecker()

# 检查音频质量
quality_report = quality_checker.check_directory(
    audio_dir="data/generated",
    checks=[
        "sample_rate_consistency",
        "silence_detection",
        "clipping_detection",
        "noise_level_analysis"
    ]
)

# 显示质量报告
for file_path, issues in quality_report.items():
    if issues:
        print(f"⚠️ {file_path}:")
        for issue in issues:
            print(f"  - {issue}")
```

#### 数据平衡性检查

```python
from kws_utils.quality_control import DatasetBalanceChecker

# 检查数据集平衡性
balance_checker = DatasetBalanceChecker()

balance_report = balance_checker.analyze_dataset(
    dataset_dir="data/kws_dataset",
    group_by=["speaker", "noise_type", "label"]
)

# 可视化数据分布
balance_checker.plot_distribution(
    balance_report,
    output_path="reports/data_distribution.png"
)
```

### 性能优化

#### 内存管理

```python
# 使用生成器减少内存占用
def audio_generator(file_list, batch_size=32):
    for i in range(0, len(file_list), batch_size):
        batch_files = file_list[i:i+batch_size]
        batch_audio = []
        
        for file_path in batch_files:
            audio_data = load_audio(file_path)
            batch_audio.append(audio_data)
        
        yield batch_audio
        
        # 清理内存
        del batch_audio

# 批量处理
for audio_batch in audio_generator(audio_files):
    results = model.predict(audio_batch)
    # 处理结果
```

#### 缓存策略

```python
from kws_utils.utils import CacheManager

# 启用缓存
cache_manager = CacheManager(
    cache_dir="cache",
    max_size_gb=5.0,
    ttl_hours=24
)

# 缓存TTS结果
@cache_manager.cache_result
def generate_tts_audio(text, voice, speed):
    return tts_engine.synthesize(text, voice=voice, speed=speed)

# 缓存特征提取结果
@cache_manager.cache_result
def extract_features(audio_path):
    return feature_extractor.extract(audio_path)
```

### 错误处理和日志

#### 完善的错误处理

```python
from kws_utils.utils import Logger, ErrorHandler

# 配置日志
logger = Logger("kws_app", level="INFO")
error_handler = ErrorHandler(logger)

try:
    # 数据生成
    with error_handler.context("数据生成"):
        generator.generate_dataset(texts, output_dir)
    
    # 模型测试
    with error_handler.context("模型测试"):
        results = controller.run_tests(test_cases)
        
except Exception as e:
    error_handler.handle_error(e, context="主流程")
    # 发送错误通知
    error_handler.send_notification(
        message=f"处理失败: {str(e)}",
        channels=["email", "slack"]
    )
```

---

## ❓ 常见问题

### 安装和环境问题

**Q: 安装依赖时出现编译错误？**

A: 这通常是由于缺少编译工具导致的。请按以下步骤解决：

```bash
# Windows用户
# 1. 安装Visual Studio Build Tools
# 2. 安装预编译的wheel包
pip install --only-binary=all -r requirements.txt

# 如果仍有问题，使用conda安装
conda install pytorch torchaudio -c pytorch
pip install -r requirements.txt --no-deps
```

**Q: 音频设备无法识别？**

A: 检查音频驱动和权限设置：

```python
# 列出可用音频设备
from kws_utils.audio_processor import AudioDeviceManager

device_manager = AudioDeviceManager()
devices = device_manager.list_devices()

for device in devices:
    print(f"设备: {device.name}, 类型: {device.type}")

# 测试设备
device_manager.test_device(device_id=0)
```

### 性能问题

**Q: 数据生成速度太慢？**

A: 尝试以下优化方法：

1. **启用并行处理**：
```python
generator = DataGenerator.from_config(config)
generator.set_parallel_workers(8)  # 根据CPU核心数调整
```

2. **使用更快的TTS引擎**：
```yaml
tts:
  engine: "piper"  # 比Coqui TTS更快
```

3. **减少音频质量**：
```yaml
audio:
  sample_rate: 16000  # 而不是44100
  bit_depth: 16       # 而不是32
```

**Q: 模型推理速度慢？**

A: 优化推理性能：

```python
# 1. 使用量化模型
tester = KWSModelTester(
    model_path="models/kws_model_quantized.onnx",
    providers=["CPUExecutionProvider"]  # 或使用GPU
)

# 2. 批量推理
results = tester.batch_predict(audio_batch, batch_size=32)

# 3. 启用模型缓存
tester.enable_model_cache(cache_size=100)
```

### 数据质量问题

**Q: 生成的音频质量不好？**

A: 检查和改善音频质量：

```python
# 1. 调整TTS参数
tts_config = {
    "speed": 1.0,           # 正常语速
    "noise_scale": 0.667,   # 降低噪声
    "noise_w": 0.8          # 调整音调变化
}

# 2. 后处理音频
from kws_utils.audio_processor import AudioPostProcessor

processor = AudioPostProcessor()
processed_audio = processor.enhance_quality(
    audio_path="raw_audio.wav",
    operations=[
        "noise_reduction",
        "normalize_volume",
        "remove_silence"
    ]
)
```

**Q: 数据集不平衡？**

A: 平衡数据集：

```python
from kws_utils.data_generator import DatasetBalancer

balancer = DatasetBalancer()

# 自动平衡数据集
balanced_dataset = balancer.balance_dataset(
    dataset_dir="data/imbalanced",
    output_dir="data/balanced",
    strategy="oversample",  # 或 "undersample"
    target_ratio=1.0
)
```

### 测试问题

**Q: 测试结果不稳定？**

A: 提高测试稳定性：

```python
# 1. 增加测试样本数量
test_cases = controller.create_test_cases_from_directory(
    data_dir="data/test",
    min_samples_per_class=1000
)

# 2. 使用交叉验证
from kws_utils.test_controller import CrossValidator

validator = CrossValidator(k_folds=5)
cv_results = validator.cross_validate(
    model=tester,
    dataset=test_cases,
    metrics=["accuracy", "precision", "recall", "f1"]
)

# 3. 多次运行取平均
final_results = []
for i in range(10):
    results = controller.run_batch_tests(test_cases)
    final_results.append(results)

avg_accuracy = np.mean([r.accuracy for r in final_results])
```

### 配置问题

**Q: 配置文件格式错误？**

A: 验证和修复配置：

```python
from kws_utils.utils import ConfigValidator

# 验证配置文件
validator = ConfigValidator()
validation_result = validator.validate_file("configs/my_config.yaml")

if not validation_result.is_valid:
    print("配置错误:")
    for error in validation_result.errors:
        print(f"  - 行 {error.line}: {error.message}")
    
    # 自动修复常见错误
    fixed_config = validator.auto_fix(validation_result)
    validator.save_config(fixed_config, "configs/my_config_fixed.yaml")
```

---

## 📞 技术支持

如果您遇到本指南未涵盖的问题，请通过以下方式获取帮助：

- 📧 邮箱支持：support@kws-tools.com
- 💬 在线讨论：[GitHub Issues](https://github.com/your-repo/issues)
- 📚 详细文档：[在线文档](https://docs.kws-tools.com)
- 🎥 视频教程：[YouTube频道](https://youtube.com/kws-tools)

---

*最后更新：2024年12月*

# 统计结果
passed = sum(1 for r in results if r.actual_result == r.expected_result)
total = len(results)
accuracy = passed / total * 100

print(f"测试完成: {passed}/{total} 通过 ({accuracy:.1f}%)")
```

### 测试调度

对于大规模测试，可以使用测试调度器：

```python
from kws_utils.test_controller import TestScheduler, TestTask

# 创建调度器
scheduler = TestScheduler()

# 创建测试任务
task = TestTask(
    name="大规模唤醒词测试",
    test_cases=test_cases,
    priority="high",
    max_parallel=4
)

# 添加任务到调度器
task_id = scheduler.add_task(task)

# 启动调度器
scheduler.start_scheduler()

# 监控任务状态
while scheduler.get_task_status(task_id) != "completed":
    time.sleep(1)
    print(f"任务状态: {scheduler.get_task_status(task_id)}")

print("测试任务完成!")
```

---

## 配置管理

### 配置文件结构

KWS工具集使用YAML格式的配置文件，主要包含以下部分：

```yaml
# 完整配置示例
tts:
  engine: "coqui"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  language: "zh"
  speed: 1.0

audio:
  sample_rate: 16000
  bit_depth: 16
  channels: 1
  format: "wav"

augmentation:
  background_noise:
    enabled: true
    noise_level: 0.1
    noise_types: ["cafe", "street", "office"]
  reverb:
    enabled: true
    room_size: 0.5
    damping: 0.5

test:
  timeout: 10.0
  play_interval: 2.0
  output_device: "default"
  log_level: "INFO"

dataset:
  train_ratio: 0.7
  val_ratio: 0.15
  test_ratio: 0.15
  shuffle: true

paths:
  data_dir: "data"
  output_dir: "output"
  log_dir: "logs"
  noise_dir: "data/noise"
  rir_dir: "data/rir"

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file_rotation: true
  max_file_size: "10MB"
  backup_count: 5
```

### 配置管理器使用

```python
from kws_utils.utils import ConfigManager

# 加载配置
config_manager = ConfigManager("configs/my_config.yaml")
config = config_manager.get_config()

# 修改配置
config["tts"]["speed"] = 1.2
config["audio"]["sample_rate"] = 22050

# 验证配置
is_valid, errors = config_manager.validate_config(config)
if not is_valid:
    print("配置错误:")
    for error in errors:
        print(f"  - {error}")

# 保存配置
config_manager.save_config(config, "configs/modified_config.yaml")
```

### 环境特定配置

#### 开发环境配置

```yaml
# configs/dev_config.yaml
tts:
  engine: "system"  # 使用系统TTS，速度更快
  
audio:
  sample_rate: 16000
  
augmentation:
  background_noise:
    enabled: false  # 开发时禁用噪声增强
    
test:
  timeout: 5.0  # 较短的超时时间
  
logging:
  level: "DEBUG"  # 详细日志
```

#### 生产环境配置

```yaml
# configs/prod_config.yaml
tts:
  engine: "coqui"  # 高质量TTS
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  
audio:
  sample_rate: 22050  # 更高采样率
  bit_depth: 24
  
augmentation:
  background_noise:
    enabled: true
    noise_level: 0.05  # 较低噪声水平
    
test:
  timeout: 15.0  # 较长超时时间
  
logging:
  level: "INFO"  # 标准日志级别
```

---

## 高级功能

### 并行处理

#### 并行数据生成

```python
import concurrent.futures
from kws_utils.data_generator import DataGenerator

def generate_batch(texts, output_dir, config):
    """并行生成函数"""
    generator = DataGenerator.from_config(config)
    return generator.generate_positive_samples(texts, output_dir)

# 分批处理大量文本
all_texts = ["文本1", "文本2", ...]  # 大量文本
batch_size = 100
batches = [all_texts[i:i+batch_size] for i in range(0, len(all_texts), batch_size)]

# 并行执行
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    futures = []
    for i, batch in enumerate(batches):
        output_dir = f"data/batch_{i}"
        future = executor.submit(generate_batch, batch, output_dir, config)
        futures.append(future)
    
    # 等待完成
    for future in concurrent.futures.as_completed(futures):
        result = future.result()
        print(f"批次完成: {result}")
```

#### 并行测试执行

```python
from kws_utils.test_controller import TestController

controller = TestController()

# 启用并行测试
results = controller.run_batch_tests(
    test_cases=test_cases,
    parallel=True,
    max_workers=8  # 最大并行数
)
```

### 自定义音频处理

```python
from kws_utils.utils import AudioUtils
import numpy as np

# 自定义音频处理函数
def custom_audio_processing(audio_data, sample_rate):
    """自定义音频处理"""
    # 应用低通滤波
    from scipy.signal import butter, filtfilt
    
    nyquist = sample_rate / 2
    cutoff = 4000  # 4kHz截止频率
    b, a = butter(5, cutoff / nyquist, btype='low')
    filtered_audio = filtfilt(b, a, audio_data)
    
    # 应用动态范围压缩
    threshold = 0.5
    ratio = 4.0
    compressed_audio = np.where(
        np.abs(filtered_audio) > threshold,
        np.sign(filtered_audio) * (threshold + (np.abs(filtered_audio) - threshold) / ratio),
        filtered_audio
    )
    
    return compressed_audio

# 使用自定义处理
audio_data, sr = AudioUtils.load_audio("input.wav")
processed_audio = custom_audio_processing(audio_data, sr)
AudioUtils.save_audio("processed.wav", processed_audio, sr)
```

### 性能监控

```python
from kws_utils.utils import get_logger
import time
import psutil

logger = get_logger("performance")

class PerformanceMonitor:
    def __init__(self):
        self.start_time = None
        self.start_memory = None
    
    def start(self):
        self.start_time = time.time()
        self.start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        logger.info("性能监控开始")
    
    def stop(self):
        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        
        duration = end_time - self.start_time
        memory_usage = end_memory - self.start_memory
        
        logger.info(f"执行时间: {duration:.2f}秒")
        logger.info(f"内存使用: {memory_usage:.2f}MB")
        
        return {
            "duration": duration,
            "memory_usage": memory_usage
        }

# 使用性能监控
monitor = PerformanceMonitor()
monitor.start()

# 执行数据生成或测试
data_generator.generate_positive_samples(texts, output_dir)

stats = monitor.stop()
```

---

## 最佳实践

### 1. 数据组织

```
推荐的数据目录结构:
data/
├── raw/                    # 原始数据
│   ├── wake_words/
│   ├── negative_samples/
│   └── noise/
├── generated/              # 生成的数据
│   ├── positive/
│   ├── negative/
│   └── augmented/
├── datasets/               # 分割后的数据集
│   ├── train/
│   ├── val/
│   └── test/
└── cache/                  # 缓存文件
```

### 2. 配置管理

- 为不同环境创建专门的配置文件
- 使用版本控制管理配置文件
- 定期备份重要配置
- 在配置文件中添加注释说明

### 3. 测试策略

```python
# 分层测试策略
def run_comprehensive_test():
    """全面测试策略"""
    
    # 1. 快速冒烟测试
    quick_tests = create_quick_test_cases()
    quick_results = controller.run_batch_tests(quick_tests)
    
    if not all_tests_passed(quick_results):
        logger.error("快速测试失败，停止后续测试")
        return False
    
    # 2. 标准功能测试
    standard_tests = create_standard_test_cases()
    standard_results = controller.run_batch_tests(standard_tests)
    
    # 3. 压力测试
    stress_tests = create_stress_test_cases()
    stress_results = controller.run_batch_tests(stress_tests, parallel=True)
    
    # 4. 生成综合报告
    all_results = quick_results + standard_results + stress_results
    controller.generate_report(all_results, "output/comprehensive_report.json")
    
    return True
```

### 4. 错误处理

```python
from kws_utils.utils import get_logger
import traceback

logger = get_logger("error_handling")

def robust_data_generation(texts, output_dir, config):
    """健壮的数据生成"""
    try:
        generator = DataGenerator.from_config(config)
        
        # 分批处理，避免内存问题
        batch_size = 50
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            batch_output = f"{output_dir}/batch_{i//batch_size}"
            
            try:
                generator.generate_positive_samples(batch, batch_output)
                logger.info(f"批次 {i//batch_size} 完成")
            except Exception as e:
                logger.error(f"批次 {i//batch_size} 失败: {e}")
                # 继续处理下一批次
                continue
                
    except Exception as e:
        logger.error(f"数据生成失败: {e}")
        logger.error(traceback.format_exc())
        raise
```

### 5. 资源管理

```python
import contextlib
import tempfile
import shutil

@contextlib.contextmanager
def temporary_workspace():
    """临时工作空间管理"""
    temp_dir = tempfile.mkdtemp(prefix="kws_temp_")
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

# 使用临时工作空间
with temporary_workspace() as temp_dir:
    # 在临时目录中进行处理
    generator.generate_positive_samples(texts, temp_dir)
    # 处理完成后自动清理
```

---

## 常见问题

### Q1: TTS合成速度很慢怎么办？

**A:** 可以尝试以下优化方法：

1. 使用系统TTS引擎（速度更快）
2. 减少音频质量设置
3. 启用并行处理
4. 使用GPU加速（如果支持）

```python
# 快速TTS配置
config["tts"]["engine"] = "system"
config["audio"]["sample_rate"] = 16000
config["audio"]["bit_depth"] = 16
```

### Q2: 内存使用过高怎么解决？

**A:** 内存优化策略：

1. 减少批处理大小
2. 及时释放音频数据
3. 使用流式处理
4. 监控内存使用

```python
# 内存优化示例
def memory_efficient_generation(texts, output_dir):
    for i, text in enumerate(texts):
        # 单个处理，及时释放内存
        generator.synthesize_text(text, f"{output_dir}/{i}.wav")
        
        # 每100个文件清理一次缓存
        if i % 100 == 0:
            import gc
            gc.collect()
```

### Q3: 音频播放没有声音？

**A:** 检查以下项目：

1. 音频设备是否正常工作
2. 音频文件是否存在且格式正确
3. 音量设置是否正确
4. 音频驱动是否正常

```python
# 音频测试代码
from kws_utils.test_controller import AudioPlayer
from kws_utils.utils import AudioUtils

# 检查音频文件
audio_data, sr = AudioUtils.load_audio("test.wav")
print(f"音频长度: {len(audio_data)/sr:.2f}秒")
print(f"采样率: {sr}Hz")

# 测试播放
player = AudioPlayer()
info = player.play_audio("test.wav", volume=0.8)
print(f"播放状态: {info.success}")
```

### Q4: 配置文件验证失败？

**A:** 常见配置错误：

1. YAML语法错误
2. 必需参数缺失
3. 参数类型不正确
4. 文件路径不存在

```python
# 配置验证示例
config_manager = ConfigManager()
is_valid, errors = config_manager.validate_config(config)

if not is_valid:
    print("配置错误:")
    for error in errors:
        print(f"  - {error}")
        
    # 使用默认配置
    config = config_manager.get_default_config()
```

### Q5: 如何提高测试准确率？

**A:** 提高准确率的方法：

1. 增加训练数据多样性
2. 优化音频质量
3. 调整检测阈值
4. 使用更好的特征提取

```python
# 数据多样性增强
augmentation_configs = [
    {"noise_type": "cafe", "snr_db": 15},
    {"noise_type": "street", "snr_db": 10}, 
    {"noise_type": "office", "snr_db": 20},
]

for aug_config in augmentation_configs:
    augmenter.add_background_noise(
        audio_path="clean.wav",
        output_path=f"noisy_{aug_config['noise_type']}.wav",
        **aug_config
    )
```

---

## 下一步

完成本指南后，建议：

1. 阅读 [API参考文档](API_Reference.md) 了解详细接口
2. 查看 [配置参考](Configuration.md) 学习高级配置
3. 运行 `examples/` 目录中的示例代码
4. 根据实际需求定制配置和工作流

如有问题，请参考 [故障排除文档](Troubleshooting.md) 或联系技术支持。