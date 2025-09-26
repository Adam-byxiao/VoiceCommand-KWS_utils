# Piper TTS 使用指南

## 概述

本项目成功集成了标准的Piper TTS模型，可以进行高质量的多说话人语音合成。

## 文件结构

```
VoiceCommand-KWS_utils/
├── model/
│   └── piper-standard/
│       ├── en_GB-vctk-medium.onnx      # ONNX模型文件
│       └── en_GB-vctk-medium.onnx.json # 配置文件
├── piper_demo.py                       # 演示脚本
├── test_standard_piper.py              # 完整测试脚本
└── output/
    └── standard_piper_test/            # 测试生成的音频文件
```

## 快速开始

### 1. 安装依赖

```bash
pip install piper-tts
```

### 2. 下载模型

标准Piper VCTK模型已下载到 `model/piper-standard/` 目录：
- 模型文件: `en_GB-vctk-medium.onnx` (63.2 MB)
- 配置文件: `en_GB-vctk-medium.onnx.json`

### 3. 使用演示脚本

```bash
# 基本用法
python piper_demo.py "Hello, this is a test."

# 指定说话人
python piper_demo.py "Hello, this is a test." --speaker 5

# 指定输出文件
python piper_demo.py "Hello, this is a test." --speaker 10 --output my_audio.wav

# 查看帮助
python piper_demo.py --help
```

## 模型信息

- **语言**: 英国英语 (en_GB)
- **数据集**: VCTK
- **说话人数量**: 109个不同的说话人 (ID: 0-108)
- **采样率**: 22,050 Hz
- **质量**: 中等质量 (medium)
- **音频格式**: 16位单声道WAV

## 说话人选择

模型包含109个不同的说话人，每个说话人都有独特的声音特征：
- 说话人ID范围: 0-108
- 包含男性和女性声音
- 不同的口音和语调

## 示例输出

运行演示脚本后，会生成以下信息：

```
✓ Piper库导入成功
✓ 配置文件读取成功
模型信息:
  - 采样率: 22050 Hz
  - 说话人数量: 109
✓ Piper语音初始化成功
正在合成语音...
  - 文本: Hello, this is a demonstration of Piper TTS.
  - 说话人: 0
✓ 音频合成成功 (109056 字节)
✓ 音频文件保存成功: demo_output.wav
  - 文件大小: 109056 字节
  - 时长: 2.47 秒
```

## 测试结果

完整测试脚本 `test_standard_piper.py` 的测试结果：
- ✅ 成功测试了5个不同说话人
- ✅ 每个说话人合成了5个不同文本
- ✅ 总共生成25个音频文件
- ✅ 所有测试均成功通过

## 故障排除

### 常见问题

1. **模型文件不存在**
   - 确保已下载模型文件到正确目录
   - 检查文件路径是否正确

2. **Piper库导入失败**
   ```bash
   pip install piper-tts
   ```

3. **说话人ID超出范围**
   - 使用0-108之间的说话人ID
   - 检查模型的说话人数量

4. **音频文件无法播放**
   - 确保音频播放器支持22kHz采样率
   - 检查WAV文件是否完整生成

## 高级用法

### 自定义合成参数

可以通过修改 `SynthesisConfig` 来调整合成参数：

```python
from piper import SynthesisConfig

syn_config = SynthesisConfig(
    speaker_id=0,
    length_scale=1.0,    # 语速控制 (0.5-2.0)
    noise_scale=0.667,   # 噪声控制
    noise_w_scale=0.8,   # 噪声宽度控制
    volume=1.0           # 音量控制
)
```

### 批量处理

参考 `test_standard_piper.py` 脚本了解如何批量处理多个文本和说话人。

## 性能

- 模型加载时间: ~1-2秒
- 合成速度: 实时或更快
- 内存使用: ~200MB
- 支持的文本长度: 建议单次不超过1000字符

## 许可证

- Piper TTS: MIT License
- VCTK数据集: 遵循原始数据集许可证