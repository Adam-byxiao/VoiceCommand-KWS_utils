#!/usr/bin/env python3
"""
Piper TTS多说话人语音合成示例
使用Piper (VITS2) 模型进行高质量语音合成
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from kws_utils.utils.config_manager import ConfigManager
from kws_utils.data_generator.tts_generator import TTSGenerator

def setup_logging():
    """设置日志配置"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('piper_example.log'),
            logging.StreamHandler()
        ]
    )

def main():
    """主函数"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        # 加载Piper配置
        config_path = "configs/piper_config.yaml"
        logger.info(f"加载配置文件: {config_path}")
        
        if not os.path.exists(config_path):
            logger.error(f"配置文件不存在: {config_path}")
            return
        
        config_manager = ConfigManager(config_path)
        config = config_manager.get_config()
        
        # 打印调试信息
        logger.info(f"TTS引擎: {config.tts.engine}")
        logger.info(f"模型路径: {config.tts.piper.model_path}")
        logger.info(f"模型名称: {config.tts.piper.model_name}")
        
        # 初始化TTS生成器
        logger.info("初始化Piper TTS生成器...")
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人
        speakers = tts_generator.get_available_speakers()
        logger.info(f"可用说话人数量: {len(speakers)}")
        if speakers:
            logger.info(f"说话人列表: {speakers[:10]}")  # 只显示前10个
        
        # 创建输出目录
        output_dir = "output/piper_samples"
        os.makedirs(output_dir, exist_ok=True)
        logger.info(f"输出目录: {output_dir}")
        
        # 测试文本
        test_texts = [
            "Hello, this is a test of Piper text-to-speech synthesis.",
            "The quick brown fox jumps over the lazy dog.",
            "Piper is a fast, local neural text to speech system.",
            "This voice synthesis uses the VITS2 architecture.",
            "Welcome to the world of high-quality speech synthesis."
        ]
        
        # 选择测试说话人
        test_speakers = speakers[:3] if len(speakers) >= 3 else speakers
        if not test_speakers:
            test_speakers = ["0"]  # 默认说话人
        
        logger.info(f"测试说话人: {test_speakers}")
        
        # 合成语音
        success_count = 0
        total_count = 0
        
        for i, text in enumerate(test_texts):
            for j, speaker in enumerate(test_speakers):
                total_count += 1
                output_file = os.path.join(output_dir, f"piper_sample_{i+1}_speaker_{speaker}.wav")
                
                logger.info(f"合成文本 {i+1}/{len(test_texts)}, 说话人 {speaker}")
                logger.info(f"文本: {text}")
                
                success = tts_generator.synthesize(
                    text=text,
                    output_path=output_file,
                    speaker=speaker
                )
                
                if success:
                    success_count += 1
                    logger.info(f"✓ 合成成功: {output_file}")
                else:
                    logger.error(f"✗ 合成失败: {output_file}")
        
        # 统计结果
        logger.info(f"\n=== 合成结果统计 ===")
        logger.info(f"总计: {total_count}")
        logger.info(f"成功: {success_count}")
        logger.info(f"失败: {total_count - success_count}")
        logger.info(f"成功率: {success_count/total_count*100:.1f}%")
        
        # 列出生成的文件
        if success_count > 0:
            logger.info(f"\n=== 生成的音频文件 ===")
            for file in sorted(os.listdir(output_dir)):
                if file.endswith('.wav'):
                    file_path = os.path.join(output_dir, file)
                    file_size = os.path.getsize(file_path)
                    logger.info(f"{file} ({file_size} bytes)")
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    main()