# VoiceCommand-KWS_utils 应用程序目录

本目录包含VoiceCommand-KWS_utils项目的主要应用程序，用于TTS生成、语音处理和KWS数据生成。

## 📁 项目结构

### 核心应用程序 (根目录)
- **long_text_tts_player.py** - 长文本TTS播放器主应用
- **modern_kws_gui.py** - 现代化KWS图形界面
- **main.py** - 主入口文件
- **azure_tts_service.py** - Azure TTS服务
- **elevenlabs_tts_service.py** - ElevenLabs TTS服务
- **piper_tts_app.py** - Piper TTS语音合成应用
- **real_audio_app.py** - 真实语音数据处理应用
- **real_audio_processor.py** - 真实语音处理器核心模块
- **kws_data_generator_ui.py** - KWS数据生成器UI
- **tts_broadcast_ui.py** - TTS广播UI

### 📁 tests/ - 测试文件
包含所有功能测试脚本，包括Azure集成测试、UI测试、语音配置测试等。

### 📁 demos/ - 演示文件
包含各种功能演示脚本，用于展示特定功能的使用方法。

### 📁 docs/ - 文档文件
包含所有项目文档，包括配置说明、修复总结、使用指南等。

### 📁 configs/ - 配置文件
包含所有JSON配置文件，如Azure配置、语音配置、设置文件等。

### 📁 utils/ - 工具脚本
包含各种辅助工具脚本，如语音发现、数据提取等。

### 📁 logs/ - 日志文件
应用程序运行时生成的日志文件。

### 📁 output/ - 输出文件
应用程序生成的输出文件。

## 🚀 使用方法

### 主要应用程序
```bash
# 运行长文本TTS播放器
python long_text_tts_player.py

# 运行现代化KWS GUI
python modern_kws_gui.py

# 运行Piper TTS应用
python piper_tts_app.py

# 运行真实语音处理应用
python real_audio_app.py
```

### 测试和演示
```bash
# 运行测试
python tests/test_azure_integration.py

# 运行演示
python demos/demo_azure_integration.py
```

## 📖 文档说明

- **项目结构整理说明.md** - 详细的项目结构说明
- **Azure_TTS_配置页面设计文档.md** - Azure TTS配置设计
- **Azure_UI修复总结.md** - Azure UI修复过程
- **音频错误修复总结.md** - 音频错误修复详情
- **新功能使用说明.md** - 新功能使用指南

## 🔧 配置管理

所有配置文件都位于 `configs/` 文件夹中：
- `azure_config.json` - Azure TTS配置
- `english_voices_config.json` - 英语语音配置
- `realtime_player_settings.json` - 实时播放器设置

## 🛠️ 开发指南

1. **核心开发**：在根目录下的.py文件中进行主要功能开发
2. **测试开发**：在`tests/`文件夹中添加新的测试文件
3. **文档编写**：在`docs/`文件夹中添加或更新文档
4. **配置管理**：在`configs/`文件夹中管理配置文件
5. **工具开发**：在`utils/`文件夹中添加工具脚本

更多详细信息请参考 `docs/项目结构整理说明.md` 文件。