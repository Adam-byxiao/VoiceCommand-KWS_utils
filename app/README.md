# 应用程序目录

本目录包含VoiceCommand-KWS_utils项目的主要应用程序，用于TTS生成和真实语音数据扩张。

## 应用程序说明

### TTS生成应用

- **piper_tts_app.py** - Piper TTS语音合成应用程序
- **vctk_tts_app.py** - VCTK数据集TTS应用程序

### 真实语音处理应用

- **real_audio_app.py** - 真实语音数据处理应用程序
- **real_audio_processor.py** - 真实语音处理器核心模块

## 使用方法

每个应用程序都可以独立运行，提供不同的语音数据生成和处理功能：

```bash
# 运行Piper TTS应用
python app/piper_tts_app.py

# 运行真实语音处理应用
python app/real_audio_app.py

```

更多详细使用说明请参考项目根目录的README.md文件。