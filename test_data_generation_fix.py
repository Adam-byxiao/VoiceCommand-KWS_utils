#!/usr/bin/env python3
"""
测试数据生成修复脚本
验证增强优化功能是否正常工作
"""

import sys
import os
import tempfile
import shutil
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kws_utils.data_generator.data_generator import DataGenerator, DataGenerationConfig
from kws_utils.data_generator.tts_generator import TTSConfig
from kws_utils.data_generator.noise_augmenter import AugmentationConfig

def test_data_generation():
    """测试数据生成功能"""
    
    print("=== 测试数据生成修复 ===\n")
    
    # 创建临时输出目录
    temp_dir = tempfile.mkdtemp(prefix="kws_test_")
    print(f"临时输出目录: {temp_dir}")
    
    try:
        # 配置TTS
        tts_config = TTSConfig(
            engine="piper"
        )
        
        # 配置增强（启用所有功能）
        augmentation_config = AugmentationConfig(
            enable_noise=True,
            enable_rir=True,
            enable_speed_change=True,
            enable_pitch_shift=True,
            enable_compression=False
        )
        
        # 配置数据生成
        data_config = DataGenerationConfig(
            output_dir=temp_dir,
            sample_rate=16000,
            tts_config=tts_config,
            augmentation_config=augmentation_config,
            base_samples_per_word=1,  # 每个词1个基础样本
            speakers_per_word=2,      # 每个词2个说话人
            enable_augmentation_optimization=True  # 启用增强优化
        )
        
        # 创建数据生成器
        generator = DataGenerator(data_config)
        
        # 测试数据
        wake_words = ["小爱同学"]
        negative_texts = ["你好"]
        
        print("1. 测试配置:")
        print(f"   - 唤醒词: {wake_words}")
        print(f"   - 负样本: {negative_texts}")
        print(f"   - 基础样本/词: {data_config.base_samples_per_word}")
        print(f"   - 说话人/词: {data_config.speakers_per_word}")
        print(f"   - 增强优化: {data_config.enable_augmentation_optimization}")
        print()
        
        # 检查增强分支
        branches = generator.noise_augmenter.get_augmentation_branches()
        print(f"2. 增强分支数量: {len(branches)}")
        for i, branch in enumerate(branches[:5]):  # 只显示前5个
            print(f"   - {branch['name']}: {branch['description']}")
        if len(branches) > 5:
            print(f"   - ... 还有 {len(branches) - 5} 个分支")
        print()
        
        # 预期结果计算
        total_texts = len(wake_words) + len(negative_texts)
        base_samples = total_texts * data_config.base_samples_per_word * data_config.speakers_per_word
        expected_total = base_samples * len(branches)
        
        print("3. 预期结果:")
        print(f"   - 总文本数: {total_texts}")
        print(f"   - 基础样本数: {base_samples}")
        print(f"   - 增强分支数: {len(branches)}")
        print(f"   - 预期总样本数: {expected_total}")
        print()
        
        # 执行生成（只生成少量样本进行测试）
        print("4. 开始生成测试...")
        
        # 生成正样本
        print("   - 生成正样本...")
        positive_samples = generator.generate_positive_samples(wake_words)
        print(f"     生成了 {len(positive_samples)} 个正样本")
        
        # 生成负样本
        print("   - 生成负样本...")
        negative_samples = generator.generate_negative_samples(negative_texts)
        print(f"     生成了 {len(negative_samples)} 个负样本")
        
        # 应用增强
        print("   - 应用增强...")
        all_base_samples = positive_samples + negative_samples
        augmented_samples = generator.apply_systematic_augmentation(all_base_samples)
        print(f"     生成了 {len(augmented_samples)} 个增强样本")
        
        print()
        print("5. 结果分析:")
        print(f"   - 基础样本: {len(all_base_samples)}")
        print(f"   - 增强样本: {len(augmented_samples)}")
        print(f"   - 预期样本: {expected_total}")
        
        if len(augmented_samples) == expected_total:
            print("   ✅ 结果正确！增强功能正常工作")
        elif len(augmented_samples) > 0:
            print(f"   ⚠️  样本数量不符合预期，但有生成样本")
            print(f"      实际: {len(augmented_samples)}, 预期: {expected_total}")
        else:
            print("   ❌ 没有生成任何增强样本，可能有问题")
        
        # 检查输出目录结构
        print()
        print("6. 输出目录结构:")
        for root, dirs, files in os.walk(temp_dir):
            level = root.replace(temp_dir, '').count(os.sep)
            indent = ' ' * 2 * level
            print(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 2 * (level + 1)
            for file in files[:5]:  # 只显示前5个文件
                print(f"{subindent}{file}")
            if len(files) > 5:
                print(f"{subindent}... 还有 {len(files) - 5} 个文件")
        
        return len(augmented_samples) == expected_total
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # 清理临时目录
        try:
            shutil.rmtree(temp_dir)
            print(f"\n临时目录已清理: {temp_dir}")
        except:
            print(f"\n警告: 无法清理临时目录: {temp_dir}")

if __name__ == "__main__":
    success = test_data_generation()
    
    print("\n=== 测试总结 ===")
    if success:
        print("✅ 数据生成功能正常，修复成功！")
        print("现在你应该能看到完整的增强样本了。")
    else:
        print("❌ 数据生成仍有问题，需要进一步调试。")
    
    print("\n建议:")
    print("1. 在UI中重新尝试生成数据")
    print("2. 检查生成日志中的详细信息")
    print("3. 确认输出目录中的文件数量")