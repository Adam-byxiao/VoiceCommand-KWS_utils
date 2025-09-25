# 用户指南

## 目录

1. [快速入门](#快速入门)
2. [环境配置](#环境配置)
3. [数据生成](#数据生成)
4. [测试执行](#测试执行)
5. [配置管理](#配置管理)
6. [高级功能](#高级功能)
7. [最佳实践](#最佳实践)
8. [常见问题](#常见问题)

---

## 快速入门

### 第一个示例

让我们从一个简单的例子开始，生成一些测试数据并运行基础测试。

```python
# 导入必要的模块
from kws_utils.utils import ConfigManager
from kws_utils.data_generator import DataGenerator
from kws_utils.test_controller import TestController

# 1. 加载默认配置
config_manager = ConfigManager("configs/default_config.yaml")
config = config_manager.get_config()

# 2. 创建数据生成器
data_generator = DataGenerator.from_config(config)

# 3. 定义测试文本
wake_words = ["你好小助手", "打开音乐", "关闭灯光"]
normal_speech = ["今天天气不错", "我要去买东西", "明天有什么安排"]

# 4. 生成测试数据
print("正在生成正样本...")
data_generator.generate_positive_samples(wake_words, "data/positive/")

print("正在生成负样本...")
data_generator.generate_negative_samples(normal_speech, "data/negative/")

print("数据生成完成！")
```

### 运行测试

```python
# 5. 创建测试控制器
test_controller = TestController(config)

# 6. 创建测试用例
from kws_utils.test_controller import TestCase

test_cases = [
    TestCase(
        id="test_001",
        name="唤醒词测试",
        audio_file="data/positive/你好小助手_001.wav",
        expected_result=True
    ),
    TestCase(
        id="test_002", 
        name="负样本测试",
        audio_file="data/negative/今天天气不错_001.wav",
        expected_result=False
    )
]

# 7. 执行测试
results = test_controller.run_batch_tests(test_cases)

# 8. 查看结果
for result in results:
    print(f"测试 {result.test_case_id}: {'通过' if result.actual_result == test_cases[0].expected_result else '失败'}")
```

---

## 环境配置

### 系统要求

- **操作系统**: Windows 10/11 (主要支持)
- **Python版本**: 3.8 或更高
- **内存**: 建议 8GB 以上
- **存储空间**: 至少 2GB 可用空间

### 安装步骤

#### 1. 创建虚拟环境

```bash
# 创建虚拟环境
python -m venv kws_env

# 激活虚拟环境 (Windows)
kws_env\Scripts\activate

# 激活虚拟环境 (Linux/Mac)
source kws_env/bin/activate
```

#### 2. 安装依赖包

```bash
# 安装基础依赖
pip install -r requirements.txt

# 安装可选的TTS引擎
pip install TTS  # Coqui TTS
```

#### 3. 验证安装

```python
# 测试导入
try:
    from kws_utils import DataGenerator, TestController
    print("✅ KWS工具集安装成功")
except ImportError as e:
    print(f"❌ 安装失败: {e}")
```

### 音频设备配置

#### Windows音频设置

1. 确保音频驱动程序已正确安装
2. 在"声音设置"中配置默认播放设备
3. 测试音频播放功能：

```python
from kws_utils.test_controller import AudioPlayer

player = AudioPlayer()
# 播放测试音频
player.play_audio("test_audio.wav")
```

---

## 数据生成

### TTS配置

#### 使用Coqui TTS

```yaml
# configs/tts_config.yaml
tts:
  engine: "coqui"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  language: "zh"
  speed: 1.0
  pitch: 0.0
  volume: 1.0
```

```python
from kws_utils.data_generator import TTSGenerator, TTSConfig

# 创建TTS配置
tts_config = TTSConfig(
    engine="coqui",
    model_name="tts_models/zh/baker/tacotron2-DDC-GST",
    language="zh"
)

# 创建TTS生成器
tts_generator = TTSGenerator(tts_config)

# 合成单个文本
success = tts_generator.synthesize_text(
    text="你好小助手",
    output_path="output/hello.wav",
    speed=1.2
)
```

#### 使用系统TTS

```yaml
# configs/system_tts_config.yaml
tts:
  engine: "system"
  voice: "zh-CN-XiaoxiaoNeural"  # Windows SAPI语音
  speed: 1.0
  volume: 1.0
```

### 音频增强

#### 添加背景噪声

```python
from kws_utils.data_generator import NoiseAugmenter, AugmentationConfig

# 创建增强配置
aug_config = AugmentationConfig(
    noise_dir="data/noise",
    rir_dir="data/rir"
)

# 创建噪声增强器
augmenter = NoiseAugmenter(aug_config)

# 添加咖啡厅噪声
augmenter.add_background_noise(
    audio_path="clean_audio.wav",
    output_path="noisy_audio.wav",
    noise_type="cafe",
    snr_db=15.0
)
```

#### 应用混响效果

```python
# 添加房间混响
augmenter.apply_reverb(
    audio_path="clean_audio.wav",
    output_path="reverb_audio.wav",
    room_size=0.7,
    damping=0.3
)
```

### 批量数据生成

```python
from kws_utils.data_generator import DataGenerator

# 创建数据生成器
data_generator = DataGenerator.from_config(config)

# 定义大量文本
wake_words = [
    "你好小助手", "打开音乐", "关闭灯光", "设置闹钟",
    "播放新闻", "查看天气", "发送消息", "拨打电话"
]

negative_texts = [
    "今天天气不错", "我要去买东西", "明天有什么安排",
    "这个电影很好看", "我们去吃饭吧", "工作进展如何"
]

# 生成完整数据集
dataset_info = data_generator.generate_dataset(
    positive_texts=wake_words,
    negative_texts=negative_texts,
    output_dir="data/full_dataset",
    split_ratios={"train": 0.7, "val": 0.15, "test": 0.15}
)

print(f"数据集生成完成:")
print(f"- 训练集: {dataset_info['train']['count']} 个样本")
print(f"- 验证集: {dataset_info['val']['count']} 个样本") 
print(f"- 测试集: {dataset_info['test']['count']} 个样本")
```

---

## 测试执行

### 创建测试用例

#### 手动创建

```python
from kws_utils.test_controller import TestCase

# 创建单个测试用例
test_case = TestCase(
    id="wake_word_001",
    name="唤醒词检测测试",
    audio_file="data/test/wake_word.wav",
    expected_result=True,
    timeout=5.0,
    metadata={"speaker": "female", "noise_level": "low"}
)
```

#### 从数据集创建

```python
from kws_utils.test_controller import TestController

controller = TestController()

# 从目录自动创建测试用例
test_cases = controller.create_test_cases_from_directory(
    data_dir="data/test",
    positive_pattern="*positive*",
    negative_pattern="*negative*"
)

print(f"创建了 {len(test_cases)} 个测试用例")
```

### 执行测试

#### 单个测试

```python
# 运行单个测试
result = controller.run_single_test(test_case)

print(f"测试结果: {result.actual_result}")
print(f"置信度: {result.confidence:.2f}")
print(f"响应时间: {result.response_time:.3f}秒")
```

#### 批量测试

```python
# 运行批量测试
results = controller.run_batch_tests(test_cases, parallel=True)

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