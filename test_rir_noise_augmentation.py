#!/usr/bin/env python3
"""
测试RIR和噪音增强效果的脚本
"""

import os
import random
import numpy as np
import soundfile as sf
import librosa
from pathlib import Path
import matplotlib.pyplot as plt
from scipy.signal import convolve

def load_random_rir(rir_dir="data/rir"):
    """随机加载一个RIR文件"""
    rir_files = []
    for root, dirs, files in os.walk(rir_dir):
        for file in files:
            if file.endswith('.wav'):
                rir_files.append(os.path.join(root, file))
    
    if not rir_files:
        print(f"未找到RIR文件在 {rir_dir}")
        return None, None
    
    rir_file = random.choice(rir_files)
    print(f"加载RIR文件: {rir_file}")
    
    try:
        rir, sr = sf.read(rir_file)
        return rir, sr
    except Exception as e:
        print(f"加载RIR文件失败: {e}")
        return None, None

def load_random_noise(noise_dir="data/noise"):
    """随机加载一个噪音文件"""
    noise_files = []
    for root, dirs, files in os.walk(noise_dir):
        for file in files:
            if file.endswith('.wav'):
                noise_files.append(os.path.join(root, file))
    
    if not noise_files:
        print(f"未找到噪音文件在 {noise_dir}")
        return None, None
    
    noise_file = random.choice(noise_files)
    print(f"加载噪音文件: {noise_file}")
    
    try:
        noise, sr = sf.read(noise_file)
        return noise, sr
    except Exception as e:
        print(f"加载噪音文件失败: {e}")
        return None, None

def apply_rir(audio, rir):
    """应用房间脉冲响应"""
    if rir.ndim > 1:
        rir = rir[:, 0]  # 使用第一个通道
    
    # 卷积应用RIR
    reverb_audio = convolve(audio, rir, mode='full')
    
    # 截取到原始长度
    reverb_audio = reverb_audio[:len(audio)]
    
    # 归一化
    reverb_audio = reverb_audio / np.max(np.abs(reverb_audio))
    
    return reverb_audio

def add_noise(audio, noise, snr_db=10):
    """添加噪音到音频"""
    if noise.ndim > 1:
        noise = noise[:, 0]  # 使用第一个通道
    
    # 调整噪音长度
    if len(noise) < len(audio):
        # 重复噪音
        repeat_times = (len(audio) // len(noise)) + 1
        noise = np.tile(noise, repeat_times)
    
    noise = noise[:len(audio)]
    
    # 计算信噪比
    signal_power = np.mean(audio ** 2)
    noise_power = np.mean(noise ** 2)
    
    # 调整噪音功率
    target_noise_power = signal_power / (10 ** (snr_db / 10))
    noise_scale = np.sqrt(target_noise_power / noise_power)
    
    noisy_audio = audio + noise * noise_scale
    
    # 归一化
    noisy_audio = noisy_audio / np.max(np.abs(noisy_audio))
    
    return noisy_audio

def create_test_audio():
    """创建测试音频信号"""
    sr = 16000
    duration = 2.0  # 2秒
    t = np.linspace(0, duration, int(sr * duration))
    
    # 创建一个简单的测试信号（正弦波 + 语音模拟）
    freq1 = 440  # A4音符
    freq2 = 880  # A5音符
    
    audio = 0.5 * np.sin(2 * np.pi * freq1 * t) + 0.3 * np.sin(2 * np.pi * freq2 * t)
    
    # 添加一些包络
    envelope = np.exp(-t * 0.5)
    audio = audio * envelope
    
    return audio, sr

def plot_comparison(original, reverb, noisy, reverb_noisy, sr, save_path="augmentation_comparison.png"):
    """绘制增强前后的对比图"""
    fig, axes = plt.subplots(4, 2, figsize=(15, 12))
    
    # 时域图
    time = np.linspace(0, len(original) / sr, len(original))
    
    axes[0, 0].plot(time, original)
    axes[0, 0].set_title('原始音频')
    axes[0, 0].set_ylabel('幅度')
    
    axes[1, 0].plot(time, reverb)
    axes[1, 0].set_title('应用RIR后')
    axes[1, 0].set_ylabel('幅度')
    
    axes[2, 0].plot(time, noisy)
    axes[2, 0].set_title('添加噪音后')
    axes[2, 0].set_ylabel('幅度')
    
    axes[3, 0].plot(time, reverb_noisy)
    axes[3, 0].set_title('RIR + 噪音')
    axes[3, 0].set_xlabel('时间 (秒)')
    axes[3, 0].set_ylabel('幅度')
    
    # 频域图
    def plot_spectrum(ax, audio, title):
        freqs = np.fft.fftfreq(len(audio), 1/sr)
        fft = np.fft.fft(audio)
        magnitude = np.abs(fft)
        
        # 只显示正频率部分
        positive_freqs = freqs[:len(freqs)//2]
        positive_magnitude = magnitude[:len(magnitude)//2]
        
        ax.semilogy(positive_freqs, positive_magnitude)
        ax.set_title(f'{title} - 频谱')
        ax.set_ylabel('幅度')
        if title == 'RIR + 噪音':
            ax.set_xlabel('频率 (Hz)')
    
    plot_spectrum(axes[0, 1], original, '原始音频')
    plot_spectrum(axes[1, 1], reverb, '应用RIR后')
    plot_spectrum(axes[2, 1], noisy, '添加噪音后')
    plot_spectrum(axes[3, 1], reverb_noisy, 'RIR + 噪音')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    print(f"对比图已保存到: {save_path}")
    plt.close()

def main():
    print("=== RIR和噪音增强效果测试 ===")
    
    # 检查数据目录
    if not os.path.exists("data/rir"):
        print("错误: data/rir 目录不存在")
        return
    
    if not os.path.exists("data/noise"):
        print("错误: data/noise 目录不存在")
        return
    
    # 创建测试音频
    print("\n1. 创建测试音频...")
    original_audio, sr = create_test_audio()
    
    # 加载RIR
    print("\n2. 加载随机RIR文件...")
    rir, rir_sr = load_random_rir()
    if rir is None:
        print("无法加载RIR文件，跳过RIR测试")
        return
    
    # 重采样RIR到目标采样率
    if rir_sr != sr:
        rir = librosa.resample(rir, orig_sr=rir_sr, target_sr=sr)
    
    # 加载噪音
    print("\n3. 加载随机噪音文件...")
    noise, noise_sr = load_random_noise()
    if noise is None:
        print("无法加载噪音文件，跳过噪音测试")
        return
    
    # 重采样噪音到目标采样率
    if noise_sr != sr:
        noise = librosa.resample(noise, orig_sr=noise_sr, target_sr=sr)
    
    # 应用增强
    print("\n4. 应用增强效果...")
    reverb_audio = apply_rir(original_audio, rir)
    noisy_audio = add_noise(original_audio, noise, snr_db=10)
    reverb_noisy_audio = add_noise(reverb_audio, noise, snr_db=10)
    
    # 保存音频文件
    print("\n5. 保存增强后的音频文件...")
    output_dir = "test_augmentation_output"
    os.makedirs(output_dir, exist_ok=True)
    
    sf.write(f"{output_dir}/original.wav", original_audio, sr)
    sf.write(f"{output_dir}/reverb.wav", reverb_audio, sr)
    sf.write(f"{output_dir}/noisy.wav", noisy_audio, sr)
    sf.write(f"{output_dir}/reverb_noisy.wav", reverb_noisy_audio, sr)
    
    print(f"音频文件已保存到: {output_dir}/")
    
    # 生成对比图
    print("\n6. 生成对比图...")
    plot_comparison(original_audio, reverb_audio, noisy_audio, reverb_noisy_audio, sr, 
                   f"{output_dir}/augmentation_comparison.png")
    
    # 统计信息
    print("\n=== 统计信息 ===")
    print(f"原始音频长度: {len(original_audio)/sr:.2f} 秒")
    print(f"RIR长度: {len(rir)/sr:.3f} 秒")
    print(f"噪音长度: {len(noise)/sr:.2f} 秒")
    print(f"采样率: {sr} Hz")
    
    # 计算音频特征
    def calculate_features(audio, name):
        rms = np.sqrt(np.mean(audio**2))
        peak = np.max(np.abs(audio))
        zero_crossings = np.sum(np.diff(np.sign(audio)) != 0)
        print(f"{name}: RMS={rms:.4f}, Peak={peak:.4f}, Zero Crossings={zero_crossings}")
    
    print("\n音频特征:")
    calculate_features(original_audio, "原始音频")
    calculate_features(reverb_audio, "RIR增强")
    calculate_features(noisy_audio, "噪音增强")
    calculate_features(reverb_noisy_audio, "RIR+噪音")
    
    print("\n测试完成！")

if __name__ == "__main__":
    main()