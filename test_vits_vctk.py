#!/usr/bin/env python3
"""
VITS-VCTK ONNX模型测试脚本
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.config_manager import ConfigManager
from kws_utils.data_generator.tts_generator import TTSGenerator

def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('vits_vctk_test.log', encoding='utf-8')
        ]
    )

def test_model_files():
    """测试模型文件是否存在"""
    logger = logging.getLogger(__name__)
    
    model_files = {
        "ONNX模型": "model/vits-vctk/vits-vctk.onnx",
        "量化模型": "model/vits-vctk/vits-vctk.int8.onnx",
        "词典文件": "model/vits-vctk/lexicon.txt",
        "标记文件": "model/vits-vctk/tokens.txt"
    }
    
    all_exist = True
    for name, path in model_files.items():
        if os.path.exists(path):
            file_size = os.path.getsize(path) / (1024 * 1024)  # MB
            logger.info(f"✓ {name}存在: {path} ({file_size:.2f} MB)")
        else:
            logger.error(f"✗ {name}不存在: {path}")
            all_exist = False
    
    return all_exist

def test_config_loading():
    """测试配置文件加载"""
    logger = logging.getLogger(__name__)
    
    try:
        config_manager = ConfigManager("configs/vits_vctk_config.yaml")
        config = config_manager.get_config()
        
        logger.info(f"✓ 配置加载成功")
        logger.info(f"  TTS引擎: {config.tts.engine}")
        logger.info(f"  模型路径: {config.tts.model_path}")
        logger.info(f"  采样率: {config.tts.output_sample_rate}")
        logger.info(f"  设备: {config.tts.device}")
        
        return True, config
    except Exception as e:
        logger.error(f"✗ 配置加载失败: {e}")
        return False, None

def test_tts_initialization(config):
    """测试TTS生成器初始化"""
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("开始初始化TTS生成器...")
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人
        speakers = tts_generator.get_available_speakers()
        logger.info(f"✓ TTS初始化成功")
        logger.info(f"  可用说话人数量: {len(speakers)}")
        
        if speakers:
            logger.info(f"  前5个说话人: {speakers[:5]}")
        
        return True, tts_generator
    except Exception as e:
        logger.error(f"✗ TTS初始化失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False, None

def test_speech_synthesis(tts_generator):
    """测试语音合成"""
    logger = logging.getLogger(__name__)
    
    # 创建输出目录
    output_dir = Path("output/vits_vctk_test")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 测试文本
    test_texts = [
        "Hello world, this is a test.",
        "The quick brown fox jumps over the lazy dog.",
        "How are you doing today?"
    ]
    
    # 获取可用说话人
    speakers = tts_generator.get_available_speakers()
    if not speakers:
        logger.error("✗ 没有可用的说话人")
        return False
    
    # 选择前3个说话人进行测试
    test_speakers = speakers[:3] if len(speakers) >= 3 else speakers
    
    success_count = 0
    total_tests = len(test_texts) * len(test_speakers)
    
    for i, text in enumerate(test_texts):
        for j, speaker in enumerate(test_speakers):
            try:
                output_path = str(output_dir / f"test_{i+1}_speaker_{speaker}.wav")
                
                logger.info(f"生成语音: 文本={text[:30]}..., 说话人={speaker}")
                
                success = tts_generator.synthesize(
                    text=text,
                    speaker=speaker,
                    output_path=output_path
                )
                
                if success and os.path.exists(output_path):
                    file_size = os.path.getsize(output_path)
                    logger.info(f"✓ 成功生成: {output_path} ({file_size} bytes)")
                    success_count += 1
                else:
                    logger.warning(f"✗ 生成失败: {output_path}")
                    
            except Exception as e:
                logger.error(f"✗ 语音合成出错: {e}")
    
    success_rate = (success_count / total_tests) * 100
    logger.info(f"语音合成测试完成: {success_count}/{total_tests} 成功 ({success_rate:.1f}%)")
    
    return success_count > 0

def main():
    """主函数"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("开始VITS-VCTK ONNX模型测试")
    logger.info("=" * 60)
    
    # 测试1: 检查模型文件
    logger.info("\n1. 检查模型文件...")
    files_ok = test_model_files()
    
    if not files_ok:
        logger.error("模型文件检查失败，无法继续测试")
        return False
    
    # 测试2: 加载配置
    logger.info("\n2. 加载配置文件...")
    config_ok, config = test_config_loading()
    
    if not config_ok:
        logger.error("配置加载失败，无法继续测试")
        return False
    
    # 测试3: 初始化TTS
    logger.info("\n3. 初始化TTS生成器...")
    tts_ok, tts_generator = test_tts_initialization(config)
    
    if not tts_ok:
        logger.error("TTS初始化失败，无法继续测试")
        return False
    
    # 测试4: 语音合成
    logger.info("\n4. 测试语音合成...")
    synthesis_ok = test_speech_synthesis(tts_generator)
    
    # 总结
    logger.info("\n" + "=" * 60)
    logger.info("测试总结")
    logger.info("=" * 60)
    
    if files_ok and config_ok and tts_ok and synthesis_ok:
        logger.info("✓ 所有测试通过！VITS-VCTK ONNX模型工作正常。")
        return True
    else:
        logger.error("✗ 部分测试失败，请检查配置和模型文件。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)