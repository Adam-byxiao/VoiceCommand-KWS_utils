#!/usr/bin/env python3
"""
RIR混响效果诊断脚本
用于检查RIR处理器的初始化、配置和音频处理功能
"""

import os
import sys
import numpy as np
import soundfile as sf
import librosa
from pathlib import Path

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kws_utils.data_generator.rir_processor import RIRProcessor, RIRConfig

def create_test_audio():
    """创建测试音频信号"""
    # 创建一个简单的正弦波测试信号
    duration = 1.0  # 1秒
    sample_rate = 22050
    frequency = 440  # A4音符
    
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    # 创建带有包络的正弦波，避免突然开始/结束
    envelope = np.exp(-t * 2)  # 指数衰减包络
    audio = 0.5 * np.sin(2 * np.pi * frequency * t) * envelope
    
    return audio, sample_rate

def analyze_audio_characteristics(audio, label=""):
    """分析音频特征"""
    print(f"\n=== {label} 音频特征分析 ===")
    print(f"长度: {len(audio)} 样本")
    print(f"最大值: {np.max(audio):.6f}")
    print(f"最小值: {np.min(audio):.6f}")
    print(f"RMS: {np.sqrt(np.mean(audio**2)):.6f}")
    print(f"动态范围: {np.max(audio) - np.min(audio):.6f}")
    
    # 检查是否有明显的混响尾音
    # 计算音频的能量衰减
    window_size = 1024
    energy = []
    for i in range(0, len(audio) - window_size, window_size):
        window = audio[i:i+window_size]
        energy.append(np.mean(window**2))
    
    if len(energy) > 1:
        energy_decay = np.diff(energy)
        print(f"能量变化趋势: {np.mean(energy_decay):.8f}")
        print(f"能量衰减标准差: {np.std(energy_decay):.8f}")

def test_rir_processor():
    """测试RIR处理器功能"""
    print("🔍 开始RIR处理器诊断...")
    
    # 1. 检查RIR目录
    rir_dir = "data/rir"
    print(f"\n📁 检查RIR目录: {rir_dir}")
    if not os.path.exists(rir_dir):
        print("❌ RIR目录不存在!")
        return False
    
    # 检查各房间类型的文件数量
    for room_type in ['smallroom', 'mediumroom', 'largeroom']:
        room_path = os.path.join(rir_dir, room_type)
        if os.path.exists(room_path):
            room_dirs = [d for d in os.listdir(room_path) if os.path.isdir(os.path.join(room_path, d))]
            print(f"  {room_type}: {len(room_dirs)} 个房间")
        else:
            print(f"  {room_type}: 目录不存在")
    
    # 2. 初始化RIR处理器
    print(f"\n🔧 初始化RIR处理器...")
    try:
        config = RIRConfig(
            rir_dir=rir_dir,
            wet_level=0.7,  # 使用较高的混响强度
            enable_synthetic_rir=True,
            rir_probability=1.0  # 确保总是应用RIR
        )
        rir_processor = RIRProcessor(config=config)
        print("✅ RIR处理器初始化成功")
    except Exception as e:
        print(f"❌ RIR处理器初始化失败: {e}")
        return False
    
    # 3. 检查RIR加载状态
    print(f"\n📊 RIR加载状态:")
    
    # 计算真实RIR数量
    real_rir_count = 0
    for room_size in ['small', 'medium', 'large']:
        count = len(rir_processor.rir_files.get(room_size, []))
        real_rir_count += count
        print(f"  {room_size}房间真实RIR: {count}")
    
    # 计算合成RIR数量
    synthetic_rir_count = 0
    for room_size in ['small', 'medium', 'large']:
        count = len(rir_processor.synthetic_rirs.get(room_size, []))
        synthetic_rir_count += count
        print(f"  {room_size}房间合成RIR: {count}")
    
    total_rirs = real_rir_count + synthetic_rir_count
    print(f"  总RIR数量: {total_rirs}")
    
    if total_rirs == 0:
        print("❌ 没有可用的RIR文件!")
        return False
    
    # 4. 创建测试音频
    print(f"\n🎵 创建测试音频...")
    test_audio, sample_rate = create_test_audio()
    print(f"  测试音频: {len(test_audio)} 样本, {sample_rate} Hz")
    
    # 保存原始测试音频
    os.makedirs("test_output", exist_ok=True)
    sf.write("test_output/original_test.wav", test_audio, sample_rate)
    
    # 分析原始音频
    analyze_audio_characteristics(test_audio, "原始")
    
    # 5. 应用RIR处理
    print(f"\n🔄 应用RIR处理...")
    try:
        processed_audio = rir_processor.apply_rir(test_audio, room_size="all")
        print("✅ RIR处理成功")
        
        # 保存处理后的音频
        sf.write("test_output/rir_processed_test.wav", processed_audio, sample_rate)
        
        # 分析处理后的音频
        analyze_audio_characteristics(processed_audio, "RIR处理后")
        
        # 6. 比较原始和处理后的音频
        print(f"\n📈 音频对比分析:")
        
        # 检查长度变化
        length_change = len(processed_audio) - len(test_audio)
        print(f"  长度变化: {length_change} 样本")
        
        # 检查幅度变化
        original_rms = np.sqrt(np.mean(test_audio**2))
        processed_rms = np.sqrt(np.mean(processed_audio**2))
        rms_ratio = processed_rms / original_rms if original_rms > 0 else 0
        print(f"  RMS比值: {rms_ratio:.4f}")
        
        # 检查是否有明显差异
        if length_change > 0:
            print("✅ 音频长度增加，可能包含混响尾音")
        else:
            print("⚠️  音频长度未增加")
            
        if abs(rms_ratio - 1.0) > 0.1:
            print("✅ 音频幅度有明显变化")
        else:
            print("⚠️  音频幅度变化很小")
            
        # 7. 测试不同房间大小
        print(f"\n🏠 测试不同房间大小...")
        for room_size in ['small', 'medium', 'large']:
            try:
                room_config = RIRConfig(
                    rir_dir=rir_dir,
                    room_sizes=[room_size],
                    wet_level=0.7,
                    enable_synthetic_rir=True,
                    rir_probability=1.0
                )
                rir_processor_room = RIRProcessor(config=room_config)
                room_processed = rir_processor_room.apply_rir(test_audio, room_size=room_size)
                sf.write(f"test_output/rir_{room_size}_test.wav", room_processed, sample_rate)
                
                room_rms = np.sqrt(np.mean(room_processed**2))
                room_ratio = room_rms / original_rms if original_rms > 0 else 0
                print(f"  {room_size}房间 - RMS比值: {room_ratio:.4f}, 长度: {len(room_processed)}")
                
            except Exception as e:
                print(f"  {room_size}房间处理失败: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ RIR处理失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("🎯 RIR混响效果诊断工具")
    print("=" * 50)
    
    success = test_rir_processor()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ RIR诊断完成! 请检查 test_output/ 目录中的音频文件")
        print("📁 生成的文件:")
        print("  - original_test.wav: 原始测试音频")
        print("  - rir_processed_test.wav: RIR处理后的音频")
        print("  - rir_small_test.wav: 小房间RIR效果")
        print("  - rir_medium_test.wav: 中房间RIR效果")
        print("  - rir_large_test.wav: 大房间RIR效果")
        print("\n🎧 建议用音频播放器对比这些文件，听取混响效果差异")
    else:
        print("❌ RIR诊断发现问题，请检查上述错误信息")

if __name__ == "__main__":
    main()