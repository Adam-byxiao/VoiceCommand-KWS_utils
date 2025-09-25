# 配置参考文档

## 概述

本文档详细描述了KWS工具集的所有配置选项，包括参数说明、默认值、有效范围和使用示例。

## 目录

1. [配置文件格式](#配置文件格式)
2. [TTS配置](#tts配置)
3. [音频配置](#音频配置)
4. [数据增强配置](#数据增强配置)
5. [测试配置](#测试配置)
6. [数据集配置](#数据集配置)
7. [路径配置](#路径配置)
8. [日志配置](#日志配置)
9. [预设配置](#预设配置)
10. [环境变量](#环境变量)

---

## 配置文件格式

KWS工具集使用YAML格式的配置文件。配置文件采用层次结构，主要包含以下顶级部分：

```yaml
# 完整配置模板
tts:           # TTS合成配置
audio:         # 音频处理配置  
augmentation:  # 数据增强配置
test:          # 测试控制配置
dataset:       # 数据集管理配置
paths:         # 路径配置
logging:       # 日志配置
```

---

## TTS配置

### 基本参数

```yaml
tts:
  engine: "coqui"                    # TTS引擎类型
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"  # 模型名称
  language: "zh"                     # 语言代码
  speed: 1.0                         # 语速倍率
  pitch: 0.0                         # 音调偏移
  volume: 1.0                        # 音量倍率
  voice: null                        # 指定语音（系统TTS）
  device: "auto"                     # 计算设备
  use_gpu: true                      # 是否使用GPU
```

### 参数详解

#### `engine` (字符串，必需)
TTS引擎类型，支持的值：
- `"coqui"`: Coqui TTS引擎（推荐，质量高）
- `"system"`: 系统TTS引擎（速度快）

**默认值**: `"coqui"`

#### `model_name` (字符串，Coqui引擎必需)
Coqui TTS模型名称，常用模型：
- `"tts_models/zh/baker/tacotron2-DDC-GST"`: 中文女声
- `"tts_models/en/ljspeech/tacotron2-DDC"`: 英文女声
- `"tts_models/multilingual/multi-dataset/your_tts"`: 多语言模型

**默认值**: `"tts_models/zh/baker/tacotron2-DDC-GST"`

#### `language` (字符串)
语言代码，支持的值：
- `"zh"`: 中文
- `"en"`: 英文
- `"zh-cn"`: 简体中文
- `"zh-tw"`: 繁体中文

**默认值**: `"zh"`

#### `speed` (浮点数)
语速倍率，有效范围：0.5 - 2.0
- `0.5`: 半速播放
- `1.0`: 正常速度
- `2.0`: 双倍速度

**默认值**: `1.0`

#### `pitch` (浮点数)
音调偏移，有效范围：-1.0 - 1.0
- `-1.0`: 降低音调
- `0.0`: 正常音调
- `1.0`: 提高音调

**默认值**: `0.0`

#### `volume` (浮点数)
音量倍率，有效范围：0.0 - 2.0
- `0.0`: 静音
- `1.0`: 正常音量
- `2.0`: 双倍音量

**默认值**: `1.0`

#### `voice` (字符串，可选)
系统TTS语音名称（仅系统引擎），Windows常用语音：
- `"zh-CN-XiaoxiaoNeural"`: 中文女声
- `"zh-CN-YunyangNeural"`: 中文男声
- `"en-US-AriaNeural"`: 英文女声

**默认值**: `null`（使用默认语音）

### 示例配置

#### 高质量中文TTS
```yaml
tts:
  engine: "coqui"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  language: "zh"
  speed: 1.0
  pitch: 0.0
  volume: 1.0
  device: "cuda"
  use_gpu: true
```

#### 快速系统TTS
```yaml
tts:
  engine: "system"
  voice: "zh-CN-XiaoxiaoNeural"
  speed: 1.2
  volume: 0.8
```

---

## 音频配置

### 基本参数

```yaml
audio:
  sample_rate: 16000                 # 采样率 (Hz)
  bit_depth: 16                      # 位深度 (bits)
  channels: 1                        # 声道数
  format: "wav"                      # 音频格式
  normalize: true                    # 是否归一化
  target_level: -20.0                # 目标电平 (dB)
  trim_silence: true                 # 是否去除静音
  silence_threshold: 0.01            # 静音阈值
  min_duration: 0.5                  # 最小时长 (秒)
  max_duration: 10.0                 # 最大时长 (秒)
```

### 参数详解

#### `sample_rate` (整数)
音频采样率，常用值：
- `8000`: 电话质量
- `16000`: 语音识别标准
- `22050`: 音乐质量
- `44100`: CD质量
- `48000`: 专业音频

**默认值**: `16000`

#### `bit_depth` (整数)
音频位深度，支持的值：
- `16`: 标准质量
- `24`: 高质量
- `32`: 专业质量

**默认值**: `16`

#### `channels` (整数)
声道数：
- `1`: 单声道（推荐）
- `2`: 立体声

**默认值**: `1`

#### `format` (字符串)
音频格式，支持的值：
- `"wav"`: WAV格式（推荐）
- `"mp3"`: MP3格式
- `"flac"`: FLAC格式

**默认值**: `"wav"`

#### `normalize` (布尔值)
是否对音频进行归一化处理

**默认值**: `true`

#### `target_level` (浮点数)
归一化目标电平，单位dB，有效范围：-60.0 - 0.0

**默认值**: `-20.0`

### 示例配置

#### 高质量音频
```yaml
audio:
  sample_rate: 22050
  bit_depth: 24
  channels: 1
  format: "wav"
  normalize: true
  target_level: -18.0
  trim_silence: true
  silence_threshold: 0.005
```

#### 快速处理音频
```yaml
audio:
  sample_rate: 16000
  bit_depth: 16
  channels: 1
  format: "wav"
  normalize: false
  trim_silence: false
```

---

## 数据增强配置

### 基本参数

```yaml
augmentation:
  background_noise:                  # 背景噪声配置
    enabled: true                    # 是否启用
    noise_level: 0.1                 # 噪声强度
    noise_types: ["cafe", "street"]  # 噪声类型
    snr_range: [5, 20]              # 信噪比范围 (dB)
    
  reverb:                           # 混响配置
    enabled: true                   # 是否启用
    room_size: 0.5                  # 房间大小
    damping: 0.5                    # 阻尼系数
    wet_level: 0.3                  # 湿声比例
    
  speed_perturbation:               # 语速扰动
    enabled: false                  # 是否启用
    speed_range: [0.9, 1.1]        # 速度范围
    
  pitch_shift:                      # 音调变换
    enabled: false                  # 是否启用
    pitch_range: [-2, 2]           # 音调范围 (半音)
    
  volume_perturbation:              # 音量扰动
    enabled: true                   # 是否启用
    volume_range: [0.8, 1.2]       # 音量范围
```

### 背景噪声配置

#### `noise_types` (列表)
支持的噪声类型：
- `"cafe"`: 咖啡厅噪声
- `"street"`: 街道噪声
- `"office"`: 办公室噪声
- `"home"`: 家庭环境噪声
- `"car"`: 车内噪声
- `"restaurant"`: 餐厅噪声

#### `snr_range` (列表)
信噪比范围，格式：`[最小值, 最大值]`
- 较高SNR（15-25dB）：轻微噪声
- 中等SNR（5-15dB）：中等噪声
- 较低SNR（0-5dB）：强噪声

### 混响配置

#### `room_size` (浮点数)
房间大小，有效范围：0.0 - 1.0
- `0.0 - 0.3`: 小房间
- `0.3 - 0.7`: 中等房间
- `0.7 - 1.0`: 大房间

#### `damping` (浮点数)
阻尼系数，有效范围：0.0 - 1.0
- `0.0`: 无阻尼（强混响）
- `1.0`: 强阻尼（弱混响）

### 示例配置

#### 全面增强配置
```yaml
augmentation:
  background_noise:
    enabled: true
    noise_level: 0.15
    noise_types: ["cafe", "street", "office", "home"]
    snr_range: [5, 25]
    
  reverb:
    enabled: true
    room_size: 0.6
    damping: 0.4
    wet_level: 0.25
    
  speed_perturbation:
    enabled: true
    speed_range: [0.95, 1.05]
    
  volume_perturbation:
    enabled: true
    volume_range: [0.9, 1.1]
```

#### 轻量增强配置
```yaml
augmentation:
  background_noise:
    enabled: true
    noise_level: 0.05
    noise_types: ["cafe"]
    snr_range: [15, 25]
    
  reverb:
    enabled: false
    
  speed_perturbation:
    enabled: false
    
  volume_perturbation:
    enabled: true
    volume_range: [0.95, 1.05]
```

---

## 测试配置

### 基本参数

```yaml
test:
  timeout: 10.0                      # 测试超时时间 (秒)
  play_interval: 2.0                 # 播放间隔 (秒)
  output_device: "default"           # 音频输出设备
  input_device: "default"            # 音频输入设备
  volume: 1.0                        # 播放音量
  log_level: "INFO"                  # 日志级别
  max_parallel: 4                    # 最大并行数
  retry_count: 3                     # 重试次数
  retry_delay: 1.0                   # 重试延迟 (秒)
```

### 参数详解

#### `timeout` (浮点数)
单个测试的超时时间，单位秒
- 建议范围：5.0 - 30.0秒
- 过短可能导致误判
- 过长影响测试效率

**默认值**: `10.0`

#### `play_interval` (浮点数)
测试间播放间隔，单位秒
- 建议范围：1.0 - 5.0秒
- 确保设备有足够时间重置

**默认值**: `2.0`

#### `output_device` (字符串)
音频输出设备名称
- `"default"`: 系统默认设备
- 具体设备名称（如"扬声器"）

**默认值**: `"default"`

#### `max_parallel` (整数)
最大并行测试数量
- 建议范围：1 - 8
- 取决于系统性能和设备数量

**默认值**: `4`

### 示例配置

#### 快速测试配置
```yaml
test:
  timeout: 5.0
  play_interval: 1.0
  output_device: "default"
  volume: 0.8
  log_level: "DEBUG"
  max_parallel: 8
  retry_count: 1
```

#### 稳定测试配置
```yaml
test:
  timeout: 15.0
  play_interval: 3.0
  output_device: "default"
  volume: 1.0
  log_level: "INFO"
  max_parallel: 2
  retry_count: 3
  retry_delay: 2.0
```

---

## 数据集配置

### 基本参数

```yaml
dataset:
  train_ratio: 0.7                   # 训练集比例
  val_ratio: 0.15                    # 验证集比例
  test_ratio: 0.15                   # 测试集比例
  shuffle: true                      # 是否随机打乱
  random_seed: 42                    # 随机种子
  min_samples_per_class: 10          # 每类最小样本数
  max_samples_per_class: 1000        # 每类最大样本数
  balance_classes: true              # 是否平衡类别
```

### 参数详解

#### 数据集分割比例
三个比例之和必须等于1.0：
- `train_ratio + val_ratio + test_ratio = 1.0`

常用分割比例：
- `0.7, 0.15, 0.15`: 标准分割
- `0.8, 0.1, 0.1`: 大训练集
- `0.6, 0.2, 0.2`: 大验证/测试集

#### `shuffle` (布尔值)
是否在分割前随机打乱数据

**默认值**: `true`

#### `random_seed` (整数)
随机种子，确保结果可重现

**默认值**: `42`

### 示例配置

#### 标准数据集配置
```yaml
dataset:
  train_ratio: 0.7
  val_ratio: 0.15
  test_ratio: 0.15
  shuffle: true
  random_seed: 42
  min_samples_per_class: 20
  max_samples_per_class: 500
  balance_classes: true
```

#### 小数据集配置
```yaml
dataset:
  train_ratio: 0.6
  val_ratio: 0.2
  test_ratio: 0.2
  shuffle: true
  random_seed: 42
  min_samples_per_class: 5
  max_samples_per_class: 100
  balance_classes: false
```

---

## 路径配置

### 基本参数

```yaml
paths:
  data_dir: "data"                   # 数据根目录
  output_dir: "output"               # 输出目录
  log_dir: "logs"                    # 日志目录
  cache_dir: "cache"                 # 缓存目录
  temp_dir: "temp"                   # 临时目录
  
  # 数据子目录
  datasets_dir: "data/datasets"      # 数据集目录
  generated_dir: "data/generated"    # 生成数据目录
  noise_dir: "data/noise"           # 噪声数据目录
  rir_dir: "data/rir"               # 房间响应目录
  
  # 模型和配置
  models_dir: "models"              # 模型目录
  configs_dir: "configs"            # 配置目录
```

### 路径类型

#### 绝对路径
```yaml
paths:
  data_dir: "D:/Projects/KWS/data"
  output_dir: "D:/Projects/KWS/output"
```

#### 相对路径
```yaml
paths:
  data_dir: "data"                  # 相对于项目根目录
  output_dir: "../output"           # 相对于上级目录
```

#### 环境变量
```yaml
paths:
  data_dir: "${KWS_DATA_DIR}"       # 使用环境变量
  output_dir: "${HOME}/kws_output"  # 用户目录
```

### 示例配置

#### 开发环境路径
```yaml
paths:
  data_dir: "data"
  output_dir: "output"
  log_dir: "logs"
  cache_dir: "cache"
  temp_dir: "temp"
  
  datasets_dir: "data/datasets"
  generated_dir: "data/generated"
  noise_dir: "data/noise"
  rir_dir: "data/rir"
```

#### 生产环境路径
```yaml
paths:
  data_dir: "/opt/kws/data"
  output_dir: "/opt/kws/output"
  log_dir: "/var/log/kws"
  cache_dir: "/tmp/kws_cache"
  temp_dir: "/tmp/kws_temp"
  
  datasets_dir: "/opt/kws/data/datasets"
  generated_dir: "/opt/kws/data/generated"
  noise_dir: "/opt/kws/data/noise"
  rir_dir: "/opt/kws/data/rir"
```

---

## 日志配置

### 基本参数

```yaml
logging:
  level: "INFO"                      # 日志级别
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"  # 日志格式
  
  # 控制台输出
  console:
    enabled: true                    # 是否启用控制台输出
    level: "INFO"                    # 控制台日志级别
    colored: true                    # 是否使用彩色输出
    
  # 文件输出
  file:
    enabled: true                    # 是否启用文件输出
    level: "DEBUG"                   # 文件日志级别
    filename: "kws_utils.log"        # 日志文件名
    max_size: "10MB"                 # 最大文件大小
    backup_count: 5                  # 备份文件数量
    rotation: true                   # 是否启用轮转
```

### 日志级别

支持的日志级别（从低到高）：
- `"DEBUG"`: 调试信息
- `"INFO"`: 一般信息
- `"WARNING"`: 警告信息
- `"ERROR"`: 错误信息
- `"CRITICAL"`: 严重错误

### 日志格式

#### 预定义格式
```yaml
# 简单格式
format: "%(levelname)s - %(message)s"

# 标准格式
format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# 详细格式
format: "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
```

#### 自定义格式变量
- `%(asctime)s`: 时间戳
- `%(name)s`: 日志器名称
- `%(levelname)s`: 日志级别
- `%(message)s`: 日志消息
- `%(filename)s`: 文件名
- `%(lineno)d`: 行号
- `%(funcName)s`: 函数名

### 示例配置

#### 开发环境日志
```yaml
logging:
  level: "DEBUG"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  
  console:
    enabled: true
    level: "DEBUG"
    colored: true
    
  file:
    enabled: true
    level: "DEBUG"
    filename: "debug.log"
    max_size: "50MB"
    backup_count: 3
    rotation: true
```

#### 生产环境日志
```yaml
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  
  console:
    enabled: false
    
  file:
    enabled: true
    level: "INFO"
    filename: "production.log"
    max_size: "100MB"
    backup_count: 10
    rotation: true
```

---

## 预设配置

### 快速测试配置 (quick_test_config.yaml)

适用于快速开发和调试：

```yaml
tts:
  engine: "system"
  speed: 1.5
  volume: 0.8

audio:
  sample_rate: 16000
  bit_depth: 16
  normalize: false
  trim_silence: false

augmentation:
  background_noise:
    enabled: false
  reverb:
    enabled: false

test:
  timeout: 5.0
  play_interval: 1.0
  max_parallel: 8

dataset:
  train_ratio: 0.8
  val_ratio: 0.1
  test_ratio: 0.1
  min_samples_per_class: 5

logging:
  level: "DEBUG"
  console:
    enabled: true
    colored: true
```

### 高质量配置 (high_quality_config.yaml)

适用于生产环境和高质量数据生成：

```yaml
tts:
  engine: "coqui"
  model_name: "tts_models/zh/baker/tacotron2-DDC-GST"
  speed: 1.0
  use_gpu: true

audio:
  sample_rate: 22050
  bit_depth: 24
  normalize: true
  target_level: -18.0
  trim_silence: true

augmentation:
  background_noise:
    enabled: true
    noise_level: 0.1
    noise_types: ["cafe", "street", "office", "home"]
    snr_range: [10, 25]
  reverb:
    enabled: true
    room_size: 0.5
    damping: 0.4

test:
  timeout: 15.0
  play_interval: 3.0
  max_parallel: 2
  retry_count: 3

dataset:
  train_ratio: 0.7
  val_ratio: 0.15
  test_ratio: 0.15
  min_samples_per_class: 50
  balance_classes: true

logging:
  level: "INFO"
  file:
    enabled: true
    max_size: "100MB"
    backup_count: 10
```

### 默认配置 (default_config.yaml)

平衡质量和性能的标准配置：

```yaml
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
  normalize: true
  target_level: -20.0

augmentation:
  background_noise:
    enabled: true
    noise_level: 0.1
    snr_range: [10, 20]
  reverb:
    enabled: true
    room_size: 0.5

test:
  timeout: 10.0
  play_interval: 2.0
  max_parallel: 4

dataset:
  train_ratio: 0.7
  val_ratio: 0.15
  test_ratio: 0.15
  shuffle: true

logging:
  level: "INFO"
  console:
    enabled: true
  file:
    enabled: true
```

---

## 环境变量

### 支持的环境变量

```bash
# 数据路径
export KWS_DATA_DIR="/path/to/data"
export KWS_OUTPUT_DIR="/path/to/output"
export KWS_LOG_DIR="/path/to/logs"

# TTS配置
export KWS_TTS_ENGINE="coqui"
export KWS_TTS_MODEL="tts_models/zh/baker/tacotron2-DDC-GST"

# 设备配置
export KWS_DEVICE="cuda"
export KWS_USE_GPU="true"

# 日志配置
export KWS_LOG_LEVEL="INFO"
export KWS_LOG_FILE="kws.log"
```

### 在配置文件中使用环境变量

```yaml
# 使用环境变量的配置示例
tts:
  engine: "${KWS_TTS_ENGINE:-coqui}"
  model_name: "${KWS_TTS_MODEL}"
  device: "${KWS_DEVICE:-auto}"

paths:
  data_dir: "${KWS_DATA_DIR:-data}"
  output_dir: "${KWS_OUTPUT_DIR:-output}"
  log_dir: "${KWS_LOG_DIR:-logs}"

logging:
  level: "${KWS_LOG_LEVEL:-INFO}"
  file:
    filename: "${KWS_LOG_FILE:-kws_utils.log}"
```

### 环境变量优先级

配置值的优先级（从高到低）：
1. 代码中直接设置的值
2. 环境变量
3. 配置文件中的值
4. 默认值

---

## 配置验证

### 自动验证

配置管理器会自动验证配置的有效性：

```python
from kws_utils.utils import ConfigManager

config_manager = ConfigManager("config.yaml")
is_valid, errors = config_manager.validate_config()

if not is_valid:
    for error in errors:
        print(f"配置错误: {error}")
```

### 常见验证错误

1. **必需参数缺失**
   ```
   错误: TTS引擎类型未指定
   解决: 添加 tts.engine 参数
   ```

2. **参数类型错误**
   ```
   错误: audio.sample_rate 必须是整数
   解决: 将字符串改为数字
   ```

3. **参数范围错误**
   ```
   错误: tts.speed 超出有效范围 [0.5, 2.0]
   解决: 调整速度值到有效范围内
   ```

4. **路径不存在**
   ```
   错误: 噪声目录不存在: data/noise
   解决: 创建目录或修改路径
   ```

### 配置模式验证

```python
# 验证特定模式的配置
config_manager.validate_for_mode("production")  # 生产模式
config_manager.validate_for_mode("development")  # 开发模式
config_manager.validate_for_mode("testing")     # 测试模式
```

---

## 配置最佳实践

### 1. 分环境管理

```
configs/
├── base_config.yaml          # 基础配置
├── dev_config.yaml           # 开发环境
├── test_config.yaml          # 测试环境
└── prod_config.yaml          # 生产环境
```

### 2. 配置继承

```yaml
# base_config.yaml
defaults:
  tts:
    language: "zh"
    speed: 1.0
  audio:
    sample_rate: 16000
    channels: 1

# dev_config.yaml
inherit_from: "base_config.yaml"
tts:
  engine: "system"  # 覆盖基础配置
logging:
  level: "DEBUG"    # 添加新配置
```

### 3. 配置版本控制

- 将配置文件纳入版本控制
- 使用有意义的提交信息
- 为重要配置创建标签
- 定期备份配置文件

### 4. 配置文档化

```yaml
# 在配置文件中添加注释
tts:
  engine: "coqui"              # TTS引擎: coqui(高质量) 或 system(快速)
  speed: 1.0                   # 语速倍率: 0.5-2.0, 1.0为正常速度
  
audio:
  sample_rate: 16000           # 采样率: 16000(标准) 或 22050(高质量)
  normalize: true              # 音频归一化: 建议启用以保证音量一致性
```

---

## 故障排除

### 配置加载失败

**问题**: 配置文件无法加载
**解决方案**:
1. 检查文件路径是否正确
2. 验证YAML语法
3. 确认文件权限
4. 查看详细错误信息

### TTS模型下载失败

**问题**: Coqui TTS模型下载失败
**解决方案**:
1. 检查网络连接
2. 使用代理或镜像源
3. 手动下载模型文件
4. 切换到系统TTS引擎

### 音频设备配置错误

**问题**: 找不到指定的音频设备
**解决方案**:
1. 列出可用设备
2. 使用默认设备
3. 更新音频驱动
4. 检查设备连接

### 路径配置问题

**问题**: 指定路径不存在或无权限
**解决方案**:
1. 创建缺失的目录
2. 检查路径权限
3. 使用绝对路径
4. 验证环境变量

---

## 更多信息

- [API参考文档](API_Reference.md)
- [用户指南](User_Guide.md)
- [故障排除](Troubleshooting.md)
- [示例配置](../configs/)