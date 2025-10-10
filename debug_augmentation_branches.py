#!/usr/bin/env python3
"""
调试数据生成过程脚本
用于检查为什么只生成2个结果
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kws_utils.data_generator.noise_augmenter import AugmentationConfig, NoiseAugmenter

def debug_data_generation():
    """调试数据生成过程"""
    
    print("=== 数据生成调试分析 ===\n")
    
    # 模拟UI中的典型设置
    print("1. 模拟UI配置:")
    
    # 假设用户输入
    wake_words = ["小爱同学"]  # 1个唤醒词
    negative_texts = ["你好"]   # 1个负样本
    
    # UI中的设置（优化预设）
    variations = 1  # base_samples_per_word
    speakers_per_word = 2
    
    print(f"   - 唤醒词: {wake_words} (数量: {len(wake_words)})")
    print(f"   - 负样本: {negative_texts} (数量: {len(negative_texts)})")
    print(f"   - 基础TTS样本数/词: {variations}")
    print(f"   - 每词说话人数量: {speakers_per_word}")
    print()
    
    # 检查增强配置
    print("2. 增强配置检查:")
    config = AugmentationConfig(
        enable_noise=True,
        enable_rir=True,
        enable_speed_change=True,
        enable_pitch_shift=True,
        enable_compression=False
    )
    augmenter = NoiseAugmenter(config)
    branches = augmenter.get_augmentation_branches()
    
    print(f"   - 增强分支数量: {len(branches)}")
    print(f"   - 分支列表:")
    for i, branch in enumerate(branches):
        print(f"     {i+1}. {branch['name']}: {branch['description']}")
    print()
    
    # 计算预期的文件数量
    print("3. 数据量计算:")
    
    # 基础TTS样本数量
    n_wake_words = len(wake_words)
    n_negative = len(negative_texts)
    total_texts = n_wake_words + n_negative
    
    base_tts_samples = total_texts * variations * speakers_per_word
    
    print(f"   - 基础TTS样本计算:")
    print(f"     总文本数 = {n_wake_words}(唤醒词) + {n_negative}(负样本) = {total_texts}")
    print(f"     基础TTS样本 = {total_texts} × {variations}(基础样本/词) × {speakers_per_word}(说话人/词) = {base_tts_samples}")
    print()
    
    # 增强后的总样本数量
    total_augmented_samples = base_tts_samples * len(branches)
    
    print(f"   - 增强后样本计算:")
    print(f"     总样本数 = {base_tts_samples}(基础TTS) × {len(branches)}(增强分支) = {total_augmented_samples}")
    print()
    
    # 分析可能的问题
    print("4. 问题分析:")
    
    if total_texts == 2:
        print("   ✓ 发现问题：你输入了1个唤醒词 + 1个负样本 = 2个文本")
        print("   ✓ 如果只看到2个结果文件，可能的原因：")
        print("     a) 增强功能被禁用或出错")
        print("     b) 只生成了基础TTS样本，没有应用增强")
        print("     c) 说话人数量设置有问题")
        print("     d) 增强分支处理失败")
    else:
        print(f"   - 文本数量正常：{total_texts}")
    
    print()
    print("5. 建议检查:")
    print("   1. 在UI中查看'增强分支预览'，确认显示了多个分支")
    print("   2. 检查生成日志中是否有错误信息")
    print("   3. 确认输出目录中的文件结构")
    print("   4. 检查是否启用了'增强优化'选项")
    print("   5. 尝试增加唤醒词或负样本数量进行测试")
    
    return {
        'total_texts': total_texts,
        'base_tts_samples': base_tts_samples,
        'augmentation_branches': len(branches),
        'expected_total': total_augmented_samples
    }

def check_common_scenarios():
    """检查常见场景"""
    print("\n=== 常见场景分析 ===\n")
    
    scenarios = [
        {
            'name': '场景1: 最小测试（1唤醒词+1负样本）',
            'wake_words': ['小爱同学'],
            'negative_texts': ['你好'],
            'variations': 1,
            'speakers_per_word': 2
        },
        {
            'name': '场景2: 标准测试（2唤醒词+3负样本）',
            'wake_words': ['小爱同学', 'hey siri'],
            'negative_texts': ['你好', '再见', '谢谢'],
            'variations': 1,
            'speakers_per_word': 2
        },
        {
            'name': '场景3: 增强功能全部禁用',
            'wake_words': ['小爱同学'],
            'negative_texts': ['你好'],
            'variations': 1,
            'speakers_per_word': 2,
            'disable_augmentation': True
        }
    ]
    
    for scenario in scenarios:
        print(f"{scenario['name']}:")
        
        n_wake = len(scenario['wake_words'])
        n_neg = len(scenario['negative_texts'])
        total_texts = n_wake + n_neg
        variations = scenario['variations']
        speakers = scenario['speakers_per_word']
        
        base_samples = total_texts * variations * speakers
        
        if scenario.get('disable_augmentation'):
            # 禁用增强时只有原始分支
            branches = 1
        else:
            # 正常情况下有11个分支
            branches = 11
        
        total_samples = base_samples * branches
        
        print(f"  - 文本: {n_wake}唤醒词 + {n_neg}负样本 = {total_texts}")
        print(f"  - 基础样本: {total_texts} × {variations} × {speakers} = {base_samples}")
        print(f"  - 增强分支: {branches}")
        print(f"  - 总样本: {base_samples} × {branches} = {total_samples}")
        print()

if __name__ == "__main__":
    results = debug_data_generation()
    check_common_scenarios()
    
    print("=== 总结 ===")
    print("如果你只看到2个结果文件，最可能的原因是：")
    print("1. 你输入了1个唤醒词 + 1个负样本，但增强功能没有正常工作")
    print("2. 检查UI中的'增强分支预览'是否显示多个分支")
    print("3. 查看生成日志中是否有增强处理的相关信息")
    print("4. 确认输出目录的文件结构是否正确")