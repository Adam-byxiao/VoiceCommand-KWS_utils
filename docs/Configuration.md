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
  engine: "piper"                    # TTS引擎类型
  model_name: "en_GB-vctk-medium"    # 模型名称
  model_path: "model/piper/model.onnx"  # 模型文件路径（Piper）
  config_path: "model/piper/config.json"  # 配置文件路径（Piper）
  language: "en"                     # 语言代码
  speaker: "0"                       # 说话人ID（多说话人模型）
  speed: 1.0                         # 语速倍率
  pitch: 1.0                         # 音调倍率
  volume: 1.0                        # 音量倍率
  output_sample_rate: 22050          # 输出采样率
  device: "auto"                     # 计算设备
```

### 参数详解

#### `engine` (字符串，必需)
TTS引擎类型，支持的值：
- `"piper"`: Piper TTS引擎（推荐，高质量VITS2模型）
- `"coqui"`: Coqui TTS引擎（高质量，支持多语言）
- `"system"`: 系统TTS引擎（速度快，兼容性好）

**默认值**: `"piper"`

#### `model_name` (字符串，Piper/Coqui引擎必需)
模型名称，根据引擎类型不同：

**Piper模型**：
- `"en_GB-vctk-medium"`: 英文多说话人模型
- `"en_US-lessac-medium"`: 美式英语女声
- `"en_US-ryan-high"`: 美式英语男声（高质量）
- `"zh_CN-huayan-medium"`: 中文女声

**Coqui模型**：
- `"tts_models/en/ljspeech/tacotron2-DDC"`: 英文女声
- `"tts_models/zh/baker/tacotron2-DDC-GST"`: 中文女声
- `"tts_models/multilingual/multi-dataset/your_tts"`: 多语言模型

**默认值**: `"en_GB-vctk-medium"`

#### `model_path` (字符串，Piper引擎必需)
Piper模型文件路径，指向.onnx文件

**示例**: `"model/piper/en_GB-vctk-medium.onnx"`

#### `config_path` (字符串，Piper引擎必需)
Piper配置文件路径，指向.onnx.json文件

**示例**: `"model/piper/en_GB-vctk-medium.onnx.json"`

#### `language` (字符串)
语言代码，支持的值：
- `"en"`: 英文
- `"zh"`: 中文
- `"zh-cn"`: 简体中文
- `"zh-tw"`: 繁体中文

**默认值**: `"en"`

#### `speaker` (字符串，可选)
说话人ID，用于多说话人模型：
- `"0"`: 第一个说话人
- `"1"`: 第二个说话人
- 具体数值取决于模型支持的说话人数量

**默认值**: `"0"`

#### `speed` (浮点数)
语速倍率，有效范围：0.5 - 2.0
- `0.5`: 半速播放
- `1.0`: 正常速度
- `2.0`: 双倍速度

**默认值**: `1.0`

#### `pitch` (浮点数)
音调倍率，有效范围：0.5 - 2.0
- `0.5`: 降低音调
- `1.0`: 正常音调
- `2.0`: 提高音调

**默认值**: `1.0`

#### `volume` (浮点数)
音量倍率，有效范围：0.0 - 2.0
- `0.0`: 静音
- `1.0`: 正常音量
- `2.0`: 双倍音量

**默认值**: `1.0`

#### `output_sample_rate` (整数)
输出音频采样率，常用值：
- `16000`: 语音识别标准
- `22050`: Piper默认采样率
- `44100`: CD质量

**默认值**: `22050`

### 示例配置

#### 高质量Piper TTS（推荐）
```yaml
tts:
  engine: "piper"
  model_name: "en_GB-vctk-medium"
  model_path: "model/piper/en_GB-vctk-medium.onnx"
  config_path: "model/piper/en_GB-vctk-medium.onnx.json"
  language: "en"
  speaker: "0"
  speed: 1.0
  pitch: 1.0
  volume: 1.0
  output_sample_rate: 22050
  device: "cpu"
```

#### 高质量Coqui TTS
```yaml
tts:
  engine: "coqui"
  model_name: "tts_models/en/ljspeech/tacotron2-DDC"
  language: "en"
  speed: 1.0
  pitch: 1.0
  volume: 1.0
  output_sample_rate: 22050
  device: "auto"
```

#### 快速系统TTS
```yaml
tts:
  engine: "system"
  language: "en"
  speed: 1.2
  volume: 0.8
  output_sample_rate: 16000
```

#### 快速测试配置
```yaml
# 快速测试配置 - 优化速度
tts:
  engine: "system"  # 系统TTS速度最快
  voice: "default"
  rate: 250
  speed: 1.2

audio:
  sample_rate: 16000
  channels: 1
  bit_depth: 16
  normalize: true

augmentation:
  enable_noise: false  # 禁用增强以提高速度
  enable_rir: false
  enable_speed_change: true
  speed_range: [0.95, 1.05]

test:
  test_duration: 10.0  # 短测试时长
  inter_test_delay: 1.0
  volume: 0.8

dataset:
  positive_samples: 20  # 小数据集
  negative_samples: 80
  validation_split: 0.2
  test_split: 0.1
  augmentation_factor: 1  # 无增强

logging:
  level: "WARNING"  # 减少日志输出
```

#### 高质量配置
```yaml
# 高质量配置 - 生产环境
tts:
  engine: "coqui"  # 高质量TTS
  model_name: "tts_models/en/ljspeech/tacotron2-DDC"
  language: "en"
  speed: 1.0
  output_sample_rate: 22050

audio:
  sample_rate: 22050  # 高采样率
  channels: 1
  bit_depth: 24  # 高位深度
  normalize: true
  target_db: -18.0

augmentation:
  enable_noise: true
  noise_level_range: [0.05, 0.25]
  enable_rir: true
  enable_speed_change: true
  speed_range: [0.85, 1.15]
  enable_pitch_shift: true
  pitch_range: [-3, 3]

test:
  test_duration: 60.0  # 长测试时长
  inter_test_delay: 3.0
  volume: 0.8

dataset:
  positive_samples: 500  # 大数据集
  negative_samples: 2000
  validation_split: 0.15
  test_split: 0.1
  augmentation_factor: 5

logging:
  level: "INFO"
  max_file_size: 20971520  # 20MB
  backup_count: 10
```

---

## 音频配置

### 基本参数

```yaml
audio:
  sample_rate: 22050                 # 采样率 (Hz)
  channels: 1                        # 声道数
  bit_depth: 16                      # 位深度 (bits)
  format: "wav"                      # 音频格式
  normalize: true                    # 是否归一化
  target_db: -20.0                   # 目标电平 (dB)
  trim_silence: true                 # 是否去除静音
  silence_threshold_db: -40.0        # 静音阈值 (dB)
```

### 参数详解

#### `sample_rate` (整数)
音频采样率，常用值：
- `8000`: 电话质量
- `16000`: 语音识别标准
- `22050`: 高质量音频（Piper默认）
- `44100`: CD质量
- `48000`: 专业音频

**默认值**: `22050`

#### `channels` (整数)
声道数：
- `1`: 单声道（推荐）
- `2`: 立体声

**默认值**: `1`

#### `bit_depth` (整数)
音频位深度，支持的值：
- `16`: 标准质量
- `24`: 高质量
- `32`: 专业质量

**默认值**: `16`

#### `format` (字符串)
音频格式，支持的值：
- `"wav"`: WAV格式（推荐）
- `"mp3"`: MP3格式
- `"flac"`: FLAC格式

**默认值**: `"wav"`

#### `normalize` (布尔值)
是否对音频进行归一化处理

**默认值**: `true`

#### `target_db` (浮点数)
归一化目标电平，单位dB，有效范围：-60.0 - 0.0

**默认值**: `-20.0`

#### `trim_silence` (布尔值)
是否去除音频开头和结尾的静音部分

**默认值**: `true`

#### `silence_threshold_db` (浮点数)
静音检测阈值，单位dB，有效范围：-80.0 - 0.0
- 较低值（如-50dB）：更严格的静音检测
- 较高值（如-30dB）：更宽松的静音检测

**默认值**: `-40.0`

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
  enable_noise: true                 # 是否启用噪声增强
  noise_level_range: [0.1, 0.3]     # 噪声强度范围
  enable_rir: true                   # 是否启用房间脉冲响应
  enable_speed_change: true          # 是否启用语速变化
  speed_range: [0.9, 1.1]           # 语速变化范围
  enable_pitch_shift: true           # 是否启用音调变换
  pitch_range: [-2, 2]              # 音调变化范围 (半音)
  enable_compression: true           # 是否启用动态压缩
  compression_ratio_range: [2, 8]    # 压缩比范围
```

### 参数详解

#### `enable_noise` (布尔值)
是否启用背景噪声增强

**默认值**: `true`

#### `noise_level_range` (列表)
噪声强度范围，格式：`[最小值, 最大值]`
- `[0.05, 0.15]`: 轻微噪声
- `[0.1, 0.3]`: 中等噪声
- `[0.2, 0.5]`: 强噪声

**默认值**: `[0.1, 0.3]`

#### `enable_rir` (布尔值)
是否启用房间脉冲响应（Room Impulse Response）增强，模拟不同房间的声学环境

**默认值**: `true`

#### `enable_speed_change` (布尔值)
是否启用语速变化增强

**默认值**: `true`

#### `speed_range` (列表)
语速变化范围，格式：`[最小倍率, 最大倍率]`
- `[0.95, 1.05]`: 轻微变化
- `[0.9, 1.1]`: 中等变化
- `[0.85, 1.15]`: 较大变化

**默认值**: `[0.9, 1.1]`

#### `enable_pitch_shift` (布尔值)
是否启用音调变换增强

**默认值**: `true`

#### `pitch_range` (列表)
音调变化范围，单位为半音，格式：`[最小值, 最大值]`
- `[-1, 1]`: 轻微变化
- `[-2, 2]`: 中等变化
- `[-3, 3]`: 较大变化

**默认值**: `[-2, 2]`

#### `enable_compression` (布尔值)
是否启用动态压缩增强，模拟音频压缩效果

**默认值**: `true`

#### `compression_ratio_range` (列表)
压缩比范围，格式：`[最小比率, 最大比率]`
- `[1.5, 4]`: 轻微压缩
- `[2, 8]`: 中等压缩
- `[4, 12]`: 强压缩

**默认值**: `[2, 8]`

### 示例配置

#### 全面增强配置
```yaml
augmentation:
  enable_noise: true
  noise_level_range: [0.1, 0.3]
  enable_rir: true
  enable_speed_change: true
  speed_range: [0.85, 1.15]
  enable_pitch_shift: true
  pitch_range: [-3, 3]
  enable_compression: true
  compression_ratio_range: [2, 10]
```

#### 轻量增强配置
```yaml
augmentation:
  enable_noise: true
  noise_level_range: [0.05, 0.15]
  enable_rir: false
  enable_speed_change: true
  speed_range: [0.95, 1.05]
  enable_pitch_shift: false
  pitch_range: [0, 0]
  enable_compression: false
  compression_ratio_range: [1, 1]
```

#### 高质量增强配置
```yaml
augmentation:
  enable_noise: true
  noise_level_range: [0.05, 0.25]
  enable_rir: true
  enable_speed_change: true
  speed_range: [0.9, 1.1]
  enable_pitch_shift: true
  pitch_range: [-2, 2]
  enable_compression: true
  compression_ratio_range: [1.5, 8]
```

---

## 测试配置

### 基本参数

```yaml
test:
  test_duration: 30.0                # 测试持续时间 (秒)
  inter_test_delay: 2.0              # 测试间隔 (秒)
  audio_fade_in: 0.1                 # 音频淡入时间 (秒)
  audio_fade_out: 0.1                # 音频淡出时间 (秒)
  volume: 0.8                        # 播放音量
  record_events: true                # 是否记录事件
  auto_save_results: true            # 是否自动保存结果
```

### 参数详解

#### `test_duration` (浮点数)
单次测试的持续时间，单位秒
- 建议范围：10.0 - 120.0秒
- 较短时间适合快速测试
- 较长时间适合稳定性测试

**默认值**: `30.0`

#### `inter_test_delay` (浮点数)
测试间的延迟时间，单位秒
- 建议范围：1.0 - 5.0秒
- 确保设备有足够时间重置状态

**默认值**: `2.0`

#### `audio_fade_in` (浮点数)
音频淡入时间，单位秒
- 建议范围：0.0 - 1.0秒
- 避免突然的音频开始造成干扰

**默认值**: `0.1`

#### `audio_fade_out` (浮点数)
音频淡出时间，单位秒
- 建议范围：0.0 - 1.0秒
- 避免突然的音频结束造成干扰

**默认值**: `0.1`

#### `volume` (浮点数)
播放音量，有效范围：0.0 - 1.0
- `0.0`: 静音
- `0.8`: 推荐音量
- `1.0`: 最大音量

**默认值**: `0.8`

#### `record_events` (布尔值)
是否记录测试过程中的事件和状态变化

**默认值**: `true`

#### `auto_save_results` (布尔值)
是否自动保存测试结果到文件

**默认值**: `true`

### 示例配置

#### 快速测试配置
```yaml
test:
  test_duration: 15.0
  inter_test_delay: 1.0
  audio_fade_in: 0.05
  audio_fade_out: 0.05
  volume: 0.8
  record_events: false
  auto_save_results: false
```

#### 稳定测试配置
```yaml
test:
  test_duration: 60.0
  inter_test_delay: 3.0
  audio_fade_in: 0.2
  audio_fade_out: 0.2
  volume: 0.6
  record_events: true
  auto_save_results: true
```

#### 长时间测试配置
```yaml
test:
  test_duration: 120.0
  inter_test_delay: 5.0
  audio_fade_in: 0.1
  audio_fade_out: 0.1
  volume: 0.7
  record_events: true
  auto_save_results: true
```

---

## 数据集配置

### 基本参数

```yaml
dataset:
  positive_samples: 100              # 正样本数量
  negative_samples: 500              # 负样本数量
  validation_split: 0.2              # 验证集比例
  test_split: 0.1                    # 测试集比例
  min_duration: 0.5                  # 最小音频时长(秒)
  max_duration: 3.0                  # 最大音频时长(秒)
  augmentation_factor: 3             # 数据增强倍数
```

### 参数详解

#### `positive_samples` (整数)
正样本（关键词）的数量
- 建议范围：50 - 1000
- 影响模型对关键词的识别能力

**默认值**: `100`

#### `negative_samples` (整数)
负样本（非关键词）的数量
- 建议范围：200 - 5000
- 通常应为正样本的3-10倍
- 影响模型的误报率

**默认值**: `500`

#### `validation_split` (浮点数)
验证集占总数据的比例
- 有效范围：0.1 - 0.3
- 用于模型训练过程中的验证

**默认值**: `0.2`

#### `test_split` (浮点数)
测试集占总数据的比例
- 有效范围：0.05 - 0.2
- 用于最终模型性能评估

**默认值**: `0.1`

#### `min_duration` (浮点数)
最小音频时长，单位秒
- 建议范围：0.3 - 1.0秒
- 过短的音频可能影响识别效果

**默认值**: `0.5`

#### `max_duration` (浮点数)
最大音频时长，单位秒
- 建议范围：2.0 - 5.0秒
- 过长的音频会增加计算负担

**默认值**: `3.0`

#### `augmentation_factor` (整数)
数据增强倍数
- 建议范围：2 - 10
- 表示每个原始样本生成多少个增强样本
- 较高的值可以提高模型泛化能力

**默认值**: `3`

### 示例配置

#### 标准数据集配置
```yaml
dataset:
  positive_samples: 100
  negative_samples: 500
  validation_split: 0.2
  test_split: 0.1
  min_duration: 0.5
  max_duration: 3.0
  augmentation_factor: 3
```

#### 小数据集配置（快速测试）
```yaml
dataset:
  positive_samples: 10
  negative_samples: 50
  validation_split: 0.2
  test_split: 0.1
  min_duration: 0.5
  max_duration: 2.0
  augmentation_factor: 2
```

#### 大数据集配置（高质量训练）
```yaml
dataset:
  positive_samples: 500
  negative_samples: 2500
  validation_split: 0.15
  test_split: 0.1
  min_duration: 0.3
  max_duration: 4.0
  augmentation_factor: 5
```

---

## 路径配置

### 基本参数

```yaml
paths:
  data_dir: "data"                   # 数据根目录
  datasets_dir: "data/datasets"      # 数据集目录
  generated_dir: "data/generated"    # 生成数据目录
  noise_dir: "data/noise"            # 噪声文件目录
  rir_dir: "data/rir"                # RIR文件目录
  output_dir: "output"               # 输出目录
  logs_dir: "logs"                   # 日志目录
  configs_dir: "configs"             # 配置文件目录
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
  level: "INFO"                      # 日志级别: DEBUG, INFO, WARNING, ERROR, CRITICAL
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"  # 日志格式
  file_handler: true                 # 启用文件日志
  console_handler: true              # 启用控制台日志
  max_file_size: 10485760            # 最大日志文件大小(10MB)
  backup_count: 5                    # 日志文件备份数量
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
  language: "zh"
  speed: 1.5
  volume: 0.8

audio:
  sample_rate: 16000
  bit_depth: 16
  normalize: false
  trim_silence: false

augmentation:
  enable_noise: false
  enable_rir: false
  enable_speed_change: false
  enable_pitch_shift: false

test:
  test_duration: 15.0
  inter_test_delay: 1.0
  volume: 0.8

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
  language: "zh"
  speed: 1.0
  device: "auto"

audio:
  sample_rate: 22050
  bit_depth: 24
  normalize: true
  target_db: -18.0
  trim_silence: true

augmentation:
  enable_noise: true
  noise_level_range: [0.05, 0.25]
  enable_rir: true
  enable_speed_change: true
  speed_range: [0.9, 1.1]
  enable_pitch_shift: true
  pitch_range: [-2, 2]
  enable_compression: true
  compression_ratio_range: [2, 8]

test:
  test_duration: 60.0
  inter_test_delay: 3.0
  volume: 0.6
  record_events: true
  auto_save_results: true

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

### Piper配置 (piper_config.yaml)

使用Piper TTS引擎的推荐配置：

```yaml
tts:
  engine: "piper"
  model_name: "zh_CN-huayan-medium"
  model_path: "model/piper/zh_CN-huayan-medium.onnx"
  config_path: "model/piper/zh_CN-huayan-medium.onnx.json"
  language: "zh"
  speaker: "0"
  speed: 1.0
  output_sample_rate: 22050

audio:
  sample_rate: 22050
  bit_depth: 16
  channels: 1
  format: "wav"
  normalize: true
  target_db: -20.0

augmentation:
  enable_noise: true
  noise_level_range: [0.05, 0.25]
  enable_speed_change: true
  speed_range: [0.9, 1.1]
  enable_pitch_shift: true
  pitch_range: [-2, 2]

test:
  test_duration: 30.0
  inter_test_delay: 2.0
  volume: 0.8

dataset:
  train_ratio: 0.8
  val_ratio: 0.1
  test_ratio: 0.1
  shuffle: true

logging:
  level: "INFO"
  console:
    enabled: true
  file:
    enabled: true
```

### 默认配置 (default_config.yaml)

平衡质量和性能的标准配置：

```yaml
tts:
  engine: "piper"
  model_name: "en_GB-vctk-medium"
  model_path: "model/piper/en_GB-vctk-medium.onnx"
  config_path: "model/piper/en_GB-vctk-medium.onnx.json"
  language: "en"
  speed: 1.0

audio:
  sample_rate: 22050
  bit_depth: 16
  channels: 1
  format: "wav"
  normalize: true
  target_db: -20.0

augmentation:
  enable_noise: true
  noise_level_range: [0.1, 0.3]
  enable_rir: true
  enable_speed_change: true
  speed_range: [0.9, 1.1]

test:
  test_duration: 30.0
  inter_test_delay: 2.0
  volume: 0.8

dataset:
  train_ratio: 0.8
  val_ratio: 0.1
  test_ratio: 0.1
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