#!/usr/bin/env python3
"""
创建RIR文件目录结构的脚本
根据rir_list和noise_list文件中的路径创建相应的目录结构和占位符音频文件
"""

import os
import re
import numpy as np
import soundfile as sf
from pathlib import Path
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_placeholder_audio(file_path, duration=1.0, sample_rate=16000):
    """创建占位符音频文件"""
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 生成简单的正弦波作为占位符
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        # 使用不同频率来区分不同类型的文件
        if 'rir' in os.path.basename(file_path):
            # RIR文件：短脉冲响应
            audio = np.zeros_like(t)
            audio[:100] = 0.5 * np.exp(-np.arange(100) / 10)  # 衰减脉冲
        else:
            # 噪声文件：低频噪声
            audio = 0.1 * np.random.normal(0, 1, len(t))
        
        # 保存为WAV文件
        sf.write(file_path, audio, sample_rate)
        logger.debug(f"创建占位符音频文件: {file_path}")
        return True
    except Exception as e:
        logger.error(f"创建音频文件失败 {file_path}: {e}")
        return False

def parse_list_file(file_path):
    """解析列表文件，提取音频文件路径"""
    paths = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    # 查找以RIRS_NOISES开头的路径
                    if 'RIRS_NOISES/' in line:
                        # 提取RIRS_NOISES路径
                        start_idx = line.find('RIRS_NOISES/')
                        audio_path = line[start_idx:].split()[0]  # 取第一个空格前的部分
                        if audio_path.endswith('.wav'):
                            paths.append(audio_path)
                            logger.debug(f"找到路径: {audio_path}")
    except Exception as e:
        logger.error(f"解析文件失败 {file_path}: {e}")
    
    return paths

def create_rir_structure(base_dir):
    """创建RIR目录结构"""
    base_path = Path(base_dir)
    
    # 解析rir_list和noise_list文件
    rir_list_file = base_path / "rir_list"
    noise_list_file = base_path / "noise_list"
    
    all_paths = []
    
    if rir_list_file.exists():
        logger.info(f"解析RIR列表文件: {rir_list_file}")
        rir_paths = parse_list_file(rir_list_file)
        all_paths.extend(rir_paths)
        logger.info(f"找到 {len(rir_paths)} 个RIR文件路径")
    
    if noise_list_file.exists():
        logger.info(f"解析噪声列表文件: {noise_list_file}")
        noise_paths = parse_list_file(noise_list_file)
        all_paths.extend(noise_paths)
        logger.info(f"找到 {len(noise_paths)} 个噪声文件路径")
    
    # 创建目录结构和占位符文件
    created_files = 0
    created_dirs = set()
    
    for relative_path in all_paths:
        # 构建完整路径
        full_path = base_path / relative_path
        
        # 记录创建的目录
        dir_path = full_path.parent
        if dir_path not in created_dirs:
            os.makedirs(dir_path, exist_ok=True)
            created_dirs.add(dir_path)
            logger.debug(f"创建目录: {dir_path}")
        
        # 创建占位符音频文件
        if create_placeholder_audio(str(full_path)):
            created_files += 1
    
    logger.info(f"创建完成:")
    logger.info(f"  - 创建目录: {len(created_dirs)} 个")
    logger.info(f"  - 创建音频文件: {created_files} 个")
    
    return created_dirs, created_files

def main():
    """主函数"""
    # RIR数据目录
    rir_dir = r"d:\work\Repository\VoiceCommand-KWS_utils\data\rir"
    
    logger.info("开始创建RIR目录结构...")
    logger.info(f"基础目录: {rir_dir}")
    
    try:
        created_dirs, created_files = create_rir_structure(rir_dir)
        
        logger.info("RIR目录结构创建完成!")
        logger.info(f"总计创建了 {len(created_dirs)} 个目录和 {created_files} 个音频文件")
        
        # 验证关键路径
        test_paths = [
            "RIRS_NOISES/real_rirs_isotropic_noises/RVB2014_type1_rir_largeroom1_far_angla.wav",
            "RIRS_NOISES/real_rirs_isotropic_noises/RVB2014_type1_noise_largeroom1_1.wav"
        ]
        
        logger.info("验证关键文件:")
        for test_path in test_paths:
            full_path = os.path.join(rir_dir, test_path)
            if os.path.exists(full_path):
                logger.info(f"  ✓ {test_path}")
            else:
                logger.warning(f"  ✗ {test_path}")
                
    except Exception as e:
        logger.error(f"创建RIR结构时出错: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()