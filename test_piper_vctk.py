#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Piper VCTK模型测试脚本
测试新下载的en_GB-vctk-medium模型是否正常工作
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.logger import get_logger
from kws_utils.utils.config_manager import ConfigManager

def test_model_files():
    """测试模型文件是否存在"""
    logger = get_logger("model_test")
    
    model_dir = project_root / "model" / "piper-standard"
    required_files = [
        "en_GB-vctk-medium.onnx",
        "en_GB-vctk-medium.onnx.json",
        "MODEL_CARD"
    ]
    
    logger.info("检查模型文件...")
    
    for file_name in required_files:
        file_path = model_dir / file_name
        if file_path.exists():
            file_size = file_path.stat().st_size
            logger.info(f"✓ {file_name}: {file_size:,} 字节")
        else:
            logger.error(f"✗ {file_name}: 文件不存在")
            return False
    
    return True

def test_config_loading():
    """测试配置文件加载"""
    logger = get_logger("config_test")
    
    config_files = [
        "configs/piper_config.yaml",
        "configs/vctk_config.yaml"
    ]
    
    logger.info("测试配置文件加载...")
    
    for config_file in config_files:
        try:
            config_manager = ConfigManager(config_file)
            config = config_manager.get_config()
            
            # 检查TTS配置
            tts_config = getattr(config, 'tts', None)
            if tts_config:
                model_path = getattr(tts_config, 'model_path', '')
                engine = getattr(tts_config, 'engine', 'N/A')
                model_name = getattr(tts_config, 'model_name', 'N/A')
            else:
                model_path = ''
                engine = 'N/A'
                model_name = 'N/A'
            
            logger.info(f"✓ {config_file}: 加载成功")
            logger.info(f"  - 引擎: {engine}")
            logger.info(f"  - 模型: {model_name}")
            logger.info(f"  - 路径: {model_path}")
            
            # 检查模型文件是否存在
            if model_path and not os.path.exists(model_path):
                logger.warning(f"  ⚠ 模型文件不存在: {model_path}")
            
        except Exception as e:
            logger.error(f"✗ {config_file}: 加载失败 - {e}")
            return False
    
    return True

def test_piper_import():
    """测试Piper TTS导入"""
    logger = get_logger("import_test")
    
    logger.info("测试Piper TTS导入...")
    
    try:
        # 尝试导入piper
        import piper
        logger.info("✓ piper模块导入成功")
        
        # 检查版本信息
        if hasattr(piper, '__version__'):
            logger.info(f"  - 版本: {piper.__version__}")
        
        return True
        
    except ImportError as e:
        logger.warning(f"⚠ piper模块未安装: {e}")
        logger.info("  请运行: pip install piper-tts")
        return False
    except Exception as e:
        logger.error(f"✗ piper导入失败: {e}")
        return False

def test_model_info():
    """显示模型详细信息"""
    logger = get_logger("model_info")
    
    logger.info("模型详细信息:")
    
    # 读取MODEL_CARD
    model_card_path = project_root / "model" / "piper-standard" / "MODEL_CARD"
    if model_card_path.exists():
        with open(model_card_path, 'r', encoding='utf-8') as f:
            content = f.read()
            logger.info(f"\n{content}")
    
    # 读取配置文件信息
    config_path = project_root / "model" / "piper-standard" / "en_GB-vctk-medium.onnx.json"
    if config_path.exists():
        try:
            import json
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            audio_config = config.get('audio', {})
            logger.info("\n音频配置:")
            logger.info(f"  - 采样率: {audio_config.get('sample_rate', 'N/A')} Hz")
            logger.info(f"  - 质量: {audio_config.get('quality', 'N/A')}")
            
            inference_config = config.get('inference', {})
            logger.info("\n推理配置:")
            logger.info(f"  - 噪声比例: {inference_config.get('noise_scale', 'N/A')}")
            logger.info(f"  - 长度比例: {inference_config.get('length_scale', 'N/A')}")
            logger.info(f"  - 噪声宽度: {inference_config.get('noise_w', 'N/A')}")
            
        except Exception as e:
            logger.error(f"读取配置文件失败: {e}")

def main():
    """主测试函数"""
    logger = get_logger("piper_vctk_test")
    logger.info("开始Piper VCTK模型测试...")
    
    tests = [
        ("模型文件检查", test_model_files),
        ("配置文件加载", test_config_loading),
        ("Piper导入测试", test_piper_import),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"运行测试: {test_name}")
        logger.info(f"{'='*50}")
        
        try:
            if test_func():
                logger.info(f"✓ {test_name}: 通过")
                passed += 1
            else:
                logger.error(f"✗ {test_name}: 失败")
        except Exception as e:
            logger.error(f"✗ {test_name}: 异常 - {e}")
    
    # 显示模型信息
    logger.info(f"\n{'='*50}")
    logger.info("模型信息")
    logger.info(f"{'='*50}")
    test_model_info()
    
    # 总结
    logger.info(f"\n{'='*50}")
    logger.info(f"测试完成: {passed}/{total} 个测试通过")
    
    if passed == total:
        logger.info("🎉 所有测试都通过了！Piper VCTK模型已准备就绪。")
        return True
    else:
        logger.warning(f"⚠ {total - passed} 个测试失败，请检查配置。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)