#!/usr/bin/env python3
"""
VCTK语音合成演示脚本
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
            logging.FileHandler('vctk_demo.log', encoding='utf-8')
        ]
    )

def main():
    """主函数"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("开始VCTK语音合成演示")
    
    try:
        # 加载配置
        config_manager = ConfigManager("configs/vctk_config.yaml")
        config = config_manager.get_config()
        
        # 初始化TTS生成器
        logger.info("初始化VCTK TTS生成器...")
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人
        speakers = tts_generator.get_available_speakers()
        logger.info(f"可用说话人数量: {len(speakers)}")
        
        # 测试文本
        test_texts = [
            "Hello world",
            "This is a test",
            "How are you today",
            "The weather is nice",
            "Good morning"
        ]
        
        # 选择几个说话人进行测试
        test_speakers = speakers[:3] if len(speakers) >= 3 else speakers
        
        logger.info(f"使用说话人: {test_speakers}")
        
        # 创建输出目录
        output_dir = Path("output/vctk_demo")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 为每个说话人和文本生成语音
        for speaker_id in test_speakers:
            for i, text in enumerate(test_texts):
                try:
                    logger.info(f"生成语音: 说话人={speaker_id}, 文本='{text}'")
                    
                    # 生成语音
                    output_path = str(output_dir / f"speaker_{speaker_id}_text_{i+1}.wav")
                    success = tts_generator.synthesize(
                        text=text,
                        speaker=speaker_id,
                        output_path=output_path
                    )
                    
                    if success and os.path.exists(output_path):
                        logger.info(f"成功生成: {output_path}")
                    else:
                        logger.warning(f"生成失败: 说话人={speaker_id}, 文本='{text}'")
                        
                except Exception as e:
                    logger.error(f"生成语音时出错: {e}")
        
        logger.info(f"演示完成！生成的音频文件保存在: {output_dir}")
        logger.info("VCTK语音合成演示成功完成！")
        
    except Exception as e:
        logger.error(f"演示失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)