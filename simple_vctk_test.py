#!/usr/bin/env python3
"""
简化的VCTK TTS测试脚本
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
            logging.FileHandler('simple_vctk_test.log', encoding='utf-8')
        ]
    )

def test_vctk_initialization():
    """测试VCTK初始化"""
    logger = logging.getLogger(__name__)
    
    try:
        # 加载配置
        config_manager = ConfigManager("configs/vctk_config.yaml")
        config = config_manager.get_config()
        
        logger.info(f"TTS引擎: {config.tts.engine}")
        logger.info(f"VCTK文本目录: {config.tts.vctk_txt_dir}")
        logger.info(f"VCTK音频目录: {config.tts.vctk_wav_dir}")
        logger.info(f"说话人信息路径: {config.tts.speaker_info_path}")
        
        # 检查VCTK路径是否存在
        if config.tts.vctk_txt_dir and os.path.exists(config.tts.vctk_txt_dir):
            logger.info(f"VCTK文本目录存在: {config.tts.vctk_txt_dir}")
            txt_files = list(Path(config.tts.vctk_txt_dir).glob("*/*.txt"))
            logger.info(f"找到 {len(txt_files)} 个文本文件")
        else:
            logger.warning(f"VCTK文本目录不存在: {config.tts.vctk_txt_dir}")
            
        if config.tts.vctk_wav_dir and os.path.exists(config.tts.vctk_wav_dir):
            logger.info(f"VCTK音频目录存在: {config.tts.vctk_wav_dir}")
            wav_files = list(Path(config.tts.vctk_wav_dir).glob("*/*.wav"))
            logger.info(f"找到 {len(wav_files)} 个音频文件")
        else:
            logger.warning(f"VCTK音频目录不存在: {config.tts.vctk_wav_dir}")
            
        if config.tts.speaker_info_path and os.path.exists(config.tts.speaker_info_path):
            logger.info(f"说话人信息文件存在: {config.tts.speaker_info_path}")
        else:
            logger.warning(f"说话人信息文件不存在: {config.tts.speaker_info_path}")
        
        # 尝试初始化TTS生成器
        logger.info("开始初始化TTS生成器...")
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人
        speakers = tts_generator.get_available_speakers()
        logger.info(f"可用说话人数量: {len(speakers)}")
        
        if speakers:
            logger.info(f"前5个说话人: {speakers[:5]}")
            return True
        else:
            logger.error("没有可用的说话人")
            return False
            
    except Exception as e:
        logger.error(f"测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    """主函数"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("开始简化VCTK测试")
    
    success = test_vctk_initialization()
    
    if success:
        logger.info("VCTK测试成功!")
    else:
        logger.error("VCTK测试失败!")
        
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)