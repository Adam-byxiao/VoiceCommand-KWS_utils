#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试音频增强记录功能
"""

import json
import tempfile
from pathlib import Path
from datetime import datetime
import numpy as np
import soundfile as sf

def test_enhancement_recording():
    """测试音频增强记录功能"""
    print("开始测试音频增强记录功能...")
    
    # 创建测试音频文件
    duration = 1.0
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate))
    test_audio = np.sin(2 * np.pi * 440 * t).astype(np.float32)  # 440Hz正弦波
    
    # 创建临时音频文件
    temp_dir = Path(tempfile.gettempdir()) / "test_enhancement"
    temp_dir.mkdir(exist_ok=True)
    test_audio_file = temp_dir / "test_audio.wav"
    sf.write(test_audio_file, test_audio, sample_rate)
    
    print(f"创建测试音频文件: {test_audio_file}")
    
    # 模拟音频增强设置
    test_settings = {
        "noise_enabled": True,
        "noise_probability": 1.0,  # 100%概率应用噪声
        "noise_level_min": 0.1,
        "noise_level_max": 0.3,
        "duration_scaling_enabled": True,
        "duration_scaling_probability": 1.0,  # 100%概率应用时长缩放
        "duration_scaling_min": 0.8,
        "duration_scaling_max": 1.2,
        "volume_min": 0.7,
        "volume_max": 1.0
    }
    
    # 模拟增强记录
    enhancement_records = []
    
    for i in range(3):
        print(f"\n测试第 {i+1} 次音频增强...")
        
        # 模拟增强效果应用
        effects_applied = []
        enhancement_details = {}
        
        # 模拟噪声增强
        if test_settings.get("noise_enabled", False):
            noise_level = 0.15  # 模拟值
            effects_applied.append(f"noise_{noise_level:.2f}")
            enhancement_details["noise"] = {
                "applied": True,
                "noise_level": round(noise_level, 3),
                "noise_type": "white_noise"
            }
        else:
            enhancement_details["noise"] = {"applied": False}
        
        # 模拟时长缩放
        if test_settings.get("duration_scaling_enabled", False):
            scaling_factor = 0.9  # 模拟值
            effects_applied.append(f"duration_{scaling_factor:.2f}")
            enhancement_details["duration_scaling"] = {
                "applied": True,
                "scaling_factor": round(scaling_factor, 3),
                "original_length": 22050,
                "new_length": int(22050 / scaling_factor)
            }
        else:
            enhancement_details["duration_scaling"] = {"applied": False}
        
        # 模拟音量调整
        volume_factor = 0.8  # 模拟值
        effects_applied.append(f"volume_{volume_factor:.2f}")
        enhancement_details["volume"] = {
            "applied": True,
            "volume_factor": round(volume_factor, 3),
            "volume_range": [0.7, 1.0]
        }
        
        # 创建记录条目
        record = {
            "timestamp": datetime.now().isoformat(),
            "output_count": i + 1,
            "effects_applied": effects_applied,
            "enhancement_details": enhancement_details,
            "settings_used": test_settings
        }
        
        enhancement_records.append(record)
        print(f"应用的效果: {', '.join(effects_applied)}")
        print(f"增强详情: {enhancement_details}")
    
    # 保存测试记录
    test_log_file = Path(__file__).parent / "test_audio_enhancement_log.json"
    log_data = {
        "metadata": {
            "version": "1.0",
            "description": "测试音频增强参数记录",
            "created_at": datetime.now().isoformat(),
            "total_outputs": len(enhancement_records)
        },
        "enhancement_records": enhancement_records
    }
    
    with open(test_log_file, 'w', encoding='utf-8') as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n测试记录已保存到: {test_log_file}")
    print(f"总共记录了 {len(enhancement_records)} 次音频增强")
    
    # 验证记录内容
    print("\n验证记录内容:")
    for i, record in enumerate(enhancement_records):
        print(f"记录 {i+1}:")
        print(f"  时间戳: {record['timestamp']}")
        print(f"  输出次数: {record['output_count']}")
        print(f"  应用的效果: {record['effects_applied']}")
        print(f"  噪声增强: {'是' if record['enhancement_details']['noise']['applied'] else '否'}")
        print(f"  时长缩放: {'是' if record['enhancement_details']['duration_scaling']['applied'] else '否'}")
        print(f"  音量调整: {'是' if record['enhancement_details']['volume']['applied'] else '否'}")
    
    print("\n音频增强记录功能测试完成！")
    return True

if __name__ == "__main__":
    test_enhancement_recording()