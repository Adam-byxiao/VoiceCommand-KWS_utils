#!/usr/bin/env python3
"""
VCTK多说话人语音合成示例脚本

这个脚本展示了如何使用VCTK-Corpus数据集进行多说话人语音合成。
VCTK数据集包含109个英语说话人，每个说话人约400个句子。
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
            logging.FileHandler('vctk_example.log', encoding='utf-8')
        ]
    )
    return logging.getLogger(__name__)

def main():
    """主函数"""
    logger = setup_logging()
    logger.info("开始VCTK多说话人语音合成示例")
    
    try:
        # 加载VCTK配置
        config_path = project_root / "configs" / "vctk_config.yaml"
        if not config_path.exists():
            logger.error(f"配置文件不存在: {config_path}")
            return
        
        config_manager = ConfigManager(str(config_path))
        config = config_manager.get_config()
        
        # 调试：打印TTS配置
        logger.info(f"TTS引擎: {config.tts.engine}")
        logger.info(f"模型路径: {config.tts.model_path}")
        logger.info(f"VCTK文本目录: {config.tts.vctk_txt_dir}")
        logger.info(f"VCTK音频目录: {config.tts.vctk_wav_dir}")
        logger.info(f"说话人信息路径: {config.tts.speaker_info_path}")
        
        # 创建TTS生成器
        logger.info("初始化VCTK TTS生成器...")
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人列表
        available_speakers = tts_generator.get_available_speakers()
        logger.info(f"可用说话人数量: {len(available_speakers)}")
        
        if not available_speakers:
            logger.error("未找到可用的说话人")
            return
        
        # 显示部分说话人信息
        logger.info("部分可用说话人:")
        for i, speaker_id in enumerate(available_speakers[:10]):
            speaker_info = tts_generator.vctk_speakers.get(speaker_id, {})
            logger.info(f"  {speaker_id}: {speaker_info.get('gender', 'Unknown')} "
                       f"{speaker_info.get('age', 'Unknown')}岁 "
                       f"{speaker_info.get('accent', 'Unknown')}口音")
        
        # 创建输出目录
        output_dir = project_root / "vctk_output"
        output_dir.mkdir(exist_ok=True)
        
        # 测试文本
        test_texts = [
            "Hello world",
            "How are you today",
            "This is a test",
            "Good morning",
            "Thank you very much"
        ]
        
        # 选择不同类型的说话人进行测试
        test_speakers = []
        
        # 选择不同性别和口音的说话人
        for speaker_id in available_speakers:
            speaker_info = tts_generator.vctk_speakers.get(speaker_id, {})
            if len(test_speakers) < 5:
                test_speakers.append({
                    'id': speaker_id,
                    'info': speaker_info
                })
        
        logger.info(f"选择 {len(test_speakers)} 个说话人进行测试")
        
        # 进行语音合成测试
        success_count = 0
        total_count = 0
        
        for i, text in enumerate(test_texts):
            for j, speaker in enumerate(test_speakers):
                speaker_id = speaker['id']
                speaker_info = speaker['info']
                
                output_file = output_dir / f"test_{i+1}_{speaker_id}_{text.replace(' ', '_')}.wav"
                
                logger.info(f"合成: '{text}' - 说话人: {speaker_id} "
                           f"({speaker_info.get('gender', 'Unknown')} "
                           f"{speaker_info.get('accent', 'Unknown')})")
                
                try:
                    success = tts_generator.synthesize(
                        text=text,
                        output_path=str(output_file),
                        speaker=speaker_id
                    )
                    
                    if success and output_file.exists():
                        file_size = output_file.stat().st_size
                        logger.info(f"  ✓ 成功生成: {output_file.name} ({file_size} bytes)")
                        success_count += 1
                    else:
                        logger.error(f"  ✗ 生成失败: {output_file.name}")
                    
                    total_count += 1
                    
                except Exception as e:
                    logger.error(f"  ✗ 合成异常: {e}")
                    total_count += 1
        
        # 输出统计信息
        logger.info(f"\n=== 合成统计 ===")
        logger.info(f"总计: {total_count}")
        logger.info(f"成功: {success_count}")
        logger.info(f"失败: {total_count - success_count}")
        logger.info(f"成功率: {success_count/total_count*100:.1f}%")
        
        # 显示输出文件
        output_files = list(output_dir.glob("*.wav"))
        logger.info(f"\n生成的音频文件 ({len(output_files)} 个):")
        for file_path in sorted(output_files):
            file_size = file_path.stat().st_size
            logger.info(f"  {file_path.name} ({file_size} bytes)")
        
        logger.info(f"\n所有音频文件保存在: {output_dir}")
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}", exc_info=True)

if __name__ == "__main__":
    main()