#!/usr/bin/env python3
"""
VCTK TTS测试脚本
测试VCTK数据集是否可以正常使用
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
            logging.FileHandler('vctk_test.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def test_vctk_availability():
    """测试VCTK数据集可用性"""
    logger = logging.getLogger(__name__)
    
    # 检查VCTK目录
    vctk_txt_dir = Path("model/VCTK-Corpus/txt")
    vctk_wav_dir = Path("model/VCTK-Corpus/wav48")
    speaker_info_path = Path("model/VCTK-Corpus/speaker-info.txt")
    
    logger.info("=== VCTK数据集可用性检查 ===")
    
    # 检查目录存在性
    logger.info(f"文本目录: {vctk_txt_dir} - {'存在' if vctk_txt_dir.exists() else '不存在'}")
    logger.info(f"音频目录: {vctk_wav_dir} - {'存在' if vctk_wav_dir.exists() else '不存在'}")
    logger.info(f"说话人信息: {speaker_info_path} - {'存在' if speaker_info_path.exists() else '不存在'}")
    
    if not vctk_txt_dir.exists() or not vctk_wav_dir.exists():
        logger.error("VCTK数据集目录不完整！")
        return False
    
    # 统计说话人数量
    speakers = [d.name for d in vctk_txt_dir.iterdir() if d.is_dir()]
    logger.info(f"发现说话人数量: {len(speakers)}")
    logger.info(f"前10个说话人: {speakers[:10]}")
    
    # 检查第一个说话人的文件
    if speakers:
        first_speaker = speakers[0]
        txt_files = list((vctk_txt_dir / first_speaker).glob("*.txt"))
        wav_files = list((vctk_wav_dir / first_speaker).glob("*.wav"))
        logger.info(f"说话人 {first_speaker}: {len(txt_files)} 个文本文件, {len(wav_files)} 个音频文件")
        
        # 检查文件对应关系
        if txt_files and wav_files:
            txt_file = txt_files[0]
            wav_file = vctk_wav_dir / first_speaker / f"{txt_file.stem}.wav"
            logger.info(f"文件对应检查: {txt_file.name} -> {wav_file.name} ({'存在' if wav_file.exists() else '不存在'})")
    
    return True

def test_vctk_config():
    """测试VCTK配置"""
    logger = logging.getLogger(__name__)
    
    logger.info("=== VCTK配置测试 ===")
    
    try:
        # 创建VCTK配置
        config_manager = ConfigManager("configs/vctk_config.yaml")
        config = config_manager.get_config()
        
        logger.info(f"TTS引擎: {config.tts.engine}")
        logger.info(f"模型路径: {config.tts.model_path}")
        logger.info(f"VCTK文本目录: {config.tts.vctk_txt_dir}")
        logger.info(f"VCTK音频目录: {config.tts.vctk_wav_dir}")
        logger.info(f"说话人信息路径: {config.tts.speaker_info_path}")
        
        return config
    except Exception as e:
        logger.error(f"配置加载失败: {e}")
        return None

def test_vctk_tts_generator():
    """测试VCTK TTS生成器"""
    logger = logging.getLogger(__name__)
    
    logger.info("=== VCTK TTS生成器测试 ===")
    
    try:
        # 加载配置
        config_manager = ConfigManager("configs/vctk_config.yaml")
        config = config_manager.get_config()
        
        # 创建TTS生成器
        tts_generator = TTSGenerator(config.tts)
        
        # 获取可用说话人
        speakers = tts_generator.get_available_speakers()
        logger.info(f"可用说话人数量: {len(speakers)}")
        logger.info(f"前10个说话人: {speakers[:10]}")
        
        # 测试语音合成
        if speakers:
            test_speaker = speakers[0]
            test_text = "Hello world"
            output_path = "output/vctk_test.wav"
            
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            logger.info(f"测试合成: 说话人={test_speaker}, 文本='{test_text}'")
            
            success = tts_generator.synthesize(
                text=test_text,
                output_path=output_path,
                speaker=test_speaker
            )
            
            if success:
                logger.info(f"合成成功！输出文件: {output_path}")
                if os.path.exists(output_path):
                    file_size = os.path.getsize(output_path)
                    logger.info(f"输出文件大小: {file_size} 字节")
                else:
                    logger.warning("输出文件不存在")
            else:
                logger.error("合成失败")
            
            return success
        else:
            logger.error("没有可用的说话人")
            return False
            
    except Exception as e:
        logger.error(f"TTS生成器测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    """主函数"""
    logger = setup_logging()
    
    logger.info("开始VCTK TTS测试")
    
    # 测试步骤
    tests = [
        ("VCTK数据集可用性", test_vctk_availability),
        ("VCTK配置", test_vctk_config),
        ("VCTK TTS生成器", test_vctk_tts_generator),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"执行测试: {test_name}")
        logger.info(f"{'='*50}")
        
        try:
            result = test_func()
            results[test_name] = result
            status = "通过" if result else "失败"
            logger.info(f"测试 '{test_name}': {status}")
        except Exception as e:
            results[test_name] = False
            logger.error(f"测试 '{test_name}' 异常: {e}")
    
    # 总结
    logger.info(f"\n{'='*50}")
    logger.info("测试总结")
    logger.info(f"{'='*50}")
    
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        logger.info(f"{test_name}: {status}")
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    logger.info(f"\n总计: {passed}/{total} 个测试通过")
    
    if passed == total:
        logger.info("所有测试通过！VCTK TTS可以正常使用。")
    else:
        logger.warning("部分测试失败，请检查VCTK配置和数据集。")

if __name__ == "__main__":
    main()