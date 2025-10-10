#!/usr/bin/env python3
"""
前端数据生成测试脚本
模拟UI界面的数据生成流程，用于诊断问题
"""

import os
import sys
import yaml
import logging
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kws_utils.data_generator.optimized_data_generator import OptimizedDataGenerator
from kws_utils.utils.config_manager import ConfigManager
from kws_utils.utils.logger import setup_logger

def setup_test_logging():
    """设置测试日志"""
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"frontend_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)

def create_test_config():
    """创建测试配置，模拟UI界面的设置"""
    # 创建一个简单的配置对象
    class TestConfig:
        def __init__(self):
            # 基础配置
            self.wake_word = 'hey computer'
            self.negative_samples = ['hello world']
            self.num_positive_samples = 1
            self.num_negative_samples = 1
            self.enable_augmentation = True
            
            # OptimizedDataGenerator需要的配置
            self.base_samples_per_word = 1
            self.speakers_per_word = 3
            self.max_negative_samples = 100
            self.sample_rate = 22050
            self.augmentation_strategy = "all_branches"
            
            # TTS配置
            class PiperConfig:
                def __init__(self):
                    self.model_path = "model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx"
                    self.config_path = "model/vits-piper-en_US-libritts_r-medium/en_US-libritts_r-medium.onnx.json"
                    self.speaker_id = 0  # 默认说话人ID
                    self.multi_speaker = True  # 启用多说话人模式
                    self.speaker_list = [0, 50, 100]  # 测试用说话人列表
            
            class CoquiConfig:
                def __init__(self):
                    self.model_name = "tts_models/en/ljspeech/tacotron2-DDC"
                    self.use_gpu = False
                    self.vocoder = None
            
            class SystemConfig:
                def __init__(self):
                    self.voice = "default"
                    self.rate = 200
            
            class TTSConfig:
                def __init__(self):
                    self.engine = "piper"
                    self.language = "zh"
                    self.speed = 1.0
                    self.pitch = 1.0
                    self.volume = 1.0
                    self.output_sample_rate = 16000
                    self.device = "auto"
                    self.piper = PiperConfig()
                    self.coqui = CoquiConfig()
                    self.system = SystemConfig()
            
            self.tts_config = TTSConfig()
            
            # 增强配置
            class AugmentationConfig:
                def __init__(self):
                    # 基本开关
                    self.enable_noise = True
                    self.enable_rir = True
                    self.enable_speed_change = True
                    self.enable_pitch_shift = True
                    self.enable_compression = True
                    
                    # 路径配置
                    self.noise_dir = 'data/noise'
                    self.rir_dir = 'data/rir'
                    
                    # 噪声配置
                    self.noise_types = ['music']  # 这个会被过滤掉
                    self.snr_range = (5.0, 20.0)
                    self.noise_prob = 0.8
                    
                    # RIR配置
                    self.room_sizes = ['small', 'medium', 'large']
                    self.rir_prob = 0.3
                    
                    # 音频处理
                    self.sample_rate = 16000
                    self.normalize = True
                    
                    # 参数范围
                    self.speed_range = (0.8, 1.2)
                    self.pitch_range = (-2.0, 2.0)
                    self.volume_range = (0.7, 1.3)
                    self.distortion_prob = 0.2
                    self.speed_change_prob = 0.3
                    
                    # UI新增配置
                    self.rir_types = ['simulated_rirs']
                    self.rir_probability = 0.3
                    self.rir_wet_level = 0.5
                    self.rir_room_size = 'all'
                    self.enable_background_noise = False
                    self.noise_probability = 0.4
                    self.noise_fade = True
                    self.effect_order = 'RIR → 噪音'
                    self.combined_probability = 0.2
                    
                    # 高级效果
                    self.advanced_effects = {}
            
            self.augmentation_config = AugmentationConfig()
            
            # 输出配置
            self.output_config = type('OutputConfig', (), {
                'sample_rate': 16000,
                'output_format': 'wav'
            })()
            
            # 路径配置
            self.paths = type('PathsConfig', (), {
                'noise_dir': 'data/noise',
                'rir_dir': 'data/rir'
            })()
    
    return TestConfig()

def test_augmentation_branches(generator):
    """测试增强分支生成和过滤"""
    logger = logging.getLogger(__name__)
    
    logger.info("=== 测试增强分支生成 ===")
    
    try:
        # 获取可用的增强分支
        branches = generator.noise_augmenter.get_augmentation_branches()
        
        logger.info(f"总共生成了 {len(branches)} 个增强分支:")
        for i, branch in enumerate(branches):
            logger.info(f"  分支 {i+1}: {branch['name']} - 参数: {branch['params']}")
        
        # 检查噪声文件状态
        noise_files = generator.noise_augmenter.noise_files
        logger.info(f"噪声文件状态: {noise_files}")
        
        if not noise_files or not any(noise_files.values()):
            logger.warning("没有可用的噪声文件，噪声相关的增强分支将被跳过")
        
        return branches
        
    except Exception as e:
        logger.error(f"测试增强分支时出错: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return []

def test_tts_generation(generator, config):
    """测试TTS生成功能"""
    logger = logging.getLogger(__name__)
    
    logger.info("=== 测试TTS生成功能 ===")
    
    try:
        # 测试正样本生成
        logger.info("测试正样本TTS生成...")
        import tempfile
        import os
        
        # 创建临时文件用于测试
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            positive_output = tmp_file.name
        
        # 使用说话人列表中的第一个说话人进行测试
        test_speaker = config.tts_config.piper.speaker_list[0] if config.tts_config.piper.speaker_list else config.tts_config.piper.speaker_id
        success = generator.tts_generator.synthesize(
            text=config.wake_word,
            output_path=positive_output,
            speaker=test_speaker
        )
        
        if success and os.path.exists(positive_output):
            file_size = os.path.getsize(positive_output)
            logger.info(f"正样本生成成功，文件大小: {file_size} 字节")
        else:
            logger.error("正样本生成失败")
            return False
        
        # 测试负样本生成
        logger.info("测试负样本TTS生成...")
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            negative_output = tmp_file.name
        
        success = generator.tts_generator.synthesize(
            text=config.negative_samples[0],
            output_path=negative_output,
            speaker=test_speaker
        )
        
        if success and os.path.exists(negative_output):
            file_size = os.path.getsize(negative_output)
            logger.info(f"负样本生成成功，文件大小: {file_size} 字节")
        else:
            logger.error("负样本生成失败")
            return False
        
        # 清理临时文件
        try:
            os.unlink(positive_output)
            os.unlink(negative_output)
        except:
            pass
        
        return True
        
    except Exception as e:
        logger.error(f"TTS生成测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def test_full_generation_pipeline(generator, config):
    """测试完整的数据生成流程"""
    logger = logging.getLogger(__name__)
    
    logger.info("=== 测试完整数据生成流程 ===")
    
    # 创建测试输出目录
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = project_root / "output" / f"frontend_test_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        logger.info(f"开始生成数据到目录: {output_dir}")
        
        # 更新生成器配置的输出目录
        generator.config.output_dir = str(output_dir)
        
        # 执行数据生成 - 使用配置的说话人列表
        speakers_list = config.tts_config.piper.speaker_list if config.tts_config.piper.multi_speaker else [config.tts_config.piper.speaker_id]
        logger.info(f"使用说话人列表: {speakers_list}")
        
        result = generator.generate_dataset(
            wake_words=[config.wake_word],
            negative_texts=config.negative_samples[:5],  # 限制负样本数量用于测试
            negative_audio_dir=None,  # 不使用负样本音频目录
            speakers=speakers_list  # 使用配置的说话人列表
        )
        
        # 检查生成结果
        logger.info("检查生成结果...")
        logger.info(f"生成结果: {result}")
        
        positive_dir = output_dir / "positive"
        negative_dir = output_dir / "negative"
        augmented_dir = output_dir / "augmented"
        
        positive_files = list(positive_dir.glob("*.wav")) if positive_dir.exists() else []
        negative_files = list(negative_dir.glob("*.wav")) if negative_dir.exists() else []
        augmented_files = list(augmented_dir.glob("*.wav")) if augmented_dir.exists() else []
        
        # 从返回结果中获取统计信息
        positive_count = result.get('positive_samples', len(positive_files)) if isinstance(result, dict) else len(positive_files)
        negative_count = result.get('negative_samples', len(negative_files)) if isinstance(result, dict) else len(negative_files)
        total_count = result.get('total_samples', len(positive_files) + len(negative_files) + len(augmented_files)) if isinstance(result, dict) else len(positive_files) + len(negative_files) + len(augmented_files)
        
        logger.info(f"生成结果统计:")
        logger.info(f"  正样本文件: {len(positive_files)} 个 (返回值: {positive_count})")
        logger.info(f"  负样本文件: {len(negative_files)} 个 (返回值: {negative_count})")
        logger.info(f"  增强样本文件: {len(augmented_files)} 个")
        logger.info(f"  总计: {total_count} 个")
        
        if positive_files:
            logger.info(f"  正样本文件列表: {[f.name for f in positive_files]}")
        if negative_files:
            logger.info(f"  负样本文件列表: {[f.name for f in negative_files]}")
        if augmented_files:
            logger.info(f"  增强样本文件列表: {[f.name for f in augmented_files[:10]]}...")  # 只显示前10个
        
        return output_dir, len(positive_files), len(negative_files), len(augmented_files)
        
    except Exception as e:
        logger.error(f"完整生成流程测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None, 0, 0, 0

def main():
    """主测试函数"""
    logger = setup_test_logging()
    
    logger.info("=" * 60)
    logger.info("开始前端数据生成测试")
    logger.info("=" * 60)
    
    try:
        # 创建测试配置
        config = create_test_config()
        logger.info("测试配置创建完成")
        
        # 初始化数据生成器
        logger.info("初始化数据生成器...")
        generator = OptimizedDataGenerator(config)
        logger.info("数据生成器初始化完成")
        
        # 测试增强分支
        branches = test_augmentation_branches(generator)
        
        # 测试TTS生成
        tts_success = test_tts_generation(generator, config)
        
        # 测试完整流程
        if tts_success:
            output_dir, pos_count, neg_count, aug_count = test_full_generation_pipeline(generator, config)
            
            logger.info("=" * 60)
            logger.info("测试结果总结:")
            logger.info(f"  可用增强分支数量: {len(branches)}")
            logger.info(f"  TTS生成功能: {'正常' if tts_success else '异常'}")
            logger.info(f"  生成的正样本数量: {pos_count}")
            logger.info(f"  生成的负样本数量: {neg_count}")
            logger.info(f"  生成的增强样本数量: {aug_count}")
            
            if output_dir:
                logger.info(f"  输出目录: {output_dir}")
            
            # 诊断建议
            logger.info("=" * 60)
            logger.info("诊断建议:")
            
            if len(branches) == 0:
                logger.warning("  ⚠️  没有可用的增强分支，可能是因为噪声文件缺失")
            elif len(branches) < 10:
                logger.warning(f"  ⚠️  增强分支数量较少 ({len(branches)}个)，建议检查增强配置")
            else:
                logger.info(f"  ✅ 增强分支数量正常 ({len(branches)}个)")
            
            if not tts_success:
                logger.error("  ❌ TTS生成功能异常，需要检查TTS配置和模型")
            else:
                logger.info("  ✅ TTS生成功能正常")
            
            if aug_count == 0:
                logger.warning("  ⚠️  没有生成增强样本，可能是增强分支被全部过滤")
            elif aug_count < pos_count * 10:
                logger.warning(f"  ⚠️  增强样本数量较少，期望约 {pos_count * 20} 个，实际 {aug_count} 个")
            else:
                logger.info(f"  ✅ 增强样本数量正常 ({aug_count}个)")
        
        logger.info("=" * 60)
        logger.info("前端测试完成")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    main()